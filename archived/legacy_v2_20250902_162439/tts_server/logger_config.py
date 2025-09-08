# -*- coding: utf-8 -*-
"""
日志配置模块
提供统一的日志配置和管理功能，支持结构化日志记录
"""

import logging
import logging.handlers
import os
import time
import glob
import json
import functools
from typing import Optional, List, Dict, Any, Tuple, Callable
from datetime import datetime, timezone
from enum import Enum

def setup_logger(
    name: str = "tts_server",
    level: str = "INFO",
    log_file: str = "tts_server.log",
    max_bytes: int = 5 * 1024 * 1024,  # 5MB，减小单个日志文件大小
    backup_count: int = 3,  # 减少备份文件数量
    console_output: bool = True,
    encoding: str = 'utf-8'  # 明确指定编码为utf-8
) -> logging.Logger:
    """
    设置并配置日志记录器
    
    Args:
        name: 日志记录器名称
        level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: 日志文件路径
        max_bytes: 单个日志文件最大字节数
        backup_count: 保留的备份文件数量
        console_output: 是否输出到控制台
        encoding: 日志文件编码
    
    Returns:
        配置好的日志记录器
    """
    # 创建日志记录器
    logger = logging.getLogger(name)
    
    # 如果已经配置过，清除现有处理器以避免重复
    if logger.handlers:
        logger.handlers.clear()
    
    # 防止日志向上传播到根日志记录器，避免重复输出
    logger.propagate = False
    
    # 设置日志级别
    log_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(log_level)
    
    # 创建格式化器 - 简化格式，减少冗余信息
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 文件处理器（带轮转）
    if log_file:
        # 确保日志目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
        
        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding=encoding
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    # 控制台处理器
    if console_output:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        
        # 控制台使用简化格式
        console_formatter = logging.Formatter(
            fmt='%(levelname)s - %(name)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
    
    return logger

def get_logger(name: str) -> logging.Logger:
    """
    获取指定名称的日志记录器
    
    Args:
        name: 日志记录器名称
    
    Returns:
        日志记录器实例
    """
    return logging.getLogger(name)

def set_module_log_level(module_name: str, level: str):
    """
    设置特定模块的日志级别
    
    Args:
        module_name: 模块名称
        level: 日志级别
    """
    logger = logging.getLogger(module_name)
    log_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(log_level)

def log_exception(logger: logging.Logger, message: str, exc_info: bool = True):
    """
    记录异常信息的便捷函数
    
    Args:
        logger: 日志记录器
        message: 错误消息
        exc_info: 是否包含异常堆栈信息
    """
    logger.error(message, exc_info=exc_info)

def log_performance(logger: logging.Logger, operation: str, duration: float, **kwargs):
    """
    记录性能指标
    
    Args:
        logger: 日志记录器
        operation: 操作名称
        duration: 执行时间（秒）
        **kwargs: 其他性能相关参数
    """
    extra_info = ", ".join([f"{k}={v}" for k, v in kwargs.items()])
    message = f"性能指标 - {operation}: {duration:.3f}s"
    if extra_info:
        message += f" ({extra_info})"
    logger.info(message)


class LogCategory(Enum):
    """日志分类枚举"""
    PERFORMANCE = "PERFORMANCE"  # 性能指标
    PROCESS = "PROCESS"        # 流程状态
    BUSINESS = "BUSINESS"      # 业务指标
    ERROR = "ERROR"            # 错误异常
    DEBUG = "DEBUG"            # 调试信息
    API = "API"                # API调用
    MODEL = "MODEL"            # 模型操作
    AUDIO = "AUDIO"            # 音频处理


class StructuredFormatter(logging.Formatter):
    """结构化日志格式化器"""
    
    def format(self, record):
        # 检查是否是结构化日志记录
        if hasattr(record, 'structured_data'):
            return json.dumps(record.structured_data, ensure_ascii=False, separators=(',', ':'))
        else:
            # 回退到标准格式
            return super().format(record)


def log_structured(logger: logging.Logger, category: str, operation: str, 
                   status: str, message: str, metadata: Dict = None, **kwargs):
    """
    记录结构化日志
    
    Args:
        logger: 日志记录器
        category: 日志分类（PERFORMANCE, PROCESS, BUSINESS, ERROR, DEBUG, API, MODEL, AUDIO）
        operation: 操作名称
        status: 状态（started, completed, failed, warning）
        message: 日志消息
        metadata: 元数据字典
        **kwargs: 其他字段
    """
    # 构建结构化日志数据
    log_entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "logger": logger.name,
        "level": "INFO",  # 默认级别
        "category": category,
        "operation": operation,
        "status": status,
        "message": message,
        "metadata": metadata or {},
        **kwargs
    }
    
    # 创建日志记录，附带结构化数据
    record = logging.LogRecord(
        name=logger.name,
        level=logging.INFO,
        pathname="",
        lineno=0,
        msg=message,
        args=(),
        exc_info=None
    )
    record.structured_data = log_entry
    
    # 发送结构化日志
    logger.handle(record)


