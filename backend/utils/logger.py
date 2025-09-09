# -*- coding: utf-8 -*-
"""
Logger Utility
日志工具模块
"""

import logging
import sys
import json
import time
import threading
from typing import Optional, Dict, Any, Union
from datetime import datetime
from pathlib import Path
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from .config import get_config, get_logging_config, add_config_listener
from .exceptions import SmartReaderException


class StructuredFormatter(logging.Formatter):
    """结构化日志格式化器"""
    
    def __init__(self, fmt: Optional[str] = None, datefmt: Optional[str] = None, 
                 structured: bool = True):
        self.structured = structured
        super().__init__(fmt, datefmt)
    
    def format(self, record: logging.LogRecord) -> str:
        if self.structured:
            return self._format_structured(record)
        else:
            return super().format(record)
    
    def _format_structured(self, record: logging.LogRecord) -> str:
        """
        格式化为结构化日志
        
        Args:
            record: 日志记录
            
        Returns:
            str: JSON格式的结构化日志
        """
        log_entry = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "thread": record.thread,
            "process": record.process
        }
        
        # 添加额外字段
        if hasattr(record, 'extra'):
            log_entry.update(record.extra)
        
        # 添加异常信息
        if record.exc_info:
            log_entry['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': self.formatException(record.exc_info)
            }
        
        return json.dumps(log_entry, ensure_ascii=False)


class PerformanceTracker:
    """性能追踪器"""
    
    def __init__(self):
        self.metrics = {}
        self.lock = threading.Lock()
    
    def record_metric(self, name: str, value: Union[int, float], 
                     tags: Optional[Dict[str, str]] = None) -> None:
        """
        记录性能指标
        
        Args:
            name: 指标名称
            value: 指标值
            tags: 标签
        """
        with self.lock:
            if name not in self.metrics:
                self.metrics[name] = []
            
            metric_entry = {
                'timestamp': time.time(),
                'value': value,
                'tags': tags or {}
            }
            
            self.metrics[name].append(metric_entry)
            
            # 保持最近1000条记录
            if len(self.metrics[name]) > 1000:
                self.metrics[name] = self.metrics[name][-1000:]
    
    def get_metrics(self, name: Optional[str] = None) -> Dict[str, Any]:
        """
        获取性能指标
        
        Args:
            name: 指标名称，如果为None则返回所有指标
            
        Returns:
            Dict[str, Any]: 性能指标
        """
        with self.lock:
            if name:
                return {name: self.metrics.get(name, [])}
            else:
                return self.metrics.copy()
    
    def get_summary(self, name: str) -> Dict[str, float]:
        """
        获取指标摘要统计
        
        Args:
            name: 指标名称
            
        Returns:
            Dict[str, float]: 统计信息
        """
        with self.lock:
            values = [m['value'] for m in self.metrics.get(name, [])]
            
            if not values:
                return {}
            
            return {
                'count': len(values),
                'min': min(values),
                'max': max(values),
                'avg': sum(values) / len(values),
                'p95': sorted(values)[int(len(values) * 0.95)] if len(values) > 20 else values[-1],
                'p99': sorted(values)[int(len(values) * 0.99)] if len(values) > 100 else values[-1]
            }


