"""
TTS实例池管理模块

该模块提供了TTS实例池和参考音频缓存的功能，用于优化模型加载和切换过程。
通过重用已加载的TTS实例和缓存参考音频处理结果，可以显著提高系统性能，
特别是在处理多角色对话场景时。

主要功能：
1. TTS实例池：管理多个预加载的TTS实例，避免重复加载底模
2. 参考音频缓存：缓存参考音频的处理结果，避免重复处理
3. 提供异步接口：支持异步获取TTS实例和处理参考音频
"""

import os
import time
import logging
import asyncio
import torch
from collections import OrderedDict
from typing import Dict, Tuple, Any, Optional, List, Union

# 导入TTS相关模块
# 注意：我们不修改GPT_SoVITS的代码，只是导入并使用它
from GPT_SoVITS_infer.TTS_infer_pack.TTS import TTS, TTS_Config

# 设置日志记录器
logger = logging.getLogger("tts_instance_pool")


class TTSInstancePool:
    """
    TTS实例池，用于管理多个预加载的TTS实例。
    
    通过实例池可以避免重复加载底模，提高模型切换的效率。
    当请求一个特定配置的TTS实例时，如果池中已有对应实例，则直接返回；
    否则创建新实例并添加到池中。
    """
    
    def __init__(self, max_size: int = 3):
        """
        初始化TTS实例池
        
        Args:
            max_size: 池的最大容量，默认为3
        """
        self.instances: Dict[Tuple[str, str, str], Any] = OrderedDict()
        self.max_size = max_size
        logger.info(f"初始化TTS实例池，最大容量: {max_size}")
    
    def get_or_create(self, gpt_path: str, sovits_path: str, 
                      ref_audio_path: str = None,
                      tts_config_class=TTS_Config, tts_class=TTS) -> TTS:
        """
        获取或创建TTS实例
        
        如果池中已有对应配置的实例，则直接返回；否则创建新实例并添加到池中。
        如果池已满，则移除最早添加的实例。
        
        Args:
            gpt_path: GPT模型路径
            sovits_path: SoVITS模型路径
            ref_audio_path: 参考音频路径，作为缓存键的一部分
            tts_config_class: TTS_Config类，用于依赖注入（便于测试）
            tts_class: TTS类，用于依赖注入（便于测试）
            
        Returns:
            TTS实例
        """
        cache_key = (gpt_path, sovits_path, ref_audio_path)
        
        # 如果已有对应实例，则更新其位置并返回
        if cache_key in self.instances:
            logger.info(f"从实例池获取底模: GPT={os.path.basename(gpt_path)}, SoVITS={os.path.basename(sovits_path)}, RefAudio={os.path.basename(ref_audio_path) if ref_audio_path else None}")
            instance = self.instances.pop(cache_key)
            self.instances[cache_key] = instance  # 移到最后（最近使用）
            instance.last_used = time.time()  # 更新最后使用时间
            return instance
        
        # 创建新实例
        logger.info(f"创建新底模实例: GPT={os.path.basename(gpt_path)}, SoVITS={os.path.basename(sovits_path)}, RefAudio={os.path.basename(ref_audio_path) if ref_audio_path else None}")
        try:
            # 加载配置和创建TTS实例
            config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
                                      "tts_server", "config", "tts_infer.yaml")
            tts_config = tts_config_class(config_path)
            new_instance = tts_class(tts_config)
            
            # 加载底模
            new_instance.init_vits_weights(sovits_path)
            new_instance.init_t2s_weights(gpt_path)
            
            # 记录最后使用时间
            new_instance.last_used = time.time()
            
            # 如果池已满，移除最早的实例
            if len(self.instances) >= self.max_size:
                # 找出最久未使用的实例
                oldest_key = None
                oldest_time = float('inf')
                for key, instance in self.instances.items():
                    if hasattr(instance, 'last_used') and instance.last_used < oldest_time:
                        oldest_key = key
                        oldest_time = instance.last_used
                
                if oldest_key:
                    logger.info(f"实例池已满，移除最久未使用的底模: GPT={os.path.basename(oldest_key[0])}")
                    self.instances.pop(oldest_key)
            
            # 添加新实例到池中
            self.instances[cache_key] = new_instance
            return new_instance
            
        except Exception as e:
            logger.error(f"创建底模实例失败: {str(e)}")
            raise RuntimeError(f"创建底模实例失败: {str(e)}")


