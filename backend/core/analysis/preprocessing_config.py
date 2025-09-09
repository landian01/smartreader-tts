# -*- coding: utf-8 -*-
"""
Preprocessing Configuration
预处理配置管理
"""

import json
import yaml
from pathlib import Path
from typing import Dict, Any, Optional, Union
from dataclasses import dataclass, asdict

from .preprocessor import PreprocessingConfig


class PreprocessingConfigManager:
    """预处理配置管理器"""
    
    def __init__(self, config_path: Optional[Union[str, Path]] = None):
        """
        初始化配置管理器
        
        Args:
            config_path: 配置文件路径
        """
        self.config_path = Path(config_path) if config_path else None
        self._config = PreprocessingConfig()
        
        # 如果指定了配置文件，加载配置
        if self.config_path and self.config_path.exists():
            self.load_config()
    
    def load_config(self, config_path: Optional[Union[str, Path]] = None) -> PreprocessingConfig:
        """
        加载配置文件
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            PreprocessingConfig: 加载的配置
        """
        if config_path:
            self.config_path = Path(config_path)
        
        if not self.config_path or not self.config_path.exists():
            return self._config
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                if self.config_path.suffix.lower() in ['.yaml', '.yml']:
                    data = yaml.safe_load(f)
                elif self.config_path.suffix.lower() == '.json':
                    data = json.load(f)
                else:
                    raise ValueError(f"不支持的配置文件格式: {self.config_path.suffix}")
            
            # 更新配置
            self._update_config_from_dict(data)
            
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            # 使用默认配置
        
        return self._config
    
    def save_config(self, config_path: Optional[Union[str, Path]] = None):
        """
        保存配置文件
        
        Args:
            config_path: 配置文件路径
        """
        if config_path:
            self.config_path = Path(config_path)
        
        if not self.config_path:
            raise ValueError("未指定配置文件路径")
        
        # 确保目录存在
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 转换配置为字典
        config_dict = asdict(self._config)
        
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                if self.config_path.suffix.lower() in ['.yaml', '.yml']:
                    yaml.dump(config_dict, f, default_flow_style=False, allow_unicode=True)
                elif self.config_path.suffix.lower() == '.json':
                    json.dump(config_dict, f, indent=2, ensure_ascii=False)
                else:
                    raise ValueError(f"不支持的配置文件格式: {self.config_path.suffix}")
        
        except Exception as e:
            raise ValueError(f"保存配置文件失败: {e}")
    
    def get_config(self) -> PreprocessingConfig:
        """
        获取当前配置
        
        Returns:
            PreprocessingConfig: 当前配置
        """
        return self._config
    
    def update_config(self, **kwargs):
        """
        更新配置
        
        Args:
            **kwargs: 配置参数
        """
        for key, value in kwargs.items():
            if hasattr(self._config, key):
                setattr(self._config, key, value)
            else:
                print(f"警告: 未知的配置参数: {key}")
    
    def _update_config_from_dict(self, data: Dict[str, Any]):
        """
        从字典更新配置
        
        Args:
            data: 配置数据字典
        """
        for key, value in data.items():
            if hasattr(self._config, key):
                setattr(self._config, key, value)
            else:
                print(f"警告: 忽略未知配置参数: {key}")
    
    def reset_to_default(self):
        """重置为默认配置"""
        self._config = PreprocessingConfig()
    
    def get_config_dict(self) -> Dict[str, Any]:
        """
        获取配置字典
        
        Returns:
            Dict[str, Any]: 配置字典
        """
        return asdict(self._config)
    
    def validate_config(self) -> bool:
        """
        验证配置
        
        Returns:
            bool: 配置是否有效
        """
        try:
            # 验证数值范围
            if self._config.max_segment_length <= 0:
                return False
            
            if self._config.min_segment_length < 0:
                return False
            
            if self._config.max_segment_length_hard <= self._config.max_segment_length:
                return False
            
            if self._config.max_workers <= 0:
                return False
            
            if self._config.chunk_size <= 0:
                return False
            
            return True
        
        except Exception:
            return False


def create_default_config() -> PreprocessingConfig:
    """
    创建默认配置
    
    Returns:
        PreprocessingConfig: 默认配置
    """
    return PreprocessingConfig()


def load_config_from_file(config_path: Union[str, Path]) -> PreprocessingConfig:
    """
    从文件加载配置
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        PreprocessingConfig: 加载的配置
    """
    manager = PreprocessingConfigManager(config_path)
    return manager.load_config()


def save_config_to_file(config: PreprocessingConfig, config_path: Union[str, Path]):
    """
    保存配置到文件
    
    Args:
        config: 配置对象
        config_path: 配置文件路径
    """
    manager = PreprocessingConfigManager()
    manager._config = config
    manager.save_config(config_path)