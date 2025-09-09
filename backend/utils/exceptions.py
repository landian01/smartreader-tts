# -*- coding: utf-8 -*-
"""
Custom Exceptions
自定义异常模块
"""

from typing import Optional, Dict, Any


class SmartReaderException(Exception):
    """SmartReader基础异常"""
    
    def __init__(self, message: str, error_code: Optional[str] = None, 
                 details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.error_code = error_code or "SMARTREADER_ERROR"
        self.details = details or {}
        super().__init__(self.message)


class ConfigurationException(SmartReaderException):
    """配置异常"""
    
    def __init__(self, message: str, config_key: Optional[str] = None):
        super().__init__(
            message=message,
            error_code="CONFIGURATION_ERROR",
            details={"config_key": config_key}
        )


class AnalysisException(SmartReaderException):
    """分析异常"""
    
    def __init__(self, message: str, analysis_type: Optional[str] = None, 
                 text_length: Optional[int] = None):
        super().__init__(
            message=message,
            error_code="ANALYSIS_ERROR",
            details={
                "analysis_type": analysis_type,
                "text_length": text_length
            }
        )


class TTSException(SmartReaderException):
    """TTS异常"""
    
    def __init__(self, message: str, speaker: Optional[str] = None, 
                 text_length: Optional[int] = None):
        super().__init__(
            message=message,
            error_code="TTS_ERROR",
            details={
                "speaker": speaker,
                "text_length": text_length
            }
        )


class ContextException(SmartReaderException):
    """上下文异常"""
    
    def __init__(self, message: str, context_id: Optional[str] = None):
        super().__init__(
            message=message,
            error_code="CONTEXT_ERROR",
            details={"context_id": context_id}
        )


class SpeakerException(SmartReaderException):
    """说话人异常"""
    
    def __init__(self, message: str, speaker_name: Optional[str] = None):
        super().__init__(
            message=message,
            error_code="SPEAKER_ERROR",
            details={"speaker_name": speaker_name}
        )


class ModelException(SmartReaderException):
    """模型异常"""
    
    def __init__(self, message: str, model_name: Optional[str] = None):
        super().__init__(
            message=message,
            error_code="MODEL_ERROR",
            details={"model_name": model_name}
        )


class ValidationException(SmartReaderException):
    """验证异常"""
    
    def __init__(self, message: str, field_name: Optional[str] = None, 
                 field_value: Optional[Any] = None):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            details={
                "field_name": field_name,
                "field_value": field_value
            }
        )


class ResourceNotFoundException(SmartReaderException):
    """资源不存在异常"""
    
    def __init__(self, resource_type: str, resource_id: str):
        super().__init__(
            message=f"{resource_type} 不存在: {resource_id}",
            error_code="RESOURCE_NOT_FOUND",
            details={
                "resource_type": resource_type,
                "resource_id": resource_id
            }
        )


class ResourceAlreadyExistsException(SmartReaderException):
    """资源已存在异常"""
    
    def __init__(self, resource_type: str, resource_id: str):
        super().__init__(
            message=f"{resource_type} 已存在: {resource_id}",
            error_code="RESOURCE_ALREADY_EXISTS",
            details={
                "resource_type": resource_type,
                "resource_id": resource_id
            }
        )


class PermissionDeniedException(SmartReaderException):
    """权限拒绝异常"""
    
    def __init__(self, message: str, required_permission: Optional[str] = None):
        super().__init__(
            message=message,
            error_code="PERMISSION_DENIED",
            details={"required_permission": required_permission}
        )


class RateLimitExceededException(SmartReaderException):
    """速率限制异常"""
    
    def __init__(self, message: str, limit_type: str, current_count: int, max_limit: int):
        super().__init__(
            message=message,
            error_code="RATE_LIMIT_EXCEEDED",
            details={
                "limit_type": limit_type,
                "current_count": current_count,
                "max_limit": max_limit
            }
        )


