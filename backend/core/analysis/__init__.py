# -*- coding: utf-8 -*-
"""
Text Analysis Module
智能文本分析模块
"""

from .preprocessor import (
    TextPreprocessor,
    PreprocessingConfig,
    TextFeatures,
    TextFormat,
    TextType
)
from .preprocessing_config import (
    PreprocessingConfigManager,
    create_default_config,
    load_config_from_file,
    save_config_to_file
)
from .rule_analyzer import (
    RuleAnalyzer,
    RuleAnalyzerConfig
)
from .rule_engine import (
    RuleEngine,
    RuleEngineConfig,
    RuleMatch
)
from .context_manager import (
    ContextManager,
    ContextManagerConfig
)
from .coordinator import (
    AnalysisCoordinator,
    CoordinatorConfig,
    AnalysisStrategy,
    AnalysisMode,
    AnalysisMetrics
)
from .text_analyzer import (
    UnifiedTextAnalyzer,
    TextAnalyzerConfig,
    AnalysisPriority
)
from .models.context_models import (
    DialogueContext,
    SpeakerContext,
    ContextScope
)
from .models.text_segment import (
    TextSegment,
    SegmentType,
    EmotionType
)
from .models.speaker import (
    Speaker,
    GenderType,
    AgeGroup,
    VoiceCharacteristicType
)
from .models.analysis_result import (
    AnalysisResult
)

__all__ = [
    # 预处理器
    'TextPreprocessor',
    'PreprocessingConfig',
    'TextFeatures',
    'TextFormat',
    'TextType',
    'PreprocessingConfigManager',
    'create_default_config',
    'load_config_from_file',
    'save_config_to_file',
    
    # 规则分析器
    'RuleAnalyzer',
    'RuleAnalyzerConfig',
    'RuleEngine',
    'RuleEngineConfig',
    'RuleMatch',
    
    # 上下文管理器
    'ContextManager',
    'ContextManagerConfig',
    
    # 分析协调器
    'AnalysisCoordinator',
    'CoordinatorConfig',
    'AnalysisStrategy',
    'AnalysisMode',
    'AnalysisMetrics',
    
    # 统一文本分析器
    'UnifiedTextAnalyzer',
    'TextAnalyzerConfig',
    'AnalysisPriority',
    
    # 数据模型
    'DialogueContext',
    'SpeakerContext',
    'ContextScope',
    'TextSegment',
    'SegmentType',
    'EmotionType',
    'Speaker',
    'GenderType',
    'AgeGroup',
    'VoiceCharacteristicType',
    'AnalysisResult'
]