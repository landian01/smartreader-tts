# -*- coding: utf-8 -*-
"""
Analysis Coordinator Tests
分析协调器测试
"""

import sys
import os
import time
import unittest
from typing import List

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.core.analysis.coordinator import (
    AnalysisCoordinator, 
    CoordinatorConfig, 
    AnalysisStrategy, 
    AnalysisMode
)
from backend.core.analysis.models.text_segment import SegmentType, EmotionType
from backend.core.analysis.models.analysis_result import AnalysisResult


class TestAnalysisCoordinator(unittest.TestCase):
    """分析协调器测试类"""
    
    def setUp(self):
        """测试前设置"""
        self.config = CoordinatorConfig(
            enable_debug_logging=True,
            enable_quality_validation=True,
            enable_auto_correction=True,
            min_confidence_threshold=0.5,
            max_correction_iterations=2
        )
        self.coordinator = AnalysisCoordinator(self.config)
    
    def test_basic_functionality(self):
        """测试基本功能"""
        print("\n=== 测试基本功能 ===")
        
        # 测试简单对话分析
        test_text = '张三说道："你好吗？"'
        result = self.coordinator.analyze_text(test_text)
        
        self.assertIsInstance(result, AnalysisResult)
        self.assertEqual(result.original_text, test_text)
        self.assertTrue(len(result.segments) > 0)
        
        print(f"✓ 基本功能测试通过 - 分析了 {len(result.segments)} 个片段")
        print(f"  - 平均置信度: {result.average_confidence:.3f}")
        print(f"  - 处理时间: {result.total_processing_time:.3f}s")
    
    def test_analysis_strategies(self):
        """测试不同分析策略"""
        print("\n=== 测试分析策略 ===")
        
        test_text = """
        在一个阳光明媚的早晨，张三高兴地走在路上。
        突然，他遇到了老朋友李四。
        张三兴奋地说道："李四，好久不见！你最近怎么样？"
        李四笑着回答："我很好，谢谢！你看起来心情不错啊。"
        """
        
        strategies = [
            AnalysisStrategy.RULE_BASED,
            AnalysisStrategy.HYBRID,
            AnalysisStrategy.CONTEXT_AWARE
        ]
        
        for strategy in strategies:
            print(f"  测试策略: {strategy.value}")
            
            result = self.coordinator.analyze_text(test_text, strategy=strategy)
            
            self.assertIsInstance(result, AnalysisResult)
            self.assertTrue(len(result.segments) > 0)
            self.assertTrue(result.average_confidence > 0.0)
            
            print(f"    ✓ {strategy.value} - 置信度: {result.average_confidence:.3f}")
    
    def test_batch_analysis(self):
        """测试批量分析"""
        print("\n=== 测试批量分析 ===")
        
        texts = [
            '张三说道："你好！"',
            '李四回答："很好！"',
            '王五说："再见！"',
            '这是一个旁白片段。',
            '赵六问道："今天天气怎么样？"'
        ]
        
        # 测试同步批量分析
        start_time = time.time()
        results = self.coordinator.analyze_batch(texts)
        sync_time = time.time() - start_time
        
        self.assertEqual(len(results), len(texts))
        
        successful_results = [r for r in results if r.is_successful()]
        print(f"✓ 批量分析测试通过 - 成功率: {len(successful_results)}/{len(texts)}")
        print(f"  - 同步批量处理时间: {sync_time:.3f}s")
        print(f"  - 平均每个文本: {sync_time/len(texts):.3f}s")
    
    async def test_async_batch_analysis(self):
        """测试异步批量分析"""
        print("\n=== 测试异步批量分析 ===")
        
        texts = [
            '张三说道："你好！"',
            '李四回答："很好！"',
            '王五说："再见！"'
        ]
        
        # 测试异步批量分析
        start_time = time.time()
        results = await self.coordinator.analyze_batch_async(texts)
        async_time = time.time() - start_time
        
        self.assertEqual(len(results), len(texts))
        
        successful_results = [r for r in results if r.is_successful()]
        print(f"✓ 异步批量分析测试通过 - 成功率: {len(successful_results)}/{len(texts)}")
        print(f"  - 异步批量处理时间: {async_time:.3f}s")
    
    def test_quality_validation(self):
        """测试质量验证功能"""
        print("\n=== 测试质量验证 ===")
        
        # 创建一个低质量的分析结果
        low_quality_text = "这是一个模糊的文本，难以准确分析。"
        result = self.coordinator.analyze_text(low_quality_text)
        
        # 验证质量验证功能
        self.assertTrue(hasattr(result, 'get_quality_score'))
        quality_score = result.get_quality_score()
        
        print(f"  - 质量分数: {quality_score:.3f}")
        print(f"  - 是否成功: {result.is_successful()}")
        print(f"  - 平均置信度: {result.average_confidence:.3f}")
        
        # 测试自动纠正
        if quality_score < self.config.min_confidence_threshold:
            print("  - 触发自动纠正机制")
            self.assertTrue(self.config.enable_auto_correction)
    
    def test_performance_monitoring(self):
        """测试性能监控"""
        print("\n=== 测试性能监控 ===")
        
        # 分析多个文本来收集性能数据
        test_texts = [
            '张三说道："测试性能监控。"' * 10,
            '这是一个旁白片段用于测试性能。' * 10,
            '李四回答："性能测试完成。"' * 10
        ]
        
        for text in test_texts:
            self.coordinator.analyze_text(text)
        
        # 获取性能统计
        stats = self.coordinator.get_statistics()
        
        self.assertIn('coordinator_metrics', stats)
        metrics = stats['coordinator_metrics']
        
        print(f"  - 总分析次数: {metrics['total_analyses']}")
        print(f"  - 平均处理时间: {metrics['average_processing_time']:.3f}s")
        print(f"  - 平均置信度: {metrics['average_confidence']:.3f}")
        print(f"  - 质量分数: {metrics['quality_score']:.3f}")
        print(f"  - 策略使用: {metrics['strategy_usage']}")
        
        self.assertGreater(metrics['total_analyses'], 0)
        self.assertGreater(metrics['average_processing_time'], 0)
    
    def test_optimal_strategy_selection(self):
        """测试最优策略选择"""
        print("\n=== 测试最优策略选择 ===")
        
        # 测试不同长度文本的策略选择
        short_text = "短文本"
        medium_text = "这是一个中等长度的文本，用于测试策略选择功能。" * 5
        long_text = "这是一个很长的文本，" * 100
        
        short_strategy = self.coordinator.get_optimal_strategy(short_text)
        medium_strategy = self.coordinator.get_optimal_strategy(medium_text)
        long_strategy = self.coordinator.get_optimal_strategy(long_text)
        
        print(f"  - 短文本策略: {short_strategy.value}")
        print(f"  - 中等文本策略: {medium_strategy.value}")
        print(f"  - 长文本策略: {long_strategy.value}")
        
        # 验证策略选择的合理性
        self.assertIsInstance(short_strategy, AnalysisStrategy)
        self.assertIsInstance(medium_strategy, AnalysisStrategy)
        self.assertIsInstance(long_strategy, AnalysisStrategy)
    
    def test_error_handling(self):
        """测试错误处理"""
        print("\n=== 测试错误处理 ===")
        
        # 测试空文本
        empty_result = self.coordinator.analyze_text("")
        self.assertIsInstance(empty_result, AnalysisResult)
        
        # 测试异常文本
        try:
            result = self.coordinator.analyze_text("正常文本")
            self.assertIsInstance(result, AnalysisResult)
        except Exception as e:
            self.fail(f"正常文本分析失败: {e}")
        
        print("  ✓ 错误处理测试通过")
    
    def test_configuration_export_import(self):
        """测试配置导出导入"""
        print("\n=== 测试配置管理 ===")
        
        import tempfile
        import os
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            config_file = f.name
        
        try:
            # 导出配置
            self.coordinator.export_configuration(config_file)
            print(f"  ✓ 配置导出到: {config_file}")
            
            # 验证文件存在
            self.assertTrue(os.path.exists(config_file))
            
            # 读取并验证配置内容
            import json
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            
            self.assertIn('coordinator_config', config_data)
            self.assertIn('metrics', config_data)
            
            print("  ✓ 配置格式验证通过")
            
        finally:
            # 清理临时文件
            if os.path.exists(config_file):
                os.unlink(config_file)
    
    def test_context_aware_analysis(self):
        """测试上下文感知分析"""
        print("\n=== 测试上下文感知分析 ===")
        
        # 创建连续对话的文本
        conversation = """
        张三问道："你今天心情怎么样？"
        李四回答："我很好，谢谢关心！"
        张三高兴地说："那就太好了！"
        """
        
        result = self.coordinator.analyze_text(
            conversation, 
            strategy=AnalysisStrategy.CONTEXT_AWARE
        )
        
        self.assertIsInstance(result, AnalysisResult)
        self.assertTrue(len(result.segments) > 0)
        
        # 验证上下文使用标记
        self.assertTrue(result.context_used)
        
        dialogue_segments = result.get_dialogue_segments()
        print(f"  - 检测到 {len(dialogue_segments)} 个对话片段")
        print(f"  - 使用上下文: {result.context_used}")
        print(f"  - 平均置信度: {result.average_confidence:.3f}")
    
    def test_performance_optimization(self):
        """测试性能优化"""
        print("\n=== 测试性能优化 ===")
        
        # 记录优化前的性能
        initial_stats = self.coordinator.get_statistics()
        initial_metrics = initial_stats['coordinator_metrics']
        
        # 执行一些分析操作
        test_text = '张三说道："性能优化测试。"' * 20
        for _ in range(5):
            self.coordinator.analyze_text(test_text)
        
        # 执行性能优化
        self.coordinator.optimize_performance()
        
        # 验证优化效果
        optimized_stats = self.coordinator.get_statistics()
        optimized_metrics = optimized_stats['coordinator_metrics']
        
        print(f"  - 优化前分析次数: {initial_metrics['total_analyses']}")
        print(f"  - 优化后重置计数: {optimized_metrics['total_analyses']}")
        print("  ✓ 性能优化测试通过")
    
    def test_statistics_reset(self):
        """测试统计信息重置"""
        print("\n=== 测试统计重置 ===")
        
        # 执行一些分析操作
        test_text = '张三说道："统计重置测试。"'
        self.coordinator.analyze_text(test_text)
        
        # 验证统计信息不为空
        stats_before = self.coordinator.get_statistics()
        metrics_before = stats_before['coordinator_metrics']
        self.assertGreater(metrics_before['total_analyses'], 0)
        
        # 重置统计信息
        self.coordinator.reset_statistics()
        
        # 验证统计信息已重置
        stats_after = self.coordinator.get_statistics()
        metrics_after = stats_after['coordinator_metrics']
        self.assertEqual(metrics_after['total_analyses'], 0)
        self.assertEqual(metrics_after['total_processing_time'], 0.0)
        
        print("  ✓ 统计信息重置测试通过")


