#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
运行时修复验证测试
验证三个关键修复：
1. 配置文件从llm_only改为auto
2. unified_text_analyzer的空值检查
3. 端到端说话人识别功能
"""

import os
import sys
import unittest
import yaml
from unittest.mock import Mock, patch, AsyncMock

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from tts_server.core.data_models import TextSegment, ContextInfo, SegmentType, EmotionType, AnalysisConfig
from tts_server.core.unified_text_analyzer import UnifiedTextAnalyzer
from tts_server.core.analysis_strategies import AnalysisStrategy


class TestRuntimeFixVerification(unittest.TestCase):
    """运行时修复验证测试"""
    
    def test_config_file_fix(self):
        """测试配置文件是否已修复为auto模式"""
        config_path = os.path.join(
            os.path.dirname(__file__), 
            '../config/llm_config.yaml'
        )
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # 验证模式已改为auto
        self.assertEqual(
            config['text_parsing']['mode'], 
            'auto',
            "配置文件中的mode应该是'auto'而不是'llm_only'"
        )
        print("[通过] 配置文件修复验证通过：mode已设置为'auto'")
    
    async def test_null_result_handling(self):
        """测试空值结果处理"""
        # 创建mock配置
        mock_config = {
            'analysis_strategy': 'auto',
            'default_mode': 'single',
            'enable_fallback': True,
            'fallback_strategy': 'rule_only',
            'rule_analyzer': {},
            'advanced_rule_analyzer': {},
            'llm_analyzer': {}
        }
        
        analyzer = UnifiedTextAnalyzer(mock_config)
        
        # Mock一个返回None的分析器
        mock_analyzer = Mock()
        mock_analyzer.analyze_segments = AsyncMock(return_value=None)
        mock_analyzer.is_available = Mock(return_value=True)
        
        # 替换分析器
        analyzer.llm_analyzer = mock_analyzer
        
        # 创建测试片段
        segments = [
            TextSegment(
                text='关兴摊手笑道：“这个简单。”',
                type=SegmentType.DIALOGUE,
                index=0
            )
        ]
        
        # 执行分析
        result = await analyzer.analyze_segments(segments)
        
        # 验证没有抛出AttributeError
        self.assertIsNotNone(result)
        self.assertIsNotNone(result.segments)
        print("[通过] 空值处理修复验证通过：系统正确处理了分析器返回None的情况")
    
    async def test_speaker_extraction_integration(self):
        """测试说话人提取的端到端集成"""
        # 创建mock配置，启用advanced rule analyzer
        mock_config = {
            'analysis_strategy': 'auto',
            'default_mode': 'single', 
            'enable_fallback': True,
            'fallback_strategy': 'rule_only',
            'rule_analyzer': {},
            'advanced_rule_analyzer': {
                'voice_map': {
                    "关兴": {"model": "guanxing", "emotion": "neutral"},
                    "张承": {"model": "zhangcheng", "emotion": "neutral"}
                }
            },
            'llm_analyzer': {}
        }
        
        analyzer = UnifiedTextAnalyzer(mock_config)
        
        # 创建测试文本（用户报告的问题案例）
        test_segments = [
            TextSegment(
                text="关兴摊手笑道：“这个简单。”",
                type=SegmentType.DIALOGUE,
                index=0
            ),
            TextSegment(
                text="张承有些无语，然后点头对关兴说道：“好吧。”",
                type=SegmentType.DIALOGUE,
                index=1
            )
        ]
        
        # 执行分析
        config = AnalysisConfig(dialogue_analysis_strategy='auto')
        result = await analyzer.analyze_segments(test_segments, None, config)
        
        # 验证结果
        self.assertIsNotNone(result)
        self.assertEqual(len(result.segments), 2, "应该返回2个处理后的片段")
        
        # 验证说话人识别
        speakers = [seg.speaker for seg in result.segments if seg.speaker]
        self.assertIn("关兴", speakers, "应该识别出关兴作为说话人")
        self.assertIn("张承", speakers, "应该识别出张承作为说话人") 
        
        # 验证不包含错误的说话人（如"摊手"、"点头"）
        for seg in result.segments:
            if seg.speaker:
                self.assertNotIn("摊手", seg.speaker, "说话人不应包含动作词'摊手'")
                self.assertNotIn("点头", seg.speaker, "说话人不应包含动作词'点头'")
        
        print("[通过] 端到端集成验证通过：")
        print(f"   - 处理了 {len(result.segments)} 个片段")
        print(f"   - 识别的说话人: {[seg.speaker for seg in result.segments if seg.speaker]}")
        print(f"   - 使用策略: {result.analysis_metadata.get('strategy_used', 'unknown')}")
    
    def test_analysis_strategy_enum_integration(self):
        """测试分析策略枚举集成"""
        # 验证AUTO策略存在且可用
        self.assertTrue(hasattr(AnalysisStrategy, 'AUTO'))
        self.assertEqual(AnalysisStrategy.AUTO.value, 'auto')
        
        # 验证ADVANCED_RULE策略存在
        self.assertTrue(hasattr(AnalysisStrategy, 'ADVANCED_RULE'))
        self.assertEqual(AnalysisStrategy.ADVANCED_RULE.value, 'advanced_rule')
        
        print("[通过] 分析策略枚举集成验证通过")


async def run_async_tests():
    """运行异步测试"""
    test_instance = TestRuntimeFixVerification()
    
    print("开始运行运行时修复验证测试...")
    print("=" * 50)
    
    # 测试1：配置文件修复
    test_instance.test_config_file_fix()
    
    # 测试2：空值处理
    await test_instance.test_null_result_handling()
    
    # 测试3：端到端集成
    await test_instance.test_speaker_extraction_integration()
    
    # 测试4：策略枚举
    test_instance.test_analysis_strategy_enum_integration()
    
    print("=" * 50)
    print("[成功] 所有运行时修复验证测试通过！")


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_async_tests())