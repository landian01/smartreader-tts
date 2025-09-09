# -*- coding: utf-8 -*-
"""
Speaker Data Model
说话人数据模型，包含角色特征和音色映射信息
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class VoiceCharacteristicType(str, Enum):
    """音色特点类型枚举"""
    GENTLE = "温柔"
    LIVELY = "活泼"
    STEADY = "沉稳"
    CLEAR = "清脆"
    DEEP = "低沉"
    SWEET = "甜美"
    STRONG = "强势"
    MATURE = "成熟"
    YOUNG = "青涩"
    UNKNOWN = "未知"


class GenderType(str, Enum):
    """性别类型枚举"""
    MALE = "男"
    FEMALE = "女"
    UNKNOWN = "未知"


class AgeGroup(str, Enum):
    """年龄段枚举"""
    CHILD = "儿童"
    TEENAGER = "少年"
    YOUNG_ADULT = "青年"
    MIDDLE_AGED = "中年"
    ELDERLY = "老年"
    UNKNOWN = "未知"


class Speaker(BaseModel):
    """说话人详细信息模型"""
    name: str = Field(..., description="说话人姓名", min_length=1)
    gender: Optional[GenderType] = Field(None, description="性别")
    age_group: Optional[AgeGroup] = Field(None, description="年龄段")
    voice_characteristic: Optional[VoiceCharacteristicType] = Field(None, description="音色特点")
    personality: Optional[List[str]] = Field(None, description="性格特点")
    confidence: float = Field(1.0, description="识别置信度", ge=0.0, le=1.0)
    
    # 音色映射信息
    voice_id: Optional[str] = Field(None, description="分配的音色ID")
    emotion_mapping: Optional[Dict[str, str]] = Field(None, description="情感到音色的映射")
    
    # 角色描述
    description: Optional[str] = Field(None, description="角色描述")
    role_type: Optional[str] = Field(None, description="角色类型（主角、配角等）")
    
    # 元数据
    metadata: Dict[str, Any] = Field(default_factory=dict, description="额外元数据")
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        """
        验证说话人姓名
        
        Args:
            v: 说话人姓名
            
        Returns:
            str: 处理后的姓名
        """
        if not v or not v.strip():
            raise ValueError("说话人姓名不能为空")
        
        return v.strip()
    
    def model_post_init(self, __context) -> None:
        """
        模型初始化后的处理
        """
        # 清理姓名
        if self.name:
            self.name = self.name.strip()
    
    @field_validator('personality')
    @classmethod
    def validate_personality(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """
        验证性格特点列表
        
        Args:
            v: 性格特点列表
            
        Returns:
            Optional[List[str]]: 处理后的性格特点列表
        """
        if v is None:
            return None
        
        # 过滤空字符串和重复项
        cleaned_personality = []
        seen = set()
        
        for trait in v:
            if trait and trait.strip():
                cleaned_trait = trait.strip()
                if cleaned_trait not in seen:
                    cleaned_personality.append(cleaned_trait)
                    seen.add(cleaned_trait)
        
        return cleaned_personality if cleaned_personality else None
    
    @field_validator('emotion_mapping')
    @classmethod
    def validate_emotion_mapping(cls, v: Optional[Dict[str, str]]) -> Optional[Dict[str, str]]:
        """
        验证情感映射字典
        
        Args:
            v: 情感映射字典
            
        Returns:
            Optional[Dict[str, str]]: 处理后的情感映射字典
        """
        if v is None:
            return None
        
        # 过滤空键值
        cleaned_mapping = {}
        for emotion, voice_id in v.items():
            if emotion and emotion.strip() and voice_id and voice_id.strip():
                cleaned_mapping[emotion.strip()] = voice_id.strip()
        
        return cleaned_mapping if cleaned_mapping else None
    
    def get_voice_id_for_emotion(self, emotion: str) -> Optional[str]:
        """
        根据情感获取对应的音色ID
        
        Args:
            emotion: 情感类型
            
        Returns:
            Optional[str]: 音色ID，如果没有映射则返回默认音色ID
        """
        if not self.emotion_mapping or not emotion:
            return self.voice_id
        
        return self.emotion_mapping.get(emotion, self.voice_id)
    
    def add_personality_trait(self, trait: str) -> None:
        """
        添加性格特点
        
        Args:
            trait: 性格特点
        """
        if not trait or not trait.strip():
            return
        
        if self.personality is None:
            self.personality = []
        
        cleaned_trait = trait.strip()
        if cleaned_trait not in self.personality:
            self.personality.append(cleaned_trait)
    
    def remove_personality_trait(self, trait: str) -> None:
        """
        移除性格特点
        
        Args:
            trait: 要移除的性格特点
        """
        if not self.personality or not trait:
            return
        
        cleaned_trait = trait.strip()
        if cleaned_trait in self.personality:
            self.personality.remove(cleaned_trait)
        
        # 如果性格特点列表为空，设置为None
        if not self.personality:
            self.personality = None
    
    def set_emotion_mapping(self, emotion: str, voice_id: str) -> None:
        """
        设置情感映射
        
        Args:
            emotion: 情感类型
            voice_id: 音色ID
        """
        if not emotion or not emotion.strip() or not voice_id or not voice_id.strip():
            return
        
        if self.emotion_mapping is None:
            self.emotion_mapping = {}
        
        self.emotion_mapping[emotion.strip()] = voice_id.strip()
    
    def get_gender_name(self) -> str:
        """获取性别名称"""
        return self.gender.value if self.gender else "未知"
    
    def get_age_group_name(self) -> str:
        """获取年龄段名称"""
        return self.age_group.value if self.age_group else "未知"
    
    def get_voice_characteristic_name(self) -> str:
        """获取音色特点名称"""
        return self.voice_characteristic.value if self.voice_characteristic else "未知"
    
    def get_personality_string(self) -> str:
        """获取性格特点字符串"""
        if not self.personality:
            return ""
        return "、".join(self.personality)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式
        
        Returns:
            Dict[str, Any]: 字典格式的说话人信息
        """
        return {
            "name": self.name,
            "gender": self.get_gender_name(),
            "age_group": self.get_age_group_name(),
            "voice_characteristic": self.get_voice_characteristic_name(),
            "personality": self.personality,
            "confidence": self.confidence,
            "voice_id": self.voice_id,
            "emotion_mapping": self.emotion_mapping,
            "description": self.description,
            "role_type": self.role_type,
            "metadata": self.metadata
        }
    
    def __str__(self) -> str:
        """字符串表示"""
        gender_info = f", 性别: {self.get_gender_name()}" if self.gender else ""
        age_info = f", 年龄: {self.get_age_group_name()}" if self.age_group else ""
        voice_info = f", 音色: {self.get_voice_characteristic_name()}" if self.voice_characteristic else ""
        personality_info = f", 性格: {self.get_personality_string()}" if self.personality else ""
        
        return f"说话人: {self.name}{gender_info}{age_info}{voice_info}{personality_info}"
    
    def __repr__(self) -> str:
        """对象表示"""
        return f"Speaker(name='{self.name}', gender={self.gender}, voice_characteristic={self.voice_characteristic})"