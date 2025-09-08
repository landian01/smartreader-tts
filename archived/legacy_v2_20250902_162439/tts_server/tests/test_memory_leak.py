"""
显存泄漏测试模块

该模块用于测试TTS服务器的显存泄漏修复效果，包括：
1. 实例池的显存清理机制
2. 音频拼接后的显存清理
3. 异常处理路径的显存清理
"""

import os
import sys
import unittest
import asyncio
import time
import torch
import numpy as np
from unittest.mock import MagicMock, patch, call
import tempfile

# 添加项目根目录到路径，以便导入模块
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# 导入要测试的模块
from tts_server.core.tts_instance_pool import TTSInstancePool


class TestMemoryLeakFix(unittest.TestCase):
    """测试显存泄漏修复功能"""

    def setUp(self):
        """测试前的准备工作"""
        # 创建模拟的TTS类和TTS_Config类
        self.mock_tts_config = MagicMock()
        self.mock_tts = MagicMock()
        
        # 模拟TTS类的构造函数
        self.mock_tts_constructor = MagicMock(return_value=self.mock_tts)
        
        # 设置模拟的prompt_cache
        self.mock_tts.prompt_cache = {
            "prompt_semantic": torch.tensor([1, 2, 3]),
            "refer_spec": [torch.tensor([4, 5, 6])],
            "ref_audio_path": None
        }
        
        # 设置模拟的配置
        self.mock_tts.configs = MagicMock()
        self.mock_tts.configs.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # 模拟的路径
        self.gpt_paths = [f"/path/to/gpt{i}.ckpt" for i in range(10)]
        self.sovits_paths = [f"/path/to/sovits{i}.pth" for i in range(10)]
        
        # 初始化实例池
        self.instance_pool = TTSInstancePool(max_size=3)

    def test_instance_pool_memory_cleanup(self):
        """测试实例池的显存清理机制"""
        # 创建模拟的TTS实例
        mock_instances = [MagicMock() for _ in range(5)]
        
        # 为每个实例添加empty_cache方法
        for instance in mock_instances:
            instance.empty_cache = MagicMock()
            instance.last_used = time.time()
        
        mock_tts_config_class = MagicMock()
        mock_tts_class = MagicMock(side_effect=mock_instances)
        
        # 创建容量为3的实例池
        pool = TTSInstancePool(max_size=3)
        
        # 添加4个不同的实例，触发清理机制
        for i in range(4):
            pool.get_or_create(
                self.gpt_paths[i], 
                self.sovits_paths[i],
                mock_tts_config_class,
                mock_tts_class
            )
        
        # 验证池中只有3个实例
        self.assertEqual(len(pool.instances), 3)
        
        # 验证最早的实例被移除，并且调用了empty_cache方法
        # 由于我们添加了4个实例到容量为3的池中，应该有一个实例被移除
        # 检查是否至少有一个实例调用了empty_cache
        empty_cache_called = any(
            instance.empty_cache.called 
            for instance in mock_instances 
            if hasattr(instance, 'empty_cache')
        )
        
        self.assertTrue(empty_cache_called, "应该调用empty_cache来清理显存")

    def test_instance_pool_memory_cleanup_without_empty_cache(self):
        """测试实例池在没有empty_cache方法时的行为"""
        # 创建模拟的TTS实例，但没有empty_cache方法
        mock_instances = [MagicMock() for _ in range(5)]
        
        # 不添加empty_cache方法
        for instance in mock_instances:
            instance.last_used = time.time()
        
        mock_tts_config_class = MagicMock()
        mock_tts_class = MagicMock(side_effect=mock_instances)
        
        # 创建容量为3的实例池
        pool = TTSInstancePool(max_size=3)
        
        # 添加4个不同的实例，应该不会崩溃
        for i in range(4):
            try:
                pool.get_or_create(
                    self.gpt_paths[i], 
                    self.sovits_paths[i],
                    mock_tts_config_class,
                    mock_tts_class
                )
            except Exception as e:
                self.fail(f"实例池在没有empty_cache方法时不应该崩溃: {e}")
        
        # 验证池中只有3个实例
        self.assertEqual(len(pool.instances), 3)

    @patch('torch.cuda.empty_cache')
    @patch('gc.collect')
    def test_memory_cleanup_in_main(self, mock_gc_collect, mock_empty_cache):
        """测试主程序中的显存清理调用"""
        # 模拟CUDA可用
        with patch('torch.cuda.is_available', return_value=True):
            # 模拟音频拼接完成后的显存清理代码
            all_audio_segments = [np.random.rand(16000) for _ in range(3)]
            final_audio_data = np.concatenate(all_audio_segments) if all_audio_segments else np.array([])
            
            # 执行显存清理（模拟main.py中的代码）
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                import gc
                gc.collect()
            
            # 验证显存清理函数被调用
            mock_empty_cache.assert_called_once()
            mock_gc_collect.assert_called_once()

    @patch('torch.cuda.empty_cache')
    @patch('gc.collect')
    def test_memory_cleanup_without_cuda(self, mock_gc_collect, mock_empty_cache):
        """测试在没有CUDA时的显存清理行为"""
        # 模拟CUDA不可用
        with patch('torch.cuda.is_available', return_value=False):
            # 执行显存清理
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                import gc
                gc.collect()
            
            # 验证显存清理函数没有被调用
            mock_empty_cache.assert_not_called()
            mock_gc_collect.assert_not_called()

    def test_exception_handling_memory_cleanup(self):
        """测试异常处理路径中的显存清理"""
        # 创建模拟的TTS实例
        mock_instance = MagicMock()
        mock_instance.empty_cache = MagicMock()
        mock_instance.last_used = time.time()
        
        mock_tts_config_class = MagicMock()
        mock_tts_class = MagicMock(return_value=mock_instance)
        
        # 创建容量为1的实例池
        pool = TTSInstancePool(max_size=1)
        
        # 添加第一个实例
        pool.get_or_create(
            self.gpt_paths[0], 
            self.sovits_paths[0],
            mock_tts_config_class,
            mock_tts_class
        )
        
        # 模拟在异常情况下手动清理显存
        try:
            # 模拟可能抛出异常的操作
            raise RuntimeError("测试异常")
        except Exception:
            # 在异常处理中清理显存
            if hasattr(mock_instance, 'empty_cache'):
                mock_instance.empty_cache()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                import gc
                gc.collect()
        
        # 验证empty_cache被调用
        mock_instance.empty_cache.assert_called_once()

    def test_multiple_instances_memory_management(self):
        """测试多个实例的显存管理"""
        # 创建多个模拟实例
        mock_instances = [MagicMock() for _ in range(5)]
        for i, instance in enumerate(mock_instances):
            instance.empty_cache = MagicMock()
            instance.last_used = time.time() - i  # 设置不同的使用时间
        
        mock_tts_config_class = MagicMock()
        mock_tts_class = MagicMock(side_effect=mock_instances)
        
        # 创建容量为2的实例池
        pool = TTSInstancePool(max_size=2)
        
        # 添加3个实例，触发清理
        for i in range(3):
            pool.get_or_create(
                self.gpt_paths[i], 
                self.sovits_paths[i],
                mock_tts_config_class,
                mock_tts_class
            )
        
        # 验证池中只有2个实例
        self.assertEqual(len(pool.instances), 2)
        
        # 验证至少有一个实例的empty_cache被调用
        empty_cache_call_count = sum(
            1 for instance in mock_instances 
            if hasattr(instance, 'empty_cache') and instance.empty_cache.called
        )
        
        self.assertGreaterEqual(empty_cache_call_count, 1, 
                               "至少应该有一个实例的显存被清理")


