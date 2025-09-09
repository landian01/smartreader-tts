# -*- coding: utf-8 -*-
"""
Text Segment Model Tests
文本片段数据模型测试
"""

import pytest
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../..")))

from backend.core.analysis.models.text_segment import TextSegment, SegmentType, EmotionType


class TestTextSegment:
    """TextSegment模型测试类"""
    
    def test_create_narration_segment(self):
        """测试创建旁白片段"""
        segment = TextSegment(
            text="这是一个旁白片段。",
            type=SegmentType.NARRATION,
            index=0
        )
        
        assert segment.text == "这是一个旁白片段。"
        assert segment.type == SegmentType.NARRATION
        assert segment.speaker is None
        assert segment.index == 0
        assert segment.confidence == 1.0
        assert segment.is_narration() is True
        assert segment.is_dialogue() is False
    
    def test_create_dialogue_segment(self):
        """测试创建对话片段"""
        segment = TextSegment(
            text="你好，世界！",
            type=SegmentType.DIALOGUE,
            speaker="张三",
            index=1
        )
        
        assert segment.text == "你好，世界！"
        assert segment.type == SegmentType.DIALOGUE
        assert segment.speaker == "张三"
        assert segment.index == 1
        assert segment.is_dialogue() is True
        assert segment.is_narration() is False
        assert segment.has_speaker() is True
    
    def test_dialogue_segment_without_speaker(self):
        """测试没有说话人的对话片段"""
        segment = TextSegment(
            text="这是一段对话。",
            type=SegmentType.DIALOGUE,
            index=0
        )
        
        # 验证器应该自动设置默认说话人
        assert segment.speaker == "未知说话人"
        assert segment.has_speaker() is True
    
    def test_text_validation(self):
        """测试文本内容验证"""
        # 测试空文本
        with pytest.raises(ValueError):
            TextSegment(text="", type=SegmentType.NARRATION, index=0)
        
        # 测试只有空格的文本
        with pytest.raises(ValueError):
            TextSegment(text="   ", type=SegmentType.NARRATION, index=0)
        
        # 测试正常文本的清理
        segment = TextSegment(text="  测试文本  ", type=SegmentType.NARRATION, index=0)
        assert segment.text == "测试文本"
    
    def test_speaker_validation(self):
        """测试说话人验证"""
        # 测试空格说话人的清理
        segment = TextSegment(
            text="测试",
            type=SegmentType.DIALOGUE,
            speaker="  张三  ",
            index=0
        )
        assert segment.speaker == "张三"
        
        # 测试只有空格的说话人
        segment = TextSegment(
            text="测试",
            type=SegmentType.DIALOGUE,
            speaker="   ",
            index=0
        )
        assert segment.speaker == "未知说话人"
    
    def test_confidence_validation(self):
        """测试置信度验证"""
        # 测试正常置信度
        segment = TextSegment(
            text="测试",
            type=SegmentType.NARRATION,
            index=0,
            confidence=0.8
        )
        assert segment.confidence == 0.8
        
        # 测试超出范围的置信度
        with pytest.raises(ValueError):
            TextSegment(text="测试", type=SegmentType.NARRATION, index=0, confidence=1.5)
        
        with pytest.raises(ValueError):
            TextSegment(text="测试", type=SegmentType.NARRATION, index=0, confidence=-0.1)
    
    def test_emotion_handling(self):
        """测试情感处理"""
        segment = TextSegment(
            text="我很高兴！",
            type=SegmentType.DIALOGUE,
            speaker="李四",
            emotion=EmotionType.HAPPY,
            index=0
        )
        
        assert segment.emotion == EmotionType.HAPPY
        assert segment.get_emotion_name() == "happy"
    
    def test_to_context_string(self):
        """测试上下文字符串转换"""
        # 测试对话片段
        dialogue_segment = TextSegment(
            text="你好吗？",
            type=SegmentType.DIALOGUE,
            speaker="王五",
            index=0
        )
        context_str = dialogue_segment.to_context_string()
        assert "你好吗？ (说话人: 王五)" in context_str
        
        # 测试旁白片段
        narration_segment = TextSegment(
            text="这是一个旁白。",
            type=SegmentType.NARRATION,
            index=1
        )
        context_str = narration_segment.to_context_string()
        assert context_str == "这是一个旁白。"
        
        # 测试未知类型片段
        unknown_segment = TextSegment(
            text="未知片段。",
            type=SegmentType.UNKNOWN,
            index=2
        )
        context_str = unknown_segment.to_context_string()
        assert "未知片段。 (类型: 未知)" in context_str
    
    def test_get_speaker_name(self):
        """测试获取说话人名称"""
        # 测试有说话人的情况
        segment = TextSegment(
            text="测试",
            type=SegmentType.DIALOGUE,
            speaker="赵六",
            index=0
        )
        assert segment.get_speaker_name() == "赵六"
        
        # 测试没有说话人的情况
        segment = TextSegment(
            text="测试",
            type=SegmentType.NARRATION,
            index=0
        )
        assert segment.get_speaker_name() == "未知说话人"
    
    def test_get_emotion_name(self):
        """测试获取情感名称"""
        # 测试有情感的情况
        segment = TextSegment(
            text="测试",
            type=SegmentType.DIALOGUE,
            emotion=EmotionType.SAD,
            index=0
        )
        assert segment.get_emotion_name() == "sad"
        
        # 测试没有情感的情况
        segment = TextSegment(
            text="测试",
            type=SegmentType.NARRATION,
            index=0
        )
        assert segment.get_emotion_name() == "未知情感"
    
    def test_string_representation(self):
        """测试字符串表示"""
        segment = TextSegment(
            text="这是一段测试文本。",
            type=SegmentType.DIALOGUE,
            speaker="测试角色",
            emotion=EmotionType.HAPPY,
            index=0
        )
        
        str_repr = str(segment)
        assert "[dialogue]" in str_repr
        assert "(说话人: 测试角色)" in str_repr
        assert "(情感: happy)" in str_repr
        assert "这是一段测试文本。" in str_repr
        
        repr_str = repr(segment)
        assert "TextSegment" in repr_str
        assert "dialogue" in repr_str
        assert "测试角色" in repr_str
    
    def test_voice_id_assignment(self):
        """测试音色ID分配"""
        segment = TextSegment(
            text="测试",
            type=SegmentType.DIALOGUE,
            speaker="测试角色",
            voice_id="voice_001",
            index=0
        )
        
        assert segment.voice_id == "voice_001"
    
    def test_processing_time(self):
        """测试处理时间"""
        segment = TextSegment(
            text="测试",
            type=SegmentType.NARRATION,
            index=0,
            processing_time=1.5
        )
        
        assert segment.processing_time == 1.5
        
        # 测试负数的处理时间
        with pytest.raises(ValueError):
            TextSegment(text="测试", type=SegmentType.NARRATION, index=0, processing_time=-1.0)
    
    def test_raw_analysis_storage(self):
        """测试原始分析结果存储"""
        raw_data = {
            "analysis_method": "rule_based",
            "confidence_score": 0.85,
            "keywords": ["测试", "分析"]
        }
        
        segment = TextSegment(
            text="测试",
            type=SegmentType.NARRATION,
            index=0,
            raw_analysis=raw_data
        )
        
        assert segment.raw_analysis == raw_data
        assert segment.raw_analysis["analysis_method"] == "rule_based"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])