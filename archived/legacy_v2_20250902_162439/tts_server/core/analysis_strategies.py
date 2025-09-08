# -*- coding: utf-8 -*-
"""
分析策略定义
定义文本分析的策略枚举和基础接口
"""

from enum import Enum
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, validator # 导入Pydantic的BaseModel和validator
from tts_server.core.data_models import TextSegment, ContextInfo, AnalysisConfig # 从data_models导入AnalysisConfig


class AnalysisStrategy(Enum):
    """分析策略枚举"""
    RULE_ONLY = "rule_only"          # 仅使用基于规则的分析
    ADVANCED_RULE = "advanced_rule"  # 使用高级规则分析器（voice_map + 智能匹配）
    LLM_ONLY = "llm_only"            # 仅使用基于LLM的分析
    AUTO = "auto"                    # 自动选择，根据配置和可用性决定


class AnalysisMode(Enum):
    """分析模式枚举"""
    SINGLE_SEGMENT = "single"     # 单片段分析模式


# 移除旧的 AnalysisResult 类定义，改用 data_models.AnalysisResult


class BaseAnalyzer(ABC):
    """分析器基类"""
    
    @abstractmethod
    async def analyze_segments(self, 
                             segments: List[TextSegment], 
                             context: Optional[ContextInfo] = None) -> "AnalysisResult": # 使用字符串字面量避免循环导入
        """分析文本片段
        
        Args:
            segments: 待分析的文本片段列表
            context: 上下文信息
            
        Returns:
            分析结果
        """
        pass
    
    @abstractmethod
    def get_strategy_name(self) -> str:
        """获取分析器策略名称"""
        pass
    
    @abstractmethod
    def get_capabilities(self) -> List["AnalyzerCapability"]:
        """获取分析器能力"""
        pass

# AnalysisConfig类已从data_models模块导入，删除此处的定义

# 为了避免循环导入，将 AnalysisResult 的类型提示移到 data_models.py
# from data_models import AnalysisResult # 这行会导致循环导入，已移除
    
    @abstractmethod
    def get_strategy_name(self) -> str:
        """获取分析器策略名称"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """检查分析器是否可用"""
        pass


class AnalyzerCapability:
    """分析器能力描述"""
    
    def __init__(self, 
                 supports_speaker_recognition: bool = False,
                 supports_emotion_analysis: bool = False,
                 supports_narration_style: bool = False,
                 supports_context_awareness: bool = False,
                 supports_batch_processing: bool = False,
                 max_segments_per_batch: int = 10,
                 available: bool = True):
        self.supports_speaker_recognition = supports_speaker_recognition
        self.supports_emotion_analysis = supports_emotion_analysis
        self.supports_narration_style = supports_narration_style
        self.supports_context_awareness = supports_context_awareness
        self.supports_batch_processing = supports_batch_processing
        self.max_segments_per_batch = max_segments_per_batch
        self.available = available