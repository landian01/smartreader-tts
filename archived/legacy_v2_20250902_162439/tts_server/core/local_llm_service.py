#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地LLM服务模块
使用Qwen3-0.6B本地模型提供文本分析服务
与LLMService接口完全兼容，可无缝替换
"""

import os
import json
import time
import logging
import asyncio
from typing import Dict, Any, Optional
from pathlib import Path

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

# 配置日志
logger = logging.getLogger("tts_server.local_llm")

class LocalLLMService:
    """
    本地LLM服务类
    与LLMService接口完全兼容，使用Qwen3-0.6B本地模型
    """
    
    def __init__(self, model_path: str = None, device: str = None, **kwargs):
        """
        初始化本地LLM服务
        Args:
            model_path: 本地模型路径（可选，默认自动下载）
            device: 设备类型，cuda/cpu（可选，默认自动检测）
            **kwargs: 兼容原LLMService的其他参数
        """
        
        # 加载配置文件
        config = self._load_config()
        
        # 兼容原LLMService构造参数
        self.api_url = kwargs.get('api_url', 'local://qwen3')
        self.api_key = kwargs.get('api_key', 'local-key')
        self.model_name = kwargs.get('model_name', config.get('model', {}).get('name', 'Qwen3-0.6B'))
        
        # 本地模型配置
        config_path = config.get('model', {}).get('path')
        if config_path and config_path.startswith('~'):
            config_path = str(Path(config_path).expanduser())
        self.model_path = model_path or config_path
        # 设备选择逻辑：auto -> 自动检测CUDA
        device_config = device or config.get('model', {}).get('device', 'auto')
        if device_config == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device_config or ("cuda" if torch.cuda.is_available() else "cpu")
        
        # 模型组件
        self.model = None
        self.tokenizer = None
        self._is_initialized = False
        self._initialization_lock = asyncio.Lock()
        
        # 从配置文件读取性能参数
        inference_config = config.get('model', {}).get('inference', {})
        self.max_new_tokens = inference_config.get('max_new_tokens', 100)  # 默认100适合4B模型
        self.temperature = inference_config.get('temperature', 0.1)
        self.do_sample = inference_config.get('do_sample', False)
        self.timeout = inference_config.get('timeout', 20.0)  # 4B模型需要更长时间
        
        # 统计信息（兼容原接口）
        self.call_stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "avg_inference_time": 0.0,
            "total_inference_time": 0.0
        }
        
        logger.info(f"LocalLLM服务初始化，设备: {self.device}, 模型: {self.model_name}")
    
    async def _ensure_initialized(self):
        """确保模型已初始化（线程安全）"""
        if self._is_initialized:
            return True
            
        async with self._initialization_lock:
            if self._is_initialized:  # 双重检查
                return True
            
            return await self._load_model()
    
    async def _load_model(self) -> bool:
        """异步加载模型"""
        try:
            logger.info(f"开始加载{self.model_name}模型...")
            start_time = time.time()
            
            # 1. 确定模型路径
            if not self.model_path:
                self.model_path = await self._get_model_path()
            
            if not self.model_path:
                raise RuntimeError("无法获取模型路径")
            
            # 2. 加载tokenizer
            logger.info("加载tokenizer...")
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_path, 
                trust_remote_code=True
            )
            
            # 3. 加载模型（支持多种兼容性方案）
            logger.info(f"加载模型到 {self.device}...")
            self.model = await self._load_model_with_fallback()
            
            # 4. 模型配置
            self.model.eval()  # 设置为评估模式
            
            load_time = time.time() - start_time
            
            # 5. 显存信息
            if self.device == "cuda":
                allocated = torch.cuda.memory_allocated() / (1024**3)
                logger.info(f"📊 显存占用: {allocated:.2f}GB")
            
            logger.info(f"✅ 模型加载完成! 耗时: {load_time:.1f}秒")
            self._is_initialized = True
            return True
            
        except Exception as e:
            logger.error(f"❌ 模型加载失败: {e}")
            self._is_initialized = False
            return False
    
    async def _load_model_with_fallback(self):
        """使用多种方案加载模型"""
        model_loading_strategies = [
            # 方案1: 强制CUDA加载（优先）
            lambda: self._load_with_cuda_force() if self.device == "cuda" else None,
            # 方案2: 标准AutoModel加载
            lambda: self._configure_model_thinking(AutoModelForCausalLM.from_pretrained(
                self.model_path,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                device_map="auto" if self.device == "cuda" else None,
                trust_remote_code=True
            )),
            # 方案3: 强制Qwen2架构
            lambda: self._load_as_qwen2(),
            # 方案4: CPU备用方案
            lambda: self._load_with_cpu_fallback()
        ]
        
        for i, strategy in enumerate(model_loading_strategies, 1):
            try:
                logger.info(f"尝试加载方案 {i}...")
                model = strategy()
                if model is None:  # 跳过空方案
                    logger.info(f"⚠️ 方案 {i} 跳过")
                    continue
                logger.info(f"✅ 方案 {i} 成功")
                return model
            except Exception as e:
                logger.warning(f"⚠️ 方案 {i} 失败: {e}")
                if i == len(model_loading_strategies):
                    raise e
    
    def _load_as_qwen2(self):
        """强制使用Qwen2架构加载"""
        try:
            from transformers import Qwen2ForCausalLM
            model = Qwen2ForCausalLM.from_pretrained(
                self.model_path,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                device_map="auto" if self.device == "cuda" else None
            )
            return self._configure_model_thinking(model)
        except ImportError:
            raise RuntimeError("Qwen2ForCausalLM不可用")
    
    def _load_with_cuda_force(self):
        """强制加载到CUDA"""
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA不可用")
        
        logger.info("强制加载模型到CUDA...")
        model = AutoModelForCausalLM.from_pretrained(
            self.model_path,
            torch_dtype=torch.float16,
            trust_remote_code=True
        )
        
        # 强制移动到GPU
        model = model.to("cuda")
        
        # 设置模型配置以关闭思考模式
        if hasattr(model, 'config'):
            if hasattr(model.config, 'thinking'):
                model.config.thinking = False
            if hasattr(model.config, 'enable_thinking'):
                model.config.enable_thinking = False
        
        logger.info(f"模型已移动到CUDA，显存占用: {torch.cuda.memory_allocated()/1024**3:.2f}GB")
        logger.info("✅ 思考模式已关闭")
        return model
    
    def _configure_model_thinking(self, model):
        """统一配置模型关闭思考模式"""
        if hasattr(model, 'config'):
            # 尝试多种可能的思考模式配置参数
            thinking_attrs = ['thinking', 'enable_thinking', 'use_thinking', 'thinking_mode']
            for attr in thinking_attrs:
                if hasattr(model.config, attr):
                    setattr(model.config, attr, False)
                    logger.debug(f"设置 {attr} = False")
        
        logger.info("✅ 模型思考模式已关闭")
        return model
    
    def _load_with_cpu_fallback(self):
        """CPU备用方案"""
        logger.warning("使用CPU推理（性能较低）")
        model = AutoModelForCausalLM.from_pretrained(
            self.model_path,
            torch_dtype=torch.float32,
            trust_remote_code=True
        )
        return self._configure_model_thinking(model)
    
    async def _get_model_path(self) -> Optional[str]:
        """获取模型路径，优先本地，然后自动下载"""
        
        # 0. 如果已经指定了路径，先检查它
        if self.model_path:
            model_path = Path(self.model_path)
            if model_path.exists() and (model_path / "config.json").exists():
                logger.info(f"✅ 使用指定的模型路径: {model_path}")
                return str(model_path)
            else:
                logger.warning(f"指定的模型路径无效: {model_path}")
        
        # 1. 检查本地路径 - 使用动态模型名称
        model_dir_name = self.model_name
        
        # 修正ModelScope缓存路径格式
        local_paths = [
            # ModelScope路径格式：~/.cache/modelscope/hub/qwen/模型名
            Path.home() / ".cache" / "modelscope" / "hub" / "qwen" / model_dir_name,
            # HuggingFace路径格式
            Path.home() / ".cache" / "huggingface" / "hub" / f"models--Qwen--{model_dir_name}",
            Path.home() / ".cache" / "huggingface" / "transformers" / model_dir_name,
            # 项目本地路径
            Path(f"./models/{model_dir_name}")
        ]
        
        for path in local_paths:
            logger.debug(f"🔍 检查路径: {path}")
            if path.exists():
                logger.debug(f"  路径存在，检查config.json...")
                if (path / "config.json").exists():
                    logger.info(f"✅ 发现本地模型: {path}")
                    return str(path)
                else:
                    logger.debug(f"  路径存在但缺少config.json")
            else:
                logger.debug(f"  路径不存在")
        
        # 2. 自动下载
        logger.info(f"本地模型未找到，开始自动下载 {model_dir_name}...")
        return await self._download_model()
    
    async def _download_model(self) -> Optional[str]:
        """自动下载模型"""
        try:
            model_repo = f"Qwen/{self.model_name}"  # 使用动态模型名称
            
            # 优先尝试ModelScope
            try:
                from modelscope import snapshot_download
                logger.info(f"使用ModelScope下载 {model_repo}...")
                model_dir = snapshot_download(model_repo)
                logger.info(f"✅ ModelScope下载完成: {model_dir}")
                return model_dir
            except Exception as e:
                logger.warning(f"ModelScope下载失败: {e}")
            
            # 备用方案：HuggingFace
            try:
                from huggingface_hub import snapshot_download
                logger.info(f"使用HuggingFace下载 {model_repo}...")
                model_dir = snapshot_download(repo_id=model_repo)
                logger.info(f"✅ HuggingFace下载完成: {model_dir}")
                return model_dir
            except Exception as e:
                logger.warning(f"HuggingFace下载失败: {e}")
            
            return None
            
        except Exception as e:
            logger.error(f"模型下载失败: {e}")
            return None
    
    async def call_llm(self, prompt: str) -> str:
        """
        调用本地LLM，返回响应字符串（兼容原接口）
        Args:
            prompt: 完整的prompt字符串
        Returns:
            LLM响应字符串
        Raises:
            RuntimeError: 调用失败时抛出
        """
        if not await self._ensure_initialized():
            self.call_stats["total_calls"] += 1
            self.call_stats["failed_calls"] += 1
            raise RuntimeError("本地LLM模型初始化失败")
        
        logger.info(f"🔍 LocalLLM原始请求: {prompt[:1000]}...")
        
        try:
            start_time = time.time()
            
            # 1. 编码输入，确保在正确的设备上
            encoding = self.tokenizer(
                prompt, 
                return_tensors="pt", 
                padding=True,
                truncation=True,
                max_length=2048
            )
            
            inputs = encoding.input_ids
            attention_mask = encoding.attention_mask
            
            if self.device == "cuda":
                inputs = inputs.to(self.device)
                attention_mask = attention_mask.to(self.device)
            
            # 2. 生成响应 - 优化参数，移除思考模式影响
            with torch.no_grad():
                outputs = self.model.generate(
                    inputs,
                    attention_mask=attention_mask,
                    max_new_tokens=self.max_new_tokens,
                    do_sample=self.do_sample,
                    pad_token_id=self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id,
                    # 注意：本地Qwen3-0.6B可能不支持思考模式控制参数
                    # 优化策略：减少max_new_tokens，使用贪婪解码
                )
            
            # 3. 解码输出
            response = self.tokenizer.decode(
                outputs[0][inputs.shape[1]:], 
                skip_special_tokens=True
            ).strip()
            
            inference_time = time.time() - start_time
            
            # 4. 更新统计
            self.call_stats["total_calls"] += 1
            self.call_stats["successful_calls"] += 1
            self.call_stats["total_inference_time"] += inference_time
            self.call_stats["avg_inference_time"] = (
                self.call_stats["total_inference_time"] / self.call_stats["successful_calls"]
            )
            
            logger.debug(f"本地LLM推理完成，耗时: {inference_time:.2f}秒")
            return response
            
        except Exception as e:
            self.call_stats["total_calls"] += 1
            self.call_stats["failed_calls"] += 1
            logger.error(f"本地LLM调用失败: {e}")
            raise RuntimeError(f"本地LLM调用失败: {e}")
    
    async def is_available(self) -> bool:
        """
        检查本地LLM服务是否可用（兼容原接口）
        Returns:
            如果服务可用则返回True
        """
        try:
            # 简单检查：模型是否已初始化
            if self._is_initialized:
                return True
            
            # 尝试初始化
            return await self._ensure_initialized()
            
        except Exception as e:
            logger.warning(f"本地LLM可用性检查失败: {e}")
            return False
    
    def get_call_stats(self) -> Dict[str, Any]:
        """
        获取LLM调用统计信息（兼容原接口）
        Returns:
            包含调用统计的字典
        """
        stats = self.call_stats.copy()
        stats.update({
            "service_type": "local",
            "model_name": self.model_name,
            "device": self.device,
            "initialized": self._is_initialized
        })
        return stats
    
    def reset_call_stats(self):
        """重置LLM调用统计信息（兼容原接口）"""
        self.call_stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "avg_inference_time": 0.0,
            "total_inference_time": 0.0
        }
        logger.info("本地LLM调用统计已重置")
    
    def __del__(self):
        """析构函数，清理资源"""
        try:
            if self.model is not None:
                del self.model
            if self.tokenizer is not None:
                del self.tokenizer
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except:
            pass
    
    def _load_config(self) -> Dict[str, Any]:
        """加载本地LLM配置文件"""
        import yaml
        config_path = Path(__file__).parent.parent / 'config' / 'local_llm_config.yaml'
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.warning(f"加载配置文件失败: {e}，使用默认配置")
            return {} 