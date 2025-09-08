#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化LLM服务模块
纯API LLM服务，移除所有本地LLM相关逻辑
与原LLMService接口完全兼容
"""

import json
import logging
import os
import yaml
from typing import Dict, Any, Optional
from pathlib import Path

from .llm_service import LLMService
from tts_server.exceptions import LLMServiceError
from tts_server.logger_config import get_logger

logger = get_logger("tts_server.simplified_llm_service")

class SimplifiedLLMService:
    """
    简化LLM服务类
    纯API LLM实现，完全移除本地LLM相关代码
    与LLMService接口完全兼容
    """
    
    def __init__(self, config: Dict[str, Any] = None, **kwargs):
        """
        初始化简化LLM服务
        Args:
            config: 配置字典，包含API LLM配置
            **kwargs: 向后兼容原LLMService的参数
        """
        self.logger = get_logger("tts_server.simplified_llm_service")
        self.config = config or self._load_config()
        
        # 向后兼容：如果提供了LLMService风格的参数，使用它们
        if kwargs.get('api_url') or kwargs.get('api_key') or kwargs.get('model_name'):
            api_config = {
                'api_url': kwargs.get('api_url'),
                'api_key': kwargs.get('api_key'),
                'model': kwargs.get('model_name')
            }
        else:
            api_config = self.config.get('llm_config', self.config.get('llm', {}))
        
        # 初始化API LLM服务
        try:
            self.api_llm = LLMService(api_config)
            logger.info("API LLM服务初始化成功")
        except Exception as e:
            logger.error(f"API LLM服务初始化失败: {e}")
            raise LLMServiceError(f"API LLM初始化失败: {e}")
        
        # 统计信息（兼容原接口）
        self.call_stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "api_calls": 0,
            "api_failures": 0
        }
        
        # 兼容性属性
        if hasattr(self.api_llm, 'api_url'):
            self.api_url = self.api_llm.api_url
        if hasattr(self.api_llm, 'api_key'):
            self.api_key = self.api_llm.api_key
        if hasattr(self.api_llm, 'model_name'):
            self.model_name = self.api_llm.model_name
        else:
            self.model_name = "api-llm"
        
        logger.info(f"简化LLM服务初始化完成 - 使用API模式: {self.model_name}")
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            config_path = Path(__file__).parent / "../config/llm_config.yaml"
            if config_path.exists():
                with open(config_path, "r", encoding="utf-8") as f:
                    config = yaml.safe_load(f)
                    logger.info(f"成功加载LLM配置: {config_path}")
                    return config
            else:
                logger.warning(f"LLM配置文件不存在: {config_path}")
                return {}
        except Exception as e:
            logger.error(f"加载LLM配置失败: {e}")
            return {}
    
    async def call_llm(self, prompt: str) -> str:
        """
        调用LLM API
        Args:
            prompt: 输入提示
        Returns:
            LLM响应字符串
        Raises:
            LLMServiceError: 调用失败时抛出
        """
        if not self.api_llm:
            raise LLMServiceError("API LLM服务不可用")
        
        try:
            self.logger.info(f"📡 调用API LLM: 提示长度={len(prompt)}字符")
            result = await self.api_llm.call_llm(prompt)
            
            # 更新统计
            self.call_stats["total_calls"] += 1
            self.call_stats["successful_calls"] += 1
            self.call_stats["api_calls"] += 1
            
            self.logger.info(f"✅ API LLM响应成功: {len(result)}字符")
            return result
            
        except Exception as e:
            # 更新统计
            self.call_stats["total_calls"] += 1
            self.call_stats["failed_calls"] += 1
            self.call_stats["api_failures"] += 1
            
            self.logger.error(f"❌ API LLM调用失败: {e}")
            raise LLMServiceError(f"API LLM调用失败: {e}")
    
    async def is_available(self) -> bool:
        """
        检查LLM服务是否可用
        Returns:
            如果服务可用则返回True
        """
        if not self.api_llm:
            return False
        
        try:
            return await self.api_llm.is_available()
        except Exception as e:
            logger.warning(f"检查API LLM可用性失败: {e}")
            return False
    
    def get_call_stats(self) -> Dict[str, int]:
        """
        获取调用统计信息
        Returns:
            包含调用统计的字典
        """
        return self.call_stats.copy()
    
    def reset_call_stats(self):
        """重置调用统计信息"""
        self.call_stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "api_calls": 0,
            "api_failures": 0
        }
        logger.info("API LLM调用统计已重置")