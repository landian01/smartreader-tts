# -*- coding: utf-8 -*-
"""
Configuration Validation Utility
配置验证工具模块
"""

import os
import re
import ipaddress
from typing import Dict, Any, List, Optional, Tuple, Union
from pathlib import Path
from .logger import get_logger
from .config import get_config
from .exceptions import ConfigurationException, ValidationException

logger = get_logger("config_validation")


class ConfigValidator:
    """配置验证器"""
    
    def __init__(self):
        self.validators = {
            "server": self._validate_server_config,
            "analysis": self._validate_analysis_config,
            "tts": self._validate_tts_config,
            "logging": self._validate_logging_config,
            "database": self._validate_database_config,
            "cache": self._validate_cache_config,
            "monitoring": self._validate_monitoring_config,
            "security": self._validate_security_config,
            "performance": self._validate_performance_config
        }
        
    def validate_config(self, config: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        验证配置
        
        Args:
            config: 配置字典
            
        Returns:
            Tuple[bool, List[str]]: (是否有效, 错误信息列表)
        """
        errors = []
        
        # 验证必需的配置节
        required_sections = ["server", "analysis", "tts", "logging"]
        for section in required_sections:
            if section not in config:
                errors.append(f"缺少必需的配置节: {section}")
                
        # 验证各个配置节
        for section_name, section_config in config.items():
            if section_name in self.validators:
                try:
                    section_errors = self.validators[section_name](section_config)
                    errors.extend(section_errors)
                except Exception as e:
                    errors.append(f"配置节 {section_name} 验证失败: {str(e)}")
                    
        return len(errors) == 0, errors
        
    def _validate_server_config(self, config: Dict[str, Any]) -> List[str]:
        """验证服务器配置"""
        errors = []
        
        # 验证host
        if "host" in config:
            host = config["host"]
            if not isinstance(host, str):
                errors.append("server.host 必须是字符串")
            elif host not in ["0.0.0.0", "127.0.0.1", "localhost"]:
                try:
                    ipaddress.ip_address(host)
                except ValueError:
                    errors.append("server.host 必须是有效的IP地址或hostname")
                    
        # 验证port
        if "port" in config:
            port = config["port"]
            if not isinstance(port, int):
                errors.append("server.port 必须是整数")
            elif port < 1 or port > 65535:
                errors.append("server.port 必须在1-65535范围内")
                
        # 验证debug
        if "debug" in config:
            debug = config["debug"]
            if not isinstance(debug, bool):
                errors.append("server.debug 必须是布尔值")
                
        # 验证cors_origins
        if "cors_origins" in config:
            cors_origins = config["cors_origins"]
            if not isinstance(cors_origins, list):
                errors.append("server.cors_origins 必须是列表")
            else:
                for origin in cors_origins:
                    if not isinstance(origin, str):
                        errors.append("server.cors_origins 中的每个元素必须是字符串")
                        
        return errors
        
    def _validate_analysis_config(self, config: Dict[str, Any]) -> List[str]:
        """验证分析配置"""
        errors = []
        
        # 验证max_text_length
        if "max_text_length" in config:
            max_length = config["max_text_length"]
            if not isinstance(max_length, int):
                errors.append("analysis.max_text_length 必须是整数")
            elif max_length < 1 or max_length > 100000:
                errors.append("analysis.max_text_length 必须在1-100000范围内")
                
        # 验证cache_results
        if "cache_results" in config:
            cache_results = config["cache_results"]
            if not isinstance(cache_results, bool):
                errors.append("analysis.cache_results 必须是布尔值")
                
        # 验证cache_ttl
        if "cache_ttl" in config:
            cache_ttl = config["cache_ttl"]
            if not isinstance(cache_ttl, int):
                errors.append("analysis.cache_ttl 必须是整数")
            elif cache_ttl < 0:
                errors.append("analysis.cache_ttl 必须是非负整数")
                
        # 验证analyzers配置
        if "analyzers" in config:
            analyzers = config["analyzers"]
            if not isinstance(analyzers, dict):
                errors.append("analysis.analyzers 必须是字典")
            else:
                for analyzer_name, analyzer_config in analyzers.items():
                    if not isinstance(analyzer_config, dict):
                        errors.append(f"analysis.analyzers.{analyzer_name} 必须是字典")
                    else:
                        # 验证enabled字段
                        if "enabled" in analyzer_config:
                            enabled = analyzer_config["enabled"]
                            if not isinstance(enabled, bool):
                                errors.append(f"analysis.analyzers.{analyzer_name}.enabled 必须是布尔值")
                                
        return errors
        
    def _validate_tts_config(self, config: Dict[str, Any]) -> List[str]:
        """验证TTS配置"""
        errors = []
        
        # 验证max_text_length
        if "max_text_length" in config:
            max_length = config["max_text_length"]
            if not isinstance(max_length, int):
                errors.append("tts.max_text_length 必须是整数")
            elif max_length < 1 or max_length > 10000:
                errors.append("tts.max_text_length 必须在1-10000范围内")
                
        # 验证sample_rate
        if "sample_rate" in config:
            sample_rate = config["sample_rate"]
            if not isinstance(sample_rate, int):
                errors.append("tts.sample_rate 必须是整数")
            elif sample_rate not in [8000, 16000, 22050, 44100, 48000]:
                errors.append("tts.sample_rate 必须是有效的采样率 (8000, 16000, 22050, 44100, 48000)")
                
        # 验证audio_format
        if "audio_format" in config:
            audio_format = config["audio_format"]
            if not isinstance(audio_format, str):
                errors.append("tts.audio_format 必须是字符串")
            elif audio_format not in ["wav", "mp3", "ogg"]:
                errors.append("tts.audio_format 必须是有效的音频格式 (wav, mp3, ogg)")
                
        # 验证emotions
        if "emotions" in config:
            emotions = config["emotions"]
            if not isinstance(emotions, list):
                errors.append("tts.emotions 必须是列表")
            else:
                valid_emotions = ["normal", "happy", "sad", "angry", "calm", "energetic", "wise", "mysterious"]
                for emotion in emotions:
                    if not isinstance(emotion, str):
                        errors.append("tts.emotions 中的每个元素必须是字符串")
                    elif emotion not in valid_emotions:
                        errors.append(f"tts.emotions 包含无效的情感: {emotion}")
                        
        return errors
        
    def _validate_logging_config(self, config: Dict[str, Any]) -> List[str]:
        """验证日志配置"""
        errors = []
        
        # 验证level
        if "level" in config:
            level = config["level"]
            valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
            if not isinstance(level, str):
                errors.append("logging.level 必须是字符串")
            elif level.upper() not in valid_levels:
                errors.append(f"logging.level 必须是有效的日志级别: {valid_levels}")
                
        # 验证file
        if "file" in config:
            log_file = config["file"]
            if not isinstance(log_file, str):
                errors.append("logging.file 必须是字符串")
            else:
                # 检查文件路径是否有效
                try:
                    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
                except Exception:
                    errors.append(f"logging.file 路径无效: {log_file}")
                    
        # 验证max_size
        if "max_size" in config:
            max_size = config["max_size"]
            if not isinstance(max_size, str):
                errors.append("logging.max_size 必须是字符串")
            elif not re.match(r'^\d+[KMG]B$', max_size.upper()):
                errors.append("logging.max_size 格式无效，例如: 10MB, 1GB")
                
        # 验证backup_count
        if "backup_count" in config:
            backup_count = config["backup_count"]
            if not isinstance(backup_count, int):
                errors.append("logging.backup_count 必须是整数")
            elif backup_count < 0 or backup_count > 100:
                errors.append("logging.backup_count 必须在0-100范围内")
                
        return errors
        
    def _validate_database_config(self, config: Dict[str, Any]) -> List[str]:
        """验证数据库配置"""
        errors = []
        
        # 验证type
        if "type" in config:
            db_type = config["type"]
            valid_types = ["sqlite", "mysql", "postgresql"]
            if not isinstance(db_type, str):
                errors.append("database.type 必须是字符串")
            elif db_type not in valid_types:
                errors.append(f"database.type 必须是有效的数据库类型: {valid_types}")
                
        # 验证path (SQLite)
        if config.get("type") == "sqlite" and "path" in config:
            path = config["path"]
            if not isinstance(path, str):
                errors.append("database.path 必须是字符串")
            else:
                # 检查路径是否有效
                try:
                    Path(path).parent.mkdir(parents=True, exist_ok=True)
                except Exception:
                    errors.append(f"database.path 路径无效: {path}")
                    
        # 验证MySQL配置
        if config.get("type") == "mysql":
            mysql_config = config.get("mysql", {})
            required_fields = ["host", "port", "database", "username"]
            for field in required_fields:
                if field not in mysql_config:
                    errors.append(f"database.mysql.{field} 是必需的")
                elif not isinstance(mysql_config[field], str):
                    errors.append(f"database.mysql.{field} 必须是字符串")
                    
            if "port" in mysql_config and not isinstance(mysql_config["port"], int):
                errors.append("database.mysql.port 必须是整数")
                
        # 验证PostgreSQL配置
        if config.get("type") == "postgresql":
            pg_config = config.get("postgresql", {})
            required_fields = ["host", "port", "database", "username"]
            for field in required_fields:
                if field not in pg_config:
                    errors.append(f"database.postgresql.{field} 是必需的")
                elif not isinstance(pg_config[field], str):
                    errors.append(f"database.postgresql.{field} 必须是字符串")
                    
            if "port" in pg_config and not isinstance(pg_config["port"], int):
                errors.append("database.postgresql.port 必须是整数")
                
        return errors
        
    def _validate_cache_config(self, config: Dict[str, Any]) -> List[str]:
        """验证缓存配置"""
        errors = []
        
        # 验证type
        if "type" in config:
            cache_type = config["type"]
            valid_types = ["memory", "redis", "file"]
            if not isinstance(cache_type, str):
                errors.append("cache.type 必须是字符串")
            elif cache_type not in valid_types:
                errors.append(f"cache.type 必须是有效的缓存类型: {valid_types}")
                
        # 验证ttl
        if "ttl" in config:
            ttl = config["ttl"]
            if not isinstance(ttl, int):
                errors.append("cache.ttl 必须是整数")
            elif ttl < 0:
                errors.append("cache.ttl 必须是非负整数")
                
        # 验证max_size
        if "max_size" in config:
            max_size = config["max_size"]
            if not isinstance(max_size, int):
                errors.append("cache.max_size 必须是整数")
            elif max_size < 1:
                errors.append("cache.max_size 必须是正整数")
                
        # 验证Redis配置
        if config.get("type") == "redis":
            redis_config = config.get("redis", {})
            required_fields = ["host", "port"]
            for field in required_fields:
                if field not in redis_config:
                    errors.append(f"cache.redis.{field} 是必需的")
                elif not isinstance(redis_config[field], (str, int)):
                    errors.append(f"cache.redis.{field} 必须是字符串或整数")
                    
        return errors
        
    def _validate_monitoring_config(self, config: Dict[str, Any]) -> List[str]:
        """验证监控配置"""
        errors = []
        
        # 验证enable_metrics
        if "enable_metrics" in config:
            enable_metrics = config["enable_metrics"]
            if not isinstance(enable_metrics, bool):
                errors.append("monitoring.enable_metrics 必须是布尔值")
                
        # 验证metrics_port
        if "metrics_port" in config:
            metrics_port = config["metrics_port"]
            if not isinstance(metrics_port, int):
                errors.append("monitoring.metrics_port 必须是整数")
            elif metrics_port < 1 or metrics_port > 65535:
                errors.append("monitoring.metrics_port 必须在1-65535范围内")
                
        # 验证health_check_interval
        if "health_check_interval" in config:
            interval = config["health_check_interval"]
            if not isinstance(interval, int):
                errors.append("monitoring.health_check_interval 必须是整数")
            elif interval < 1 or interval > 3600:
                errors.append("monitoring.health_check_interval 必须在1-3600范围内")
                
        return errors
        
    def _validate_security_config(self, config: Dict[str, Any]) -> List[str]:
        """验证安全配置"""
        errors = []
        
        # 验证enable_cors
        if "enable_cors" in config:
            enable_cors = config["enable_cors"]
            if not isinstance(enable_cors, bool):
                errors.append("security.enable_cors 必须是布尔值")
                
        # 验证enable_api_key
        if "enable_api_key" in config:
            enable_api_key = config["enable_api_key"]
            if not isinstance(enable_api_key, bool):
                errors.append("security.enable_api_key 必须是布尔值")
                
        # 验证allowed_ips
        if "allowed_ips" in config:
            allowed_ips = config["allowed_ips"]
            if not isinstance(allowed_ips, list):
                errors.append("security.allowed_ips 必须是列表")
            else:
                for ip in allowed_ips:
                    if not isinstance(ip, str):
                        errors.append("security.allowed_ips 中的每个元素必须是字符串")
                    elif ip != "*" and ip != "":
                        try:
                            ipaddress.ip_address(ip)
                        except ValueError:
                            # 尝试解析CIDR
                            if "/" not in ip:
                                errors.append(f"security.allowed_ips 包含无效的IP地址: {ip}")
                            else:
                                try:
                                    ipaddress.ip_network(ip, strict=False)
                                except ValueError:
                                    errors.append(f"security.allowed_ips 包含无效的IP网络: {ip}")
                                    
        return errors
        
    def _validate_performance_config(self, config: Dict[str, Any]) -> List[str]:
        """验证性能配置"""
        errors = []
        
        # 验证max_concurrent_requests
        if "max_concurrent_requests" in config:
            max_requests = config["max_concurrent_requests"]
            if not isinstance(max_requests, int):
                errors.append("performance.max_concurrent_requests 必须是整数")
            elif max_requests < 1 or max_requests > 10000:
                errors.append("performance.max_concurrent_requests 必须在1-10000范围内")
                
        # 验证request_timeout
        if "request_timeout" in config:
            timeout = config["request_timeout"]
            if not isinstance(timeout, (int, float)):
                errors.append("performance.request_timeout 必须是数字")
            elif timeout < 1 or timeout > 300:
                errors.append("performance.request_timeout 必须在1-300范围内")
                
        # 验证rate_limit配置
        if "rate_limit" in config:
            rate_limit = config["rate_limit"]
            if not isinstance(rate_limit, dict):
                errors.append("performance.rate_limit 必须是字典")
            else:
                if "enabled" in rate_limit:
                    enabled = rate_limit["enabled"]
                    if not isinstance(enabled, bool):
                        errors.append("performance.rate_limit.enabled 必须是布尔值")
                        
                if "requests_per_minute" in rate_limit:
                    rpm = rate_limit["requests_per_minute"]
                    if not isinstance(rpm, int):
                        errors.append("performance.rate_limit.requests_per_minute 必须是整数")
                    elif rpm < 1:
                        errors.append("performance.rate_limit.requests_per_minute 必须是正整数")
                        
                if "requests_per_hour" in rate_limit:
                    rph = rate_limit["requests_per_hour"]
                    if not isinstance(rph, int):
                        errors.append("performance.rate_limit.requests_per_hour 必须是整数")
                    elif rph < 1:
                        errors.append("performance.rate_limit.requests_per_hour 必须是正整数")
                        
        return errors


class ConfigMigration:
    """配置迁移工具"""
    
    def __init__(self):
        self.migrations = [
            ("1.0.0", self._migrate_to_1_0_0),
            ("1.1.0", self._migrate_to_1_1_0),
            ("1.2.0", self._migrate_to_1_2_0),
        ]
        
    def migrate_config(self, config: Dict[str, Any], from_version: str, to_version: str) -> Dict[str, Any]:
        """
        迁移配置
        
        Args:
            config: 配置字典
            from_version: 源版本
            to_version: 目标版本
            
        Returns:
            Dict[str, Any]: 迁移后的配置
        """
        migrations_to_apply = []
        
        # 找出需要应用的迁移
        for version, migration_func in self.migrations:
            if self._version_compare(version, from_version) > 0 and self._version_compare(version, to_version) <= 0:
                migrations_to_apply.append((version, migration_func))
                
        # 按版本顺序应用迁移
        for version, migration_func in sorted(migrations_to_apply, key=lambda x: x[0]):
            logger.info(f"🔄 应用配置迁移: {version}")
            config = migration_func(config)
            
        return config
        
    def _migrate_to_1_0_0(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """迁移到1.0.0版本"""
        # 添加默认的监控配置
        if "monitoring" not in config:
            config["monitoring"] = {
                "enable_metrics": True,
                "metrics_port": 8081,
                "health_check_interval": 30
            }
            
        # 添加默认的安全配置
        if "security" not in config:
            config["security"] = {
                "enable_cors": True,
                "enable_api_key": False,
                "allowed_ips": []
            }
            
        return config
        
    def _migrate_to_1_1_0(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """迁移到1.1.0版本"""
        # 添加性能配置
        if "performance" not in config:
            config["performance"] = {
                "max_concurrent_requests": 100,
                "request_timeout": 30,
                "rate_limit": {
                    "enabled": True,
                    "requests_per_minute": 60,
                    "requests_per_hour": 1000
                }
            }
            
        # 更新分析配置
        if "analysis" in config:
            if "cache_ttl" not in config["analysis"]:
                config["analysis"]["cache_ttl"] = 3600
                
        return config
        
    def _migrate_to_1_2_0(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """迁移到1.2.0版本"""
        # 添加告警配置
        if "monitoring" in config:
            if "alerts" not in config["monitoring"]:
                config["monitoring"]["alerts"] = {
                    "enable_critical_alerts": True,
                    "enable_warning_alerts": True,
                    "enable_info_alerts": False,
                    "critical_channels": ["email", "webhook"],
                    "warning_channels": ["email"],
                    "info_channels": ["log"]
                }
                
        # 添加SMTP配置
        if "monitoring" in config:
            if "smtp" not in config["monitoring"]:
                config["monitoring"]["smtp"] = {
                    "enabled": False,
                    "host": "smtp.gmail.com",
                    "port": 587,
                    "use_tls": True,
                    "from_email": "",
                    "to_email": "",
                    "username": "",
                    "password": ""
                }
                
        return config
        
    def _version_compare(self, version1: str, version2: str) -> int:
        """
        比较版本号
        
        Args:
            version1: 版本1
            version2: 版本2
            
        Returns:
            int: -1(v1 < v2), 0(v1 == v2), 1(v1 > v2)
        """
        v1_parts = [int(x) for x in version1.split('.')]
        v2_parts = [int(x) for x in version2.split('.')]
        
        for i in range(max(len(v1_parts), len(v2_parts))):
            v1 = v1_parts[i] if i < len(v1_parts) else 0
            v2 = v2_parts[i] if i < len(v2_parts) else 0
            
            if v1 < v2:
                return -1
            elif v1 > v2:
                return 1
                
        return 0


class ConfigManager:
    """配置管理器"""
    
    def __init__(self):
        self.validator = ConfigValidator()
        self.migration = ConfigMigration()
        
    def validate_and_load_config(self, config_file: Optional[str] = None) -> Dict[str, Any]:
        """
        验证并加载配置
        
        Args:
            config_file: 配置文件路径
            
        Returns:
            Dict[str, Any]: 配置字典
            
        Raises:
            ConfigurationException: 配置验证失败
        """
        try:
            # 加载配置
            config = get_config(config_file)
            
            # 验证配置
            is_valid, errors = self.validator.validate_config(config)
            
            if not is_valid:
                error_msg = "配置验证失败:\\n" + "\\n".join(errors)
                logger.error(f"❌ {error_msg}")
                raise ConfigurationException(error_msg)
                
            logger.info("✅ 配置验证通过")
            return config
            
        except Exception as e:
            if isinstance(e, ConfigurationException):
                raise
            logger.error(f"❌ 配置加载失败: {str(e)}")
            raise ConfigurationException(f"配置加载失败: {str(e)}")
            
    def backup_config(self, config_file: str) -> str:
        """
        备份配置文件
        
        Args:
            config_file: 配置文件路径
            
        Returns:
            str: 备份文件路径
        """
        if not os.path.exists(config_file):
            raise ConfigurationException(f"配置文件不存在: {config_file}")
            
        # 创建备份文件名
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        backup_file = f"{config_file}.backup_{timestamp}"
        
        try:
            import shutil
            shutil.copy2(config_file, backup_file)
            logger.info(f"✅ 配置文件已备份: {backup_file}")
            return backup_file
        except Exception as e:
            logger.error(f"❌ 配置文件备份失败: {str(e)}")
            raise ConfigurationException(f"配置文件备份失败: {str(e)}")
            
    def restore_config(self, backup_file: str, config_file: str) -> None:
        """
        恢复配置文件
        
        Args:
            backup_file: 备份文件路径
            config_file: 目标配置文件路径
        """
        if not os.path.exists(backup_file):
            raise ConfigurationException(f"备份文件不存在: {backup_file}")
            
        try:
            import shutil
            shutil.copy2(backup_file, config_file)
            logger.info(f"✅ 配置文件已恢复: {config_file}")
        except Exception as e:
            logger.error(f"❌ 配置文件恢复失败: {str(e)}")
            raise ConfigurationException(f"配置文件恢复失败: {str(e)}")
            
    def get_config_schema(self) -> Dict[str, Any]:
        """
        获取配置模式
        
        Returns:
            Dict[str, Any]: 配置模式
        """
        return {
            "type": "object",
            "properties": {
                "server": {
                    "type": "object",
                    "properties": {
                        "host": {"type": "string", "default": "0.0.0.0"},
                        "port": {"type": "integer", "minimum": 1, "maximum": 65535, "default": 8080},
                        "debug": {"type": "boolean", "default": False},
                        "cors_origins": {"type": "array", "items": {"type": "string"}}
                    }
                },
                "analysis": {
                    "type": "object",
                    "properties": {
                        "max_text_length": {"type": "integer", "minimum": 1, "maximum": 100000},
                        "cache_results": {"type": "boolean"},
                        "cache_ttl": {"type": "integer", "minimum": 0}
                    }
                },
                "tts": {
                    "type": "object",
                    "properties": {
                        "max_text_length": {"type": "integer", "minimum": 1, "maximum": 10000},
                        "sample_rate": {"type": "integer", "enum": [8000, 16000, 22050, 44100, 48000]},
                        "audio_format": {"type": "string", "enum": ["wav", "mp3", "ogg"]}
                    }
                },
                "logging": {
                    "type": "object",
                    "properties": {
                        "level": {"type": "string", "enum": ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]},
                        "file": {"type": "string"},
                        "max_size": {"type": "string", "pattern": "^\\d+[KMG]B$"},
                        "backup_count": {"type": "integer", "minimum": 0, "maximum": 100}
                    }
                }
            }
        }


# 全局配置管理器实例
config_manager = ConfigManager()


def get_config_manager() -> ConfigManager:
    """
    获取配置管理器实例
    
    Returns:
        ConfigManager: 配置管理器
    """
    return config_manager