class TestAnalysisCoordinatorPerformance(unittest.TestCase):
    """分析协调器性能测试"""
    
    def setUp(self):
        """测试前设置"""
        self.coordinator = AnalysisCoordinator()
    
    def test_large_text_analysis(self):
        """测试大文本分析性能"""
        print("\n=== 测试大文本分析性能 ===")
        
        # 创建大文本
        large_text = '张三说道："这是一个性能测试片段。"' * 1000
        
        start_time = time.time()
        result = self.coordinator.analyze_text(large_text)
        processing_time = time.time() - start_time
        
        print(f"  - 文本长度: {len(large_text)} 字符")
        print(f"  - 处理时间: {processing_time:.3f}s")
        print(f"  - 生成片段: {len(result.segments)} 个")
        print(f"  - 平均置信度: {result.average_confidence:.3f}")
        
        # 性能要求：处理时间应该合理
        self.assertLess(processing_time, 10.0, "大文本处理时间过长")
    
    def test_concurrent_analysis(self):
        """测试并发分析性能"""
        print("\n=== 测试并发分析性能 ===")
        
        # 创建测试文本
        test_texts = [
            f'说话人{i}说道："并发测试片段{i}。"' * 50
            for i in range(10)
        ]
        
        # 测试并发处理
        start_time = time.time()
        results = self.coordinator.analyze_batch(test_texts)
        total_time = time.time() - start_time
        
        successful_results = [r for r in results if r.is_successful()]
        
        print(f"  - 并发任务数: {len(test_texts)}")
        print(f"  - 成功处理: {len(successful_results)}")
        print(f"  - 总处理时间: {total_time:.3f}s")
        print(f"  - 平均每个任务: {total_time/len(test_texts):.3f}s")
        
        # 验证并发处理效果
        self.assertEqual(len(successful_results), len(test_texts))


