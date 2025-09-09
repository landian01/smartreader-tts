# -*- coding: utf-8 -*-
"""
Context Data Models
上下文数据模型，包含对话上下文和角色状态管理
"""

from typing import List, Optional, Dict, Any, Set
from pydantic import BaseModel, Field, field_validator
from datetime import datetime, timedelta
from enum import Enum
from .text_segment import TextSegment, SegmentType, EmotionType
from .speaker import Speaker, GenderType, AgeGroup, VoiceCharacteristicType


class ContextScope(str, Enum):
    """上下文作用域枚举"""
    SESSION = "session"          # 会话级别
    CHAPTER = "chapter"          # 章节级别
    SCENE = "scene"              # 场景级别
    PARAGRAPH = "paragraph"      # 段落级别
    DIALOGUE = "dialogue"        # 对话级别


class SpeakerContext(BaseModel):
    """说话人上下文模型"""
    speaker: Speaker = Field(..., description="说话人信息")
    
    # 对话统计
    total_dialogues: int = Field(0, description="总对话数", ge=0)
    recent_dialogues: List[TextSegment] = Field(default_factory=list, description="最近的对话片段")
    
    # 情感状态
    emotion_history: List[EmotionType] = Field(default_factory=list, description="情感历史")
    current_emotion: Optional[EmotionType] = Field(None, description="当前情感")
    emotion_trend: Dict[str, float] = Field(default_factory=dict, description="情感趋势")
    
    # 对话模式
    dialogue_patterns: Dict[str, int] = Field(default_factory=dict, description="对话模式统计")
    preferred_voice_ids: Dict[str, int] = Field(default_factory=dict, description="偏好的音色ID统计")
    
    # 时间信息
    first_appearance: Optional[datetime] = Field(None, description="首次出现时间")
    last_appearance: Optional[datetime] = Field(None, description="最后出现时间")
    activity_span: Optional[timedelta] = Field(None, description="活跃时间跨度")
    
    # 上下文关系
    related_speakers: Set[str] = Field(default_factory=set, description="相关的说话人")
    dialogue_frequency: float = Field(0.0, description="对话频率（对话数/分钟）", ge=0.0)
    
    # 元数据
    metadata: Dict[str, Any] = Field(default_factory=dict, description="额外元数据")
    
    @field_validator('recent_dialogues')
    @classmethod
    def validate_recent_dialogues(cls, v: List[TextSegment]) -> List[TextSegment]:
        """验证最近对话列表"""
        # 限制最近对话数量
        max_recent = 10
        if len(v) > max_recent:
            return v[-max_recent:]
        return v
    
    @field_validator('emotion_history')
    @classmethod
    def validate_emotion_history(cls, v: List[EmotionType]) -> List[EmotionType]:
        """验证情感历史"""
        # 限制情感历史数量
        max_history = 20
        if len(v) > max_history:
            return v[-max_history:]
        return v
    
    def add_dialogue(self, segment: TextSegment) -> None:
        """
        添加对话片段
        
        Args:
            segment: 对话片段
        """
        if not segment.is_dialogue():
            return
        
        # 更新对话统计
        self.total_dialogues += 1
        
        # 更新最近对话
        self.recent_dialogues.append(segment)
        if len(self.recent_dialogues) > 10:
            self.recent_dialogues.pop(0)
        
        # 更新情感历史
        if segment.emotion:
            self.emotion_history.append(segment.emotion)
            self.current_emotion = segment.emotion
            if len(self.emotion_history) > 20:
                self.emotion_history.pop(0)
        
        # 更新对话模式
        dialogue_key = self._get_dialogue_pattern_key(segment)
        self.dialogue_patterns[dialogue_key] = self.dialogue_patterns.get(dialogue_key, 0) + 1
        
        # 更新音色偏好
        if segment.voice_id:
            self.preferred_voice_ids[segment.voice_id] = self.preferred_voice_ids.get(segment.voice_id, 0) + 1
        
        # 更新时间信息
        now = datetime.now()
        if self.first_appearance is None:
            self.first_appearance = now
        self.last_appearance = now
        
        # 更新活动时间跨度
        if self.first_appearance:
            self.activity_span = self.last_appearance - self.first_appearance
        
        # 更新对话频率
        if self.activity_span and self.activity_span.total_seconds() > 0:
            minutes = self.activity_span.total_seconds() / 60
            self.dialogue_frequency = self.total_dialogues / minutes
    
    def _get_dialogue_pattern_key(self, segment: TextSegment) -> str:
        """
        获取对话模式键
        
        Args:
            segment: 对话片段
            
        Returns:
            str: 对话模式键
        """
        pattern_parts = []
        
        # 情感类型
        if segment.emotion:
            pattern_parts.append(f"emotion:{segment.emotion.value}")
        
        # 对话长度
        text_length = len(segment.text)
        if text_length < 20:
            pattern_parts.append("length:short")
        elif text_length < 50:
            pattern_parts.append("length:medium")
        else:
            pattern_parts.append("length:long")
        
        # 是否有提问
        if '?' in segment.text:
            pattern_parts.append("type:question")
        elif '!' in segment.text:
            pattern_parts.append("type:exclamation")
        else:
            pattern_parts.append("type:statement")
        
        return "|".join(pattern_parts)
    
    def get_dominant_emotion(self) -> Optional[EmotionType]:
        """
        获取主导情感
        
        Returns:
            Optional[EmotionType]: 主导情感
        """
        if not self.emotion_history:
            return None
        
        # 统计情感频率
        emotion_counts = {}
        for emotion in self.emotion_history:
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
        
        # 返回频率最高的情感
        return max(emotion_counts, key=emotion_counts.get)
    
    def get_preferred_voice_id(self) -> Optional[str]:
        """
        获取偏好的音色ID
        
        Returns:
            Optional[str]: 偏好的音色ID
        """
        if not self.preferred_voice_ids:
            return None
        
        # 返回使用频率最高的音色ID
        return max(self.preferred_voice_ids, key=self.preferred_voice_ids.get)
    
    def get_dialogue_style_summary(self) -> Dict[str, Any]:
        """
        获取对话风格摘要
        
        Returns:
            Dict[str, Any]: 对话风格摘要
        """
        return {
            "total_dialogues": self.total_dialogues,
            "dominant_emotion": self.get_dominant_emotion().value if self.get_dominant_emotion() else None,
            "preferred_voice_id": self.get_preferred_voice_id(),
            "dialogue_frequency": self.dialogue_frequency,
            "common_patterns": dict(sorted(self.dialogue_patterns.items(), key=lambda x: x[1], reverse=True)[:5]),
            "activity_span_minutes": self.activity_span.total_seconds() / 60 if self.activity_span else 0
        }
    
    def update_related_speakers(self, speaker_name: str) -> None:
        """
        更新相关说话人
        
        Args:
            speaker_name: 相关说话人名称
        """
        if speaker_name and speaker_name != self.speaker.name:
            self.related_speakers.add(speaker_name)
    
    def is_active(self, timeout_minutes: int = 30) -> bool:
        """
        判断说话人是否活跃
        
        Args:
            timeout_minutes: 超时时间（分钟）
            
        Returns:
            bool: 是否活跃
        """
        if not self.last_appearance:
            return False
        
        timeout = timedelta(minutes=timeout_minutes)
        return datetime.now() - self.last_appearance < timeout
    
    def merge_context(self, other: 'SpeakerContext') -> None:
        """
        合并另一个上下文
        
        Args:
            other: 另一个说话人上下文
        """
        if other.speaker.name != self.speaker.name:
            return
        
        # 合并对话统计
        self.total_dialogues += other.total_dialogues
        
        # 合并最近对话
        for dialogue in other.recent_dialogues:
            if dialogue not in self.recent_dialogues:
                self.recent_dialogues.append(dialogue)
        
        # 限制最近对话数量
        if len(self.recent_dialogues) > 10:
            self.recent_dialogues = self.recent_dialogues[-10:]
        
        # 合并情感历史
        for emotion in other.emotion_history:
            if emotion not in self.emotion_history:
                self.emotion_history.append(emotion)
        
        # 限制情感历史数量
        if len(self.emotion_history) > 20:
            self.emotion_history = self.emotion_history[-20:]
        
        # 合并对话模式
        for pattern, count in other.dialogue_patterns.items():
            self.dialogue_patterns[pattern] = self.dialogue_patterns.get(pattern, 0) + count
        
        # 合并音色偏好
        for voice_id, count in other.preferred_voice_ids.items():
            self.preferred_voice_ids[voice_id] = self.preferred_voice_ids.get(voice_id, 0) + count
        
        # 合并相关说话人
        self.related_speakers.update(other.related_speakers)
        
        # 合并元数据
        self.metadata.update(other.metadata)
        
        # 更新时间信息
        if other.first_appearance and (self.first_appearance is None or other.first_appearance < self.first_appearance):
            self.first_appearance = other.first_appearance
        
        if other.last_appearance and (self.last_appearance is None or other.last_appearance > self.last_appearance):
            self.last_appearance = other.last_appearance
        
        # 重新计算活动时间跨度和对话频率
        if self.first_appearance and self.last_appearance:
            self.activity_span = self.last_appearance - self.first_appearance
            if self.activity_span.total_seconds() > 0:
                minutes = self.activity_span.total_seconds() / 60
                self.dialogue_frequency = self.total_dialogues / minutes


