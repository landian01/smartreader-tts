# -*- coding: utf-8 -*-
"""
Rule Analyzer Tests
规则分析器测试
"""

import unittest
import time
from typing import List, Dict, Any

from .rule_analyzer import RuleAnalyzer, RuleAnalyzerConfig
from .models.text_segment import TextSegment, SegmentType, EmotionType
from .models.speaker import Speaker, GenderType, AgeGroup
from .models.analysis_result import AnalysisResult


class TestRuleAnalyzer(unittest.TestCase):
    """规则分析器测试类"""
    
    def setUp(self):
        """测试前设置"""
        self.config = RuleAnalyzerConfig(
            enable_debug_logging=True,
            dialogue_confidence_threshold=0.6,
            emotion_confidence_threshold=0.4,
            character_confidence_threshold=0.5
        )
        self.analyzer = RuleAnalyzer(self.config)
    
    def test_initialization(self):
        """测试初始化"""
        print("\n=== 测试初始化 ===")
        
        # 检查分析器是否正确初始化
        self.assertIsNotNone(self.analyzer)
        self.assertIsNotNone(self.analyzer.rule_engine)
        self.assertIsNotNone(self.analyzer.preprocessor)
        self.assertIsNotNone(self.analyzer.dialogue_rules)
        self.assertIsNotNone(self.analyzer.emotion_rules)
        self.assertIsNotNone(self.analyzer.character_rules)
        
        print("✓ 规则分析器初始化成功")
    
    def test_dialogue_detection(self):
        """测试对话检测"""
        print("\n=== 测试对话检测 ===")
        
        # 测试简单对话
        test_cases = [
            {
                'text': '张三说道："你好吗？"',
                'expected_speaker': '张三',
                'expected_type': SegmentType.DIALOGUE,
                'description': '简单对话测试'
            },
            {
                'text': '李四笑着问道："今天天气怎么样？"',
                'expected_speaker': '李四',
                'expected_type': SegmentType.DIALOGUE,
                'description': '带动作词的对话测试'
            },
            {
                'text': '"我很高兴见到你"王五说道。',
                'expected_speaker': '王五',
                'expected_type': SegmentType.DIALOGUE,
                'description': '后置说话人测试'
            },
            {
                'text': '这是一个普通的故事叙述。',
                'expected_speaker': None,
                'expected_type': SegmentType.NARRATION,
                'description': '旁白测试'
            }
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n测试用例 {i}: {test_case['description']}")
            print(f"输入文本: {test_case['text']}")
            
            result = self.analyzer.analyze_text(test_case['text'])
            
            self.assertIsInstance(result, AnalysisResult)
            self.assertGreater(len(result.segments), 0)
            
            segment = result.segments[0]
            print(f"检测结果: 类型={segment.type.value}, 说话人={segment.speaker}, 置信度={segment.confidence:.3f}")
            
            # 验证结果
            self.assertEqual(segment.type, test_case['expected_type'])
            
            if test_case['expected_speaker']:
                self.assertEqual(segment.speaker, test_case['expected_speaker'])
            else:
                # 对于旁白，说话人应该为None或默认值
                self.assertTrue(segment.speaker is None or segment.speaker == '未知说话人')
            
            print(f"✓ {test_case['description']} 通过")
    
    def test_emotion_detection(self):
        """测试情感检测"""
        print("\n=== 测试情感检测 ===")
        
        test_cases = [
            {
                'text': '今天真高兴！',
                'expected_emotion': EmotionType.HAPPY,
                'description': '高兴情感测试'
            },
            {
                'text': '他感到很悲伤。',
                'expected_emotion': EmotionType.SAD,
                'description': '悲伤情感测试'
            },
            {
                'text': '他非常愤怒！',
                'expected_emotion': EmotionType.ANGRY,
                'description': '愤怒情感测试'
            },
            {
                'text': '这太令人惊讶了！',
                'expected_emotion': EmotionType.SURPRISED,
                'description': '惊讶情感测试'
            },
            {
                'text': '他很平静地听着。',
                'expected_emotion': EmotionType.CALM,
                'description': '平静情感测试'
            }
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n测试用例 {i}: {test_case['description']}")
            print(f"输入文本: {test_case['text']}")
            
            result = self.analyzer.analyze_text(test_case['text'])
            
            self.assertIsInstance(result, AnalysisResult)
            self.assertGreater(len(result.segments), 0)
            
            segment = result.segments[0]
            print(f"检测结果: 情感={segment.emotion.value if segment.emotion else 'None'}, 置信度={segment.confidence:.3f}")
            
            # 验证结果
            if test_case['expected_emotion']:
                self.assertEqual(segment.emotion, test_case['expected_emotion'])
            
            print(f"✓ {test_case['description']} 通过")
    
    def test_character_detection(self):
        """测试角色检测"""
        print("\n=== 测试角色检测 ===")
        
        test_text = """
        张三是一位年轻的男性，性格活泼开朗。
        李四是一个成熟稳重的中年人。
        王五是个温柔的女孩。
        """
        
        print(f"输入文本: {test_text}")
        
        result = self.analyzer.analyze_text(test_text)
        
        self.assertIsInstance(result, AnalysisResult)
        
        # 查找角色信息
        characters = self.analyzer.analyze_characters_only(test_text)
        
        print(f"检测到 {len(characters)} 个角色:")
        for character in characters:
            print(f"  - {character.name}: 性别={character.gender.value if character.gender else 'None'}, "
                  f"年龄={character.age_group.value if character.age_group else 'None'}, "
                  f"音色={character.voice_characteristic.value if character.voice_characteristic else 'None'}")
        
        # 验证角色检测
        self.assertGreaterEqual(len(characters), 2)  # 至少检测到2个角色
        
        # 验证特定角色
        character_names = [char.name for char in characters]
        self.assertIn('张三', character_names)
        self.assertIn('李四', character_names)
        
        print("✓ 角色检测测试通过")
    
    def test_mixed_content_analysis(self):
        """测试混合内容分析"""
        print("\n=== 测试混合内容分析 ===")
        
        test_text = """
        张三高兴地说道："今天天气真好！"
        李四笑着回答："是啊，我们去公园吧。"
        他们一起走在路上，心情都很愉快。
        """
        
        print(f"输入文本: {test_text}")
        
        result = self.analyzer.analyze_text(test_text)
        
        self.assertIsInstance(result, AnalysisResult)
        self.assertGreater(len(result.segments), 0)
        
        print(f"分析结果: 共 {len(result.segments)} 个片段")
        print(f"整体置信度: {result.confidence:.3f}")
        print(f"处理时间: {result.processing_time:.3f}秒")
        
        # 分析每个片段
        dialogue_count = 0
        narration_count = 0
        
        for i, segment in enumerate(result.segments, 1):
            print(f"\n片段 {i}:")
            print(f"  文本: {segment.text}")
            print(f"  类型: {segment.type.value}")
            print(f"  说话人: {segment.speaker}")
            print(f"  情感: {segment.emotion.value if segment.emotion else 'None'}")
            print(f"  置信度: {segment.confidence:.3f}")
            
            if segment.type == SegmentType.DIALOGUE:
                dialogue_count += 1
            elif segment.type == SegmentType.NARRATION:
                narration_count += 1
        
        # 验证结果
        self.assertGreaterEqual(dialogue_count, 2)  # 至少2个对话片段
        self.assertGreaterEqual(narration_count, 1)  # 至少1个旁白片段
        
        print("✓ 混合内容分析测试通过")
    
    def test_performance(self):
        """测试性能"""
        print("\n=== 测试性能 ===")
        
        # 创建较长的测试文本
        test_text = """
        张三说道："你好，最近怎么样？"
        李四回答："挺好的，谢谢关心。你呢？"
        张三笑着说："我也不错，今天天气真好。"
        李四点头道："是啊，我们去公园走走吧。"
        张三高兴地说："好主意！"
        """ * 10  # 重复10次
        
        print(f"测试文本长度: {len(test_text)} 字符")
        
        # 测试分析时间
        start_time = time.time()
        result = self.analyzer.analyze_text(test_text)
        end_time = time.time()
        
        analysis_time = end_time - start_time
        print(f"分析时间: {analysis_time:.3f}秒")
        print(f"片段数量: {len(result.segments)}")
        print(f"平均每个片段时间: {analysis_time/len(result.segments):.4f}秒")
        
        # 验证性能要求
        self.assertLess(analysis_time, 5.0, "分析时间应小于5秒")
        self.assertLess(analysis_time/len(result.segments), 0.1, "每个片段分析时间应小于0.1秒")
        
        print("✓ 性能测试通过")
    
    def test_speaker_info_extraction(self):
        """测试说话人信息提取"""
        print("\n=== 测试说话人信息提取 ===")
        
        test_text = """
        王五是一个温柔的女孩，她性格内向。
        王五轻声说道："我喜欢安静的环境。"
        """
        
        print(f"输入文本: {test_text}")
        
        # 获取说话人信息
        speaker_info = self.analyzer.get_speaker_info("王五", test_text)
        
        self.assertIsInstance(speaker_info, Speaker)
        self.assertEqual(speaker_info.name, "王五")
        
        print(f"说话人信息: {speaker_info}")
        print(f"性别: {speaker_info.gender.value if speaker_info.gender else 'None'}")
        print(f"年龄: {speaker_info.age_group.value if speaker_info.age_group else 'None'}")
        print(f"音色: {speaker_info.voice_characteristic.value if speaker_info.voice_characteristic else 'None'}")
        print(f"性格: {speaker_info.personality}")
        
        print("✓ 说话人信息提取测试通过")
    
    def test_statistics(self):
        """测试统计信息"""
        print("\n=== 测试统计信息 ===")
        
        # 执行几次分析
        test_texts = [
            '张三说："你好！"',
            '李四回答："很好，谢谢！"',
            '这是一个故事。',
            '王五高兴地说："太棒了！"'
        ]
        
        for text in test_texts:
            self.analyzer.analyze_text(text)
        
        # 获取统计信息
        stats = self.analyzer.get_statistics()
        
        print(f"分析器统计信息:")
        print(f"  总分析次数: {stats['analyzer_stats']['total_analyses']}")
        print(f"  平均处理时间: {stats['analyzer_stats']['average_processing_time']:.3f}秒")
        print(f"  规则引擎统计: {stats['rule_engine_stats']['rule_engine']['total_matches']} 次匹配")
        
        # 验证统计信息
        self.assertGreater(stats['analyzer_stats']['total_analyses'], 0)
        self.assertGreater(stats['analyzer_stats']['average_processing_time'], 0)
        
        print("✓ 统计信息测试通过")
    
    def test_error_handling(self):
        """测试错误处理"""
        print("\n=== 测试错误处理 ===")
        
        # 测试空文本
        result = self.analyzer.analyze_text("")
        self.assertIsInstance(result, AnalysisResult)
        self.assertEqual(len(result.segments), 0)
        
        # 测试只有标点符号的文本
        result = self.analyzer.analyze_text("，。！？")
        self.assertIsInstance(result, AnalysisResult)
        
        # 测试超长文本（性能测试）
        long_text = "这是一个测试。" * 1000
        result = self.analyzer.analyze_text(long_text)
        self.assertIsInstance(result, AnalysisResult)
        
        print("✓ 错误处理测试通过")
    
    def test_configuration_export_import(self):
        """测试配置导出导入"""
        print("\n=== 测试配置导出导入 ===")
        
        import tempfile
        import os
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            config_file = f.name
        
        try:
            # 导出配置
            self.analyzer.export_configuration(config_file)
            print(f"配置已导出到: {config_file}")
            
            # 创建新的分析器
            new_analyzer = RuleAnalyzer()
            
            # 导入配置
            new_analyzer.import_configuration(config_file)
            print("配置已导入")
            
            # 验证配置是否正确导入
            original_stats = self.analyzer.get_statistics()
            new_stats = new_analyzer.get_statistics()
            
            # 验证规则数量
            self.assertEqual(
                len(self.analyzer.dialogue_rules.rules),
                len(new_analyzer.dialogue_rules.rules)
            )
            
            print("✓ 配置导出导入测试通过")
            
        finally:
            # 清理临时文件
            if os.path.exists(config_file):
                os.unlink(config_file)
    
    def tearDown(self):
        """测试后清理"""
        print("\n=== 测试完成 ===")


class TestRuleAnalyzerIntegration(unittest.TestCase):
    """规则分析器集成测试"""
    
    def setUp(self):
        """测试前设置"""
        self.analyzer = RuleAnalyzer()
    
    def test_end_to_end_analysis(self):
        """测试端到端分析"""
        print("\n=== 测试端到端分析 ===")
        
        # 复杂的测试文本
        test_text = """
        在一个阳光明媚的早晨，张三高兴地走在路上。
        突然，他遇到了老朋友李四。
        
        张三兴奋地说道："李四，好久不见！你最近怎么样？"
        李四笑着回答："我很好，谢谢！你看起来心情不错啊。"
        张三点头说："是啊，今天天气真好，而且我有个好消息要告诉你。"
        李四好奇地问："什么好消息啊？"
        
        张三神秘地笑了笑："我升职了！"
        李四惊喜地说："太棒了！恭喜你！"
        张三谦虚地说："谢谢，这都是运气好。"
        
        两人一起向公司走去，聊得很开心。
        """
        
        print(f"输入文本长度: {len(test_text)} 字符")
        
        # 执行分析
        result = self.analyzer.analyze_text(test_text)
        
        # 验证结果
        self.assertIsInstance(result, AnalysisResult)
        self.assertGreater(len(result.segments), 0)
        self.assertGreater(result.confidence, 0.5)
        
        # 分析结果统计
        dialogue_segments = [s for s in result.segments if s.type == SegmentType.DIALOGUE]
        narration_segments = [s for s in result.segments if s.type == SegmentType.NARRATION]
        
        print(f"分析结果:")
        print(f"  总片段数: {len(result.segments)}")
        print(f"  对话片段: {len(dialogue_segments)}")
        print(f"  旁白片段: {len(narration_segments)}")
        print(f"  整体置信度: {result.confidence:.3f}")
        print(f"  处理时间: {result.processing_time:.3f}秒")
        
        # 验证对话片段
        self.assertGreaterEqual(len(dialogue_segments), 6)  # 至少6个对话片段
        
        # 验证说话人识别
        speakers = set()
        for segment in dialogue_segments:
            if segment.speaker:
                speakers.add(segment.speaker)
        
        expected_speakers = {'张三', '李四'}
        self.assertTrue(expected_speakers.issubset(speakers))
        
        print(f"  识别到的说话人: {speakers}")
        
        # 验证情感识别
        emotion_detected = any(segment.emotion for segment in dialogue_segments)
        self.assertTrue(emotion_detected)
        
        print("✓ 端到端分析测试通过")


def run_tests():
    """运行所有测试"""
    print("开始运行规则分析器测试...")
    
    # 创建测试套件
    test_suite = unittest.TestSuite()
    
    # 添加测试类
    test_suite.addTest(unittest.makeSuite(TestRuleAnalyzer))
    test_suite.addTest(unittest.makeSuite(TestRuleAnalyzerIntegration))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # 输出测试结果
    print(f"\n测试结果:")
    print(f"  运行测试: {result.testsRun}")
    print(f"  失败测试: {len(result.failures)}")
    print(f"  错误测试: {len(result.errors)}")
    
    if result.failures:
        print("\n失败的测试:")
        for test, traceback in result.failures:
            print(f"  - {test}: {traceback}")
    
    if result.errors:
        print("\n错误的测试:")
        for test, traceback in result.errors:
            print(f"  - {test}: {traceback}")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    exit(0 if success else 1)