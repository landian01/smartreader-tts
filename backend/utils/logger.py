# -*- coding: utf-8 -*-
"""
Logger Utility
日志工具模块
"""

import logging
import sys
from typing import Optional
from datetime import datetime


class SmartReaderLogger:
    """SmartReader日志管理器"""
    
    def __init__(self, name: str = "smartreader", level: int = logging.INFO):
        """
        初始化日志管理器
        
        Args:
            name: 日志器名称
            level: 日志级别
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)
        
        # 避免重复添加处理器
        if not self.logger.handlers:
            self._setup_handlers()
    
    def _setup_handlers(self):
        """设置日志处理器"""
        # 创建控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # 创建文件处理器
        file_handler = logging.FileHandler('smartreader.log', encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # 创建格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        console_handler.setFormatter(formatter)
        file_handler.setFormatter(formatter)
        
        # 添加处理器到日志器
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
    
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