def log_performance_structured(logger: logging.Logger, operation: str, 
                             duration_ms: float, status: str = "completed", 
                             metadata: Dict = None, **kwargs):
    """
    记录性能指标结构化日志
    
    Args:
        logger: 日志记录器
        operation: 操作名称
        duration_ms: 执行时间（毫秒）
        status: 状态
        metadata: 额外元数据
        **kwargs: 其他字段
    """
    perf_metadata = {
        "duration_ms": duration_ms,
        **(metadata or {})
    }
    
    log_structured(
        logger=logger,
        category=LogCategory.PERFORMANCE.value,
        operation=operation,
        status=status,
        message=f"{operation} {status}",
        metadata=perf_metadata,
        **kwargs
    )


def log_business_metric(logger: logging.Logger, operation: str, 
                       metrics: Dict, status: str = "completed", 
                       message: str = None, **kwargs):
    """
    记录业务指标结构化日志
    
    Args:
        logger: 日志记录器
        operation: 操作名称
        metrics: 业务指标字典
        status: 状态
        message: 自定义消息
        **kwargs: 其他字段
    """
    log_structured(
        logger=logger,
        category=LogCategory.BUSINESS.value,
        operation=operation,
        status=status,
        message=message or f"{operation}业务指标",
        metadata=metrics,
        **kwargs
    )


def log_process_status(logger: logging.Logger, operation: str, status: str, 
                      message: str, metadata: Dict = None, **kwargs):
    """
    记录流程状态结构化日志
    
    Args:
        logger: 日志记录器
        operation: 操作名称
        status: 状态（started, completed, failed等）
        message: 状态消息
        metadata: 元数据
        **kwargs: 其他字段
    """
    log_structured(
        logger=logger,
        category=LogCategory.PROCESS.value,
        operation=operation,
        status=status,
        message=message,
        metadata=metadata or {},
        **kwargs
    )


def log_api_call(logger: logging.Logger, operation: str, status: str,
                method: str = None, endpoint: str = None, 
                duration_ms: float = None, metadata: Dict = None, **kwargs):
    """
    记录API调用结构化日志
    
    Args:
        logger: 日志记录器
        operation: 操作名称
        status: 状态
        method: HTTP方法
        endpoint: API端点
        duration_ms: 调用时长
        metadata: 元数据
        **kwargs: 其他字段
    """
    api_metadata = {
        **(metadata or {})
    }
    
    if method:
        api_metadata["method"] = method
    if endpoint:
        api_metadata["endpoint"] = endpoint
    if duration_ms is not None:
        api_metadata["duration_ms"] = duration_ms
    
    log_structured(
        logger=logger,
        category=LogCategory.API.value,
        operation=operation,
        status=status,
        message=f"{operation} API调用{status}",
        metadata=api_metadata,
        **kwargs
    )


