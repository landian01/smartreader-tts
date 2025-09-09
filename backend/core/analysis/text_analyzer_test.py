# -*- coding: utf-8 -*-
"""
Unified Text Analyzer Tests
统一文本分析器测试
"""

import sys
import os
import time
import unittest
from typing import List

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.core.analysis.text_analyzer import (
    UnifiedTextAnalyzer, 
    TextAnalyzerConfig, 
    AnalysisPriority
)
from backend.core.analysis.models.text_segment import SegmentType, EmotionType
from backend.core.analysis.models.analysis_result import AnalysisResult
from backend.core.analysis.models.speaker import Speaker, GenderType, AgeGroup


class TestUnifiedTextAnalyzer(unittest.TestCase):
    """统一文本分析器测试类"""
    
    def setUp(self):
        """测试前设置"""
        self.config = TextAnalyzerConfig(
            include_raw_analysis=True,
            include_performance_metrics=True,
            include_speaker_profiles=True,
            enable_context_tracking=True
        )
        self.analyzer = UnifiedTextAnalyzer(self.config)
    
    def test_basic_text_analysis(self):
        """测试基本文本分析"""
        print("\n=== 测试基本文本分析 ===")
        
        test_text = """
        在一个阳光明媚的早晨，张三高兴地走在路上。
        突然，他遇到了老朋友李四。
        张三兴奋地说道："李四，好久不见！你最近怎么样？"
        李四笑着回答："我很好，谢谢！你看起来心情不错啊。"
        """
        
        result = self.analyzer.analyze_text(test_text)
        
        self.assertIsInstance(result, AnalysisResult)
        self.assertTrue(result.is_successful())
        self.assertGreater(len(result.segments), 0)
        self.assertGreater(result.average_confidence, 0.0)
        
        print(f"✓ 基本文本分析测试通过")
        print(f"  - 片段数量: {result.total_segments}")
        print(f"  - 对话片段: {result.dialogue_count}")
        print(f"  - 旁白片段: {result.narration_count}")
        print(f"  - 识别说话人: {result.speakers_detected}")
        print(f"  - 平均置信度: {result.average_confidence:.3f}")
        print(f"  - 质量分数: {result.get_quality_score():.3f}")
    
    def test_analysis_priorities(self):
        """测试不同分析优先级"""
        print("\n=== 测试分析优先级 ===")
        
        test_text = '张三说道："你好！这是一个优先级测试。"'
        
        priorities = [
            AnalysisPriority.SPEED,
            AnalysisPriority.ACCURACY,
            AnalysisPriority.BALANCED,
            AnalysisPriority.COMPREHENSIVE
        ]
        
        for priority in priorities:
            print(f"  测试优先级: {priority.value}")
            
            result = self.analyzer.analyze_text(test_text, priority=priority)
            
            self.assertIsInstance(result, AnalysisResult)
            self.assertTrue(result.is_successful())
            
            print(f"    ✓ {priority.value} - 处理时间: {result.total_processing_time:.3f}s")
            print(f"    ✓ {priority.value} - 置信度: {result.average_confidence:.3f}")
    
    def test_dialogue_analysis(self):
        """测试对话分析"""
        print("\n=== 测试对话分析 ===")
        
        dialogue_text = """
        张三问道："今天天气怎么样？"
        李四回答："天气很好，阳光明媚。"
        张三高兴地说："那我们去公园吧！"
        李四点头说："好主意！"
        """
        
        dialogue_segments = self.analyzer.analyze_dialogue(dialogue_text)
        
        self.assertIsInstance(dialogue_segments, list)
        self.assertGreater(len(dialogue_segments), 0)
        
        print(f"✓ 对话分析测试通过")
        print(f"  - 识别对话片段: {len(dialogue_segments)}")
        
        for i, segment in enumerate(dialogue_segments[:3]):  # 只显示前3个
            print(f"    {i+1}. {segment.speaker}: {segment.text[:30]}...")
    
    def test_emotion_analysis(self):
        """测试情感分析"""
        print("\n=== 测试情感分析 ===")
        
        emotion_text = """
        张三高兴地说："今天真是个好日子！"
        李四悲伤地回答："我感到很难过。"
        张三愤怒地喊道："这太不公平了！"
        """
        
        emotions = self.analyzer.analyze_emotions(emotion_text)
        
        self.assertIsInstance(emotions, dict)
        
        print(f"✓ 情感分析测试通过")
        print(f"  - 检测到的情感: {list(emotions.keys())}")
        
        for emotion, ratio in emotions.items():
            print(f"    {emotion}: {ratio:.2%}")
    
    def test_character_analysis(self):
        """测试角色分析"""
        print("\n=== 测试角色分析 ===")
        
        character_text = """
        张三是一位年轻的程序员，性格开朗。
        李四是一个成熟的设计师，性格稳重。
        张三说道："我们来讨论一下项目吧。"
        李四回答："好的，我有一些建议。"
        """
        
        characters = self.analyzer.analyze_characters(character_text)
        
        self.assertIsInstance(characters, list)
        self.assertGreater(len(characters), 0)
        
        print(f"✓ 角色分析测试通过")
        print(f"  - 识别角色数量: {len(characters)}")
        
        for character in characters:
            print(f"    - {character.name}: {character.total_segments} 个片段")
    
    def test_character_profile(self):
        """测试角色画像"""
        print("\n=== 测试角色画像 ===")
        
        profile_text = """
        张三是一个活泼的年轻人，经常充满活力。
        张三高兴地说："今天天气真好！"
        张三兴奋地喊道："我们出去玩吧！"
        张三温柔地安慰道："别担心，一切都会好起来的。"
        """
        
        profile = self.analyzer.get_character_profile("张三", profile_text)
        
        self.assertIsInstance(profile, dict)
        self.assertEqual(profile['name'], "张三")
        
        print(f"✓ 角色画像测试通过")
        print(f"  - 角色名称: {profile['name']}")
        print(f"  - 总片段数: {profile['total_segments']}")
        print(f"  - 对话片段: {profile['dialogue_count']}")
        print(f"  - 平均置信度: {profile['avg_confidence']:.3f}")
        print(f"  - 情感分布: {profile['emotions']}")
        print(f"  - 对话示例数量: {len(profile['dialogue_examples'])}")
    
    def test_narration_analysis(self):
        """测试旁白分析"""
        print("\n=== 测试旁白分析 ===")
        
        narration_text = """
        这是一个故事的开始。在一个宁静的小镇上，生活着许多快乐的居民。
        阳光洒在街道上，鸟儿在枝头歌唱。
        突然，一个陌生人来到了镇上。
        """
        
        narration_segments = self.analyzer.analyze_narration(narration_text)
        
        self.assertIsInstance(narration_segments, list)
        self.assertGreater(len(narration_segments), 0)
        
        print(f"✓ 旁白分析测试通过")
        print(f"  - 识别旁白片段: {len(narration_segments)}")
        
        for i, segment in enumerate(narration_segments[:2]):  # 只显示前2个
            print(f"    {i+1}. {segment.text[:50]}...")
    
    def test_batch_analysis(self):
        """测试批量分析"""
        print("\n=== 测试批量分析 ===")
        
        texts = [
            '张三说道："测试批量分析1。"',
            '李四回答："测试批量分析2。"',
            '王五说："测试批量分析3。"',
            '这是一个旁白片段。'
        ]
        
        results = self.analyzer.batch_analyze(texts)
        
        self.assertEqual(len(results), len(texts))
        
        successful_results = [r for r in results if r.is_successful()]
        
        print(f"✓ 批量分析测试通过")
        print(f"  - 输入文本数: {len(texts)}")
        print(f"  - 成功分析数: {len(successful_results)}")
        print(f"  - 成功率: {len(successful_results)/len(texts):.1%}")
    
    def test_analysis_summary(self):
        """测试分析摘要"""
        print("\n=== 测试分析摘要 ===")
        
        test_text = """
        张三高兴地说："今天天气真好！"
        李四回答："是啊，阳光明媚。"
        张三提议："我们去公园吧。"
        李四同意："好主意！"
        """
        
        result = self.analyzer.analyze_text(test_text)
        summary = self.analyzer.get_analysis_summary(result)
        
        self.assertIsInstance(summary, dict)
        self.assertIn('text_length', summary)
        self.assertIn('total_segments', summary)
        self.assertIn('dialogue_ratio', summary)
        self.assertIn('unique_speakers', summary)
        
        print(f"✓ 分析摘要测试通过")
        print(f"  - 文本长度: {summary['text_length']}")
        print(f"  - 总片段数: {summary['total_segments']}")
        print(f"  - 对话比例: {summary['dialogue_ratio']:.2%}")
        print(f"  - 唯一说话人: {summary['unique_speakers']}")
        print(f"  - 质量分数: {summary['quality_score']:.3f}")
        
        if 'speaker_profiles' in summary:
            print(f"  - 说话人画像: {len(summary['speaker_profiles'])} 个")
    
    def test_performance_report(self):
        """测试性能报告"""
        print("\n=== 测试性能报告 ===")
        
        # 执行一些分析操作来收集数据
        test_texts = [
            '张三说道："性能测试1。"' * 10,
            '李四回答："性能测试2。"' * 10,
            '王五说："性能测试3。"' * 10
        ]
        
        for text in test_texts:
            self.analyzer.analyze_text(text)
        
        report = self.analyzer.get_performance_report()
        
        self.assertIsInstance(report, dict)
        self.assertIn('analyzer_stats', report)
        self.assertIn('performance_metrics', report)
        
        print(f"✓ 性能报告测试通过")
        
        analyzer_stats = report['analyzer_stats']
        print(f"  - 总分析文本数: {analyzer_stats['total_texts_analyzed']}")
        print(f"  - 总处理字符数: {analyzer_stats['total_characters_processed']}")
        print(f"  - 成功率: {analyzer_stats['success_rate']:.2%}")
        print(f"  - 平均处理时间: {analyzer_stats['average_analysis_time']:.3f}s")
        
        metrics = report['performance_metrics']
        print(f"  - 效率分数: {metrics['efficiency_score']:.3f}")
        print(f"  - 可靠性分数: {metrics['reliability_score']:.3f}")
        print(f"  - 吞吐量: {metrics['throughput']:.1f} 字符/秒")
    
    def test_use_case_optimization(self):
        """测试使用场景优化"""
        print("\n=== 测试使用场景优化 ===")
        
        use_cases = ['real_time', 'batch_processing', 'high_accuracy', 'conversational']
        
        for use_case in use_cases:
            print(f"  测试场景优化: {use_case}")
            
            # 获取优化前的配置
            original_priority = self.analyzer.config.default_priority
            
            # 优化配置
            self.analyzer.optimize_for_use_case(use_case)
            
            # 验证配置变化
            optimized_priority = self.analyzer.config.default_priority
            print(f"    ✓ 优先级从 {original_priority.value} 变为 {optimized_priority.value}")
            
            # 测试优化后的分析
            test_text = '张三说道："场景优化测试。"'
            result = self.analyzer.analyze_text(test_text)
            self.assertTrue(result.is_successful())
            print(f"    ✓ 优化后分析成功，耗时: {result.total_processing_time:.3f}s")
    
    def test_error_handling(self):
        """测试错误处理"""
        print("\n=== 测试错误处理 ===")
        
        # 测试空文本
        empty_result = self.analyzer.analyze_text("")
        self.assertIsInstance(empty_result, AnalysisResult)
        self.assertFalse(empty_result.is_successful())
        
        # 测试超长文本
        long_text = "测试文本" * 10000  # 超过默认限制
        long_result = self.analyzer.analyze_text(long_text)
        self.assertIsInstance(long_result, AnalysisResult)
        self.assertTrue(long_result.is_successful())
        self.assertLessEqual(len(long_result.original_text), self.analyzer.config.max_text_length)
        
        print(f"✓ 错误处理测试通过")
        print(f"  - 空文本处理: {'成功' if not empty_result.is_successful() else '失败'}")
        print(f"  - 长文本截断: {len(long_result.original_text)} 字符")
    
    def test_statistics_management(self):
        """测试统计信息管理"""
        print("\n=== 测试统计信息管理 ===")
        
        # 执行一些分析操作
        test_text = '张三说道："统计管理测试。"'
        self.analyzer.analyze_text(test_text)
        
        # 验证统计信息
        stats_before = self.analyzer.analysis_stats
        self.assertGreater(stats_before['total_texts_analyzed'], 0)
        
        # 重置统计信息
        self.analyzer.reset_statistics()
        
        # 验证重置
        stats_after = self.analyzer.analysis_stats
        self.assertEqual(stats_after['total_texts_analyzed'], 0)
        self.assertEqual(stats_after['total_characters_processed'], 0)
        self.assertEqual(stats_after['average_analysis_time'], 0.0)
        
        print(f"✓ 统计信息管理测试通过")
        print(f"  - 重置前分析数: {stats_before['total_texts_analyzed']}")
        print(f"  - 重置后分析数: {stats_after['total_texts_analyzed']}")


