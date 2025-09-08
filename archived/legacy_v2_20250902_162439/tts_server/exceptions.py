# -*- coding: utf-8 -*-
"""
自定义异常类型模块
为TTS服务器定义专用的异常类型，便于错误分类和处理
"""

class TTSServerError(Exception):
    """TTS服务器基础异常类"""
    def __init__(self, message: str, error_code: str = None):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)

class ModelLoadError(TTSServerError):
    """模型加载异常"""
    def __init__(self, model_name: str, message: str = None):
        self.model_name = model_name
        default_message = f"模型 '{model_name}' 加载失败"
        super().__init__(message or default_message, "MODEL_LOAD_ERROR")

class LLMAPIError(TTSServerError):
    """LLM API调用异常"""
    def __init__(self, api_url: str, status_code: int = None, message: str = None):
        self.api_url = api_url
        self.status_code = status_code
        default_message = f"LLM API调用失败: {api_url}"
        if status_code:
            default_message += f" (状态码: {status_code})"
        super().__init__(message or default_message, "LLM_API_ERROR")

class LLMServiceError(TTSServerError):
    """LLM服务异常"""
    def __init__(self, message: str = None, service_name: str = None):
        self.service_name = service_name
        default_message = "LLM服务异常"
        if service_name:
            default_message += f": {service_name}"
        super().__init__(message or default_message, "LLM_SERVICE_ERROR")

class ConfigurationError(TTSServerError):
    """配置文件异常"""
    def __init__(self, config_file: str, message: str = None):
        self.config_file = config_file
        default_message = f"配置文件错误: {config_file}"
        super().__init__(message or default_message, "CONFIG_ERROR")

class AudioProcessingError(TTSServerError):
    """音频处理异常"""
    def __init__(self, operation: str, message: str = None):
        self.operation = operation
        default_message = f"音频处理失败: {operation}"
        super().__init__(message or default_message, "AUDIO_PROCESSING_ERROR")

class TextAnalysisError(TTSServerError):
    """文本分析异常"""
    def __init__(self, text_snippet: str, message: str = None):
        self.text_snippet = text_snippet[:50] + "..." if len(text_snippet) > 50 else text_snippet
        default_message = f"文本分析失败: '{self.text_snippet}'"
        super().__init__(message or default_message, "TEXT_ANALYSIS_ERROR")

class VoiceMappingError(TTSServerError):
    """音色映射异常"""
    def __init__(self, speaker: str, emotion: str = None, message: str = None):
        self.speaker = speaker
        self.emotion = emotion
        default_message = f"音色映射失败: 说话人='{speaker}'"
        if emotion:
            default_message += f", 情感='{emotion}'"
        super().__init__(message or default_message, "VOICE_MAPPING_ERROR")

class TTSInferenceError(TTSServerError):
    """TTS推理异常"""
    def __init__(self, message: str = None, model_name: str = None):
        self.model_name = model_name
        default_message = "TTS推理失败"
        if model_name:
            default_message += f": 模型='{model_name}'"
        super().__init__(message or default_message, "TTS_INFERENCE_ERROR")