def log_error_structured(logger: logging.Logger, operation: str, 
                        error_type: str, error_message: str, 
                        metadata: Dict = None, stack_trace: str = None, 
                        recovery_action: str = None, **kwargs):
    """
    记录错误结构化日志
    
    Args:
        logger: 日志记录器
        operation: 操作名称
        error_type: 错误类型
        error_message: 错误消息
        metadata: 元数据
        stack_trace: 堆栈信息
        recovery_action: 恢复措施
        **kwargs: 其他字段
    """
    error_metadata = {
        "error_type": error_type,
        "error_message": error_message,
        **(metadata or {})
    }
    
    if stack_trace:
        error_metadata["stack_trace"] = stack_trace
    if recovery_action:
        error_metadata["recovery_action"] = recovery_action
    
    # 创建ERROR级别的日志记录
    record = logging.LogRecord(
        name=logger.name,
        level=logging.ERROR,
        pathname="",
        lineno=0,
        msg=error_message,
        args=(),
        exc_info=None
    )
    
    log_entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "logger": logger.name,
        "level": "ERROR",
        "category": LogCategory.ERROR.value,
        "operation": operation,
        "status": "failed",
        "message": error_message,
        "metadata": error_metadata,
        **kwargs
    }
    
    record.structured_data = log_entry
    logger.handle(record)


def performance_monitor(operation_name: str, category: str = "PERFORMANCE", 
                       include_args: bool = False):
    """
    性能监控装饰器
    
    Args:
        operation_name: 操作名称
        category: 日志分类
        include_args: 是否包含函数参数信息
    """
    def decorator(func: Callable):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            logger = get_logger(f"{func.__module__}.{func.__name__}")
            
            # 记录开始
            start_metadata = {"function": func.__name__}
            if include_args:
                start_metadata["args_count"] = len(args)
                start_metadata["kwargs_keys"] = list(kwargs.keys())
            
            log_structured(logger, category, operation_name, "started", 
                         f"{operation_name}开始", start_metadata)
            
            try:
                result = await func(*args, **kwargs)
                duration_ms = (time.time() - start_time) * 1000
                
                # 记录成功完成
                log_performance_structured(logger, operation_name, duration_ms, 
                                         "completed", {"function": func.__name__})
                
                return result
                
            except Exception as e:
                duration_ms = (time.time() - start_time) * 1000
                
                # 记录错误
                log_error_structured(
                    logger, operation_name, type(e).__name__, str(e),
                    {"function": func.__name__, "duration_ms": duration_ms}
                )
                raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            logger = get_logger(f"{func.__module__}.{func.__name__}")
            
            # 记录开始
            start_metadata = {"function": func.__name__}
            if include_args:
                start_metadata["args_count"] = len(args)
                start_metadata["kwargs_keys"] = list(kwargs.keys())
            
            log_structured(logger, category, operation_name, "started", 
                         f"{operation_name}开始", start_metadata)
            
            try:
                result = func(*args, **kwargs)
                duration_ms = (time.time() - start_time) * 1000
                
                # 记录成功完成
                log_performance_structured(logger, operation_name, duration_ms, 
                                         "completed", {"function": func.__name__})
                
                return result
                
            except Exception as e:
                duration_ms = (time.time() - start_time) * 1000
                
                # 记录错误
                log_error_structured(
                    logger, operation_name, type(e).__name__, str(e),
                    {"function": func.__name__, "duration_ms": duration_ms}
                )
                raise
        
        # 根据函数类型返回对应的包装器
        import inspect
        if inspect.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator

# 全局日志记录器变量
main_logger = None
llm_based_analyzer_logger = None
api_logger = None  # 新增API访问日志记录器

