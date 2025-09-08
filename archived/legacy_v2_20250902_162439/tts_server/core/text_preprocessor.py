#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文本预处理器
负责文本的初步清洗、分段和基础结构识别
"""

import re
import time
from typing import List, Dict, Any, Tuple
from tts_server.core.data_models import TextSegment, PreprocessResult, SegmentType, EmotionType
from tts_server.logger_config import get_logger
from tts_server.debug.events import TextPreprocessEvent, PerformanceEvent, ErrorDetailEvent
from tts_server.debug.websocket_manager import DebugWebSocketManager

# 配置日志记录器
logger = get_logger("tts_server.preprocessor")


class TextPreprocessor:
    """文本预处理器"""
    
    def __init__(self):
        """初始化预处理器（简化版）"""
        # 简化的清理模式
        self.cleanup_patterns = [
            (r'\s+', ' '),           # 多个空白字符替换为单个空格
            (r'^\s+|\s+$', ''),     # 去除首尾空白
            (r'[\u200b-\u200f]', ''),  # 去除零宽字符
        ]
        
        # === 调试事件系统 ===
        self.debug_manager = DebugWebSocketManager()
        self._current_session_id = 'default'
    
    def set_debug_session(self, session_id: str):
        """设置当前调试会话ID"""
        self._current_session_id = session_id
    
    async def preprocess(self, text: str, context: str = "") -> PreprocessResult:
        """
        预处理文本，融合分段类型标记
        """
        start_time = time.time()
        
        # 推送预处理开始事件
        start_event = TextPreprocessEvent(
            session_id=self._current_session_id,
            original_text=text,
            processed_text="",  # 稍后更新
            processing_time_ms=0,
            changes_made=["开始预处理"]
        )
        await self.debug_manager.push_event(start_event)
        
        try:
            logger.debug(f"开始预处理文本: {text[:50]}...")
            # 1. 分段+类型识别
            seg_typed = self._segment_text(text)
            text_segments = []
            for i, (segment_text, segment_type) in enumerate(seg_typed):
                text_segment = TextSegment(
                    text=segment_text,
                    type=SegmentType.DIALOGUE if segment_type == 'dialogue' else SegmentType.NARRATION,
                    speaker="",  # 不提取说话人信息
                    index=i,
                    confidence=0.8  # 预处理阶段的基础置信度
                )
                text_segments.append(text_segment)
            for seg in text_segments:
                print(f"【预处理结果】片段内容: '{seg.text}' | 类型: {seg.type}")
            processing_time = time.time() - start_time
            result = PreprocessResult(
                segments=text_segments,
                original_text=text,
                cleaned_text=text,
                processing_time=processing_time,
                metadata={
                    "total_segments": len(text_segments),
                    "dialogue_segments": len([s for s in text_segments if s.type == SegmentType.DIALOGUE]),
                    "narration_segments": len([s for s in text_segments if s.type == SegmentType.NARRATION]),
                    "unknown_segments": len([s for s in text_segments if s.type == SegmentType.UNKNOWN])
                }
            )
            logger.info(f"预处理完成，生成 {len(text_segments)} 个片段，耗时 {processing_time:.3f}s")
            
            # 推送预处理完成事件
            complete_event = TextPreprocessEvent(
                session_id=self._current_session_id,
                original_text=text,
                processed_text="".join([s.text for s in text_segments]),
                processing_time_ms=processing_time * 1000,
                changes_made=[f"生成 {len(text_segments)} 个片段"]
            )
            await self.debug_manager.push_event(complete_event)
            
            # 推送性能指标事件
            perf_event = PerformanceEvent(
                session_id=self._current_session_id,
                operation_name="text_preprocessing",
                duration_ms=processing_time * 1000,
                throughput=len(text) / processing_time if processing_time > 0 else 0
            )
            await self.debug_manager.push_event(perf_event)
            
            return result
        except Exception as e:
            logger.error(f"预处理失败: {e}")
            
            # 推送错误事件
            error_event = ErrorDetailEvent(
                session_id=self._current_session_id,
                error_type=type(e).__name__,
                error_message=str(e),
                error_location="TextPreprocessor.preprocess",
                context_data={
                    "input_text_length": len(text),
                    "context": context
                }
            )
            await self.debug_manager.push_event(error_event)
            
            return PreprocessResult(
                segments=[
                    TextSegment(
                        text=text,
                        type=SegmentType.UNKNOWN,
                        index=0,
                        confidence=0.1
                    )
                ],
                original_text=text,
                cleaned_text=text,
                processing_time=time.time() - start_time,
                metadata={"error": str(e)}
            )
    
    def _clean_text(self, text: str) -> str:
        """
        清洗文本
        
        Args:
            text: 原始文本
            
        Returns:
            str: 清洗后的文本
        """
        cleaned = text
        
        # 应用清理模式
        for pattern, replacement in self.cleanup_patterns:
            cleaned = re.sub(pattern, replacement, cleaned)
        
        return cleaned
    
    def _segment_text(self, text: str) -> List[Tuple[str, str]]:
        """
        基础分段：支持中英文引号，正确识别对话和旁白
        Args:
            text: 原始文本
        Returns:
            List[Tuple[str, str]]: (片段文本, 类型) 的列表
        """
        # 定义引号对
        quote_pairs = [
            ('“', '”'),   # 中文引号
            ('"', '"'),   # 英文引号
            ("'", "'"),   # 英文单引号（可选）
        ]
        
        segments = []
        current_text = ''
        quote_stack = []  # 引号栈，处理嵌套情况
        
        i = 0
        while i < len(text):
            char = text[i]
            
            # 检查是否是开引号
            is_open_quote = False
            is_close_quote = False
            matching_close = None
            
            for open_q, close_q in quote_pairs:
                if char == open_q and (not quote_stack or quote_stack[-1] != close_q):
                    # 这是一个开引号
                    is_open_quote = True
                    matching_close = close_q
                    break
                elif char == close_q and quote_stack and quote_stack[-1] == close_q:
                    # 这是一个匹配的闭引号
                    is_close_quote = True
                    break
            
            if is_open_quote:
                # 遇到开引号：保存之前的旁白（如果有），开始对话
                if current_text.strip():
                    segments.append((current_text.strip(), 'narration'))
                current_text = char  # 开始新片段，包含开引号
                quote_stack.append(matching_close)  # 压入预期的闭引号
            elif is_close_quote:
                # 遇到闭引号：结束当前对话
                current_text += char  # 包含闭引号
                if current_text.strip():
                    segments.append((current_text.strip(), 'dialogue'))
                current_text = ''
                quote_stack.pop()  # 弹出引号栈
            else:
                current_text += char
            
            i += 1
        
        # 处理剩余文本
        if current_text.strip():
            # 如果还有未闭合的引号，当作对话；否则当作旁白
            segment_type = 'dialogue' if quote_stack else 'narration'
            segments.append((current_text.strip(), segment_type))
        
        # 如果没有分段，将整个文本作为旁白
        if not segments:
            segments.append((text.strip(), 'narration'))
        
        # 记录分段结果
        for s, t in segments:
            logger.info(f"分段内容: '{s}' | 类型: {t}")
        
        return segments
    
