# -*- coding: utf-8 -*-
"""
Configuration Utility
配置管理工具模块
"""

import os
import json
import yaml
import time
import threading
from typing import Dict, Any, Optional, Callable, List
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from .logger import get_logger
from .exceptions import ConfigurationException

logger = get_logger("config")

# 全局配置缓存
_config_cache: Optional[Dict[str, Any]] = None
_config_file_path: Optional[str] = None
_config_observers: List[Observer] = []
_config_listeners: List[Callable] = []
_last_modified: Optional[float] = None

def get_config(config_file: Optional[str] = None) -> Dict[str, Any]:
    """
    获取配置信息
    
    Args:
        config_file: 配置文件路径
        
    Returns:
        Dict[str, Any]: 配置信息
    """
    global _config_cache, _config_file_path, _last_modified
    
    # 如果没有指定配置文件，使用默认路径
    if not config_file:
        current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        config_file = os.path.join(current_dir, "config", "config.yaml")
    
    # 如果配置文件路径改变，重新加载
    if _config_file_path != config_file:
        _config_cache = None
        _config_file_path = config_file
        _stop_file_watchers()
        _start_file_watcher(config_file)
    
    # 如果配置已缓存，直接返回
    if _config_cache is not None:
        return _config_cache
    
    # 检查文件修改时间
    if os.path.exists(config_file):
        current_modified = os.path.getmtime(config_file)
        if _last_modified is None or current_modified > _last_modified:
            _last_modified = current_modified
            _config_cache = None
    
    try:
        # 加载配置文件
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                if config_file.endswith('.yaml') or config_file.endswith('.yml'):
                    _config_cache = yaml.safe_load(f)
                elif config_file.endswith('.json'):
                    _config_cache = json.load(f)
                else:
                    logger.warning(f"不支持的配置文件格式: {config_file}")
                    _config_cache = {}
            
            # 验证配置
            _validate_config(_config_cache)
            
            logger.info(f"✅ 配置文件加载成功: {config_file}")
        else:
            logger.warning(f"⚠️ 配置文件不存在: {config_file}")
            _config_cache = {}
        
        # 合并环境变量
        _merge_env_variables(_config_cache)
        
        return _config_cache
        
    except Exception as e:
        logger.error(f"❌ 配置文件加载失败: {str(e)}")
        _config_cache = {}
        return _config_cache

def _merge_env_variables(config: Dict[str, Any]) -> None:
    """
    合并环境变量到配置中
    
    Args:
        config: 配置字典
    """
    # 支持的环境变量前缀
    env_prefixes = ['SMARTREADER_', 'TTS_', 'ANALYSIS_']
    
    for key, value in os.environ.items():
        # 检查是否是相关环境变量
        for prefix in env_prefixes:
            if key.startswith(prefix):
                # 移除前缀并转换为小写
                config_key = key[len(prefix):].lower()
                
                # 尝试解析值
                parsed_value = _parse_env_value(value)
                
                # 嵌套设置配置值
                _set_nested_config(config, config_key, parsed_value)
                
                logger.debug(f"环境变量 {key} -> {config_key} = {parsed_value}")

def _parse_env_value(value: str) -> Any:
    """
    解析环境变量值
    
    Args:
        value: 环境变量值
        
    Returns:
        Any: 解析后的值
    """
    # 尝试解析为JSON
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        pass
    
    # 尝试解析为布尔值
    if value.lower() in ('true', 'yes', '1', 'on'):
        return True
    elif value.lower() in ('false', 'no', '0', 'off'):
        return False
    
    # 尝试解析为数字
    try:
        if '.' in value:
            return float(value)
        else:
            return int(value)
    except ValueError:
        pass
    
    # 返回字符串
    return value

