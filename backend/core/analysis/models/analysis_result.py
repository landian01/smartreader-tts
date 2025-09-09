# -*- coding: utf-8 -*-
"""
Analysis Result Data Model
分析结果数据模型，封装完整的文本分析结果
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from .text_segment import TextSegment, SegmentType, EmotionType


class AnalysisResult(BaseModel):
    """完整的文本分析结果模型"""
    segments: List[TextSegment] = Field(..., description="分析后的文本片段列表")
    original_text: str = Field(..., description="原始文本", min_length=1)
    total_segments: int = Field(..., description="总片段数", ge=0)
    dialogue_count: int = Field(0, description="对话片段数", ge=0)
    narration_count: int = Field(0, description="旁白片段数", ge=0)
    
    # 分析统计信息
    speakers_detected: List[str] = Field(default_factory=list, description="检测到的说话人列表")
    emotions_detected: List[EmotionType] = Field(default_factory=list, description="检测到的情感列表")
    voice_ids_assigned: List[str] = Field(default_factory=list, description="分配的音色ID列表")
    
    # 性能和质量指标
    total_processing_time: float = Field(0.0, description="总处理耗时（秒）", ge=0.0)
    average_confidence: float = Field(0.0, description="平均置信度", ge=0.0, le=1.0)
    fallback_count: int = Field(0, description="使用回退策略的片段数", ge=0)
    
    # 元数据
    analysis_metadata: Dict[str, Any] = Field(default_factory=dict, description="分析元数据")
    context_used: bool = Field(False, description="是否使用了上下文信息")
    llm_calls_made: int = Field(0, description="LLM API调用次数", ge=0)
    
    # 时间戳
    created_at: datetime = Field(default_factory=datetime.now, description="分析完成时间")
    analysis_version: str = Field("1.0.0", description="分析版本")
    
    @field_validator('segments')
    @classmethod
    def validate_segments(cls, v: List[TextSegment]) -> List[TextSegment]:
        """
        验证文本片段列表
        
        Args:
            v: 文本片段列表
            
        Returns:
            List[TextSegment]: 验证后的文本片段列表
        """
        if not v:
            raise ValueError("文本片段列表不能为空")
        
        # 验证索引连续性
        for i, segment in enumerate(v):
            if segment.index != i:
                raise ValueError(f"文本片段索引不连续: 期望 {i}, 实际 {segment.index}")
        
        return v
    
    @field_validator('original_text')
    @classmethod
    def validate_original_text(cls, v: str) -> str:
        """
        验证原始文本
        
        Args:
            v: 原始文本
            
        Returns:
            str: 处理后的原始文本
        """
        if not v or not v.strip():
            raise ValueError("原始文本不能为空")
        
        return v.strip()
    
    @field_validator('total_segments')
    @classmethod
    def validate_total_segments(cls, v: int, info) -> int:
        """
        验证总片段数
        
        Args:
            v: 总片段数
            info: 验证信息上下文
            
        Returns:
            int: 验证后的总片段数
        """
        segments = info.data.get('segments', [])
        if v != len(segments):
            raise ValueError(f"总片段数 {v} 与实际片段数 {len(segments)} 不匹配")
        
        return v
    
    @field_validator('dialogue_count')
    @classmethod
    def validate_dialogue_count(cls, v: int, info) -> int:
        """
        验证对话片段数
        
        Args:
            v: 对话片段数
            info: 验证信息上下文
            
        Returns:
            int: 验证后的对话片段数
        """
        segments = info.data.get('segments', [])
        actual_dialogue_count = sum(1 for segment in segments if segment.type == SegmentType.DIALOGUE)
        
        if v != actual_dialogue_count:
            raise ValueError(f"对话片段数 {v} 与实际对话片段数 {actual_dialogue_count} 不匹配")
        
        return v
    
    @field_validator('narration_count')
    @classmethod
    def validate_narration_count(cls, v: int, info) -> int:
        """
        验证旁白片段数
        
        Args:
            v: 旁白片段数
            info: 验证信息上下文
            
        Returns:
            int: 验证后的旁白片段数
        """
        segments = info.data.get('segments', [])
        actual_narration_count = sum(1 for segment in segments if segment.type == SegmentType.NARRATION)
        
        if v != actual_narration_count:
            raise ValueError(f"旁白片段数 {v} 与实际旁白片段数 {actual_narration_count} 不匹配")
        
        return v
    
    def update_statistics(self) -> None:
        """
        更新统计信息
        根据segments重新计算各项统计数据
        """
        if not self.segments:
            return
        
        # 重新计算片段数量
        self.total_segments = len(self.segments)
        self.dialogue_count = sum(1 for segment in self.segments if segment.type == SegmentType.DIALOGUE)
        self.narration_count = sum(1 for segment in self.segments if segment.type == SegmentType.NARRATION)
        
        # 重新计算说话人列表
        speakers_set = set()
        for segment in self.segments:
            if segment.speaker and segment.speaker.strip():
                speakers_set.add(segment.speaker.strip())
        self.speakers_detected = sorted(list(speakers_set))
        
        # 重新计算情感列表
        emotions_set = set()
        for segment in self.segments:
            if segment.emotion:
                emotions_set.add(segment.emotion)
        self.emotions_detected = sorted(list(emotions_set), key=lambda x: x.value)
        
        # 重新计算音色ID列表
        voice_ids_set = set()
        for segment in self.segments:
            if segment.voice_id and segment.voice_id.strip():
                voice_ids_set.add(segment.voice_id.strip())
        self.voice_ids_assigned = sorted(list(voice_ids_set))
        
        # 重新计算平均置信度
        if self.segments:
            total_confidence = sum(segment.confidence for segment in self.segments)
            calculated_confidence = total_confidence / len(self.segments)
            # 只有在当前置信度为0时才更新（避免覆盖用户设置的值）
            if self.average_confidence == 0.0:
                self.average_confidence = calculated_confidence
    
    def get_segments_by_type(self, segment_type: SegmentType) -> List[TextSegment]:
        """
        根据类型获取文本片段
        
        Args:
            segment_type: 片段类型
            
        Returns:
            List[TextSegment]: 指定类型的文本片段列表
        """
        return [segment for segment in self.segments if segment.type == segment_type]
    
    def get_segments_by_speaker(self, speaker: str) -> List[TextSegment]:
        """
        根据说话人获取文本片段
        
        Args:
            speaker: 说话人名称
            
        Returns:
            List[TextSegment]: 指定说话人的文本片段列表
        """
        return [segment for segment in self.segments if segment.speaker == speaker]
    
    def get_segments_by_emotion(self, emotion: EmotionType) -> List[TextSegment]:
        """
        根据情感获取文本片段
        
        Args:
            emotion: 情感类型
            
        Returns:
            List[TextSegment]: 指定情感的文本片段列表
        """
        return [segment for segment in self.segments if segment.emotion == emotion]
    
    def get_dialogue_segments(self) -> List[TextSegment]:
        """获取所有对话片段"""
        return self.get_segments_by_type(SegmentType.DIALOGUE)
    
    def get_narration_segments(self) -> List[TextSegment]:
        """获取所有旁白片段"""
        return self.get_segments_by_type(SegmentType.NARRATION)
    
    def get_unique_speakers(self) -> List[str]:
        """获取唯一的说话人列表"""
        return self.speakers_detected
    
    def get_statistics_summary(self) -> Dict[str, Any]:
        """
        获取统计摘要
        
        Returns:
            Dict[str, Any]: 统计摘要信息
        """
        return {
            "total_segments": self.total_segments,
            "dialogue_count": self.dialogue_count,
            "narration_count": self.narration_count,
            "unique_speakers": len(self.speakers_detected),
            "unique_emotions": len(self.emotions_detected),
            "unique_voice_ids": len(self.voice_ids_assigned),
            "average_confidence": self.average_confidence,
            "total_processing_time": self.total_processing_time,
            "fallback_count": self.fallback_count,
            "llm_calls_made": self.llm_calls_made,
            "context_used": self.context_used
        }
    
    def get_speaker_statistics(self) -> Dict[str, Dict[str, Any]]:
        """
        获取说话人统计信息
        
        Returns:
            Dict[str, Dict[str, Any]]: 说话人统计信息
        """
        speaker_stats = {}
        
        for segment in self.segments:
            if segment.speaker and segment.speaker.strip():
                speaker_name = segment.speaker.strip()
                
                if speaker_name not in speaker_stats:
                    speaker_stats[speaker_name] = {
                        "total_segments": 0,
                        "dialogue_count": 0,
                        "narration_count": 0,
                        "emotions": set(),
                        "average_confidence": 0.0,
                        "voice_ids": set()
                    }
                
                speaker_stats[speaker_name]["total_segments"] += 1
                
                if segment.type == SegmentType.DIALOGUE:
                    speaker_stats[speaker_name]["dialogue_count"] += 1
                elif segment.type == SegmentType.NARRATION:
                    speaker_stats[speaker_name]["narration_count"] += 1
                
                if segment.emotion:
                    speaker_stats[speaker_name]["emotions"].add(segment.emotion)
                
                if segment.voice_id and segment.voice_id.strip():
                    speaker_stats[speaker_name]["voice_ids"].add(segment.voice_id.strip())
        
        # 计算平均置信度
        for speaker_name, stats in speaker_stats.items():
            speaker_segments = self.get_segments_by_speaker(speaker_name)
            if speaker_segments:
                total_confidence = sum(segment.confidence for segment in speaker_segments)
                stats["average_confidence"] = total_confidence / len(speaker_segments)
            
            # 转换集合为列表
            stats["emotions"] = sorted(list(stats["emotions"]), key=lambda x: x.value)
            stats["voice_ids"] = sorted(list(stats["voice_ids"]))
        
        return speaker_stats
    
    def is_successful(self) -> bool:
        """
        判断分析是否成功
        
        Returns:
            bool: 分析是否成功
        """
        return (
            self.segments is not None 
            and len(self.segments) > 0 
            and self.total_segments > 0
            and self.average_confidence > 0.0
        )
    
    def get_quality_score(self) -> float:
        """
        获取分析质量评分
        
        Returns:
            float: 质量评分 (0.0-1.0)
        """
        if not self.segments:
            return 0.0
        
        # 基础分数：平均置信度
        base_score = self.average_confidence
        
        # 奖励分数：有说话人标识的对话片段比例
        dialogue_segments = self.get_dialogue_segments()
        if dialogue_segments:
            speaker_ratio = sum(1 for segment in dialogue_segments if segment.has_speaker()) / len(dialogue_segments)
            base_score += speaker_ratio * 0.1
        
        # 奖励分数：有情感标识的片段比例
        emotion_ratio = sum(1 for segment in self.segments if segment.emotion) / len(self.segments)
        base_score += emotion_ratio * 0.1
        
        # 惩罚分数：回退策略使用比例
        if self.total_segments > 0:
            fallback_ratio = self.fallback_count / self.total_segments
            base_score -= fallback_ratio * 0.2
        
        return max(0.0, min(1.0, base_score))
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式
        
        Returns:
            Dict[str, Any]: 字典格式的分析结果
        """
        return {
            "segments": [segment.to_dict() if hasattr(segment, 'to_dict') else segment.model_dump() for segment in self.segments],
            "original_text": self.original_text,
            "total_segments": self.total_segments,
            "dialogue_count": self.dialogue_count,
            "narration_count": self.narration_count,
            "speakers_detected": self.speakers_detected,
            "emotions_detected": [emotion.value for emotion in self.emotions_detected],
            "voice_ids_assigned": self.voice_ids_assigned,
            "total_processing_time": self.total_processing_time,
            "average_confidence": self.average_confidence,
            "fallback_count": self.fallback_count,
            "analysis_metadata": self.analysis_metadata,
            "context_used": self.context_used,
            "llm_calls_made": self.llm_calls_made,
            "created_at": self.created_at.isoformat(),
            "analysis_version": self.analysis_version,
            "statistics_summary": self.get_statistics_summary(),
            "quality_score": self.get_quality_score()
        }
    
    def __str__(self) -> str:
        """字符串表示"""
        return (
            f"AnalysisResult(segments={self.total_segments}, "
            f"dialogue={self.dialogue_count}, "
            f"narration={self.narration_count}, "
            f"speakers={len(self.speakers_detected)}, "
            f"confidence={self.average_confidence:.2f})"
        )
    
    def __repr__(self) -> str:
        """对象表示"""
        return f"AnalysisResult(total_segments={self.total_segments}, average_confidence={self.average_confidence:.2f})"
    
    def model_post_init(self, __context) -> None:
        """
        模型初始化后的处理
        自动更新统计信息
        """
        # 只有在没有明确设置average_confidence时才自动更新
        if self.average_confidence == 0.0 and self.segments:
            self.update_statistics()