# 日志配置
LOG_CONFIG = {
    "main": {
        "level": "INFO",
        "file": "logs/main.log",
        "max_bytes": 5 * 1024 * 1024,  # 5MB
        "backup_count": 3
    },
    "llm_based_analyzer": {
        "level": "INFO",
        "file": "logs/llm_based_analyzer.log",
        "max_bytes": 5 * 1024 * 1024,
        "backup_count": 2
    },
    "api": {  # 新增API日志配置
        "level": "INFO",
        "file": "logs/api.log",
        "max_bytes": 5 * 1024 * 1024,
        "backup_count": 2
    },
    "structured": {  # 结构化日志配置
        "level": "INFO",
        "file": "logs/structured.log",
        "max_bytes": 10 * 1024 * 1024,  # 10MB
        "backup_count": 7,
        "format": "json"
    },
    "performance": {  # 性能监控日志
        "level": "INFO",
        "file": "logs/performance.log",
        "max_bytes": 10 * 1024 * 1024,
        "backup_count": 3,
        "format": "json"
    },
    "business": {  # 业务指标日志
        "level": "INFO",
        "file": "logs/business.log",
        "max_bytes": 5 * 1024 * 1024,
        "backup_count": 3,
        "format": "json"
    }
}

def clean_old_logs(log_dir: str = "logs", max_age_days: int = 30):
    """
    清理超过指定天数的旧日志文件
    
    Args:
        log_dir: 日志目录
        max_age_days: 最大保留天数
    """
    try:
        if not os.path.exists(log_dir):
            return
            
        current_time = time.time()
        max_age_seconds = max_age_days * 24 * 60 * 60
        
        # 查找所有日志文件
        log_files = glob.glob(os.path.join(log_dir, "*.log*"))
        
        for file_path in log_files:
            # 检查文件修改时间
            file_mod_time = os.path.getmtime(file_path)
            if current_time - file_mod_time > max_age_seconds:
                try:
                    os.remove(file_path)
                    print(f"已删除过期日志文件: {file_path}")
                except Exception as e:
                    print(f"删除日志文件失败 {file_path}: {e}")
    except Exception as e:
        print(f"清理日志文件时出错: {e}")

