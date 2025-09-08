# -*- coding: utf-8 -*-
"""
文本分析专用日志记录器
专门用于记录文本解析全链条的详细过程，包括LLM请求响应、角色映射、性能指标等
"""

import json
import time
import uuid
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, timezone
from enum import Enum
import asyncio
import logging
from dataclasses import dataclass, asdict

from tts_server.logger_config import (
    get_structured_logger, log_structured, LogCategory,
    setup_structured_logger, StructuredFormatter
)


class TextAnalysisCategory(Enum):
    """文本分析日志分类"""
    TEXT_ANALYSIS = "TEXT_ANALYSIS"      # 文本分析相关
    LLM_REQUEST = "LLM_REQUEST"          # LLM请求和响应
    VOICE_MAPPING = "VOICE_MAPPING"      # 语音映射过程
    PERFORMANCE = "PERFORMANCE"          # 性能指标
    PREPROCESSING = "PREPROCESSING"       # 文本预处理
    POSTPROCESSING = "POSTPROCESSING"    # 后处理
    ERROR_HANDLING = "ERROR_HANDLING"    # 错误处理
    STRATEGY_SELECTION = "STRATEGY_SELECTION"  # 策略选择


class AnalysisStage(Enum):
    """分析阶段枚举"""
    INPUT_RECEIVED = "input_received"
    PREPROCESSING = "preprocessing"
    STRATEGY_SELECTION = "strategy_selection"
    LLM_REQUEST_SENT = "llm_request_sent"
    LLM_RESPONSE_RECEIVED = "llm_response_received"
    RESPONSE_PARSING = "response_parsing"
    VOICE_MAPPING = "voice_mapping"
    POSTPROCESSING = "postprocessing"
    RESULT_GENERATED = "result_generated"
    ERROR_OCCURRED = "error_occurred"
    FALLBACK_TRIGGERED = "fallback_triggered"


@dataclass
class AnalysisSession:
    """分析会话信息"""
    session_id: str
    request_id: str
    start_time: datetime
    original_text: str
    text_length: int
    strategy: str
    stage_timings: Dict[str, float]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return asdict(self)


