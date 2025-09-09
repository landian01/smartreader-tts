# -*- coding: utf-8 -*-
"""
Analysis Result Model Tests
分析结果数据模型测试
"""

import pytest
import sys
import os
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../..")))

from backend.core.analysis.models.analysis_result import AnalysisResult
from backend.core.analysis.models.text_segment import TextSegment, SegmentType, EmotionType


class TestAnalysisResult:
    """AnalysisResult模型测试类"""
    
    def test_create_basic_analysis_result(self):
        """测试创建基础分析结果"""
        segments = [
            TextSegment(text="这是一个旁白。", type=SegmentType.NARRATION, index=0),
            TextSegment(text="你好！", type=SegmentType.DIALOGUE, speaker="张三", index=1)
        ]
        
        result = AnalysisResult(
            segments=segments,
            original_text="这是一个旁白。你好！",
            total_segments=2,
            dialogue_count=1,
            narration_count=1
        )
        
        assert result.segments == segments
        assert result.original_text == "这是一个旁白。你好！"
        assert result.total_segments == 2
        assert result.dialogue_count == 1
        assert result.narration_count == 1
        assert result.is_successful() is True
    
    def test_segments_validation(self):
        """测试文本片段验证"""
        # 测试空片段列表
        with pytest.raises(ValueError, match="文本片段列表不能为空"):
            AnalysisResult(
                segments=[],
                original_text="测试",
                total_segments=0,
                dialogue_count=0,
                narration_count=0
            )
        
        # 测试索引不连续
        segments = [
            TextSegment(text="片段1", type=SegmentType.NARRATION, index=0),
            TextSegment(text="片段2", type=SegmentType.NARRATION, index=2)  # 跳过了1
        ]
        
        with pytest.raises(ValueError, match="文本片段索引不连续"):
            AnalysisResult(
                segments=segments,
                original_text="测试",
                total_segments=2,
                dialogue_count=0,
                narration_count=2
            )
    
    def test_original_text_validation(self):
        """测试原始文本验证"""
        segments = [TextSegment(text="测试", type=SegmentType.NARRATION, index=0)]
        
        # 测试空原始文本
        with pytest.raises(ValueError):
            AnalysisResult(
                segments=segments,
                original_text="",
                total_segments=1,
                dialogue_count=0,
                narration_count=1
            )
        
        # 测试原始文本清理
        result = AnalysisResult(
            segments=segments,
            original_text="  测试文本  ",
            total_segments=1,
            dialogue_count=0,
            narration_count=1
        )
        assert result.original_text == "测试文本"
    
    def test_count_validation(self):
        """测试计数验证"""
        segments = [
            TextSegment(text="旁白", type=SegmentType.NARRATION, index=0),
            TextSegment(text="对话", type=SegmentType.DIALOGUE, speaker="张三", index=1),
            TextSegment(text="旁白2", type=SegmentType.NARRATION, index=2)
        ]
        
        # 测试正确的计数
        result = AnalysisResult(
            segments=segments,
            original_text="旁白对话旁白2",
            total_segments=3,
            dialogue_count=1,
            narration_count=2
        )
        assert result.total_segments == 3
        assert result.dialogue_count == 1
        assert result.narration_count == 2
        
        # 测试错误的总片段数
        with pytest.raises(ValueError, match="总片段数.*与实际片段数.*不匹配"):
            AnalysisResult(
                segments=segments,
                original_text="旁白对话旁白2",
                total_segments=2,  # 错误的计数
                dialogue_count=1,
                narration_count=2
            )
        
        # 测试错误的对话片段数
        with pytest.raises(ValueError, match="对话片段数.*与实际对话片段数.*不匹配"):
            AnalysisResult(
                segments=segments,
                original_text="旁白对话旁白2",
                total_segments=3,
                dialogue_count=2,  # 错误的计数
                narration_count=2
            )
    
    def test_update_statistics(self):
        """测试统计信息更新"""
        segments = [
            TextSegment(text="旁白1", type=SegmentType.NARRATION, index=0),
            TextSegment(text="你好", type=SegmentType.DIALOGUE, speaker="张三", emotion=EmotionType.HAPPY, index=1),
            TextSegment(text="旁白2", type=SegmentType.NARRATION, index=2),
            TextSegment(text="再见", type=SegmentType.DIALOGUE, speaker="李四", emotion=EmotionType.SAD, voice_id="voice_001", index=3)
        ]
        
        result = AnalysisResult(
            segments=segments,
            original_text="旁白1你好旁白2再见",
            total_segments=4,
            dialogue_count=2,
            narration_count=2
        )
        
        # 修改一些数据以测试更新功能
        result.dialogue_count = 0  # 错误的值
        result.narration_count = 0  # 错误的值
        result.speakers_detected = []  # 清空说话人列表
        result.emotions_detected = []  # 清空情感列表
        result.voice_ids_assigned = []  # 清空音色ID列表
        result.average_confidence = 0.0  # 重置置信度
        
        # 更新统计信息
        result.update_statistics()
        
        assert result.total_segments == 4
        assert result.dialogue_count == 2
        assert result.narration_count == 2
        assert set(result.speakers_detected) == {"张三", "李四"}
        assert set(result.emotions_detected) == {EmotionType.HAPPY, EmotionType.SAD}
        assert result.voice_ids_assigned == ["voice_001"]
        assert result.average_confidence > 0.0
    
    def test_get_segments_by_type(self):
        """测试按类型获取片段"""
        segments = [
            TextSegment(text="旁白1", type=SegmentType.NARRATION, index=0),
            TextSegment(text="对话1", type=SegmentType.DIALOGUE, speaker="张三", index=1),
            TextSegment(text="旁白2", type=SegmentType.NARRATION, index=2),
            TextSegment(text="对话2", type=SegmentType.DIALOGUE, speaker="李四", index=3)
        ]
        
        result = AnalysisResult(
            segments=segments,
            original_text="旁白1对话1旁白2对话2",
            total_segments=4,
            dialogue_count=2,
            narration_count=2
        )
        
        narration_segments = result.get_segments_by_type(SegmentType.NARRATION)
        assert len(narration_segments) == 2
        assert all(segment.type == SegmentType.NARRATION for segment in narration_segments)
        
        dialogue_segments = result.get_segments_by_type(SegmentType.DIALOGUE)
        assert len(dialogue_segments) == 2
        assert all(segment.type == SegmentType.DIALOGUE for segment in dialogue_segments)
    
    def test_get_segments_by_speaker(self):
        """测试按说话人获取片段"""
        segments = [
            TextSegment(text="你好", type=SegmentType.DIALOGUE, speaker="张三", index=0),
            TextSegment(text="你好吗", type=SegmentType.DIALOGUE, speaker="李四", index=1),
            TextSegment(text="我很好", type=SegmentType.DIALOGUE, speaker="张三", index=2)
        ]
        
        result = AnalysisResult(
            segments=segments,
            original_text="你好你好吗我很好",
            total_segments=3,
            dialogue_count=3,
            narration_count=0
        )
        
        zhang_segments = result.get_segments_by_speaker("张三")
        assert len(zhang_segments) == 2
        assert all(segment.speaker == "张三" for segment in zhang_segments)
        
        li_segments = result.get_segments_by_speaker("李四")
        assert len(li_segments) == 1
        assert li_segments[0].speaker == "李四"
    
    def test_get_segments_by_emotion(self):
        """测试按情感获取片段"""
        segments = [
            TextSegment(text="哈哈", type=SegmentType.DIALOGUE, speaker="张三", emotion=EmotionType.HAPPY, index=0),
            TextSegment(text="呜呜", type=SegmentType.DIALOGUE, speaker="李四", emotion=EmotionType.SAD, index=1),
            TextSegment(text="呵呵", type=SegmentType.DIALOGUE, speaker="王五", emotion=EmotionType.HAPPY, index=2)
        ]
        
        result = AnalysisResult(
            segments=segments,
            original_text="哈哈呜呜呵呵",
            total_segments=3,
            dialogue_count=3,
            narration_count=0
        )
        
        happy_segments = result.get_segments_by_emotion(EmotionType.HAPPY)
        assert len(happy_segments) == 2
        assert all(segment.emotion == EmotionType.HAPPY for segment in happy_segments)
        
        sad_segments = result.get_segments_by_emotion(EmotionType.SAD)
        assert len(sad_segments) == 1
        assert sad_segments[0].emotion == EmotionType.SAD
    
    def test_convenience_methods(self):
        """测试便利方法"""
        segments = [
            TextSegment(text="旁白", type=SegmentType.NARRATION, index=0),
            TextSegment(text="对话", type=SegmentType.DIALOGUE, speaker="张三", index=1)
        ]
        
        result = AnalysisResult(
            segments=segments,
            original_text="旁白对话",
            total_segments=2,
            dialogue_count=1,
            narration_count=1
        )
        
        # 确保统计信息已更新
        result.update_statistics()
        
        dialogue_segments = result.get_dialogue_segments()
        assert len(dialogue_segments) == 1
        assert dialogue_segments[0].type == SegmentType.DIALOGUE
        
        narration_segments = result.get_narration_segments()
        assert len(narration_segments) == 1
        assert narration_segments[0].type == SegmentType.NARRATION
        
        speakers = result.get_unique_speakers()
        assert speakers == ["张三"]
    
    def test_statistics_summary(self):
        """测试统计摘要"""
        segments = [
            TextSegment(text="旁白", type=SegmentType.NARRATION, index=0, confidence=0.9),
            TextSegment(text="对话", type=SegmentType.DIALOGUE, speaker="张三", emotion=EmotionType.HAPPY, voice_id="voice_001", index=1, confidence=0.8)
        ]
        
        result = AnalysisResult(
            segments=segments,
            original_text="旁白对话",
            total_segments=2,
            dialogue_count=1,
            narration_count=1,
            total_processing_time=1.5,
            fallback_count=0,
            llm_calls_made=1,
            context_used=True
        )
        
        # 确保统计信息已更新
        result.update_statistics()
        
        summary = result.get_statistics_summary()
        
        assert summary["total_segments"] == 2
        assert summary["dialogue_count"] == 1
        assert summary["narration_count"] == 1
        assert summary["unique_speakers"] == 1
        assert summary["unique_emotions"] == 1
        assert summary["unique_voice_ids"] == 1
        assert abs(summary["average_confidence"] - 0.85) < 0.001
        assert summary["total_processing_time"] == 1.5
        assert summary["fallback_count"] == 0
        assert summary["llm_calls_made"] == 1
        assert summary["context_used"] is True
    
    def test_speaker_statistics(self):
        """测试说话人统计"""
        segments = [
            TextSegment(text="你好", type=SegmentType.DIALOGUE, speaker="张三", emotion=EmotionType.HAPPY, voice_id="voice_001", index=0, confidence=0.9),
            TextSegment(text="你好吗", type=SegmentType.DIALOGUE, speaker="李四", emotion=EmotionType.SAD, voice_id="voice_002", index=1, confidence=0.8),
            TextSegment(text="我很好", type=SegmentType.DIALOGUE, speaker="张三", emotion=EmotionType.CALM, voice_id="voice_001", index=2, confidence=0.95)
        ]
        
        result = AnalysisResult(
            segments=segments,
            original_text="你好你好吗我很好",
            total_segments=3,
            dialogue_count=3,
            narration_count=0
        )
        
        speaker_stats = result.get_speaker_statistics()
        
        # 检查张三的统计
        zhang_stats = speaker_stats["张三"]
        assert zhang_stats["total_segments"] == 2
        assert zhang_stats["dialogue_count"] == 2
        assert zhang_stats["narration_count"] == 0
        assert set(zhang_stats["emotions"]) == {EmotionType.HAPPY, EmotionType.CALM}
        assert zhang_stats["average_confidence"] == 0.925
        assert zhang_stats["voice_ids"] == ["voice_001"]
        
        # 检查李四的统计
        li_stats = speaker_stats["李四"]
        assert li_stats["total_segments"] == 1
        assert li_stats["dialogue_count"] == 1
        assert li_stats["narration_count"] == 0
        assert li_stats["emotions"] == [EmotionType.SAD]
        assert li_stats["average_confidence"] == 0.8
        assert li_stats["voice_ids"] == ["voice_002"]
    
    def test_quality_score(self):
        """测试质量评分"""
        # 测试高质量结果
        segments = [
            TextSegment(text="你好", type=SegmentType.DIALOGUE, speaker="张三", emotion=EmotionType.HAPPY, index=0, confidence=0.9),
            TextSegment(text="我很好", type=SegmentType.DIALOGUE, speaker="李四", emotion=EmotionType.CALM, index=1, confidence=0.95)
        ]
        
        result = AnalysisResult(
            segments=segments,
            original_text="你好我很好",
            total_segments=2,
            dialogue_count=2,
            narration_count=0,
            average_confidence=0.925,
            fallback_count=0
        )
        
        quality_score = result.get_quality_score()
        assert quality_score > 0.9  # 高质量分数
        
        # 测试低质量结果
        segments_low = [
            TextSegment(text="测试", type=SegmentType.DIALOGUE, speaker=None, index=0, confidence=0.5)
        ]
        
        result_low = AnalysisResult(
            segments=segments_low,
            original_text="测试",
            total_segments=1,
            dialogue_count=1,
            narration_count=0,
            average_confidence=0.5,
            fallback_count=1
        )
        
        quality_score_low = result_low.get_quality_score()
        assert quality_score_low < 0.5  # 低质量分数
    
    def test_is_successful(self):
        """测试成功判断"""
        # 测试成功的结果
        segments = [TextSegment(text="测试", type=SegmentType.NARRATION, index=0)]
        result = AnalysisResult(
            segments=segments,
            original_text="测试",
            total_segments=1,
            dialogue_count=0,
            narration_count=1,
            average_confidence=0.8
        )
        assert result.is_successful() is True
        
        # 测试失败的结果 - 空片段
        with pytest.raises(ValueError):
            AnalysisResult(
                segments=[],
                original_text="测试",
                total_segments=0,
                dialogue_count=0,
                narration_count=0
            )
    
    def test_to_dict(self):
        """测试转换为字典"""
        segments = [
            TextSegment(text="旁白", type=SegmentType.NARRATION, index=0),
            TextSegment(text="对话", type=SegmentType.DIALOGUE, speaker="张三", emotion=EmotionType.HAPPY, index=1)
        ]
        
        result = AnalysisResult(
            segments=segments,
            original_text="旁白对话",
            total_segments=2,
            dialogue_count=1,
            narration_count=1,
            total_processing_time=1.0,
            average_confidence=0.85,
            fallback_count=0,
            context_used=True,
            llm_calls_made=1
        )
        
        # 确保统计信息已更新
        result.update_statistics()
        
        result_dict = result.to_dict()
        
        assert result_dict["original_text"] == "旁白对话"
        assert result_dict["total_segments"] == 2
        assert result_dict["dialogue_count"] == 1
        assert result_dict["narration_count"] == 1
        assert result_dict["speakers_detected"] == ["张三"]
        assert result_dict["emotions_detected"] == ["happy"]
        assert result_dict["total_processing_time"] == 1.0
        assert abs(result_dict["average_confidence"] - 0.85) < 0.001
        assert result_dict["context_used"] is True
        assert result_dict["llm_calls_made"] == 1
        assert "statistics_summary" in result_dict
        assert "quality_score" in result_dict
        assert "created_at" in result_dict
    
    def test_string_representation(self):
        """测试字符串表示"""
        segments = [
            TextSegment(text="旁白", type=SegmentType.NARRATION, index=0),
            TextSegment(text="对话", type=SegmentType.DIALOGUE, speaker="张三", index=1)
        ]
        
        result = AnalysisResult(
            segments=segments,
            original_text="旁白对话",
            total_segments=2,
            dialogue_count=1,
            narration_count=1,
            average_confidence=0.85
        )
        
        # 确保统计信息已更新
        result.update_statistics()
        
        str_repr = str(result)
        assert "AnalysisResult" in str_repr
        assert "segments=2" in str_repr
        assert "dialogue=1" in str_repr
        assert "narration=1" in str_repr
        assert "speakers=1" in str_repr
        assert "confidence=0.85" in str_repr
        
        repr_str = repr(result)
        assert "AnalysisResult" in repr_str
        assert "total_segments=2" in repr_str
        assert "average_confidence=0.85" in repr_str


if __name__ == "__main__":
    pytest.main([__file__, "-v"])