class DialogueContext(BaseModel):
    """对话上下文模型"""
    context_id: str = Field(..., description="上下文唯一标识")
    scope: ContextScope = Field(..., description="上下文作用域")
    
    # 基础信息
    title: Optional[str] = Field(None, description="上下文标题")
    description: Optional[str] = Field(None, description="上下文描述")
    
    # 时间信息
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
    expires_at: Optional[datetime] = Field(None, description="过期时间")
    
    # 文本片段
    segments: List[TextSegment] = Field(default_factory=list, description="文本片段列表")
    total_segments: int = Field(0, description="总片段数", ge=0)
    
    # 说话人上下文
    speaker_contexts: Dict[str, SpeakerContext] = Field(default_factory=dict, description="说话人上下文映射")
    
    # 上下文状态
    current_speaker: Optional[str] = Field(None, description="当前说话人")
    conversation_flow: List[str] = Field(default_factory=list, description="对话流程（说话人顺序）")
    
    # 上下文特征
    dominant_emotion: Optional[EmotionType] = Field(None, description="主导情感")
    emotion_distribution: Dict[str, int] = Field(default_factory=dict, description="情感分布")
    topic_keywords: Set[str] = Field(default_factory=set, description="主题关键词")
    
    # 统计信息
    dialogue_count: int = Field(0, description="对话片段数", ge=0)
    narration_count: int = Field(0, description="旁白片段数", ge=0)
    unique_speakers: int = Field(0, description="唯一说话人数", ge=0)
    
    # 元数据
    metadata: Dict[str, Any] = Field(default_factory=dict, description="额外元数据")
    
    @field_validator('segments')
    @classmethod
    def validate_segments(cls, v: List[TextSegment]) -> List[TextSegment]:
        """验证文本片段列表"""
        # 限制片段数量
        max_segments = 1000
        if len(v) > max_segments:
            return v[-max_segments:]
        return v
    
    @field_validator('conversation_flow')
    @classmethod
    def validate_conversation_flow(cls, v: List[str]) -> List[str]:
        """验证对话流程"""
        # 限制对话流程长度
        max_flow = 100
        if len(v) > max_flow:
            return v[-max_flow:]
        return v
    
    def add_segment(self, segment: TextSegment) -> None:
        """
        添加文本片段
        
        Args:
            segment: 文本片段
        """
        # 添加到片段列表
        self.segments.append(segment)
        self.total_segments += 1
        
        # 更新统计信息
        if segment.is_dialogue():
            self.dialogue_count += 1
            
            # 更新对话流程
            if segment.speaker:
                self.conversation_flow.append(segment.speaker)
                if len(self.conversation_flow) > 100:
                    self.conversation_flow.pop(0)
                
                # 更新当前说话人
                self.current_speaker = segment.speaker
                
                # 更新说话人上下文
                self._update_speaker_context(segment)
                
                # 更新相关说话人关系
                self._update_speaker_relationships(segment.speaker)
        else:
            self.narration_count += 1
        
        # 更新情感分布
        if segment.emotion:
            emotion_key = segment.emotion.value
            self.emotion_distribution[emotion_key] = self.emotion_distribution.get(emotion_key, 0) + 1
        
        # 更新主导情感
        if self.emotion_distribution:
            self.dominant_emotion = EmotionType(max(self.emotion_distribution, key=self.emotion_distribution.get))
        
        # 更新唯一说话人数
        self.unique_speakers = len(self.speaker_contexts)
        
        # 更新时间戳
        self.updated_at = datetime.now()
    
    def _update_speaker_context(self, segment: TextSegment) -> None:
        """
        更新说话人上下文
        
        Args:
            segment: 对话片段
        """
        if not segment.speaker:
            return
        
        speaker_name = segment.speaker
        
        # 创建或获取说话人上下文
        if speaker_name not in self.speaker_contexts:
            # 创建说话人信息
            speaker_info = Speaker(name=speaker_name)
            self.speaker_contexts[speaker_name] = SpeakerContext(speaker=speaker_info)
        
        # 更新说话人上下文
        self.speaker_contexts[speaker_name].add_dialogue(segment)
    
    def _update_speaker_relationships(self, current_speaker: str) -> None:
        """
        更新说话人关系
        
        Args:
            current_speaker: 当前说话人
        """
        if len(self.conversation_flow) < 2:
            return
        
        # 获取前一个说话人
        previous_speaker = self.conversation_flow[-2]
        if previous_speaker != current_speaker:
            # 更新当前说话人的相关说话人
            if current_speaker in self.speaker_contexts:
                self.speaker_contexts[current_speaker].update_related_speakers(previous_speaker)
            
            # 更新前一个说话人的相关说话人
            if previous_speaker in self.speaker_contexts:
                self.speaker_contexts[previous_speaker].update_related_speakers(current_speaker)
    
    def get_speaker_context(self, speaker_name: str) -> Optional[SpeakerContext]:
        """
        获取说话人上下文
        
        Args:
            speaker_name: 说话人名称
            
        Returns:
            Optional[SpeakerContext]: 说话人上下文
        """
        return self.speaker_contexts.get(speaker_name)
    
    def get_active_speakers(self, timeout_minutes: int = 30) -> List[str]:
        """
        获取活跃说话人列表
        
        Args:
            timeout_minutes: 超时时间（分钟）
            
        Returns:
            List[str]: 活跃说话人列表
        """
        active_speakers = []
        for speaker_name, context in self.speaker_contexts.items():
            if context.is_active(timeout_minutes):
                active_speakers.append(speaker_name)
        return active_speakers
    
    def get_conversation_summary(self) -> Dict[str, Any]:
        """
        获取对话摘要
        
        Returns:
            Dict[str, Any]: 对话摘要
        """
        return {
            "context_id": self.context_id,
            "scope": self.scope.value,
            "total_segments": self.total_segments,
            "dialogue_count": self.dialogue_count,
            "narration_count": self.narration_count,
            "unique_speakers": self.unique_speakers,
            "dominant_emotion": self.dominant_emotion.value if self.dominant_emotion else None,
            "current_speaker": self.current_speaker,
            "active_speakers": self.get_active_speakers(),
            "conversation_flow_length": len(self.conversation_flow),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "is_expired": self.is_expired()
        }
    
    def get_speaker_summaries(self) -> Dict[str, Dict[str, Any]]:
        """
        获取说话人摘要
        
        Returns:
            Dict[str, Dict[str, Any]]: 说话人摘要
        """
        summaries = {}
        for speaker_name, context in self.speaker_contexts.items():
            summaries[speaker_name] = {
                "speaker_info": context.speaker.to_dict(),
                "dialogue_style": context.get_dialogue_style_summary(),
                "is_active": context.is_active(),
                "related_speakers": list(context.related_speakers)
            }
        return summaries
    
    def merge_context(self, other: 'DialogueContext') -> None:
        """
        合并另一个对话上下文
        
        Args:
            other: 另一个对话上下文
        """
        # 合并文本片段
        for segment in other.segments:
            if segment not in self.segments:
                self.add_segment(segment)
        
        # 合并说话人上下文
        for speaker_name, other_context in other.speaker_contexts.items():
            if speaker_name in self.speaker_contexts:
                self.speaker_contexts[speaker_name].merge_context(other_context)
            else:
                self.speaker_contexts[speaker_name] = other_context
        
        # 合并主题关键词
        self.topic_keywords.update(other.topic_keywords)
        
        # 合并元数据
        self.metadata.update(other.metadata)
        
        # 更新时间信息
        if other.created_at < self.created_at:
            self.created_at = other.created_at
        
        self.updated_at = datetime.now()
    
    def is_expired(self) -> bool:
        """
        判断上下文是否过期
        
        Returns:
            bool: 是否过期
        """
        if not self.expires_at:
            return False
        
        return datetime.now() > self.expires_at
    
    def set_expiry(self, timeout_minutes: int) -> None:
        """
        设置过期时间
        
        Args:
            timeout_minutes: 超时时间（分钟）
        """
        self.expires_at = datetime.now() + timedelta(minutes=timeout_minutes)
    
    def clear_expired_data(self, timeout_minutes: int = 60) -> None:
        """
        清理过期数据
        
        Args:
            timeout_minutes: 超时时间（分钟）
        """
        # 清理不活跃的说话人上下文
        inactive_speakers = []
        for speaker_name, context in self.speaker_contexts.items():
            if not context.is_active(timeout_minutes):
                inactive_speakers.append(speaker_name)
        
        for speaker_name in inactive_speakers:
            del self.speaker_contexts[speaker_name]
        
        # 更新唯一说话人数
        self.unique_speakers = len(self.speaker_contexts)
        
        # 更新时间戳
        self.updated_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式
        
        Returns:
            Dict[str, Any]: 字典格式的对话上下文
        """
        return {
            "context_id": self.context_id,
            "scope": self.scope.value,
            "title": self.title,
            "description": self.description,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "total_segments": self.total_segments,
            "dialogue_count": self.dialogue_count,
            "narration_count": self.narration_count,
            "unique_speakers": self.unique_speakers,
            "current_speaker": self.current_speaker,
            "dominant_emotion": self.dominant_emotion.value if self.dominant_emotion else None,
            "emotion_distribution": self.emotion_distribution,
            "topic_keywords": list(self.topic_keywords),
            "conversation_flow": self.conversation_flow,
            "speaker_summaries": self.get_speaker_summaries(),
            "metadata": self.metadata
        }
    
    def __str__(self) -> str:
        """字符串表示"""
        return f"DialogueContext(id={self.context_id}, scope={self.scope.value}, segments={self.total_segments}, speakers={self.unique_speakers})"
    
    def __repr__(self) -> str:
        """对象表示"""
        return f"DialogueContext(context_id='{self.context_id}', scope={self.scope}, total_segments={self.total_segments})"