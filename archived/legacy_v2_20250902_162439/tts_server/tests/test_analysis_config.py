#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试AnalysisConfig类及其与其他组件的集成
"""

import unittest
import sys
import os
import asyncio
from unittest.mock import MagicMock, patch

# 添加项目根目录到Python路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from tts_server.core.data_models import AnalysisConfig, TextSegment, ContextInfo, SegmentType, EmotionType
from tts_server.core.analysis_strategies import AnalysisStrategy, AnalysisMode


class TestAnalysisConfig(unittest.TestCase):
    """测试AnalysisConfig基本功能"""

    def test_create_default_config(self):
        """测试创建默认配置"""
        config = AnalysisConfig()
        # 验证默认值
        self.assertTrue(config.use_llm)
        self.assertTrue(config.use_cache)
        self.assertTrue(config.enable_context)
        self.assertEqual(config.dialogue_analysis_strategy, "auto")
        self.assertEqual(config.narration_analysis_strategy, "rule_only")
        self.assertTrue(config.emotion_analysis_enabled)
        self.assertTrue(config.speaker_detection_enabled)
        
    def test_create_custom_config(self):
        """测试创建自定义配置"""
        config = AnalysisConfig(
            use_llm=False,
            dialogue_analysis_strategy="llm_only",
            narration_analysis_strategy="llm_only",
            emotion_analysis_enabled=False
        )
        # 验证自定义值
        self.assertFalse(config.use_llm)
        self.assertEqual(config.dialogue_analysis_strategy, "llm_only")
        self.assertEqual(config.narration_analysis_strategy, "llm_only")
        self.assertFalse(config.emotion_analysis_enabled)
        # 其他字段应保持默认值
        self.assertTrue(config.use_cache)
        self.assertTrue(config.enable_context)
        
    def test_config_dict_conversion(self):
        """测试配置对象与字典转换"""
        config = AnalysisConfig(
            use_llm=False,
            dialogue_analysis_strategy="llm_only"
        )
        # 转换为字典
        config_dict = config.dict()
        # 验证字典内容
        self.assertFalse(config_dict["use_llm"])
        self.assertEqual(config_dict["dialogue_analysis_strategy"], "llm_only")
        
        # 从字典创建配置
        new_config = AnalysisConfig(**config_dict)
        self.assertFalse(new_config.use_llm)
        self.assertEqual(new_config.dialogue_analysis_strategy, "llm_only")


class TestAnalysisCoordinatorIntegration(unittest.TestCase):
    """测试AnalysisConfig与AnalysisCoordinator的集成"""
    
    def setUp(self):
        """设置测试环境"""
        # 创建模拟依赖
        self.mock_preprocessor = MagicMock()
        self.mock_speaker_agent = MagicMock()
        self.mock_context_manager = MagicMock()
        self.mock_llm_service = MagicMock()
        self.mock_unified_analyzer = MagicMock()
        
        # 设置返回值
        self.mock_preprocessor.preprocess.return_value.segments = []
        self.mock_context_manager.get_context_info.return_value = ContextInfo()
        
        # 设置实际导入
        sys.modules['tts_server.core.unified_text_analyzer'] = MagicMock()
        
        # 导入AnalysisCoordinator
        from tts_server.core.analysis_coordinator import AnalysisCoordinator
        
        # 创建测试配置
        self.test_config = {
            "analysis_strategy": "auto",
            "text_parsing": {
                "mode": "auto",
                "enable_emotion_analysis": True,
                "enable_speaker_detection": True
            }
        }
        
        # 创建分析协调器
        with patch('tts_server.core.analysis_coordinator.UnifiedTextAnalyzer') as mock_unified_analyzer_class:
            mock_unified_analyzer_class.return_value = self.mock_unified_analyzer
            self.coordinator = AnalysisCoordinator(
                config=self.test_config,
                preprocessor=self.mock_preprocessor,
                speaker_agent=self.mock_speaker_agent,
                context_manager=self.mock_context_manager,
                llm_service=self.mock_llm_service
            )
    
    def test_analysis_config_creation(self):
        """测试在AnalysisCoordinator中创建和使用AnalysisConfig"""
        # 验证协调器是否正确创建
        self.assertIsNotNone(self.coordinator)
        # 验证协调器中的配置
        self.assertEqual(self.coordinator.default_strategy, AnalysisStrategy.AUTO)


class TestUnifiedTextAnalyzerWithConfig(unittest.TestCase):
    """测试UnifiedTextAnalyzer对AnalysisConfig的使用"""
    
    def setUp(self):
        """设置测试环境"""
        # 模拟依赖
        self.mock_rule_analyzer = MagicMock()
        self.mock_llm_analyzer = MagicMock()
        
        # 配置模拟对象
        self.mock_rule_analyzer.is_available.return_value = True
        self.mock_llm_analyzer.is_available.return_value = True
        
        # 导入相关模块
        from tts_server.core.unified_text_analyzer import UnifiedTextAnalyzer
        
        # 创建测试实例
        with patch('tts_server.core.unified_text_analyzer.RuleBasedAnalyzer', return_value=self.mock_rule_analyzer), \
             patch('tts_server.core.unified_text_analyzer.LLMBasedAnalyzer', return_value=self.mock_llm_analyzer):
            self.analyzer = UnifiedTextAnalyzer({
                'analysis_strategy': 'auto',
                'enable_fallback': True,
                'fallback_strategy': 'rule_only'
            })
    
    def test_config_handling(self):
        """测试AnalysisConfig在UnifiedTextAnalyzer中的处理"""
        # 验证分析器是否正确创建
        self.assertIsNotNone(self.analyzer)
        # 其他验证...


if __name__ == "__main__":
    unittest.main() 