def setup_structured_logger(name: str, config: Dict[str, Any]) -> logging.Logger:
    """
    设置结构化日志记录器
    
    Args:
        name: 日志记录器名称
        config: 日志配置
    
    Returns:
        配置好的结构化日志记录器
    """
    logger = logging.getLogger(name)
    
    # 清除现有处理器
    if logger.handlers:
        logger.handlers.clear()
    
    logger.propagate = False
    logger.setLevel(getattr(logging, config["level"].upper(), logging.INFO))
    
    # 文件处理器
    if config.get("file"):
        log_dir = os.path.dirname(config["file"])
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
        
        file_handler = logging.handlers.RotatingFileHandler(
            filename=config["file"],
            maxBytes=config.get("max_bytes", 10 * 1024 * 1024),
            backupCount=config.get("backup_count", 5),
            encoding='utf-8'
        )
        
        # 根据格式类型选择格式化器
        if config.get("format") == "json":
            file_handler.setFormatter(StructuredFormatter())
        else:
            formatter = logging.Formatter(
                fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
    
    return logger


def init_all_loggers(base_level: str = "INFO"):
    """
    初始化所有模块的日志记录器，包括结构化日志记录器
    
    Args:
        base_level: 基础日志级别
    """
    global main_logger, llm_based_analyzer_logger, api_logger
    
    # 清理旧日志
    clean_old_logs()
    
    # 创建传统日志记录器
    main_logger = setup_logger(
        name="tts_server.main",
        level=LOG_CONFIG["main"]["level"],
        log_file=LOG_CONFIG["main"]["file"],
        max_bytes=LOG_CONFIG["main"]["max_bytes"],
        backup_count=LOG_CONFIG["main"]["backup_count"]
    )
    
    llm_based_analyzer_logger = setup_logger(
        name="tts_server.llm_based_analyzer",
        level=LOG_CONFIG["llm_based_analyzer"]["level"],
        log_file=LOG_CONFIG["llm_based_analyzer"]["file"],
        max_bytes=LOG_CONFIG["llm_based_analyzer"]["max_bytes"],
        backup_count=LOG_CONFIG["llm_based_analyzer"]["backup_count"]
    )
    
    api_logger = setup_logger(
        name="tts_server.api",
        level=LOG_CONFIG["api"]["level"],
        log_file=LOG_CONFIG["api"]["file"],
        max_bytes=LOG_CONFIG["api"]["max_bytes"],
        backup_count=LOG_CONFIG["api"]["backup_count"]
    )
    
    # 创建结构化日志记录器
    structured_logger = setup_structured_logger("tts_server.structured", LOG_CONFIG["structured"])
    performance_logger = setup_structured_logger("tts_server.performance", LOG_CONFIG["performance"])
    business_logger = setup_structured_logger("tts_server.business", LOG_CONFIG["business"])
    
    main_logger.info("所有日志记录器初始化完成")
    
    # 记录初始化成功的结构化日志
    log_process_status(
        structured_logger, "logger_initialization", "completed",
        "日志系统初始化完成", {
            "traditional_loggers": ["main", "llm_based_analyzer", "api"],
            "structured_loggers": ["structured", "performance", "business"],
            "base_level": base_level
        }
    )
    
    return main_logger, llm_based_analyzer_logger, api_logger


def get_structured_logger(category: str = "structured") -> logging.Logger:
    """
    获取结构化日志记录器
    
    Args:
        category: 日志分类（structured, performance, business）
    
    Returns:
        结构化日志记录器
    """
    logger_name = f"tts_server.{category}"
    return logging.getLogger(logger_name)


def create_request_context(request_id: str = None) -> Dict[str, Any]:
    """
    创建请求上下文，用于关联同一请求的多个日志条目
    
    Args:
        request_id: 请求ID，如果不提供则自动生成
    
    Returns:
        请求上下文字典
    """
    if not request_id:
        import uuid
        request_id = f"req_{int(time.time())}_{uuid.uuid4().hex[:8]}"
    
    return {
        "request_id": request_id,
        "start_time": datetime.now(timezone.utc).isoformat(),
        "session_id": None  # 可以根据需要设置会话ID
    }

def adjust_log_levels(levels: Dict[str, str]):
    """
    动态调整各模块的日志级别
    
    Args:
        levels: 包含模块名和日志级别的字典，例如 {"main": "INFO", "debug_llm": "DEBUG"}
    """
    for module, level in levels.items():
        logger_name = f"tts_server.{module}"
        set_module_log_level(logger_name, level)
        logging.getLogger(logger_name).info(f"日志级别已调整为: {level}")

def get_log_stats() -> Dict[str, Any]:
    """
    获取日志文件统计信息
    
    Returns:
        包含日志文件大小和数量的字典
    """
    stats = {}
    log_dir = "logs"
    
    if not os.path.exists(log_dir):
        return {"error": "日志目录不存在"}
    
    # 获取所有日志文件
    log_files = glob.glob(os.path.join(log_dir, "*.log*"))
    
    total_size = 0
    file_count = len(log_files)
    file_stats = []
    
    for file_path in log_files:
        try:
            size = os.path.getsize(file_path)
            total_size += size
            mod_time = os.path.getmtime(file_path)
            file_stats.append({
                "name": os.path.basename(file_path),
                "size": size,
                "size_mb": round(size / (1024 * 1024), 2),
                "last_modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mod_time))
            })
        except Exception:
            pass
    
    # 按大小排序
    file_stats.sort(key=lambda x: x["size"], reverse=True)
    
    return {
        "total_size": total_size,
        "total_size_mb": round(total_size / (1024 * 1024), 2),
        "file_count": file_count,
        "files": file_stats[:10]  # 只返回前10个最大的文件
    }