"""
调试事件模块占位符
"""

import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional

logger = logging.getLogger("tts_server.debug.events")

@dataclass
class AnalysisStepEvent:
    session_id: str
    analyzer_type: str
    step_name: str
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    step_duration_ms: float

@dataclass
class DataConversionEvent:
    session_id: str
    conversion_type: str
    input_type: str
    output_type: str
    conversion_count: int
    success_count: int
    error_count: int
    duration_ms: float

@dataclass
class PerformanceEvent:
    session_id: str
    operation_name: str
    duration_ms: float
    throughput: float = 0.0

@dataclass
class ErrorDetailEvent:
    session_id: str
    error_type: str
    error_message: str
    error_location: str
    context_data: Optional[Dict[str, Any]] = None

@dataclass
class PromptValidationEvent:
    session_id: str
    prompt_length: int
    validation_issues: list
    quality_metrics: Dict[str, Any]

@dataclass
class SpeakerRecognitionEvent:
    session_id: str
    speaker_name: str
    confidence: float
    emotion: str
    context: Dict[str, Any]

@dataclass
class TextPreprocessEvent:
    session_id: str
    original_text: str
    processed_text: str
    processing_time_ms: float
    changes_made: list

# 空操作函数
def noop(*args, **kwargs):
    pass

logger.warning("调试事件模块使用占位符实现，调试功能受限")