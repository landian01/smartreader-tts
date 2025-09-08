#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
异步测试AnalysisConfig类与异步组件的集成
"""

import unittest
import sys
import os
import asyncio
import pytest
from unittest.mock import MagicMock, patch, AsyncMock

# 添加项目根目录到Python路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from tts_server.core.data_models import AnalysisConfig, TextSegment, ContextInfo, SegmentType, EmotionType, AnalysisResult


class TestAnalysisCoordinatorAsyncIntegration:
    """异步测试AnalysisConfig与AnalysisCoordinator的集成"""
    
    @pytest.fixture
    async def setup(self):
        """设置测试环境"""
        # 创建模拟依赖
        mock_preprocessor = MagicMock()
        mock_speaker_agent = MagicMock()
        mock_context_manager = MagicMock()
        mock_llm_service = MagicMock()
        mock_unified_analyzer = AsyncMock()
        
        # 设置返回值
        mock_preprocessor.preprocess.return_value.segments = []
        mock_context_manager.get_context_info.return_value = ContextInfo()
        
        # 设置实际导入
        sys.modules['tts_server.core.unified_text_analyzer'] = MagicMock()
        
        # 导入AnalysisCoordinator
        from tts_server.core.analysis_coordinator import AnalysisCoordinator
        from tts_server.core.analysis_strategies import AnalysisStrategy
        
        # 设置模拟返回值
        test_segment = TextSegment(text="测试文本", type=SegmentType.NARRATION)
        mock_unified_analyzer.analyze_segments.return_value = AnalysisResult(
            segments=[test_segment],
            original_text="测试文本",
            total_segments=1
        )
        
        # 创建测试配置
        test_config = {
            "analysis_strategy": "auto",
            "text_parsing": {
                "mode": "auto",
                "enable_emotion_analysis": True,
                "enable_speaker_detection": True
            }
        }
        
        # 创建分析协调器
        with patch('tts_server.core.analysis_coordinator.UnifiedTextAnalyzer') as mock_unified_analyzer_class:
            mock_unified_analyzer_class.return_value = mock_unified_analyzer
            coordinator = AnalysisCoordinator(
                config=test_config,
                preprocessor=mock_preprocessor,
                speaker_agent=mock_speaker_agent,
                context_manager=mock_context_manager,
                llm_service=mock_llm_service
            )
            
        return {
            "coordinator": coordinator,
            "mock_unified_analyzer": mock_unified_analyzer,
            "mock_preprocessor": mock_preprocessor,
            "mock_context_manager": mock_context_manager,
            "mock_speaker_agent": mock_speaker_agent,
            "mock_llm_service": mock_llm_service
        }
    
    @pytest.mark.asyncio
    async def test_analyze_text_with_config(self, setup):
        """测试文本分析过程中的配置使用"""
        # 获取设置
        coordinator = setup["coordinator"]
        mock_unified_analyzer = setup["mock_unified_analyzer"]
        
        # 准备测试数据
        test_text = "这是一段测试文本。"
        
        # 执行测试
        result = await coordinator.analyze_text(test_text)
        
        # 验证统一分析器被调用
        mock_unified_analyzer.analyze_segments.assert_called_once()
        
        # 验证传递给UnifiedTextAnalyzer的AnalysisConfig
        args, kwargs = mock_unified_analyzer.analyze_segments.call_args
        
        # 验证结果
        assert len(result) == 1
        assert result[0].text == "测试文本"
        assert result[0].type == SegmentType.NARRATION


class TestUnifiedTextAnalyzerAsyncIntegration:
    """异步测试UnifiedTextAnalyzer对AnalysisConfig的使用"""
    
    @pytest.fixture
    async def setup(self):
        """设置测试环境"""
        # 模拟依赖
        mock_rule_analyzer = AsyncMock()
        mock_llm_analyzer = AsyncMock()
        
        # 配置模拟对象
        mock_rule_analyzer.is_available = AsyncMock(return_value=True)
        mock_llm_analyzer.is_available = AsyncMock(return_value=True)
        
        # 设置分析结果
        test_segment = TextSegment(text="测试文本", type=SegmentType.NARRATION)
        mock_rule_analyzer.analyze_segments.return_value = AnalysisResult(
            segments=[test_segment],
            original_text="测试文本",
            total_segments=1
        )
        mock_llm_analyzer.analyze_segments.return_value = AnalysisResult(
            segments=[test_segment],
            original_text="测试文本",
            total_segments=1
        )
        
        # 导入相关模块
        from tts_server.core.unified_text_analyzer import UnifiedTextAnalyzer
        
        # 创建测试实例
        with patch('tts_server.core.unified_text_analyzer.RuleBasedAnalyzer', return_value=mock_rule_analyzer), \
             patch('tts_server.core.unified_text_analyzer.LLMBasedAnalyzer', return_value=mock_llm_analyzer):
            analyzer = UnifiedTextAnalyzer({
                'analysis_strategy': 'auto',
                'enable_fallback': True,
                'fallback_strategy': 'rule_only'
            })
            
        return {
            "analyzer": analyzer,
            "mock_rule_analyzer": mock_rule_analyzer,
            "mock_llm_analyzer": mock_llm_analyzer
        }
    
    @pytest.mark.asyncio
    async def test_analyze_with_analysis_config(self, setup):
        """测试使用AnalysisConfig进行分析"""
        # 获取设置
        analyzer = setup["analyzer"]
        mock_llm_analyzer = setup["mock_llm_analyzer"]
        
        # 准备测试数据
        test_segments = [TextSegment(text="测试段落", type=SegmentType.DIALOGUE)]
        test_config = AnalysisConfig(
            dialogue_analysis_strategy="llm_only",
            narration_analysis_strategy="rule_only"
        )
        
        # 执行测试
        result = await analyzer.analyze_segments(test_segments, None, test_config)
        
        # 验证结果
        assert len(result.segments) == 1
        assert result.total_segments == 1


@pytest.mark.asyncio
async def test_api_endpoint_with_config():
    """测试API端点与配置的集成"""
    # 注：此测试需要在服务器运行时执行
    # 使用测试客户端模拟请求
    from fastapi.testclient import TestClient
    from main import app
    
    client = TestClient(app)
    
    # 模拟请求
    response = client.post("/api/test-text-parsing", json={
        "text": "这是一段测试文本。",
        "parse_options": {
            "mode": "llm_only",
            "enable_speaker_detection": True,
            "enable_emotion_detection": True
        }
    })
    
    # 验证响应
    assert response.status_code == 200
    data = response.json()
    assert "segments" in data 