def _validate_config(config: Dict[str, Any]) -> None:
    """
    验证配置的完整性和正确性
    
    Args:
        config: 配置字典
        
    Raises:
        ConfigurationException: 配置验证失败
    """
    # 验证必需的配置项
    required_sections = ['server', 'analysis', 'tts', 'logging']
    
    for section in required_sections:
        if section not in config:
            logger.warning(f"配置中缺少必需的节: {section}")
            config[section] = {}
    
    # 验证服务器配置
    server_config = config.get('server', {})
    if 'host' not in server_config:
        server_config['host'] = '0.0.0.0'
    if 'port' not in server_config:
        server_config['port'] = 8080
    
    # 验证TTS配置
    tts_config = config.get('tts', {})
    if 'max_text_length' not in tts_config:
        tts_config['max_text_length'] = 5000
    
    # 验证分析配置
    analysis_config = config.get('analysis', {})
    if 'max_text_length' not in analysis_config:
        analysis_config['max_text_length'] = 10000
    
    logger.debug("✅ 配置验证完成")

def _start_file_watcher(config_file: str) -> None:
    """
    启动配置文件监控
    
    Args:
        config_file: 配置文件路径
    """
    try:
        if not os.path.exists(config_file):
            return
        
        class ConfigFileHandler(FileSystemEventHandler):
            def on_modified(self, event):
                if event.src_path == config_file:
                    logger.info(f"🔄 检测到配置文件变更: {config_file}")
                    time.sleep(0.1)  # 等待文件写入完成
                    reload_config()
                    _notify_config_listeners()
        
        observer = Observer()
        observer.schedule(ConfigFileHandler(), path=os.path.dirname(config_file), recursive=False)
        observer.start()
        _config_observers.append(observer)
        logger.info(f"✅ 配置文件监控已启动: {config_file}")
        
    except Exception as e:
        logger.error(f"❌ 启动配置文件监控失败: {str(e)}")

def _stop_file_watchers() -> None:
    """
    停止所有配置文件监控
    """
    global _config_observers
    
    for observer in _config_observers:
        try:
            observer.stop()
            observer.join()
        except Exception as e:
            logger.error(f"❌ 停止配置文件监控失败: {str(e)}")
    
    _config_observers = []

def _notify_config_listeners() -> None:
    """
    通知所有配置监听器
    """
    for listener in _config_listeners:
        try:
            listener()
        except Exception as e:
            logger.error(f"❌ 配置监听器执行失败: {str(e)}")

def add_config_listener(listener: Callable) -> None:
    """
    添加配置变更监听器
    
    Args:
        listener: 监听器函数
    """
    _config_listeners.append(listener)
    logger.info(f"✅ 配置监听器已添加，当前监听器数量: {len(_config_listeners)}")

def remove_config_listener(listener: Callable) -> None:
    """
    移除配置变更监听器
    
    Args:
        listener: 监听器函数
    """
    if listener in _config_listeners:
        _config_listeners.remove(listener)
        logger.info(f"✅ 配置监听器已移除，当前监听器数量: {len(_config_listeners)}")

def _set_nested_config(config: Dict[str, Any], key: str, value: Any) -> None:
    """
    设置嵌套配置值
    
    Args:
        config: 配置字典
        key: 配置键（支持点号分隔的嵌套键）
        value: 配置值
    """
    keys = key.split('_')
    
    # 如果键包含下划线，视为嵌套结构
    if len(keys) > 1:
        current = config
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        current[keys[-1]] = value
    else:
        config[key] = value

def get_server_config() -> Dict[str, Any]:
    """
    获取服务器配置
    
    Returns:
        Dict[str, Any]: 服务器配置
    """
    config = get_config()
    return config.get("server", {
        "host": "0.0.0.0",
        "port": 8080,
        "debug": False,
        "reload": True
    })

def get_analysis_config() -> Dict[str, Any]:
    """
    获取分析配置
    
    Returns:
        Dict[str, Any]: 分析配置
    """
    config = get_config()
    return config.get("analysis", {
        "default_analysis_type": "basic",
        "enable_context": True,
        "max_text_length": 10000,
        "cache_results": True
    })

def get_tts_config() -> Dict[str, Any]:
    """
    获取TTS配置
    
    Returns:
        Dict[str, Any]: TTS配置
    """
    config = get_config()
    tts_config = config.get("tts", {})
    
    # 如果配置为空，尝试加载原有的tts_infer.yaml
    if not tts_config:
        current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        tts_config_path = os.path.join(current_dir, "config", "tts_infer.yaml")
        
        if os.path.exists(tts_config_path):
            try:
                with open(tts_config_path, 'r', encoding='utf-8') as f:
                    tts_config = yaml.safe_load(f)
                logger.info(f"✅ TTS配置文件加载成功: {tts_config_path}")
            except Exception as e:
                logger.error(f"❌ TTS配置文件加载失败: {str(e)}")
                tts_config = {}
    
    return tts_config

