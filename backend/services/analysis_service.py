# -*- coding: utf-8 -*-
"""
Analysis Service
分析服务模块，提供文本分析的核心服务
"""

import time
from typing import List, Optional, Dict, Any
from ..core.analysis.models import TextSegment, AnalysisResult, SegmentType, Speaker, EmotionType
from ..utils.logger import get_logger


class AnalysisService:
    """文本分析服务"""
    
    def __init__(self):
        """初始化分析服务"""
        self.logger = get_logger("analysis_service")
    
    def analyze_text(self, text: str, **kwargs) -> AnalysisResult:
        """
        分析文本
        
        Args:
            text: 要分析的文本
            **kwargs: 额外的分析参数
            
        Returns:
            AnalysisResult: 分析结果
        """
        start_time = time.time()
        
        try:
            self.logger.log_analysis_start(len(text), "basic_text_analysis")
            
            # 基础文本预处理
            segments = self._preprocess_text(text)
            
            # 创建分析结果
            result = AnalysisResult(
                segments=segments,
                original_text=text,
                total_segments=len(segments),
                dialogue_count=sum(1 for s in segments if s.type == SegmentType.DIALOGUE),
                narration_count=sum(1 for s in segments if s.type == SegmentType.NARRATION),
                total_processing_time=time.time() - start_time,
                analysis_metadata={"method": "basic_analysis", **kwargs}
            )
            
            # 更新统计信息
            result.update_statistics()
            
            self.logger.log_analysis_complete(result.total_processing_time, result.total_segments)
            
            return result
            
        except Exception as e:
            self.logger.log_error("文本分析失败", str(e), f"文本长度: {len(text)}")
            raise
    
    def _preprocess_text(self, text: str) -> List[TextSegment]:
        """
        预处理文本，分割成片段
        
        Args:
            text: 原始文本
            
        Returns:
            List[TextSegment]: 文本片段列表
        """
        segments = []
        
        # 简单的按句号分割
        sentences = text.split('。')
        
        for i, sentence in enumerate(sentences):
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # 简单的规则判断是否为对话
            if self._is_dialogue(sentence):
                segment = TextSegment(
                    text=sentence + '。',
                    type=SegmentType.DIALOGUE,
                    speaker=self._extract_speaker(sentence),
                    index=i
                )
            else:
                segment = TextSegment(
                    text=sentence + '。',
                    type=SegmentType.NARRATION,
                    index=i
                )
            
            segments.append(segment)
            self.logger.log_segment_created(segment.type.value, segment.speaker, segment.confidence)
        
        return segments
    
    def _is_dialogue(self, text: str) -> bool:
        """
        判断是否为对话
        
        Args:
            text: 文本内容
            
        Returns:
            bool: 是否为对话
        """
        # 简单的启发式规则
        dialogue_indicators = ['"', '"', '"', '"', '「', '」', '『', '』']
        
        for indicator in dialogue_indicators:
            if indicator in text:
                return True
        
        # 检查是否包含说话人标识
        if '：' in text or ':' in text:
            return True
        
        return False
    
    def _extract_speaker(self, text: str) -> Optional[str]:
        """
        提取说话人
        
        Args:
            text: 文本内容
            
        Returns:
            Optional[str]: 说话人名称
        """
        # 查找冒号前的说话人
        if '：' in text:
            parts = text.split('：', 1)
            speaker = parts[0].strip()
            # 移除引号
            speaker = speaker.replace('"', '').replace('"', '').replace('「', '').replace('」', '')
            return speaker if speaker else None
        
        if ':' in text:
            parts = text.split(':', 1)
            speaker = parts[0].strip()
            # 移除引号
            speaker = speaker.replace('"', '').replace('"', '').replace('「', '').replace('」', '')
            return speaker if speaker else None
        
        return None
    
    def get_analysis_statistics(self, result: AnalysisResult) -> Dict[str, Any]:
        """
        获取分析统计信息
        
        Args:
            result: 分析结果
            
        Returns:
            Dict[str, Any]: 统计信息
        """
        return {
            "basic_stats": result.get_statistics_summary(),
            "speaker_stats": result.get_speaker_statistics(),
            "quality_score": result.get_quality_score(),
            "is_successful": result.is_successful()
        }
    
    def validate_analysis_result(self, result: AnalysisResult) -> bool:
        """
        验证分析结果
        
        Args:
            result: 分析结果
            
        Returns:
            bool: 验证是否通过
        """
        try:
            # 检查基本字段
            if not result.segments:
                self.logger.warning("分析结果没有片段")
                return False
            
            if not result.original_text:
                self.logger.warning("分析结果没有原始文本")
                return False
            
            # 检查索引连续性
            for i, segment in enumerate(result.segments):
                if segment.index != i:
                    self.logger.error(f"片段索引不连续: 期望 {i}, 实际 {segment.index}")
                    return False
            
            # 检查文本内容
            for segment in result.segments:
                if not segment.text or not segment.text.strip():
                    self.logger.error(f"片段 {segment.index} 没有文本内容")
                    return False
            
            # 检查对话片段的说话人
            for segment in result.segments:
                if segment.type == SegmentType.DIALOGUE and not segment.has_speaker():
                    self.logger.warning(f"对话片段 {segment.index} 没有说话人信息")
            
            self.logger.info("分析结果验证通过")
            return True
            
        except Exception as e:
            self.logger.log_error("分析结果验证失败", str(e))
            return False