# -*- coding: utf-8 -*-
"""
Data Models Module
数据模型定义模块
"""

from .text_segment import TextSegment, SegmentType, EmotionType
from .speaker import Speaker, VoiceCharacteristicType, GenderType, AgeGroup
from .analysis_result import AnalysisResult

__all__ = [
    'TextSegment',
    'SegmentType',
    'EmotionType',
    'Speaker',
    'VoiceCharacteristicType',
    'GenderType',
    'AgeGroup',
    'AnalysisResult'
]