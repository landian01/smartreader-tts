#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM服务模块
负责与外部LLM API的交互
"""

import json
import logging
from typing import Dict, Any, Optional
import httpx
from tts_server.exceptions import LLMServiceError
from tts_server.logger_config import get_logger

logger = get_logger("tts_server.llm_service")

class LLMService:
    """
    LLM服务类
    只负责与外部LLM API的交互，返回原始响应字符串
    """
    def __init__(self, api_url: Any = None, api_key: str = None, model_name: str = None):
        """
        初始化LLM服务
        Args:
            api_url: LLM API的URL地址
            api_key: LLM API的密钥
            model_name: 使用的模型名称
        """
        # 如果 api_url 是一个字典, 则假定它包含了所有配置
        if isinstance(api_url, dict):
            config_dict = api_url
            api_url = config_dict.get('api_url')
            api_key = api_key or config_dict.get('api_key')
            model_name = model_name or config_dict.get('model')

        # 如果没有提供参数或部分参数，尝试从配置文件加载
        if api_url is None or api_key is None or model_name is None:
            config = self._load_config_from_file()
            if config:
                self.api_url = api_url or config.get('llm', {}).get('api_url')
                self.api_key = api_key or config.get('llm', {}).get('api_key')
                self.model_name = model_name or config.get('llm', {}).get('model')
            else:
                self.api_url = api_url
                self.api_key = api_key
                self.model_name = model_name
        else:
            self.api_url = api_url
            self.api_key = api_key
            self.model_name = model_name

        self.timeout = 120.0  # 请求超时时间（秒）
        self.max_retries = 3  # 最大重试次数
        logger.info(f"LLM服务初始化完成，模型: {self.model_name}")
        self.call_stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0
        }

    def _load_config_from_file(self) -> Optional[Dict[str, Any]]:
        import os
        import yaml
        # 修正配置文件路径，指向正确的config目录
        current_dir = os.path.dirname(os.path.abspath(__file__))
        config_dir = os.path.join(current_dir, "..", "config")
        config_file = os.path.join(config_dir, "llm_config.yaml")
        try:
            if os.path.exists(config_file):
                with open(config_file, "r", encoding="utf-8") as f:
                    config = yaml.safe_load(f)
                    logger.info(f"成功从 {config_file} 加载LLM配置")
                    return config
            else:
                logger.warning(f"LLM配置文件不存在: {config_file}")
                # 尝试其他可能的路径
                alternative_paths = [
                    os.path.join(current_dir, "llm_config.yaml"),  # 原路径
                    os.path.join(os.path.dirname(current_dir), "config", "llm_config.yaml"),  # 上级目录的config
                ]
                for alt_path in alternative_paths:
                    if os.path.exists(alt_path):
                        with open(alt_path, "r", encoding="utf-8") as f:
                            config = yaml.safe_load(f)
                            logger.info(f"成功从备用路径 {alt_path} 加载LLM配置")
                            return config
                logger.error(f"在所有可能路径中都未找到LLM配置文件")
                return None
        except Exception as e:
            logger.error(f"加载LLM配置文件失败: {e}")
            return None

    async def call_llm(self, prompt: str) -> str:
        """
        调用LLM API，返回原始响应字符串
        Args:
            prompt: 已拼接好的完整Prompt字符串
        Returns:
            LLM原始响应字符串
        Raises:
            LLMServiceError: 调用失败时抛出
        """
        if not self.api_url or not self.api_key or not self.model_name:
            logger.error("LLM API配置不完整，无法调用API")
            raise LLMServiceError("LLM API配置不完整")

        logger.info(f"🔍 APILLM原始请求: {prompt[:1000]}...")
        
        request_data = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "max_tokens": 2048,
            "top_p": 0.9
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    logger.debug(f"调用LLM API，尝试 {attempt + 1}/{self.max_retries}")
                    response = await client.post(
                        self.api_url,
                        json=request_data,
                        headers=headers
                    )
                    logger.debug(f"LLM API Request Data: {json.dumps(request_data, ensure_ascii=False, indent=2)}")
                    logger.debug(f"LLM API Raw Response Status: {response.status_code}")
                    logger.debug(f"LLM API Raw Response Headers: {response.headers}")
                    logger.debug(f"LLM API Raw Response Content: {response.text}")
                    if response.status_code == 200:
                        response_data = response.json()
                        if "choices" in response_data and len(response_data["choices"]) > 0:
                            content = response_data["choices"][0]["message"]["content"]
                            logger.debug(f"LLM API调用成功，原始响应内容 (前100char): {content[:1000]}")
                            self.call_stats["total_calls"] += 1
                            self.call_stats["successful_calls"] += 1
                            return content
                        else:
                            logger.warning(f"LLM API响应格式异常或缺少content (status 200): {response_data}")
                            return response.text
                    else:
                        logger.warning(f"LLM API调用失败，状态码: {response.status_code}, 响应: {response.text}")
            except httpx.TimeoutException:
                logger.warning(f"LLM API调用超时，尝试 {attempt + 1}/{self.max_retries}")
            except Exception as e:
                logger.error(f"LLM API调用异常: {e}，尝试 {attempt + 1}/{self.max_retries}")
        logger.error(f"LLM API调用失败，已重试 {self.max_retries} 次")
        self.call_stats["total_calls"] += 1
        self.call_stats["failed_calls"] += 1
        raise LLMServiceError(f"LLM API调用失败，已重试 {self.max_retries} 次")

    async def is_available(self) -> bool:
        """
        检查LLM服务是否可用
        Returns:
            如果LLM服务配置正确且可用则返回True，否则返回False
        """
        # 第一步：检查基础配置
        if not all([self.api_url, self.api_key, self.model_name]):
            missing_configs = []
            if not self.api_url: missing_configs.append("api_url")
            if not self.api_key: missing_configs.append("api_key")
            if not self.model_name: missing_configs.append("model_name")
            logger.warning(f"LLM服务配置不完整，缺少: {', '.join(missing_configs)}")
            return False
        
        # 第二步：快速连接测试（降低超时时间）
        try:
            test_prompt = "test"
            async with httpx.AsyncClient(timeout=5.0) as client:  # 降低超时时间
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
                data = {
                    "model": self.model_name,
                    "messages": [
                        {"role": "user", "content": test_prompt}
                    ],
                    "max_tokens": 5  # 最小token数，加快测试
                }
                response = await client.post(
                    self.api_url,
                    headers=headers,
                    json=data
                )
                is_available = response.status_code == 200
                if is_available:
                    logger.debug("✅ LLM服务连接测试成功")
                else:
                    logger.warning(f"❌ LLM服务连接测试失败，状态码: {response.status_code}")
                return is_available
        except httpx.TimeoutException:
            logger.warning("⏰ LLM服务可用性检查超时")
            return False
        except Exception as e:
            logger.warning(f"🔌 LLM服务可用性检查失败: {e}")
            return False

    def get_call_stats(self) -> Dict[str, int]:
        """
        获取LLM API调用统计信息
        Returns:
            包含调用统计的字典
        """
        return self.call_stats.copy()

    def reset_call_stats(self):
        """
        重置LLM API调用统计信息
        """
        self.call_stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0
        }
        logger.info("LLM API调用统计已重置")