class TestUnifiedTextAnalyzerPerformance(unittest.TestCase):
    """统一文本分析器性能测试"""
    
    def setUp(self):
        """测试前设置"""
        self.analyzer = UnifiedTextAnalyzer()
    
    def test_large_text_performance(self):
        """测试大文本性能"""
        print("\n=== 测试大文本性能 ===")
        
        # 创建大文本
        large_text = """
        在一个遥远的世界里，生活着各种各样的生物。这里有高耸入云的山脉，
        有广阔无垠的海洋，有茂密的森林，还有繁华的城市。人们在这里生活、
        工作、相爱、争吵，演绎着属于自己的故事。
        
        张三是一位年轻的冒险者，他有着一头乌黑的长发和明亮的眼睛。
        他总是充满好奇心，渴望探索未知的世界。有一天，他决定踏上一段
        新的旅程，去寻找传说中的宝藏。
        
        "我要去看看外面的世界，"张三对他的朋友李四说道，"这个世界太大了，
        我想亲眼看看它的每一个角落。"
        
        李四是一个稳重的人，他总是担心张三的冒险精神会带来危险。
        "你真的要离开吗？"李四关切地问道，"外面的世界很危险，你一个人去我不放心。"
        
        "不用担心，"张三自信地回答，"我已经做好了充分的准备。而且，
        正是因为有危险，才更值得去探索啊！"
        
        李四看着张三坚定的眼神，知道无法改变他的决定。"好吧，"李四叹了口气说，
        "既然你已经决定了，我就支持你。但是一定要小心，遇到危险要及时回来。"
        
        "谢谢你的理解，"张三感激地说，"我会小心的，等我回来给你讲冒险的故事。"
        
        就这样，张三踏上了他的冒险之旅。他背着行囊，手持长剑，向着远方的
        山脉前进。阳光洒在他的身上，微风轻抚着他的脸颊，他的心中充满了
        对未来的期待。
        """ * 10  # 重复10次创建大文本
        
        start_time = time.time()
        result = self.analyzer.analyze_text(large_text)
        processing_time = time.time() - start_time
        
        print(f"  - 文本长度: {len(large_text)} 字符")
        print(f"  - 处理时间: {processing_time:.3f}s")
        print(f"  - 生成片段: {len(result.segments)} 个")
        print(f"  - 平均置信度: {result.average_confidence:.3f}")
        print(f"  - 处理速度: {len(large_text)/processing_time:.1f} 字符/秒")
        
        # 性能要求
        self.assertLess(processing_time, 15.0, "大文本处理时间过长")
        self.assertGreater(len(result.segments), 0, "应该生成分析片段")
    
    def test_batch_processing_performance(self):
        """测试批量处理性能"""
        print("\n=== 测试批量处理性能 ===")
        
        # 创建测试文本列表
        batch_texts = []
        for i in range(20):
            text = f"""
            说话人{i}说道："这是批量处理测试文本{i}。"
            这是一个旁白片段，用于测试批量处理的性能。
            说话人{i}继续说道："测试包含对话和旁白的混合文本。"
            """
            batch_texts.append(text)
        
        start_time = time.time()
        results = self.analyzer.batch_analyze(batch_texts)
        total_time = time.time() - start_time
        
        successful_results = [r for r in results if r.is_successful()]
        
        print(f"  - 批量大小: {len(batch_texts)}")
        print(f"  - 总处理时间: {total_time:.3f}s")
        print(f"  - 成功率: {len(successful_results)}/{len(batch_texts)} ({len(successful_results)/len(batch_texts):.1%})")
        print(f"  - 平均每个文本: {total_time/len(batch_texts):.3f}s")
        print(f"  - 吞吐量: {sum(len(text) for text in batch_texts)/total_time:.1f} 字符/秒")
        
        # 验证批量处理效果
        self.assertEqual(len(successful_results), len(batch_texts))
        self.assertLess(total_time, 30.0, "批量处理时间过长")


