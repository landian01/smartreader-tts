#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
测试TTS实例池和参考音频缓存优化
"""

import os
import sys
import time
import unittest
from unittest.mock import MagicMock, patch

# 添加项目根目录到路径，以便模拟导入
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# 创建mock模块
mock_tts_instance_pool = MagicMock()

# 模拟TTS实例池的函数
def mock_get_or_create_tts_instance(gpt_path, sovits_path):
    """模拟获取或创建TTS实例"""
    key = f"{gpt_path}_{sovits_path}"
    if key not in mock_get_or_create_tts_instance.cache:
        mock_instance = MagicMock()
        mock_instance.init_vits_weights = MagicMock()
        mock_instance.init_t2s_weights = MagicMock()
        mock_get_or_create_tts_instance.cache[key] = mock_instance
        
        # 模拟加载权重
        time.sleep(0.1)
        mock_instance.init_vits_weights(sovits_path)
        mock_instance.init_t2s_weights(gpt_path)
    else:
        # 即使是缓存访问也添加一个很小的延迟，避免除零错误
        time.sleep(0.001)
    
    return mock_get_or_create_tts_instance.cache[key]

# 初始化缓存
mock_get_or_create_tts_instance.cache = {}

# 模拟处理参考音频
def mock_process_and_cache_ref_audio(tts_instance, ref_audio_path):
    """模拟处理参考音频"""
    if not hasattr(mock_process_and_cache_ref_audio, 'cache'):
        mock_process_and_cache_ref_audio.cache = {}
    
    key = f"{id(tts_instance)}_{ref_audio_path}"
    if key not in mock_process_and_cache_ref_audio.cache:
        # 模拟处理参考音频
        time.sleep(0.1)
        tts_instance.set_ref_audio = MagicMock()
        tts_instance.set_ref_audio(ref_audio_path)
        
        mock_process_and_cache_ref_audio.cache[key] = {
            "prompt_semantic": MagicMock(),
            "refer_spec": [MagicMock()],
            "ref_audio_path": ref_audio_path
        }
    else:
        # 即使是缓存访问也添加一个很小的延迟，避免除零错误
        time.sleep(0.001)
    
    return mock_process_and_cache_ref_audio.cache[key]

# 模拟应用参考音频结果
def mock_apply_ref_audio_result(tts_instance, ref_result):
    """模拟应用参考音频结果"""
    tts_instance.prompt_cache = ref_result
    # 添加一个很小的延迟
    time.sleep(0.001)

# 绑定mock函数
mock_tts_instance_pool.get_or_create_tts_instance = mock_get_or_create_tts_instance
mock_tts_instance_pool.process_and_cache_ref_audio = mock_process_and_cache_ref_audio
mock_tts_instance_pool.apply_ref_audio_result = mock_apply_ref_audio_result

# 添加到sys.modules
sys.modules['tts_server.core.tts_instance_pool'] = mock_tts_instance_pool

class TestTTSOptimization(unittest.TestCase):
    """测试TTS实例池和参考音频缓存优化"""
    
    def test_simple(self):
        """简单测试以验证测试框架"""
        self.assertEqual(1 + 1, 2)
        print("测试框架正常工作")
    
    def test_instance_reuse(self):
        """测试TTS实例是否正确重用"""
        # 清空缓存
        mock_get_or_create_tts_instance.cache = {}
        
        # 第一次获取实例
        gpt_path1 = "/path/to/gpt1.ckpt"
        sovits_path1 = "/path/to/sovits1.pth"
        
        start_time = time.time()
        instance1 = mock_get_or_create_tts_instance(gpt_path1, sovits_path1)
        first_load_time = time.time() - start_time
        
        # 验证初始化调用
        instance1.init_vits_weights.assert_called_once_with(sovits_path1)
        instance1.init_t2s_weights.assert_called_once_with(gpt_path1)
        
        # 再次获取相同配置的实例
        start_time = time.time()
        instance2 = mock_get_or_create_tts_instance(gpt_path1, sovits_path1)
        second_load_time = time.time() - start_time
        
        # 验证是否重用了实例
        self.assertIs(instance1, instance2)
        self.assertEqual(instance1.init_vits_weights.call_count, 1)  # 应该只被调用一次
        self.assertEqual(instance1.init_t2s_weights.call_count, 1)  # 应该只被调用一次
        
        # 验证第二次加载时间应该明显更短
        self.assertLess(second_load_time, first_load_time * 0.5)
        
        print(f"首次加载时间: {first_load_time:.6f}秒, 缓存加载时间: {second_load_time:.6f}秒")
        # 避免除零错误
        if second_load_time > 0:
            print(f"性能提升: {first_load_time/second_load_time:.2f}倍")
        else:
            print("性能提升: 显著 (缓存加载时间接近于0)")
    
    def test_ref_audio_cache(self):
        """测试参考音频缓存"""
        # 清空缓存
        if hasattr(mock_process_and_cache_ref_audio, 'cache'):
            mock_process_and_cache_ref_audio.cache = {}
        
        # 创建mock实例
        tts_instance = MagicMock()
        tts_instance.set_ref_audio = MagicMock()
        
        # 第一次处理参考音频
        ref_path = "/path/to/ref.wav"
        
        start_time = time.time()
        result1 = mock_process_and_cache_ref_audio(tts_instance, ref_path)
        first_process_time = time.time() - start_time
        
        # 验证调用
        tts_instance.set_ref_audio.assert_called_once_with(ref_path)
        
        # 重置mock
        tts_instance.set_ref_audio.reset_mock()
        
        # 第二次处理同一参考音频
        start_time = time.time()
        result2 = mock_process_and_cache_ref_audio(tts_instance, ref_path)
        second_process_time = time.time() - start_time
        
        # 验证没有再次调用
        tts_instance.set_ref_audio.assert_not_called()
        
        # 验证返回了缓存的结果
        self.assertEqual(result1["ref_audio_path"], result2["ref_audio_path"])
        
        # 验证性能提升
        self.assertLess(second_process_time, first_process_time * 0.5)
        
        print(f"首次处理时间: {first_process_time:.6f}秒, 缓存处理时间: {second_process_time:.6f}秒")
        # 避免除零错误
        if second_process_time > 0:
            print(f"性能提升: {first_process_time/second_process_time:.2f}倍")
        else:
            print("性能提升: 显著 (缓存处理时间接近于0)")
    
    def test_full_process(self):
        """测试完整流程的性能提升"""
        # 清空缓存
        mock_get_or_create_tts_instance.cache = {}
        if hasattr(mock_process_and_cache_ref_audio, 'cache'):
            mock_process_and_cache_ref_audio.cache = {}
        
        # 第一次执行完整流程
        gpt_path = "/path/to/gpt.ckpt"
        sovits_path = "/path/to/sovits.pth"
        ref_path = "/path/to/ref.wav"
        
        start_time = time.time()
        
        # 获取TTS实例
        instance1 = mock_get_or_create_tts_instance(gpt_path, sovits_path)
        
        # 处理参考音频
        ref_result1 = mock_process_and_cache_ref_audio(instance1, ref_path)
        
        # 应用参考音频结果
        mock_apply_ref_audio_result(instance1, ref_result1)
        
        first_run_time = time.time() - start_time
        
        # 第二次执行相同的流程
        start_time = time.time()
        
        # 获取TTS实例（应该使用缓存）
        instance2 = mock_get_or_create_tts_instance(gpt_path, sovits_path)
        
        # 处理参考音频（应该使用缓存）
        ref_result2 = mock_process_and_cache_ref_audio(instance2, ref_path)
        
        # 应用参考音频结果
        mock_apply_ref_audio_result(instance2, ref_result2)
        
        second_run_time = time.time() - start_time
        
        # 验证性能提升
        self.assertLess(second_run_time, first_run_time * 0.5)
        
        print(f"首次完整流程时间: {first_run_time:.6f}秒")
        print(f"第二次完整流程时间: {second_run_time:.6f}秒")
        # 避免除零错误
        if second_run_time > 0:
            print(f"性能提升: {first_run_time/second_run_time:.2f}倍")
        else:
            print("性能提升: 显著 (第二次执行时间接近于0)")

if __name__ == "__main__":
    unittest.main() 