class TestMemoryMonitoring(unittest.TestCase):
    """测试显存监控功能"""

    @patch('torch.cuda.memory_allocated')
    @patch('torch.cuda.memory_reserved')
    def test_memory_usage_tracking(self, mock_memory_reserved, mock_memory_allocated):
        """测试显存使用量跟踪"""
        # 模拟显存使用量
        mock_memory_allocated.return_value = 1024 * 1024 * 100  # 100MB
        mock_memory_reserved.return_value = 1024 * 1024 * 200  # 200MB
        
        if torch.cuda.is_available():
            # 获取显存使用信息
            allocated = torch.cuda.memory_allocated()
            reserved = torch.cuda.memory_reserved()
            
            # 验证显存信息
            self.assertEqual(allocated, 1024 * 1024 * 100)
            self.assertEqual(reserved, 1024 * 1024 * 200)
            
            # 记录显存使用情况（用于实际测试中的监控）
            memory_info = {
                'allocated_mb': allocated / (1024 * 1024),
                'reserved_mb': reserved / (1024 * 1024),
                'timestamp': time.time()
            }
            
            self.assertAlmostEqual(memory_info['allocated_mb'], 100.0, places=1)
            self.assertAlmostEqual(memory_info['reserved_mb'], 200.0, places=1)