class TextAnalysisLogger:
    """文本分析专用日志记录器"""
    
    def __init__(self, base_name: str = "text_analysis"):
        """
        初始化文本分析日志记录器
        
        Args:
            base_name: 基础日志记录器名称
        """
        self.base_name = base_name
        self.active_sessions: Dict[str, AnalysisSession] = {}
        self.session_counter = 0
        
        # 设置专用的文本分析日志记录器
        self._setup_specialized_loggers()
        
        # 获取主日志记录器
        self.logger = get_structured_logger("text_analysis")
        
    def _setup_specialized_loggers(self):
        """设置专门的文本分析日志记录器"""
        # 文本分析主日志配置
        text_analysis_config = {
            "level": "DEBUG",
            "file": "logs/text_analysis.log",
            "max_bytes": 20 * 1024 * 1024,  # 20MB
            "backup_count": 7,
            "format": "json"
        }
        
        # LLM请求响应日志配置
        llm_request_config = {
            "level": "DEBUG", 
            "file": "logs/llm_requests.log",
            "max_bytes": 50 * 1024 * 1024,  # 50MB
            "backup_count": 10,
            "format": "json"
        }
        
        # 语音映射日志配置
        voice_mapping_config = {
            "level": "INFO",
            "file": "logs/voice_mapping.log",
            "max_bytes": 10 * 1024 * 1024,  # 10MB
            "backup_count": 5,
            "format": "json"
        }
        
        # 性能指标日志配置
        performance_config = {
            "level": "INFO",
            "file": "logs/text_analysis_performance.log", 
            "max_bytes": 15 * 1024 * 1024,  # 15MB
            "backup_count": 7,
            "format": "json"
        }
        
        # 创建专门的日志记录器
        setup_structured_logger("tts_server.text_analysis", text_analysis_config)
        setup_structured_logger("tts_server.llm_requests", llm_request_config)
        setup_structured_logger("tts_server.voice_mapping", voice_mapping_config)
        setup_structured_logger("tts_server.text_analysis_performance", performance_config)
        
    def create_session(self, original_text: str, strategy: str, 
                      metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        创建新的分析会话
        
        Args:
            original_text: 原始输入文本
            strategy: 分析策略
            metadata: 额外的元数据
            
        Returns:
            str: 会话ID
        """
        self.session_counter += 1
        session_id = f"session_{int(time.time())}_{self.session_counter:04d}_{uuid.uuid4().hex[:8]}"
        request_id = f"req_{session_id}"
        
        session = AnalysisSession(
            session_id=session_id,
            request_id=request_id,
            start_time=datetime.now(timezone.utc),
            original_text=original_text,
            text_length=len(original_text),
            strategy=strategy,
            stage_timings={},
            metadata=metadata or {}
        )
        
        self.active_sessions[session_id] = session
        
        # 记录会话创建
        self.log_stage_event(
            session_id=session_id,
            stage=AnalysisStage.INPUT_RECEIVED,
            category=TextAnalysisCategory.TEXT_ANALYSIS,
            message="文本分析会话创建",
            data={
                "original_text_preview": original_text[:200] + "..." if len(original_text) > 200 else original_text,
                "text_length": len(original_text),
                "strategy": strategy,
                "session_metadata": metadata or {}
            }
        )
        
        return session_id
        
    def log_stage_event(self, session_id: str, stage: AnalysisStage, 
                       category: TextAnalysisCategory, message: str,
                       data: Optional[Dict[str, Any]] = None,
                       duration_ms: Optional[float] = None):
        """
        记录分析阶段事件
        
        Args:
            session_id: 会话ID
            stage: 分析阶段
            category: 日志分类
            message: 日志消息
            data: 事件数据
            duration_ms: 持续时间(毫秒)
        """
        if session_id not in self.active_sessions:
            return
            
        session = self.active_sessions[session_id]
        current_time = time.time()
        
        # 记录阶段时间
        session.stage_timings[stage.value] = current_time
        
        # 计算从会话开始的总时间
        total_duration_ms = (current_time - session.start_time.timestamp()) * 1000
        
        # 构建日志条目
        log_entry = {
            "session_id": session_id,
            "request_id": session.request_id,
            "stage": stage.value,
            "category": category.value,
            "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_duration_ms": total_duration_ms,
            "stage_duration_ms": duration_ms,
            "text_length": session.text_length,
            "strategy": session.strategy,
            "data": data or {}
        }
        
        # 选择合适的日志记录器
        logger = self._get_category_logger(category)
        
        # 记录结构化日志
        log_structured(
            logger=logger,
            category=category.value,
            operation=f"text_analysis_stage_{stage.value}",
            status="completed" if stage != AnalysisStage.ERROR_OCCURRED else "failed",
            message=message,
            metadata=log_entry
        )
        
    def log_preprocessing(self, session_id: str, original_text: str, 
                         preprocessed_segments: List[Dict[str, Any]],
                         preprocessing_config: Optional[Dict[str, Any]] = None):
        """
        记录文本预处理过程
        
        Args:
            session_id: 会话ID
            original_text: 原始文本
            preprocessed_segments: 预处理后的文本段
            preprocessing_config: 预处理配置
        """
        self.log_stage_event(
            session_id=session_id,
            stage=AnalysisStage.PREPROCESSING,
            category=TextAnalysisCategory.PREPROCESSING,
            message="文本预处理完成",
            data={
                "original_text_length": len(original_text),
                "segments_count": len(preprocessed_segments),
                "segments_preview": [
                    {
                        "text_preview": seg.get("text", "")[:100] + "..." if len(seg.get("text", "")) > 100 else seg.get("text", ""),
                        "type": seg.get("type", "unknown"),
                        "index": seg.get("index", -1)
                    } for seg in preprocessed_segments[:5]  # 只显示前5个
                ],
                "preprocessing_config": preprocessing_config or {}
            }
        )
        
    def log_strategy_selection(self, session_id: str, selected_strategy: str,
                              available_strategies: List[str],
                              selection_reason: str,
                              confidence: Optional[float] = None):
        """
        记录策略选择过程
        
        Args:
            session_id: 会话ID
            selected_strategy: 选中的策略
            available_strategies: 可用策略列表
            selection_reason: 选择原因
            confidence: 置信度
        """
        self.log_stage_event(
            session_id=session_id,
            stage=AnalysisStage.STRATEGY_SELECTION,
            category=TextAnalysisCategory.STRATEGY_SELECTION,
            message="分析策略选择完成",
            data={
                "selected_strategy": selected_strategy,
                "available_strategies": available_strategies,
                "selection_reason": selection_reason,
                "confidence": confidence
            }
        )
        
    def log_llm_request(self, session_id: str, llm_provider: str,
                       prompt: str, request_config: Optional[Dict[str, Any]] = None):
        """
        记录LLM请求详情
        
        Args:
            session_id: 会话ID
            llm_provider: LLM提供商
            prompt: 完整的请求提示词
            request_config: 请求配置
        """
        self.log_stage_event(
            session_id=session_id,
            stage=AnalysisStage.LLM_REQUEST_SENT,
            category=TextAnalysisCategory.LLM_REQUEST,
            message="LLM请求发送",
            data={
                "llm_provider": llm_provider,
                "prompt_length": len(prompt),
                "prompt_preview": prompt[:500] + "..." if len(prompt) > 500 else prompt,
                "full_prompt": prompt,  # 完整提示词用于调试
                "request_config": request_config or {},
                "request_timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
        
    def log_llm_response(self, session_id: str, llm_provider: str,
                        raw_response: str, response_metadata: Optional[Dict[str, Any]] = None,
                        duration_ms: Optional[float] = None):
        """
        记录LLM响应详情
        
        Args:
            session_id: 会话ID
            llm_provider: LLM提供商
            raw_response: 原始响应内容
            response_metadata: 响应元数据
            duration_ms: 响应时间
        """
        self.log_stage_event(
            session_id=session_id,
            stage=AnalysisStage.LLM_RESPONSE_RECEIVED,
            category=TextAnalysisCategory.LLM_REQUEST,
            message="LLM响应接收",
            data={
                "llm_provider": llm_provider,
                "response_length": len(raw_response),
                "response_preview": raw_response[:500] + "..." if len(raw_response) > 500 else raw_response,
                "full_response": raw_response,  # 完整响应用于调试
                "response_metadata": response_metadata or {},
                "response_timestamp": datetime.now(timezone.utc).isoformat()
            },
            duration_ms=duration_ms
        )
        
    def log_response_parsing(self, session_id: str, raw_response: str,
                           parsed_result: Optional[Dict[str, Any]] = None,
                           parsing_errors: Optional[List[str]] = None,
                           parsing_method: Optional[str] = None):
        """
        记录响应解析过程
        
        Args:
            session_id: 会话ID
            raw_response: 原始响应
            parsed_result: 解析结果
            parsing_errors: 解析错误
            parsing_method: 解析方法
        """
        self.log_stage_event(
            session_id=session_id,
            stage=AnalysisStage.RESPONSE_PARSING,
            category=TextAnalysisCategory.TEXT_ANALYSIS,
            message="响应解析完成",
            data={
                "raw_response_length": len(raw_response),
                "parsing_success": parsed_result is not None,
                "parsed_segments_count": len(parsed_result.get("segments", [])) if parsed_result else 0,
                "parsing_errors": parsing_errors or [],
                "parsing_method": parsing_method,
                "parsed_result_preview": {
                    "segments_preview": [
                        {
                            "text": seg.get("text", "")[:50] + "..." if len(seg.get("text", "")) > 50 else seg.get("text", ""),
                            "speaker": seg.get("speaker"),
                            "emotion": seg.get("emotion")
                        } for seg in (parsed_result.get("segments", []) if parsed_result else [])[:3]
                    ]
                } if parsed_result else None
            }
        )
        
    def log_voice_mapping(self, session_id: str, speaker_mappings: List[Dict[str, Any]],
                         mapping_stats: Optional[Dict[str, Any]] = None):
        """
        记录语音映射过程
        
        Args:
            session_id: 会话ID
            speaker_mappings: 说话人映射列表
            mapping_stats: 映射统计信息
        """
        self.log_stage_event(
            session_id=session_id,
            stage=AnalysisStage.VOICE_MAPPING,
            category=TextAnalysisCategory.VOICE_MAPPING,
            message="语音映射完成",
            data={
                "total_speakers": len(speaker_mappings),
                "speaker_mappings": speaker_mappings,
                "mapping_stats": mapping_stats or {},
                "mapping_summary": {
                    "speakers_with_voice": sum(1 for m in speaker_mappings if m.get("voice_id")),
                    "speakers_without_voice": sum(1 for m in speaker_mappings if not m.get("voice_id")),
                    "unique_voices_used": len(set(m.get("voice_id") for m in speaker_mappings if m.get("voice_id")))
                }
            }
        )
        
    def log_performance_metrics(self, session_id: str, metrics: Dict[str, Any]):
        """
        记录性能指标
        
        Args:
            session_id: 会话ID
            metrics: 性能指标字典
        """
        if session_id not in self.active_sessions:
            return
            
        session = self.active_sessions[session_id]
        
        self.log_stage_event(
            session_id=session_id,
            stage=AnalysisStage.RESULT_GENERATED,  # 假设性能指标在结果生成时记录
            category=TextAnalysisCategory.PERFORMANCE,
            message="性能指标记录",
            data={
                "session_metrics": metrics,
                "session_duration_ms": (time.time() - session.start_time.timestamp()) * 1000,
                "text_processing_speed": session.text_length / ((time.time() - session.start_time.timestamp()) or 1),  # 字符/秒
                "stage_timings": session.stage_timings
            }
        )
        
    def log_error(self, session_id: str, error_type: str, error_message: str,
                 stack_trace: Optional[str] = None,
                 recovery_action: Optional[str] = None,
                 error_context: Optional[Dict[str, Any]] = None):
        """
        记录错误信息
        
        Args:
            session_id: 会话ID
            error_type: 错误类型
            error_message: 错误消息
            stack_trace: 堆栈跟踪
            recovery_action: 恢复措施
            error_context: 错误上下文
        """
        self.log_stage_event(
            session_id=session_id,
            stage=AnalysisStage.ERROR_OCCURRED,
            category=TextAnalysisCategory.ERROR_HANDLING,
            message=f"错误发生: {error_message}",
            data={
                "error_type": error_type,
                "error_message": error_message,
                "stack_trace": stack_trace,
                "recovery_action": recovery_action,
                "error_context": error_context or {}
            }
        )
        
    def log_fallback_triggered(self, session_id: str, original_strategy: str,
                              fallback_strategy: str, fallback_reason: str):
        """
        记录降级机制触发
        
        Args:
            session_id: 会话ID
            original_strategy: 原始策略
            fallback_strategy: 降级策略
            fallback_reason: 降级原因
        """
        self.log_stage_event(
            session_id=session_id,
            stage=AnalysisStage.FALLBACK_TRIGGERED,
            category=TextAnalysisCategory.STRATEGY_SELECTION,
            message="降级机制触发",
            data={
                "original_strategy": original_strategy,
                "fallback_strategy": fallback_strategy,
                "fallback_reason": fallback_reason
            }
        )
        
    def log_final_result(self, session_id: str, final_segments: List[Dict[str, Any]],
                        result_metadata: Optional[Dict[str, Any]] = None):
        """
        记录最终分析结果
        
        Args:
            session_id: 会话ID
            final_segments: 最终的分析段落
            result_metadata: 结果元数据
        """
        if session_id not in self.active_sessions:
            return
            
        session = self.active_sessions[session_id]
        total_duration_ms = (time.time() - session.start_time.timestamp()) * 1000
        
        # 统计结果信息
        dialogue_count = sum(1 for seg in final_segments if seg.get("type") == "dialogue")
        narration_count = len(final_segments) - dialogue_count
        speakers_identified = len(set(seg.get("speaker") for seg in final_segments if seg.get("speaker")))
        
        self.log_stage_event(
            session_id=session_id,
            stage=AnalysisStage.RESULT_GENERATED,
            category=TextAnalysisCategory.TEXT_ANALYSIS,
            message="文本分析完成",
            data={
                "total_segments": len(final_segments),
                "dialogue_segments": dialogue_count,
                "narration_segments": narration_count,
                "speakers_identified": speakers_identified,
                "total_duration_ms": total_duration_ms,
                "processing_speed_chars_per_sec": session.text_length / (total_duration_ms / 1000) if total_duration_ms > 0 else 0,
                "result_metadata": result_metadata or {},
                "final_segments_preview": [
                    {
                        "text_preview": seg.get("text", "")[:100] + "..." if len(seg.get("text", "")) > 100 else seg.get("text", ""),
                        "speaker": seg.get("speaker"),
                        "emotion": seg.get("emotion"),
                        "voice_id": seg.get("voice_id"),
                        "type": seg.get("type")
                    } for seg in final_segments[:5]  # 只显示前5个
                ]
            },
            duration_ms=total_duration_ms
        )
        
    def close_session(self, session_id: str):
        """
        关闭分析会话
        
        Args:
            session_id: 会话ID
        """
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            
            # 记录会话关闭
            total_duration = time.time() - session.start_time.timestamp()
            
            self.logger.info(
                f"会话关闭: {session_id}, 总时长: {total_duration:.2f}s, "
                f"文本长度: {session.text_length}, 策略: {session.strategy}"
            )
            
            # 从活动会话中移除
            del self.active_sessions[session_id]
            
    def get_session_summary(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        获取会话摘要
        
        Args:
            session_id: 会话ID
            
        Returns:
            会话摘要信息
        """
        if session_id not in self.active_sessions:
            return None
            
        session = self.active_sessions[session_id]
        current_time = time.time()
        
        return {
            "session_id": session_id,
            "request_id": session.request_id,
            "start_time": session.start_time.isoformat(),
            "duration_ms": (current_time - session.start_time.timestamp()) * 1000,
            "text_length": session.text_length,
            "strategy": session.strategy,
            "stage_count": len(session.stage_timings),
            "stages_completed": list(session.stage_timings.keys()),
            "metadata": session.metadata
        }
        
    def get_all_active_sessions(self) -> List[Dict[str, Any]]:
        """
        获取所有活动会话的摘要
        
        Returns:
            所有活动会话的摘要列表
        """
        return [self.get_session_summary(sid) for sid in self.active_sessions.keys()]
        
    def _get_category_logger(self, category: TextAnalysisCategory) -> logging.Logger:
        """
        根据分类获取对应的日志记录器
        
        Args:
            category: 日志分类
            
        Returns:
            对应的日志记录器
        """
        if category == TextAnalysisCategory.LLM_REQUEST:
            return get_structured_logger("llm_requests")
        elif category == TextAnalysisCategory.VOICE_MAPPING:
            return get_structured_logger("voice_mapping")
        elif category == TextAnalysisCategory.PERFORMANCE:
            return get_structured_logger("text_analysis_performance")
        else:
            return get_structured_logger("text_analysis")
            
    def export_session_log(self, session_id: str, 
                          export_format: str = "json") -> Optional[str]:
        """
        导出会话日志
        
        Args:
            session_id: 会话ID
            export_format: 导出格式 ("json" 或 "text")
            
        Returns:
            导出的日志内容
        """
        if session_id not in self.active_sessions:
            return None
            
        session = self.active_sessions[session_id]
        
        if export_format == "json":
            return json.dumps(session.to_dict(), indent=2, ensure_ascii=False, default=str)
        else:
            # 简单文本格式
            lines = [
                f"会话ID: {session.session_id}",
                f"请求ID: {session.request_id}",
                f"开始时间: {session.start_time.isoformat()}",
                f"文本长度: {session.text_length}",
                f"策略: {session.strategy}",
                f"阶段时间记录: {session.stage_timings}",
                f"元数据: {session.metadata}"
            ]
            return "\n".join(lines)


# 全局实例
_text_analysis_logger: Optional[TextAnalysisLogger] = None

def get_text_analysis_logger() -> TextAnalysisLogger:
    """
    获取全局文本分析日志记录器实例
    
    Returns:
        TextAnalysisLogger: 文本分析日志记录器实例
    """
    global _text_analysis_logger
    if _text_analysis_logger is None:
        _text_analysis_logger = TextAnalysisLogger()
    return _text_analysis_logger

# 便捷函数
def create_analysis_session(original_text: str, strategy: str, 
                          metadata: Optional[Dict[str, Any]] = None) -> str:
    """创建分析会话的便捷函数"""
    return get_text_analysis_logger().create_session(original_text, strategy, metadata)

def log_analysis_stage(session_id: str, stage: AnalysisStage, 
                      category: TextAnalysisCategory, message: str,
                      data: Optional[Dict[str, Any]] = None,
                      duration_ms: Optional[float] = None):
    """记录分析阶段的便捷函数"""
    get_text_analysis_logger().log_stage_event(session_id, stage, category, message, data, duration_ms)

def close_analysis_session(session_id: str):
    """关闭分析会话的便捷函数"""
    get_text_analysis_logger().close_session(session_id)