def get_models_config() -> Dict[str, Any]:
    """
    获取模型配置
    
    Returns:
        Dict[str, Any]: 模型配置
    """
    config = get_config()
    models_config = config.get("models", {})
    
    # 如果配置为空，尝试加载原有的models.json
    if not models_config:
        current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        models_config_path = os.path.join(current_dir, "config", "models.json")
        
        if os.path.exists(models_config_path):
            try:
                with open(models_config_path, 'r', encoding='utf-8') as f:
                    models_config = json.load(f)
                logger.info(f"✅ 模型配置文件加载成功: {models_config_path}")
            except Exception as e:
                logger.error(f"❌ 模型配置文件加载失败: {str(e)}")
                models_config = {}
    
    return models_config

def get_logging_config() -> Dict[str, Any]:
    """
    获取日志配置
    
    Returns:
        Dict[str, Any]: 日志配置
    """
    config = get_config()
    return config.get("logging", {
        "level": "INFO",
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        "file": "smartreader.log",
        "max_size": "10MB",
        "backup_count": 5
    })

def get_database_config() -> Dict[str, Any]:
    """
    获取数据库配置
    
    Returns:
        Dict[str, Any]: 数据库配置
    """
    config = get_config()
    return config.get("database", {
        "type": "sqlite",
        "path": "data/smartreader.db"
    })

def get_cache_config() -> Dict[str, Any]:
    """
    获取缓存配置
    
    Returns:
        Dict[str, Any]: 缓存配置
    """
    config = get_config()
    return config.get("cache", {
        "type": "memory",
        "ttl": 3600,
        "max_size": 1000
    })

def reload_config() -> None:
    """
    重新加载配置
    """
    global _config_cache, _last_modified
    _config_cache = None
    _last_modified = None
    logger.info("🔄 配置已重新加载")

def get_config_version() -> str:
    """
    获取配置版本信息
    
    Returns:
        str: 配置版本
    """
    if _config_file_path and os.path.exists(_config_file_path):
        return str(int(os.path.getmtime(_config_file_path)))
    return "unknown"

def get_config_info() -> Dict[str, Any]:
    """
    获取配置信息
    
    Returns:
        Dict[str, Any]: 配置信息
    """
    return {
        "config_file": _config_file_path,
        "config_version": get_config_version(),
        "last_modified": _last_modified,
        "is_watching": len(_config_observers) > 0,
        "listener_count": len(_config_listeners)
    }

def update_config(key: str, value: Any, save: bool = False) -> None:
    """
    更新配置
    
    Args:
        key: 配置键
        value: 配置值
        save: 是否保存到文件
    """
    config = get_config()
    
    # 设置配置值
    _set_nested_config(config, key, value)
    
    # 更新缓存
    global _config_cache
    _config_cache = config
    
    logger.info(f"✅ 配置已更新: {key} = {value}")
    
    # 如果需要保存到文件
    if save and _config_file_path:
        try:
            with open(_config_file_path, 'w', encoding='utf-8') as f:
                if _config_file_path.endswith('.yaml') or _config_file_path.endswith('.yml'):
                    yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
                elif _config_file_path.endswith('.json'):
                    json.dump(config, f, indent=2, ensure_ascii=False)
            
            logger.info(f"✅ 配置已保存到文件: {_config_file_path}")
        except Exception as e:
            logger.error(f"❌ 配置保存失败: {str(e)}")

def get_feature_flags() -> Dict[str, bool]:
    """
    获取功能开关
    
    Returns:
        Dict[str, bool]: 功能开关
    """
    config = get_config()
    return config.get("features", {
        "enable_llm_analysis": True,
        "enable_context_management": True,
        "enable_voice_allocation": True,
        "enable_cache": True,
        "enable_api_documentation": True
    })

def is_feature_enabled(feature_name: str) -> bool:
    """
    检查功能是否启用
    
    Args:
        feature_name: 功能名称
        
    Returns:
        bool: 是否启用
    """
    flags = get_feature_flags()
    return flags.get(feature_name, False)