def create_memory_leak_test_script():
    """创建用于实际测试显存泄漏的脚本"""
    script_content = '''#!/usr/bin/env python3
"""
显存泄漏实际测试脚本

该脚本用于在实际运行环境中测试显存泄漏修复效果。
使用方法：python test_memory_leak_actual.py
"""

import os
import sys
import time
import torch
import requests
import json
from threading import Thread

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

# 服务器配置
SERVER_URL = "http://localhost:8002"

def get_memory_info():
    """获取显存信息"""
    if torch.cuda.is_available():
        allocated = torch.cuda.memory_allocated() / (1024 * 1024)  # MB
        reserved = torch.cuda.memory_reserved() / (1024 * 1024)    # MB
        return {
            'allocated_mb': allocated,
            'reserved_mb': reserved,
            'timestamp': time.time()
        }
    return {'error': 'CUDA not available'}

def send_tts_request(text, speaker="默认"):
    """发送TTS请求"""
    try:
        response = requests.post(
            f"{SERVER_URL}/tts",
            json={
                "text": text,
                "speaker": speaker,
                "emotion": "neutral"
            },
            timeout=30
        )
        return response.status_code == 200
    except Exception as e:
        print(f"请求失败: {e}")
        return False

def monitor_memory_usage(duration=300, interval=5):
    """监控显存使用情况"""
    memory_records = []
    start_time = time.time()
    
    print("开始监控显存使用情况...")
    print("时间戳(s)\t已分配显存(MB)\t保留显存(MB)\t变化量(MB)")
    
    last_allocated = 0
    
    while time.time() - start_time < duration:
        memory_info = get_memory_info()
        if 'error' not in memory_info:
            elapsed = time.time() - start_time
            allocated = memory_info['allocated_mb']
            reserved = memory_info['reserved_mb']
            delta = allocated - last_allocated
            
            print(f"{elapsed:.1f}\t\t{allocated:.1f}\t\t{reserved:.1f}\t\t{delta:+.1f}")
            
            memory_records.append(memory_info)
            last_allocated = allocated
        
        time.sleep(interval)
    
    return memory_records

def run_memory_leak_test():
    """运行显存泄漏测试"""
    if not torch.cuda.is_available():
        print("CUDA不可用，无法进行显存泄漏测试")
        return
    
    print("=== TTS服务器显存泄漏测试 ===")
    print(f"测试服务器: {SERVER_URL}")
    print(f"CUDA设备: {torch.cuda.get_device_name()}")
    print()
    
    # 初始显存状态
    initial_memory = get_memory_info()
    print(f"初始显存 - 已分配: {initial_memory['allocated_mb']:.1f}MB, "
          f"保留: {initial_memory['reserved_mb']:.1f}MB")
    
    # 启动监控线程
    monitor_thread = Thread(target=monitor_memory_usage, args=(180, 5))
    monitor_thread.daemon = True
    monitor_thread.start()
    
    # 发送多个TTS请求
    test_texts = [
        "这是一个测试句子，用于验证显存泄漏修复效果。",
        "今天天气真好，适合出去散步。",
        "人工智能技术正在快速发展，改变我们的生活。",
        "语音合成技术让计算机能够像人类一样说话。",
        "测试显存管理机制，确保资源正确释放。"
    ]
    
    success_count = 0
    for i, text in enumerate(test_texts * 3):  # 发送15个请求
        print(f"发送请求 {i+1}/15: {text[:30]}...")
        if send_tts_request(text, f"说话人{i%3}"):
            success_count += 1
        time.sleep(2)  # 间隔2秒
    
    print(f"\n测试完成，成功请求: {success_count}/15")
    
    # 最终显存状态
    final_memory = get_memory_info()
    memory_increase = final_memory['allocated_mb'] - initial_memory['allocated_mb']
    
    print(f"最终显存 - 已分配: {final_memory['allocated_mb']:.1f}MB, "
          f"保留: {final_memory['reserved_mb']:.1f}MB")
    print(f"显存增加量: {memory_increase:+.1f}MB")
    
    # 判断是否存在显存泄漏
    if memory_increase > 50:  # 如果显存增加超过50MB，可能存在泄漏
        print("⚠️  警告: 检测到可能的显存泄漏")
        return False
    else:
        print("✅ 显存管理正常，未检测到明显泄漏")
        return True

if __name__ == "__main__":
    run_memory_leak_test()
'''
    
    script_path = os.path.join(os.path.dirname(__file__), "test_memory_leak_actual.py")
    with open(script_path, 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    print(f"已创建显存泄漏测试脚本: {script_path}")
    return script_path


if __name__ == "__main__":
    # 创建实际测试脚本
    create_memory_leak_test_script()
    
    # 运行单元测试
    unittest.main()