if __name__ == '__main__':
    # 运行测试
    print("🚀 开始统一文本分析器测试")
    print("=" * 60)
    
    # 创建测试套件
    test_suite = unittest.TestSuite()
    
    # 添加基本功能测试
    test_suite.addTest(TestUnifiedTextAnalyzer('test_basic_text_analysis'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_analysis_priorities'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_dialogue_analysis'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_emotion_analysis'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_character_analysis'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_character_profile'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_narration_analysis'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_batch_analysis'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_analysis_summary'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_performance_report'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_use_case_optimization'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_error_handling'))
    test_suite.addTest(TestUnifiedTextAnalyzer('test_statistics_management'))
    
    # 添加性能测试
    test_suite.addTest(TestUnifiedTextAnalyzerPerformance('test_large_text_performance'))
    test_suite.addTest(TestUnifiedTextAnalyzerPerformance('test_batch_processing_performance'))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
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
        print("\n🎉 所有测试通过！统一文本分析器实现成功！")
        print("\n✨ 主要功能:")
        print("  ✓ 智能文本分析（对话、情感、角色识别）")
        print("  ✓ 多种分析策略和优先级")
        print("  ✓ 批量和流式处理")
        print("  ✓ 上下文感知分析")
        print("  ✓ 性能优化和监控")
        print("  ✓ 完整的错误处理")
        print("  ✓ 灵活的配置选项")
    else:
        print("\n⚠️  部分测试失败，需要进一步调试")