class SmartReaderLogger:
    """SmartReader日志管理器"""
    
    def __init__(self, name: str = "smartreader", level: Optional[int] = None):
        """
        初始化日志管理器
        
        Args:
            name: 日志器名称
            level: 日志级别
        """
        self.name = name
        self.logger = logging.getLogger(name)
        self.performance_tracker = PerformanceTracker()
        
        # 设置日志级别
        if level is None:
            config = get_logging_config()
            level_name = config.get('level', 'INFO')
            level = getattr(logging, level_name.upper(), logging.INFO)
        
        self.logger.setLevel(level)
        
        # 避免重复添加处理器
        if not self.logger.handlers:
            self._setup_handlers()
    
    def _setup_handlers(self):
        """设置日志处理器"""
        config = get_logging_config()
        
        # 创建控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_level = getattr(logging, config.get('console_level', 'INFO').upper(), logging.INFO)
        console_handler.setLevel(console_level)
        
        # 创建文件处理器
        log_file = config.get('file', 'smartreader.log')
        
        # 确保日志目录存在
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 使用轮转文件处理器
        max_size = self._parse_size(config.get('max_size', '10MB'))
        backup_count = config.get('backup_count', 5)
        
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_size,
            backupCount=backup_count,
            encoding='utf-8'
        )
        
        file_level = getattr(logging, config.get('file_level', 'DEBUG').upper(), logging.DEBUG)
        file_handler.setLevel(file_level)
        
        # 创建格式化器
        log_format = config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        structured = config.get('structured', False)
        
        formatter = StructuredFormatter(
            fmt=log_format,
            datefmt='%Y-%m-%d %H:%M:%S',
            structured=structured
        )
        
        console_handler.setFormatter(formatter)
        file_handler.setFormatter(formatter)
        
        # 添加处理器到日志器
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
        
        # 设置不同模块的日志级别
        loggers_config = config.get('loggers', {})
        for logger_name, level_name in loggers_config.items():
            if logger_name in self.name or self.name in logger_name:
                level = getattr(logging, level_name.upper(), logging.INFO)
                self.logger.setLevel(level)
                break
    
    def _parse_size(self, size_str: str) -> int:
        """
        解析文件大小字符串
        
        Args:
            size_str: 大小字符串（如 "10MB"）
            
        Returns:
            int: 字节数
        """
        size_str = size_str.upper()
        if size_str.endswith('KB'):
            return int(size_str[:-2]) * 1024
        elif size_str.endswith('MB'):
            return int(size_str[:-2]) * 1024 * 1024
        elif size_str.endswith('GB'):
            return int(size_str[:-2]) * 1024 * 1024 * 1024
        else:
            return int(size_str)
    
    def debug(self, message: str, *args, **kwargs):
        """调试日志"""
        self.logger.debug(message, *args, **kwargs)
    
    def info(self, message: str, *args, **kwargs):
        """信息日志"""
        self.logger.info(message, *args, **kwargs)
    
    def warning(self, message: str, *args, **kwargs):
        """警告日志"""
        self.logger.warning(message, *args, **kwargs)
    
    def error(self, message: str, *args, **kwargs):
        """错误日志"""
        self.logger.error(message, *args, **kwargs)
    
    def critical(self, message: str, *args, **kwargs):
        """严重错误日志"""
        self.logger.critical(message, *args, **kwargs)
    
    def log_analysis_start(self, text_length: int, analysis_type: str = "text_analysis"):
        """记录分析开始"""
        self.info(f"🚀 开始{analysis_type}，文本长度: {text_length} 字符")
    
    def log_analysis_complete(self, processing_time: float, segments_count: int, analysis_type: str = "text_analysis"):
        """记录分析完成"""
        self.info(f"✅ {analysis_type}完成，耗时: {processing_time:.2f}秒，生成 {segments_count} 个片段")
    
    def log_segment_created(self, segment_type: str, speaker: Optional[str] = None, confidence: float = 1.0):
        """记录片段创建"""
        speaker_info = f" (说话人: {speaker})" if speaker else ""
        self.debug(f"📝 创建片段: [{segment_type}]{speaker_info}，置信度: {confidence:.2f}")
    
    def log_error(self, error_type: str, error_message: str, context: Optional[str] = None):
        """记录错误"""
        context_info = f" - 上下文: {context}" if context else ""
        self.error(f"❌ {error_type}: {error_message}{context_info}")
    
    def log_performance(self, operation: str, duration: float, details: Optional[str] = None):
        """记录性能指标"""
        details_info = f" - {details}" if details else ""
        self.info(f"⏱️ {operation} 耗时: {duration:.3f}秒{details_info}")
        
        # 记录到性能追踪器
        self.performance_tracker.record_metric(
            name=f"{operation}_duration",
            value=duration,
            tags={'operation': operation, 'details': details or ''}
        )
    
    def log_structured(self, level: str, message: str, **kwargs):
        """
        记录结构化日志
        
        Args:
            level: 日志级别
            message: 日志消息
            **kwargs: 额外字段
        """
        extra = kwargs.pop('extra', {})
        extra.update(kwargs)
        
        # 创建日志记录
        log_record = self.logger.makeRecord(
            self.name,
            getattr(logging, level.upper()),
            "(unknown file)",
            0,
            message,
            (),
            None
        )
        
        # 添加额外字段
        log_record.extra = extra
        
        # 处理日志
        self.logger.handle(log_record)
    
    def log_metric(self, name: str, value: Union[int, float], **kwargs):
        """
        记录指标
        
        Args:
            name: 指标名称
            value: 指标值
            **kwargs: 额外标签
        """
        self.performance_tracker.record_metric(name, value, kwargs)
        self.debug(f"📊 指标记录: {name}={value}")
    
    def log_event(self, event_type: str, event_data: Dict[str, Any]):
        """
        记录事件
        
        Args:
            event_type: 事件类型
            event_data: 事件数据
        """
        self.log_structured(
            'INFO',
            f"Event: {event_type}",
            event_type=event_type,
            event_data=event_data
        )
    
    def log_request(self, method: str, path: str, status_code: int, 
                   duration: float, user_agent: Optional[str] = None):
        """
        记录API请求
        
        Args:
            method: HTTP方法
            path: 请求路径
            status_code: 状态码
            duration: 响应时间
            user_agent: 用户代理
        """
        self.log_structured(
            'INFO',
            f"API Request: {method} {path}",
            event_type='api_request',
            method=method,
            path=path,
            status_code=status_code,
            duration=duration,
            user_agent=user_agent
        )
        
        # 记录性能指标
        self.performance_tracker.record_metric(
            name='api_response_time',
            value=duration,
            tags={'method': method, 'path': path, 'status_code': status_code}
        )
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """
        获取性能指标
        
        Returns:
            Dict[str, Any]: 性能指标
        """
        return self.performance_tracker.get_metrics()
    
    def get_performance_summary(self) -> Dict[str, Dict[str, float]]:
        """
        获取性能摘要
        
        Returns:
            Dict[str, Dict[str, float]]: 性能摘要
        """
        summary = {}
        for metric_name in self.performance_tracker.metrics.keys():
            summary[metric_name] = self.performance_tracker.get_summary(metric_name)
        return summary


# 创建全局日志实例
logger = SmartReaderLogger()


def get_logger(name: Optional[str] = None) -> SmartReaderLogger:
    """
    获取日志器实例
    
    Args:
        name: 日志器名称，如果为None则返回默认日志器
        
    Returns:
        SmartReaderLogger: 日志器实例
    """
    if name:
        return SmartReaderLogger(name)
    return logger