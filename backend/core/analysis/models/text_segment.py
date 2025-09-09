# -*- coding: utf-8 -*-
"""
Text Segment Data Model
文本片段数据模型，包含文本内容和说话人信息
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum

try:
    from pydantic import field_validator
except ImportError:
    # 兼容旧版本pydantic
    from pydantic import validator as field_validator


class SegmentType(Enum):
    """文本片段类型枚举"""
    NARRATION = "narration"  # 旁白
    DIALOGUE = "dialogue"    # 对话
    UNKNOWN = "unknown"      # 未知类型


class EmotionType(Enum):
    """情感类型枚举"""
    NEUTRAL = "neutral"      # 中性
    HAPPY = "happy"          # 高兴
    SAD = "sad"              # 悲伤
    ANGRY = "angry"          # 愤怒
    EXCITED = "excited"      # 兴奋
    CALM = "calm"            # 平静
    SURPRISED = "surprised"  # 惊讶
    FEARFUL = "fearful"      # 恐惧
    UNKNOWN = "unknown"      # 未知情感


class TextSegment(BaseModel):
    """统一的文本片段模型"""
    text: str = Field(..., description="文本内容", min_length=1)
    type: SegmentType = Field(..., description="片段类型")
    speaker: Optional[str] = Field(None, description="说话人名称，仅对话类型需要")
    emotion: Optional[EmotionType] = Field(None, description="情感类型")
    voice_id: Optional[str] = Field(None, description="分配的音色ID")
    confidence: float = Field(1.0, description="识别置信度 (0.0-1.0)", ge=0.0, le=1.0)
    index: int = Field(0, description="在原文中的索引位置", ge=0)
    
    # 分析过程中的中间数据
    raw_analysis: Optional[Dict[str, Any]] = Field(None, description="原始分析结果")
    processing_time: Optional[float] = Field(None, description="处理耗时（秒）", ge=0.0)
    
    @field_validator('speaker')
    @classmethod
    def validate_speaker_for_dialogue(cls, v: Optional[str]) -> Optional[str]:
        """
        验证说话人字段，去除首尾空白
        
        Args:
            v: 说话人名称
            
        Returns:
            Optional[str]: 处理后的说话人名称
        """
        if v is not None:
            cleaned_speaker = v.strip()
            return cleaned_speaker if cleaned_speaker else None
        
        return v
    
    @field_validator('text')
    @classmethod
    def validate_text_content(cls, v: str) -> str:
        """
        验证文本内容
        
        Args:
            v: 文本内容
            
        Returns:
            str: 处理后的文本内容
        """
        if not v or not v.strip():
            raise ValueError("文本内容不能为空")
        
        return v.strip()
    
    def to_context_string(self) -> str:
        """
        将 TextSegment 对象转换为上下文字符串格式
        用于传递给 LLM 的历史片段信息
        
        Returns:
            str: 格式化的上下文字符串
        """
        try:
            # 处理对话类型
            if self.type == SegmentType.DIALOGUE:
                speaker_name = self.speaker if self.speaker and self.speaker.strip() else "未知"
                return f"{self.text} (说话人: {speaker_name})"
            
            # 处理旁白类型
            elif self.type == SegmentType.NARRATION:
                return self.text  # 旁白不需要额外标注类型
            
            # 处理未知类型
            elif self.type == SegmentType.UNKNOWN:
                return f"{self.text} (类型: 未知)"
            
            # 处理其他类型的降级策略
            else:
                type_name = self.type.value if hasattr(self.type, 'value') else str(self.type)
                return f"{self.text} (类型: {type_name})"
                
        except Exception as e:
            # 异常处理：返回基本格式
            return f"{self.text} (格式化失败: {str(e)})"
    
    def is_dialogue(self) -> bool:
        """判断是否为对话片段"""
        return self.type == SegmentType.DIALOGUE
    
    def is_narration(self) -> bool:
        """判断是否为旁白片段"""
        return self.type == SegmentType.NARRATION
    
    def has_speaker(self) -> bool:
        """判断是否有说话人信息"""
        return bool(self.speaker and self.speaker.strip())
    
    def get_speaker_name(self) -> str:
        """获取说话人名称，如果没有则返回默认值"""
        return self.speaker.strip() if self.speaker and self.speaker.strip() else "未知说话人"
    
    def get_emotion_name(self) -> str:
        """获取情感名称，如果没有则返回默认值"""
        return self.emotion.value if self.emotion else "未知情感"
    
    def __str__(self) -> str:
        """字符串表示"""
        speaker_info = f" (说话人: {self.speaker})" if self.has_speaker() else ""
        emotion_info = f" (情感: {self.get_emotion_name()})" if self.emotion else ""
        return f"[{self.type.value}]{speaker_info}{emotion_info}: {self.text}"
    
    def __repr__(self) -> str:
        """对象表示"""
        return f"TextSegment(type={self.type.value}, speaker={self.speaker}, text='{self.text[:50]}...')"
    
    def model_post_init(self, __context) -> None:
        """
        模型初始化后的处理
        确保对话类型有说话人
        """
        # 如果是对话类型但没有说话人，设置为默认说话人
        if self.type == SegmentType.DIALOGUE and (not self.speaker or not self.speaker.strip()):
            self.speaker = "未知说话人"