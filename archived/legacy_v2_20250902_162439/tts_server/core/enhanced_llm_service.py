#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强LLM服务模块
统一管理本地LLM和API LLM，实现本地LLM优先、API LLM兜底的逻辑
与现有LLMService接口完全兼容
"""

import json
import logging
import os
import yaml
from typing import Dict, Any, Optional
from pathlib import Path

from .llm_service import LLMService
from .local_llm_service import LocalLLMService
from tts_server.exceptions import LLMServiceError
from tts_server.logger_config import get_logger

logger = get_logger("tts_server.enhanced_llm_service")

class EnhancedLLMService:
    """
    增强LLM服务类
    统一管理本地LLM和API LLM，提供本地LLM优先、API LLM兜底的功能
    与LLMService接口完全兼容
    """
    
    def __init__(self, config: Dict[str, Any] = None, **kwargs):
        """
        初始化增强LLM服务
        Args:
            config: 配置字典，可包含本地LLM和API LLM的配置
            **kwargs: 向后兼容原LLMService的参数
        """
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
        
        # 读取本地LLM配置
        local_llm_config = self._load_local_llm_config()
        
        # 确定是否启用本地LLM
        self.enable_local_llm = local_llm_config.get('integration', {}).get('enable_local_llm', False)
        self.fallback_to_api = local_llm_config.get('integration', {}).get('fallback_to_api', True)
        
        # 初始化服务
        self.local_llm: Optional[LocalLLMService] = None
        self.api_llm: Optional[LLMService] = None
        
        # 初始化API LLM（总是创建，作为兜底）
        try:
            self.api_llm = LLMService(api_config)
            logger.info("API LLM服务初始化成功")
        except Exception as e:
            logger.error(f"API LLM服务初始化失败: {e}")
            if not self.enable_local_llm:
                raise LLMServiceError(f"API LLM初始化失败且未启用本地LLM: {e}")
        
        # 初始化本地LLM（如果启用）
        if self.enable_local_llm:
            try:
                self.local_llm = LocalLLMService(**local_llm_config.get('model', {}))
                logger.info("本地LLM服务初始化成功")
            except Exception as e:
                logger.error(f"本地LLM服务初始化失败: {e}")
                if not self.fallback_to_api or not self.api_llm:
                    raise LLMServiceError(f"本地LLM初始化失败且无可用API LLM: {e}")
        
        # 统计信息（兼容原接口）
        self.call_stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "local_llm_calls": 0,
            "api_llm_calls": 0,
            "local_llm_failures": 0,
            "fallback_calls": 0
        }
        
        # 向后兼容属性
        if self.api_llm:
            self.api_url = self.api_llm.api_url
            self.api_key = self.api_llm.api_key
            self.model_name = self.api_llm.model_name
            self.timeout = getattr(self.api_llm, 'timeout', 120.0)
            self.max_retries = getattr(self.api_llm, 'max_retries', 3)
        else:
            self.api_url = None
            self.api_key = None
            self.model_name = "local-llm"
            self.timeout = 120.0
            self.max_retries = 3
        
        logger.info(f"增强LLM服务初始化完成 - 本地LLM: {'启用' if self.enable_local_llm else '禁用'}, "
                   f"API LLM: {'可用' if self.api_llm else '不可用'}")
        
        # 日志级别控制
        self.debug_logging = self.config.get('debug_logging', False)
    
    def _load_config(self) -> Dict[str, Any]:
        """加载通用配置"""
        try:
            config_path = Path(__file__).parent / "../config/llm_config.yaml"
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f) or {}
        except Exception as e:
            logger.warning(f"加载LLM配置失败: {e}")
        return {}
    
    def _load_local_llm_config(self) -> Dict[str, Any]:
        """加载本地LLM配置"""
        try:
            config_path = Path(__file__).parent / "../config/local_llm_config.yaml"
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f) or {}
        except Exception as e:
            logger.warning(f"加载本地LLM配置失败: {e}")
        return {}
    
    async def call_llm(self, prompt: str) -> str:
        """
        调用LLM API，实现本地LLM优先、API LLM兜底的逻辑
        Args:
            prompt: 已拼接好的完整Prompt字符串
        Returns:
            LLM原始响应字符串
        Raises:
            LLMServiceError: 调用失败时抛出
        """
        self.call_stats["total_calls"] += 1
        
        # 优先尝试本地LLM
        if self.enable_local_llm and self.local_llm:
            try:
                logger.debug("尝试使用本地LLM")
                if self.debug_logging:
                    logger.info(f"🔍 EnhancedLLM原始请求: {prompt[:1000]}...")
                result = await self.local_llm.call_llm(prompt)
                self.call_stats["successful_calls"] += 1
                self.call_stats["local_llm_calls"] += 1
                logger.debug("本地LLM调用成功")
                return result
            except Exception as e:
                logger.warning(f"本地LLM调用失败: {e}")
                self.call_stats["local_llm_failures"] += 1
                
                if not self.fallback_to_api or not self.api_llm:
                    self.call_stats["failed_calls"] += 1
                    raise LLMServiceError(f"本地LLM调用失败且未启用API兜底: {e}")
                
                logger.info("回退到API LLM")
        
        # 回退到API LLM
        if self.api_llm:
            try:
                logger.debug("使用API LLM")
                if self.debug_logging:
                    logger.info(f"🔍 EnhancedLLM(API)原始请求: {prompt[:1000]}...")
                result = await self.api_llm.call_llm(prompt)
                self.call_stats["successful_calls"] += 1
                self.call_stats["api_llm_calls"] += 1
                if self.enable_local_llm:
                    self.call_stats["fallback_calls"] += 1
                logger.debug("API LLM调用成功")
                return result
            except Exception as e:
                logger.error(f"API LLM调用也失败: {e}")
                self.call_stats["failed_calls"] += 1
                raise LLMServiceError(f"本地LLM和API LLM都调用失败: {e}")
        
        # 如果没有可用的LLM
        self.call_stats["failed_calls"] += 1
        raise LLMServiceError("没有可用的LLM服务")
    
    async def is_available(self) -> bool:
        """
        检查LLM服务是否可用
        Returns:
            如果至少有一个LLM服务可用则返回True
        """
        # 检查本地LLM
        if self.enable_local_llm and self.local_llm:
            try:
                if hasattr(self.local_llm, 'is_available'):
                    if await self.local_llm.is_available():
                        return True
                else:
                    # 简单测试调用
                    await self.local_llm.call_llm("测试")
                    return True
            except Exception:
                logger.debug("本地LLM不可用")
        
        # 检查API LLM
        if self.api_llm:
            try:
                return await self.api_llm.is_available()
            except Exception:
                logger.debug("API LLM不可用")
        
        return False
    
    def get_call_stats(self) -> Dict[str, int]:
        """
        获取LLM调用统计信息
        Returns:
            包含详细调用统计的字典
        """
        return self.call_stats.copy()
    
    def reset_call_stats(self):
        """重置LLM调用统计信息"""
        self.call_stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "local_llm_calls": 0,
            "api_llm_calls": 0,
            "local_llm_failures": 0,
            "fallback_calls": 0
        }
        logger.info("增强LLM调用统计已重置") 