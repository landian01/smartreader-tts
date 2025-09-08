import os
import sys
import unittest
import asyncio
from unittest.mock import MagicMock, patch
import time
import torch

# 添加项目根目录到路径，以便导入模块
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# 导入要测试的模块
from tts_server.core.tts_instance_pool import (
    TTSInstancePool,
    RefAudioCache,
    get_or_create_tts_instance,
    process_and_cache_ref_audio,
    apply_ref_audio_result
)


class TestTTSInstancePool(unittest.TestCase):
    """测试TTS实例池管理功能"""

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
        self.mock_tts.configs.device = "cpu"
        
        # 模拟的路径
        self.gpt_path1 = "/path/to/gpt1.ckpt"
        self.gpt_path2 = "/path/to/gpt2.ckpt"
        self.sovits_path1 = "/path/to/sovits1.pth"
        self.sovits_path2 = "/path/to/sovits2.pth"
        self.ref_audio_path1 = "/path/to/ref1.wav"
        self.ref_audio_path2 = "/path/to/ref2.wav"
        
        # 初始化实例池和缓存
        self.instance_pool = TTSInstancePool(max_size=3)
        self.ref_audio_cache = RefAudioCache(max_size=5)

    @patch('tts_server.core.tts_instance_pool.TTS')
    @patch('tts_server.core.tts_instance_pool.TTS_Config')
    def test_get_or_create_tts_instance(self, mock_tts_config_class, mock_tts_class):
        """测试获取或创建TTS实例的功能"""
        # 设置模拟
        mock_tts_config_instance = MagicMock()
        mock_tts_config_class.return_value = mock_tts_config_instance
        mock_tts_instance = MagicMock()
        mock_tts_class.return_value = mock_tts_instance
        
        # 第一次获取实例（应该创建新实例）
        instance1 = self.instance_pool.get_or_create(
            self.gpt_path1, self.sovits_path1, mock_tts_config_class, mock_tts_class
        )
        
        # 验证是否创建了新实例
        mock_tts_config_class.assert_called_once()
        mock_tts_class.assert_called_once_with(mock_tts_config_instance)
        mock_tts_instance.init_vits_weights.assert_called_once_with(self.sovits_path1)
        mock_tts_instance.init_t2s_weights.assert_called_once_with(self.gpt_path1)
        self.assertEqual(instance1, mock_tts_instance)
        
        # 重置模拟
        mock_tts_config_class.reset_mock()
        mock_tts_class.reset_mock()
        mock_tts_instance.init_vits_weights.reset_mock()
        mock_tts_instance.init_t2s_weights.reset_mock()
        
        # 再次获取相同配置的实例（应该返回缓存的实例）
        instance2 = self.instance_pool.get_or_create(
            self.gpt_path1, self.sovits_path1, mock_tts_config_class, mock_tts_class
        )
        
        # 验证没有创建新实例
        mock_tts_config_class.assert_not_called()
        mock_tts_class.assert_not_called()
        mock_tts_instance.init_vits_weights.assert_not_called()
        mock_tts_instance.init_t2s_weights.assert_not_called()
        self.assertEqual(instance2, mock_tts_instance)
        
        # 测试获取不同配置的实例
        new_mock_tts_instance = MagicMock()
        mock_tts_class.return_value = new_mock_tts_instance
        
        instance3 = self.instance_pool.get_or_create(
            self.gpt_path2, self.sovits_path2, mock_tts_config_class, mock_tts_class
        )
        
        # 验证创建了新实例
        mock_tts_config_class.assert_called_once()
        mock_tts_class.assert_called_once()
        new_mock_tts_instance.init_vits_weights.assert_called_once_with(self.sovits_path2)
        new_mock_tts_instance.init_t2s_weights.assert_called_once_with(self.gpt_path2)
        self.assertEqual(instance3, new_mock_tts_instance)
        
    def test_instance_pool_max_size(self):
        """测试实例池的最大大小限制"""
        # 创建模拟的TTS实例
        mock_instances = [MagicMock() for _ in range(5)]
        mock_tts_config_class = MagicMock()
        mock_tts_class = MagicMock(side_effect=mock_instances)
        
        # 创建容量为3的实例池
        pool = TTSInstancePool(max_size=3)
        
        # 添加4个不同的实例
        for i in range(4):
            pool.get_or_create(
                f"/path/to/gpt{i}.ckpt", 
                f"/path/to/sovits{i}.pth",
                mock_tts_config_class,
                mock_tts_class
            )
        
        # 验证池中只有3个实例
        self.assertEqual(len(pool.instances), 3)
        
        # 验证最早的实例被移除
        self.assertNotIn(("/path/to/gpt0.ckpt", "/path/to/sovits0.pth"), pool.instances)
        
    def test_ref_audio_cache(self):
        """测试参考音频缓存功能"""
        # 创建模拟的参考音频处理结果
        mock_result1 = {
            "prompt_semantic": torch.tensor([1, 2, 3]),
            "refer_spec": [torch.tensor([4, 5, 6])],
            "ref_audio_path": self.ref_audio_path1
        }
        
        mock_result2 = {
            "prompt_semantic": torch.tensor([7, 8, 9]),
            "refer_spec": [torch.tensor([10, 11, 12])],
            "ref_audio_path": self.ref_audio_path2
        }
        
        # 添加到缓存
        self.ref_audio_cache.add(self.ref_audio_path1, mock_result1)
        self.ref_audio_cache.add(self.ref_audio_path2, mock_result2)
        
        # 验证可以获取缓存的结果
        self.assertEqual(self.ref_audio_cache.get(self.ref_audio_path1), mock_result1)
        self.assertEqual(self.ref_audio_cache.get(self.ref_audio_path2), mock_result2)
        
        # 测试缓存大小限制
        for i in range(10):
            path = f"/path/to/ref{i+3}.wav"
            result = {
                "prompt_semantic": torch.tensor([i]),
                "refer_spec": [torch.tensor([i*2])],
                "ref_audio_path": path
            }
            self.ref_audio_cache.add(path, result)
        
        # 验证缓存大小不超过最大值
        self.assertEqual(len(self.ref_audio_cache.cache), 5)
        
        # 验证最早的项被移除
        self.assertIsNone(self.ref_audio_cache.get(self.ref_audio_path1))
        
    @patch('tts_server.core.tts_instance_pool.TTS')
    @patch('tts_server.core.tts_instance_pool.TTS_Config')
    def test_process_and_cache_ref_audio(self, mock_tts_config_class, mock_tts_class):
        """测试处理和缓存参考音频的功能"""
        # 设置模拟
        mock_tts_instance = MagicMock()
        mock_tts_instance.prompt_cache = {
            "prompt_semantic": torch.tensor([1, 2, 3]),
            "refer_spec": [torch.tensor([4, 5, 6])],
            "ref_audio_path": None
        }
        
        # 模拟处理参考音频
        result = self.ref_audio_cache.process_and_add(mock_tts_instance, self.ref_audio_path1)
        
        # 验证设置了参考音频
        mock_tts_instance.set_ref_audio.assert_called_once_with(self.ref_audio_path1)
        
        # 验证返回了正确的结果
        self.assertEqual(result["ref_audio_path"], self.ref_audio_path1)
        self.assertTrue(torch.equal(result["prompt_semantic"], mock_tts_instance.prompt_cache["prompt_semantic"]))
        
        # 验证结果被缓存
        cached_result = self.ref_audio_cache.get(self.ref_audio_path1)
        self.assertIsNotNone(cached_result)
        self.assertEqual(cached_result["ref_audio_path"], self.ref_audio_path1)
        
    def test_apply_ref_audio_result(self):
        """测试应用参考音频处理结果的功能"""
        # 创建模拟的TTS实例和参考音频结果
        mock_tts_instance = MagicMock()
        mock_tts_instance.prompt_cache = {
            "prompt_semantic": torch.tensor([0, 0, 0]),
            "refer_spec": [torch.tensor([0, 0, 0])],
            "ref_audio_path": None
        }
        mock_tts_instance.configs.device = "cpu"
        
        ref_result = {
            "prompt_semantic": torch.tensor([1, 2, 3]),
            "refer_spec": [torch.tensor([4, 5, 6])],
            "ref_audio_path": self.ref_audio_path1
        }
        
        # 应用参考音频结果
        apply_ref_audio_result(mock_tts_instance, ref_result)
        
        # 验证参考音频结果被正确应用
        self.assertTrue(torch.equal(mock_tts_instance.prompt_cache["prompt_semantic"], ref_result["prompt_semantic"]))
        self.assertTrue(torch.equal(mock_tts_instance.prompt_cache["refer_spec"][0], ref_result["refer_spec"][0]))
        self.assertEqual(mock_tts_instance.prompt_cache["ref_audio_path"], ref_result["ref_audio_path"])