class RefAudioCache:
    """
    参考音频缓存，用于缓存参考音频的处理结果。
    
    通过缓存参考音频的处理结果，可以避免重复处理，提高模型切换的效率。
    """
    
    def __init__(self, max_size: int = 50):
        """
        初始化参考音频缓存
        
        Args:
            max_size: 缓存的最大容量，默认为50
        """
        self.cache: OrderedDict[str, Dict] = OrderedDict()
        self.max_size = max_size
        logger.info(f"初始化参考音频缓存，最大容量: {max_size}")
    
    def get(self, ref_audio_path: str) -> Optional[Dict]:
        """
        获取缓存的参考音频处理结果
        
        Args:
            ref_audio_path: 参考音频路径
            
        Returns:
            缓存的处理结果，如果不存在则返回None
        """
        if not ref_audio_path:
            return None
        
        if ref_audio_path in self.cache:
            logger.debug(f"从缓存获取参考音频处理结果: {os.path.basename(ref_audio_path)}")
            self.cache.move_to_end(ref_audio_path)  # 移到最后（最近使用）
            return self.cache[ref_audio_path]
        
        return None
    
    def add(self, ref_audio_path: str, result: Dict) -> None:
        """
        添加参考音频处理结果到缓存
        
        Args:
            ref_audio_path: 参考音频路径
            result: 处理结果
        """
        if not ref_audio_path or not result:
            return
        
        # 如果缓存已满，移除最早的项
        if len(self.cache) >= self.max_size:
            logger.debug(f"参考音频缓存已满，移除最早的项")
            self.cache.popitem(last=False)
        
        # 添加到缓存
        self.cache[ref_audio_path] = result
        logger.debug(f"添加参考音频处理结果到缓存: {os.path.basename(ref_audio_path)}")
    
    def process_and_add(self, tts_instance: TTS, ref_audio_path: str) -> Dict:
        """
        处理参考音频并添加到缓存
        
        Args:
            tts_instance: TTS实例
            ref_audio_path: 参考音频路径
            
        Returns:
            处理结果
        """
        if not ref_audio_path:
            return None
        
        logger.info(f"处理参考音频: {os.path.basename(ref_audio_path)}")
        try:
            # 使用TTS实例处理参考音频
            tts_instance.set_ref_audio(ref_audio_path)
            
            # 提取处理结果
            prompt_semantic = tts_instance.prompt_cache["prompt_semantic"]
            refer_spec = tts_instance.prompt_cache["refer_spec"]
            
            # 创建可缓存的结果（将张量移到CPU）
            result = {
                "ref_audio_path": ref_audio_path
            }
            
            # 安全处理prompt_semantic
            if isinstance(prompt_semantic, torch.Tensor):
                result["prompt_semantic"] = prompt_semantic.clone().cpu()
            elif isinstance(prompt_semantic, (list, tuple)) and all(isinstance(item, torch.Tensor) for item in prompt_semantic):
                result["prompt_semantic"] = [item.clone().cpu() for item in prompt_semantic]
            else:
                result["prompt_semantic"] = prompt_semantic
                
            # 安全处理refer_spec
            if isinstance(refer_spec, torch.Tensor):
                result["refer_spec"] = refer_spec.clone().cpu()
            elif isinstance(refer_spec, (list, tuple)) and all(isinstance(item, torch.Tensor) for item in refer_spec):
                result["refer_spec"] = [item.clone().cpu() for item in refer_spec]
            else:
                result["refer_spec"] = refer_spec
            
            # 添加到缓存
            self.add(ref_audio_path, result)
            
            return result
        except Exception as e:
            logger.error(f"处理参考音频失败: {str(e)}")
            return None