class ServiceUnavailableException(SmartReaderException):
    """服务不可用异常"""
    
    def __init__(self, service_name: str, reason: Optional[str] = None):
        super().__init__(
            message=f"服务 {service_name} 暂不可用",
            error_code="SERVICE_UNAVAILABLE",
            details={
                "service_name": service_name,
                "reason": reason
            }
        )


class TimeoutException(SmartReaderException):
    """超时异常"""
    
    def __init__(self, operation: str, timeout_seconds: float):
        super().__init__(
            message=f"操作 {operation} 超时",
            error_code="TIMEOUT_ERROR",
            details={
                "operation": operation,
                "timeout_seconds": timeout_seconds
            }
        )


class DatabaseException(SmartReaderException):
    """数据库异常"""
    
    def __init__(self, message: str, operation: Optional[str] = None):
        super().__init__(
            message=message,
            error_code="DATABASE_ERROR",
            details={"operation": operation}
        )


class CacheException(SmartReaderException):
    """缓存异常"""
    
    def __init__(self, message: str, cache_key: Optional[str] = None):
        super().__init__(
            message=message,
            error_code="CACHE_ERROR",
            details={"cache_key": cache_key}
        )


class NetworkException(SmartReaderException):
    """网络异常"""
    
    def __init__(self, message: str, url: Optional[str] = None, 
                 status_code: Optional[int] = None):
        super().__init__(
            message=message,
            error_code="NETWORK_ERROR",
            details={
                "url": url,
                "status_code": status_code
            }
        )


class LLMException(SmartReaderException):
    """大语言模型异常"""
    
    def __init__(self, message: str, model_name: Optional[str] = None, 
                 request_id: Optional[str] = None):
        super().__init__(
            message=message,
            error_code="LLM_ERROR",
            details={
                "model_name": model_name,
                "request_id": request_id
            }
        )


class AudioProcessingException(SmartReaderException):
    """音频处理异常"""
    
    def __init__(self, message: str, audio_format: Optional[str] = None,
                 duration: Optional[float] = None):
        super().__init__(
            message=message,
            error_code="AUDIO_PROCESSING_ERROR",
            details={
                "audio_format": audio_format,
                "duration": duration
            }
        )


class FileProcessingException(SmartReaderException):
    """文件处理异常"""
    
    def __init__(self, message: str, file_path: Optional[str] = None,
                 file_size: Optional[int] = None):
        super().__init__(
            message=message,
            error_code="FILE_PROCESSING_ERROR",
            details={
                "file_path": file_path,
                "file_size": file_size
            }
        )


def handle_exception(exception: Exception) -> Dict[str, Any]:
    """
    处理异常并返回标准化的错误响应
    
    Args:
        exception: 异常对象
        
    Returns:
        Dict[str, Any]: 错误响应
    """
    if isinstance(exception, SmartReaderException):
        return {
            "success": False,
            "error": {
                "code": exception.error_code,
                "message": exception.message,
                "details": exception.details
            }
        }
    else:
        return {
            "success": False,
            "error": {
                "code": "UNKNOWN_ERROR",
                "message": str(exception),
                "details": {}
            }
        }


def get_http_status_code(exception: Exception) -> int:
    """
    根据异常类型获取HTTP状态码
    
    Args:
        exception: 异常对象
        
    Returns:
        int: HTTP状态码
    """
    if isinstance(exception, ValidationException):
        return 400
    elif isinstance(exception, (ResourceNotFoundException, ResourceAlreadyExistsException)):
        return 404
    elif isinstance(exception, PermissionDeniedException):
        return 403
    elif isinstance(exception, RateLimitExceededException):
        return 429
    elif isinstance(exception, ServiceUnavailableException):
        return 503
    elif isinstance(exception, TimeoutException):
        return 504
    elif isinstance(exception, SmartReaderException):
        return 500
    else:
        return 500