class TestAsyncFunctions(unittest.IsolatedAsyncioTestCase):
    """测试异步函数"""
    
    async def asyncSetUp(self):
        """异步测试前的准备工作"""
        # 创建模拟的TTS类和TTS_Config类
        self.mock_tts_config = MagicMock()
        self.mock_tts = MagicMock()
        
        # 设置模拟的prompt_cache
        self.mock_tts.prompt_cache = {
            "prompt_semantic": torch.tensor([1, 2, 3]),
            "refer_spec": [torch.tensor([4, 5, 6])],
            "ref_audio_path": None
        }
        
        # 设置模拟的配置
        self.mock_tts.configs = MagicMock()
        self.mock_tts.configs.device = "cpu"
        
        # 模拟的路径
        self.gpt_path = "/path/to/gpt.ckpt"
        self.sovits_path = "/path/to/sovits.pth"
        self.ref_audio_path = "/path/to/ref.wav"
        
    @patch('tts_server.core.tts_instance_pool.TTSInstancePool')
    @patch('tts_server.core.tts_instance_pool.TTS')
    @patch('tts_server.core.tts_instance_pool.TTS_Config')
    async def test_get_or_create_tts_instance_async(self, mock_tts_config_class, mock_tts_class, mock_pool_class):
        """测试异步获取或创建TTS实例的功能"""
        # 设置模拟
        mock_pool = MagicMock()
        mock_pool_class.return_value = mock_pool
        mock_tts_instance = MagicMock()
        mock_pool.get_or_create.return_value = mock_tts_instance
        
        # 调用异步函数
        instance = await get_or_create_tts_instance(self.gpt_path, self.sovits_path)
        
        # 验证结果
        self.assertEqual(instance, mock_tts_instance)
        mock_pool.get_or_create.assert_called_once_with(
            self.gpt_path, self.sovits_path, mock_tts_config_class, mock_tts_class
        )
        
    @patch('tts_server.core.tts_instance_pool.RefAudioCache')
    async def test_process_and_cache_ref_audio_async(self, mock_cache_class):
        """测试异步处理和缓存参考音频的功能"""
        # 设置模拟
        mock_cache = MagicMock()
        mock_cache_class.return_value = mock_cache
        mock_result = {
            "prompt_semantic": torch.tensor([1, 2, 3]),
            "refer_spec": [torch.tensor([4, 5, 6])],
            "ref_audio_path": self.ref_audio_path
        }
        mock_cache.process_and_add.return_value = mock_result
        
        # 调用异步函数
        result = await process_and_cache_ref_audio(self.mock_tts, self.ref_audio_path)
        
        # 验证结果
        self.assertEqual(result, mock_result)
        mock_cache.process_and_add.assert_called_once_with(self.mock_tts, self.ref_audio_path)


if __name__ == '__main__':
    unittest.main() 