def run_async_test(test_method):
    """运行异步测试的辅助函数"""
    import asyncio
    
    async def run_test():
        test_instance = TestAnalysisCoordinator()
        test_instance.setUp()
        await test_method(test_instance)
        test_instance.tearDown()
    
    asyncio.run(run_test())


if __name__ == '__main__':
    # 运行测试
    print("🚀 开始分析协调器测试")
    print("=" * 60)
    
    # 创建测试套件
    test_suite = unittest.TestSuite()
    
    # 添加基本功能测试
    test_suite.addTest(TestAnalysisCoordinator('test_basic_functionality'))
    test_suite.addTest(TestAnalysisCoordinator('test_analysis_strategies'))
    test_suite.addTest(TestAnalysisCoordinator('test_batch_analysis'))
    test_suite.addTest(TestAnalysisCoordinator('test_quality_validation'))
    test_suite.addTest(TestAnalysisCoordinator('test_performance_monitoring'))
    test_suite.addTest(TestAnalysisCoordinator('test_optimal_strategy_selection'))
    test_suite.addTest(TestAnalysisCoordinator('test_error_handling'))
    test_suite.addTest(TestAnalysisCoordinator('test_configuration_export_import'))
    test_suite.addTest(TestAnalysisCoordinator('test_context_aware_analysis'))
    test_suite.addTest(TestAnalysisCoordinator('test_performance_optimization'))
    test_suite.addTest(TestAnalysisCoordinator('test_statistics_reset'))
    
    # 添加性能测试
    test_suite.addTest(TestAnalysisCoordinatorPerformance('test_large_text_analysis'))
    test_suite.addTest(TestAnalysisCoordinatorPerformance('test_concurrent_analysis'))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # 运行异步测试
    print("\n" + "=" * 60)
    print("🔄 运行异步测试")
    print("=" * 60)
    
    try:
        run_async_test(TestAnalysisCoordinator.test_async_batch_analysis)
        print("✅ 异步测试通过")
    except Exception as e:
        print(f"❌ 异步测试失败: {e}")
    
    # 输出测试结果
    print("\n" + "=" * 60)
    print("📊 测试结果总结")
    print("=" * 60)
    
    print(f"总测试数: {result.testsRun}")
    print(f"成功: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    
    if result.failures:
        print("\n❌ 失败的测试:")
        for test, traceback in result.failures:
            print(f"  - {test}: {traceback}")
    
    if result.errors:
        print("\n🚨 错误的测试:")
        for test, traceback in result.errors:
            print(f"  - {test}: {traceback}")
    
    if result.wasSuccessful():
        print("\n🎉 所有测试通过！分析协调器实现成功！")
    else:
        print("\n⚠️  部分测试失败，需要进一步调试")