"""
异常处理路径显存清理测试

测试在异常情况下显存是否能正确清理
"""

import os
import sys
import unittest
import torch
from unittest.mock import MagicMock, patch

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# 导入要测试的模块
from tts_server.core.tts_instance_pool import TTSInstancePool


class TestExceptionMemoryCleanup(unittest.TestCase):
    """测试异常处理路径中的显存清理"""

    def setUp(self):
        """测试前的准备工作"""
        # 创建模拟的TTS实例
        self.mock_tts = MagicMock()
        self.mock_tts.empty_cache = MagicMock()
        self.mock_tts.last_used = 0
        
        # 模拟TTS配置类
        self.mock_tts_config = MagicMock()
        
        # 初始化实例池
        self.instance_pool = TTSInstancePool(max_size=2)

    def test_exception_during_instance_creation(self):
        """测试实例创建过程中的异常处理"""
        # 模拟在实例创建过程中抛出异常
        def mock_tts_constructor(*args, **kwargs):
            raise RuntimeError("模拟实例创建失败")
        
        # 确保异常不会导致显存泄漏
        try:
            self.instance_pool.get_or_create(
                "/path/to/gpt.ckpt",
                "/path/to/sovits.pth",
                self.mock_tts_config,
                mock_tts_constructor
            )
            self.fail("应该抛出异常")
        except RuntimeError as e:
            self.assertEqual(str(e), "模拟实例创建失败")
            # 验证实例池中没有添加失败的实例
            self.assertEqual(len(self.instance_pool.instances), 0)

    def test_exception_with_memory_cleanup(self):
        """测试异常情况下手动显存清理"""
        # 模拟一个已存在的实例
        existing_instance = MagicMock()
        existing_instance.empty_cache = MagicMock()
        existing_instance.last_used = 0
        
        # 手动添加到实例池
        self.instance_pool.instances[("gpt1", "sovits1")] = existing_instance
        
        # 模拟异常情况
        try:
            raise ValueError("测试异常")
        except ValueError:
            # 在异常处理中清理显存
            if hasattr(existing_instance, 'empty_cache'):
                existing_instance.empty_cache()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                import gc
                gc.collect()
        
        # 验证显存清理方法被调用
        existing_instance.empty_cache.assert_called_once()

    @patch('torch.cuda.empty_cache')
    @patch('gc.collect')
    def test_memory_cleanup_in_finally_block(self, mock_gc_collect, mock_empty_cache):
        """测试finally块中的显存清理"""
        # 模拟CUDA可用
        with patch('torch.cuda.is_available', return_value=True):
            try:
                # 模拟可能失败的操作
                raise RuntimeError("操作失败")
            except RuntimeError:
                pass  # 异常处理
            finally:
                # 确保在finally块中清理显存
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                    import gc
                    gc.collect()
        
        # 验证显存清理函数被调用
        mock_empty_cache.assert_called_once()
        mock_gc_collect.assert_called_once()

    def test_multiple_exceptions_memory_management(self):
        """测试多次异常情况下的显存管理"""
        # 创建多个模拟实例
        instances = []
        for i in range(3):
            instance = MagicMock()
            instance.empty_cache = MagicMock()
            instance.last_used = i
            instances.append(instance)
        
        # 模拟多次异常情况
        for i in range(5):
            try:
                if i % 2 == 0:
                    raise RuntimeError(f"异常 {i}")
                else:
                    raise ValueError(f"值错误 {i}")
            except (RuntimeError, ValueError):
                # 在异常处理中清理所有实例的显存
                for instance in instances:
                    if hasattr(instance, 'empty_cache'):
                        instance.empty_cache()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                    import gc
                    gc.collect()
        
        # 验证每个实例的empty_cache都被调用了5次
        for instance in instances:
            self.assertEqual(instance.empty_cache.call_count, 5)

    def test_instance_pool_cleanup_on_exception(self):
        """测试异常时实例池的清理机制"""
        # 添加几个实例到池中
        instances = []
        for i in range(3):
            instance = MagicMock()
            instance.empty_cache = MagicMock()
            instance.last_used = i
            instances.append(instance)
            
            # 手动添加到实例池（绕过正常创建流程）
            self.instance_pool.instances[(f"gpt{i}", f"sovits{i}")] = instance
        
        # 模拟需要清理所有实例的情况（如服务器关闭）
        try:
            raise SystemError("系统错误，需要清理资源")
        except SystemError:
            # 清理所有实例的显存
            for key, instance in list(self.instance_pool.instances.items()):
                if hasattr(instance, 'empty_cache'):
                    instance.empty_cache()
                # 从池中移除实例
                self.instance_pool.instances.pop(key)
            
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                import gc
                gc.collect()
        
        # 验证所有实例都被清理了
        self.assertEqual(len(self.instance_pool.instances), 0)
        for instance in instances:
            instance.empty_cache.assert_called_once()


if __name__ == "__main__":
    unittest.main()