# 全局实例
_instance_pool = None
_ref_audio_cache = None

def get_instance_pool() -> TTSInstancePool:
    """获取全局TTS实例池"""
    global _instance_pool
    if _instance_pool is None:
        _instance_pool = TTSInstancePool(max_size=3)
    return _instance_pool

def get_ref_audio_cache() -> RefAudioCache:
    """获取全局参考音频缓存"""
    global _ref_audio_cache
    if _ref_audio_cache is None:
        _ref_audio_cache = RefAudioCache(max_size=50)
    return _ref_audio_cache


# 异步接口

async def get_or_create_tts_instance(gpt_path: str, sovits_path: str, ref_audio_path: str = None) -> TTS:
    """
    异步获取或创建TTS实例
    
    Args:
        gpt_path: GPT模型路径
        sovits_path: SoVITS模型路径
        ref_audio_path: 参考音频路径，作为缓存键的一部分
        
    Returns:
        TTS实例
    """
    loop = asyncio.get_event_loop()
    pool = get_instance_pool()
    
    # 在线程池中执行同步操作
    return await loop.run_in_executor(
        None, 
        lambda: pool.get_or_create(gpt_path, sovits_path, ref_audio_path)
    )

async def process_and_cache_ref_audio(tts_instance: TTS, ref_audio_path: str) -> Optional[Dict]:
    """
    异步处理参考音频并缓存结果
    
    Args:
        tts_instance: TTS实例
        ref_audio_path: 参考音频路径
        
    Returns:
        处理结果
    """
    if not ref_audio_path:
        return None
    
    # 先检查缓存
    cache = get_ref_audio_cache()
    cached_result = cache.get(ref_audio_path)
    if cached_result:
        logger.info(f"使用缓存的参考音频处理结果: {os.path.basename(ref_audio_path)}")
        return cached_result
    
    # 如果缓存中没有，则处理并添加到缓存
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        None,
        lambda: cache.process_and_add(tts_instance, ref_audio_path)
    )

def apply_ref_audio_result(tts_instance: TTS, ref_result: Dict) -> TTS:
    """
    将缓存的参考音频处理结果应用到TTS实例
    
    Args:
        tts_instance: TTS实例
        ref_result: 参考音频处理结果
        
    Returns:
        更新后的TTS实例
    """
    if not ref_result:
        return tts_instance
    
    # 获取设备
    device = tts_instance.configs.device
    
    # 将处理结果应用到TTS实例
    prompt_semantic = ref_result["prompt_semantic"]
    refer_spec = ref_result["refer_spec"]
    
    # 将张量移到正确的设备上
    # 安全处理prompt_semantic
    if isinstance(prompt_semantic, torch.Tensor):
        tts_instance.prompt_cache["prompt_semantic"] = prompt_semantic.to(device)
    elif isinstance(prompt_semantic, (list, tuple)) and all(isinstance(item, torch.Tensor) for item in prompt_semantic):
        tts_instance.prompt_cache["prompt_semantic"] = [item.to(device) for item in prompt_semantic]
    else:
        tts_instance.prompt_cache["prompt_semantic"] = prompt_semantic
    
    # 安全处理refer_spec
    if isinstance(refer_spec, torch.Tensor):
        tts_instance.prompt_cache["refer_spec"] = refer_spec.to(device)
    elif isinstance(refer_spec, (list, tuple)) and all(isinstance(item, torch.Tensor) for item in refer_spec):
        tts_instance.prompt_cache["refer_spec"] = [item.to(device) for item in refer_spec]
    else:
        tts_instance.prompt_cache["refer_spec"] = refer_spec
    
    tts_instance.prompt_cache["ref_audio_path"] = ref_result["ref_audio_path"]
    
    logger.debug(f"应用参考音频处理结果: {os.path.basename(ref_result['ref_audio_path'])}")
    return tts_instance 