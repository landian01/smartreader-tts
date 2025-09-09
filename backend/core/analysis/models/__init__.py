# -*- coding: utf-8 -*-
"""
Data Models Module
数据模型定义模块
"""

from .text_segment import TextSegment, SegmentType
from .speaker import Speaker, VoiceCharacteristicType
from .analysis_result import AnalysisResult

__all__ = [
    'TextSegment',
    'SegmentType', 
    'Speaker',
    'VoiceCharacteristicType',
    'AnalysisResult'
]