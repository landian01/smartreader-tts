# -*- coding: utf-8 -*-
"""
Analysis Service
分析服务模块，提供文本分析的核心服务
"""

import time
from typing import List, Optional, Dict, Any
from ..core.analysis.models import TextSegment, AnalysisResult, SegmentType, Speaker, EmotionType
from ..core.analysis.coordinator import AnalysisCoordinator
from ..core.analysis.preprocessor import TextPreprocessor
from ..core.analysis.context_manager import ContextManager
from ..utils.logger import get_logger


class AnalysisService:
    """文本分析服务"""
    
    def __init__(self):
        """初始化分析服务"""
        self.logger = get_logger("analysis_service")
        self.preprocessor = TextPreprocessor()
        self.coordinator = AnalysisCoordinator()
        self.context_manager = ContextManager()
    
    def analyze_text(self, text: str, analysis_type: str = "basic", enable_context: bool = False, 
                   context_id: Optional[str] = None, language: str = "zh", **kwargs) -> AnalysisResult:
        """
        分析文本
        
        Args:
            text: 要分析的文本
            analysis_type: 分析类型 (basic, rule, llm, hybrid)
            enable_context: 是否启用上下文分析
            context_id: 上下文ID
            language: 文本语言
            **kwargs: 额外的分析参数
            
        Returns:
            AnalysisResult: 分析结果
        """
        start_time = time.time()
        
        try:
            self.logger.log_analysis_start(len(text), analysis_type)
            
            # 如果启用上下文分析，使用上下文管理器
            if enable_context and context_id:
                result = self.context_manager.analyze_with_context(
                    context_id=context_id,
                    text=text,
                    analysis_type=analysis_type,
                    language=language
                )
            else:
                # 使用协调器进行分析
                result = self.coordinator.analyze_text(
                    text=text,
                    analysis_type=analysis_type,
                    language=language,
                    **kwargs
                )
            
            # 更新处理时间
            result.total_processing_time = time.time() - start_time
            result.analysis_metadata.update({
                "service_version": "2.0.0",
                "language": language,
                "context_used": enable_context,
                "context_id": context_id
            })
            
            self.logger.log_analysis_complete(result.total_processing_time, result.total_segments)
            
            return result
            
        except Exception as e:
            self.logger.log_error("文本分析失败", str(e), f"文本长度: {len(text)}, 分析类型: {analysis_type}")
            raise
    
    def preprocess_text(self, text: str, language: str = "zh") -> List[TextSegment]:
        """
        预处理文本，分割成片段
        
        Args:
            text: 原始文本
            language: 文本语言
            
        Returns:
            List[TextSegment]: 文本片段列表
        """
        try:
            # 使用专业的预处理器
            processed_text = self.preprocessor.preprocess(text, language)
            return processed_text.segments
        except Exception as e:
            self.logger.log_error("文本预处理失败", str(e))
            # 回退到简单处理
            return self._fallback_preprocess(text)
    
    def _fallback_preprocess(self, text: str) -> List[TextSegment]:
        """
        回退的简单文本预处理
        
        Args:
            text: 原始文本
            
        Returns:
            List[TextSegment]: 文本片段列表
        """
        segments = []
        
        # 按句号分割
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
        # 使用预处理器的方法
        return self.preprocessor._is_dialogue(text)
    
    def _extract_speaker(self, text: str) -> Optional[str]:
        """
        提取说话人
        
        Args:
            text: 文本内容
            
        Returns:
            Optional[str]: 说话人名称
        """
        # 使用预处理器的方法
        return self.preprocessor._extract_speaker(text)
    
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
    
    def create_context(self, name: str, description: Optional[str] = None, 
                      language: str = "zh") -> str:
        """
        创建分析上下文
        
        Args:
            name: 上下文名称
            description: 上下文描述
            language: 语言
            
        Returns:
            str: 上下文ID
        """
        return self.context_manager.create_context(name, description, language)
    
    def add_text_to_context(self, context_id: str, text: str) -> bool:
        """
        添加文本到上下文
        
        Args:
            context_id: 上下文ID
            text: 文本内容
            
        Returns:
            bool: 是否成功
        """
        return self.context_manager.add_text_to_context(context_id, text)
    
    def get_context_info(self, context_id: str) -> Optional[Dict[str, Any]]:
        """
        获取上下文信息
        
        Args:
            context_id: 上下文ID
            
        Returns:
            Optional[Dict[str, Any]]: 上下文信息
        """
        return self.context_manager.get_context_info(context_id)
    
    def list_contexts(self) -> List[Dict[str, Any]]:
        """
        列出所有上下文
        
        Returns:
            List[Dict[str, Any]]: 上下文列表
        """
        return self.context_manager.list_contexts()
    
    def delete_context(self, context_id: str) -> bool:
        """
        删除上下文
        
        Args:
            context_id: 上下文ID
            
        Returns:
            bool: 是否成功
        """
        return self.context_manager.delete_context(context_id)
    
    def get_available_analysis_types(self) -> List[str]:
        """
        获取可用的分析类型
        
        Returns:
            List[str]: 分析类型列表
        """
        return self.coordinator.get_available_analysis_types()
    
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
    
    def get_service_status(self) -> Dict[str, Any]:
        """
        获取服务状态
        
        Returns:
            Dict[str, Any]: 服务状态
        """
        return {
            "preprocessor": {
                "status": "active",
                "available_rules": len(self.preprocessor.rules) if hasattr(self.preprocessor, 'rules') else 0
            },
            "coordinator": {
                "status": "active",
                "available_analyzers": self.coordinator.get_available_analysis_types()
            },
            "context_manager": {
                "status": "active",
                "active_contexts": len(self.context_manager.contexts)
            }
        }