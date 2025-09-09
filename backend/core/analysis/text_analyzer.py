# -*- coding: utf-8 -*-
"""
Unified Text Analyzer
统一文本分析器，整合预处理器、规则分析器和LLM分析器，提供智能文本分析功能
"""

import time
import logging
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum

from .coordinator import AnalysisCoordinator, CoordinatorConfig, AnalysisStrategy
from .preprocessor import TextPreprocessor, PreprocessingConfig
from .rule_analyzer import RuleAnalyzer, RuleAnalyzerConfig
from .context_manager import ContextManager, ContextManagerConfig
from .models.text_segment import TextSegment, SegmentType, EmotionType
from .models.analysis_result import AnalysisResult
from .models.speaker import Speaker, GenderType, AgeGroup

logger = logging.getLogger(__name__)


class AnalysisPriority(Enum):
    """分析优先级枚举"""
    SPEED = "speed"          # 速度优先
    ACCURACY = "accuracy"    # 准确性优先
    BALANCED = "balanced"    # 平衡模式
    COMPREHENSIVE = "comprehensive"  # 全面分析


@dataclass
class TextAnalyzerConfig:
    """统一文本分析器配置"""
    # 基础配置
    coordinator_config: Optional[CoordinatorConfig] = None
    default_priority: AnalysisPriority = AnalysisPriority.BALANCED
    
    # 分析选项
    enable_dialogue_detection: bool = True
    enable_emotion_detection: bool = True
    enable_character_analysis: bool = True
    enable_context_tracking: bool = True
    
    # 输出选项
    include_raw_analysis: bool = False
    include_performance_metrics: bool = True
    include_speaker_profiles: bool = True
    
    # 高级选项
    max_text_length: int = 50000
    enable_streaming: bool = False
    auto_optimize: bool = True


class UnifiedTextAnalyzer:
    """统一文本分析器，提供智能文本分析功能"""
    
    def __init__(self, config: Optional[TextAnalyzerConfig] = None):
        """
        初始化统一文本分析器
        
        Args:
            config: 分析器配置
        """
        self.config = config or TextAnalyzerConfig()
        
        # 初始化分析协调器
        self.coordinator = AnalysisCoordinator(self.config.coordinator_config)
        
        # 分析统计
        self.analysis_stats = {
            'total_texts_analyzed': 0,
            'total_characters_processed': 0,
            'average_analysis_time': 0.0,
            'success_rate': 1.0,
            'strategy_usage': {},
            'priority_usage': {}
        }
        
        logger.info("统一文本分析器初始化完成")
    
    def analyze_text(self, text: str, context: str = "", 
                    priority: Optional[AnalysisPriority] = None,
                    strategy: Optional[AnalysisStrategy] = None) -> AnalysisResult:
        """
        分析文本的主入口方法
        
        Args:
            text: 要分析的文本
            context: 上下文信息
            priority: 分析优先级
            strategy: 分析策略
            
        Returns:
            AnalysisResult: 完整的分析结果
        """
        start_time = time.time()
        
        try:
            logger.info(f"开始分析文本，长度: {len(text)} 字符")
            
            # 验证输入
            if not text or not text.strip():
                raise ValueError("输入文本不能为空")
            
            if len(text) > self.config.max_text_length:
                logger.warning(f"文本长度超过限制 ({len(text)} > {self.config.max_text_length})，将被截断")
                text = text[:self.config.max_text_length]
            
            # 选择分析优先级
            selected_priority = priority or self.config.default_priority
            self._update_priority_usage(selected_priority)
            
            # 根据优先级选择策略
            if strategy is None:
                strategy = self._select_strategy_by_priority(selected_priority, text)
            
            # 执行分析
            result = self.coordinator.analyze_text(text, context, strategy)
            
            # 后处理结果
            result = self._post_process_result(result, selected_priority)
            
            # 更新统计信息
            self._update_analysis_stats(result, time.time() - start_time)
            
            logger.info(f"文本分析完成，耗时: {result.total_processing_time:.3f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"文本分析失败: {e}")
            # 返回错误结果
            return self._create_error_result(text, str(e))
    
    def analyze_dialogue(self, text: str) -> List[TextSegment]:
        """
        专门分析对话内容
        
        Args:
            text: 输入文本
            
        Returns:
            List[TextSegment]: 对话片段列表
        """
        result = self.analyze_text(text, strategy=AnalysisStrategy.RULE_BASED)
        return result.get_dialogue_segments()
    
    def analyze_emotions(self, text: str) -> Dict[str, float]:
        """
        分析文本情感
        
        Args:
            text: 输入文本
            
        Returns:
            Dict[str, float]: 情感得分字典
        """
        result = self.analyze_text(text, strategy=AnalysisStrategy.RULE_BASED)
        
        # 统计情感分布
        emotion_stats = {}
        for segment in result.segments:
            if segment.emotion:
                emotion_name = segment.emotion.value
                emotion_stats[emotion_name] = emotion_stats.get(emotion_name, 0) + 1
        
        # 转换为比例
        total_segments = len(result.segments)
        if total_segments > 0:
            for emotion in emotion_stats:
                emotion_stats[emotion] /= total_segments
        
        return emotion_stats
    
    def analyze_characters(self, text: str) -> List[Speaker]:
        """
        分析文本中的角色
        
        Args:
            text: 输入文本
            
        Returns:
            List[Speaker]: 角色列表
        """
        result = self.analyze_text(text, strategy=AnalysisStrategy.CONTEXT_AWARE)
        
        # 从分析结果中提取角色信息
        characters = {}
        for segment in result.segments:
            if segment.speaker and segment.speaker.strip():
                speaker_name = segment.speaker.strip()
                if speaker_name not in characters:
                    characters[speaker_name] = {
                        'name': speaker_name,
                        'total_segments': 0,
                        'dialogue_count': 0,
                        'emotions': set(),
                        'avg_confidence': 0.0
                    }
                
                characters[speaker_name]['total_segments'] += 1
                if segment.type == SegmentType.DIALOGUE:
                    characters[speaker_name]['dialogue_count'] += 1
                if segment.emotion:
                    characters[speaker_name]['emotions'].add(segment.emotion.value)
        
        # 转换为Speaker对象
        speaker_list = []
        for name, data in characters.items():
            speaker = Speaker(
                name=name,
                gender=GenderType.UNKNOWN,  # 需要进一步分析
                age_group=AgeGroup.UNKNOWN,  # 需要进一步分析
                total_segments=data['total_segments'],
                dialogue_count=data['dialogue_count'],
                emotions=list(data['emotions'])
            )
            speaker_list.append(speaker)
        
        return speaker_list
    
    def analyze_narration(self, text: str) -> List[TextSegment]:
        """
        分析旁白内容
        
        Args:
            text: 输入文本
            
        Returns:
            List[TextSegment]: 旁白片段列表
        """
        result = self.analyze_text(text)
        return result.get_narration_segments()
    
    def get_character_profile(self, character_name: str, text: str) -> Optional[Dict[str, Any]]:
        """
        获取角色详细画像
        
        Args:
            character_name: 角色名称
            text: 文本内容
            
        Returns:
            Optional[Dict[str, Any]]: 角色画像信息
        """
        if not character_name or not character_name.strip():
            return None
        
        result = self.analyze_text(text, strategy=AnalysisStrategy.CONTEXT_AWARE)
        character_segments = result.get_segments_by_speaker(character_name.strip())
        
        if not character_segments:
            return None
        
        # 构建角色画像
        profile = {
            'name': character_name.strip(),
            'total_segments': len(character_segments),
            'dialogue_count': len([s for s in character_segments if s.type == SegmentType.DIALOGUE]),
            'narration_count': len([s for s in character_segments if s.type == SegmentType.NARRATION]),
            'emotions': {},
            'avg_confidence': 0.0,
            'voice_id': None,
            'personality_traits': [],
            'dialogue_examples': []
        }
        
        # 统计情感分布
        for segment in character_segments:
            if segment.emotion:
                emotion_name = segment.emotion.value
                profile['emotions'][emotion_name] = profile['emotions'].get(emotion_name, 0) + 1
            
            if segment.voice_id:
                profile['voice_id'] = segment.voice_id
            
            # 收集对话示例
            if segment.type == SegmentType.DIALOGUE and len(profile['dialogue_examples']) < 3:
                profile['dialogue_examples'].append(segment.text)
        
        # 计算平均置信度
        if character_segments:
            total_confidence = sum(segment.confidence for segment in character_segments)
            profile['avg_confidence'] = total_confidence / len(character_segments)
        
        return profile
    
    def batch_analyze(self, texts: List[str], priority: Optional[AnalysisPriority] = None) -> List[AnalysisResult]:
        """
        批量分析文本
        
        Args:
            texts: 文本列表
            priority: 分析优先级
            
        Returns:
            List[AnalysisResult]: 分析结果列表
        """
        logger.info(f"开始批量分析 {len(texts)} 个文本")
        
        # 根据优先级选择策略
        strategy = self._select_strategy_by_priority(priority or self.config.default_priority, "")
        
        # 使用协调器的批量分析功能
        results = self.coordinator.analyze_batch(texts, strategy)
        
        # 更新统计信息
        successful_results = [r for r in results if r.is_successful()]
        self.analysis_stats['total_texts_analyzed'] += len(texts)
        self.analysis_stats['total_characters_processed'] += sum(len(text) for text in texts)
        self.analysis_stats['success_rate'] = len(successful_results) / len(texts) if texts else 1.0
        
        logger.info(f"批量分析完成，成功率: {len(successful_results)}/{len(texts)}")
        
        return results
    
    def analyze_stream(self, text_stream, priority: Optional[AnalysisPriority] = None):
        """
        流式分析文本（生成器）
        
        Args:
            text_stream: 文本流
            priority: 分析优先级
            
        Yields:
            AnalysisResult: 分析结果
        """
        if not self.config.enable_streaming:
            logger.warning("流式分析未启用，使用批量分析")
            # 收集所有文本并批量分析
            all_text = ''.join(text_stream)
            yield self.analyze_text(all_text, priority=priority)
            return
        
        strategy = self._select_strategy_by_priority(priority or self.config.default_priority, "")
        
        for text_chunk in text_stream:
            if text_chunk.strip():
                result = self.analyze_text(text_chunk, strategy=strategy)
                yield result
    
    def get_analysis_summary(self, result: AnalysisResult) -> Dict[str, Any]:
        """
        获取分析结果摘要
        
        Args:
            result: 分析结果
            
        Returns:
            Dict[str, Any]: 分析摘要
        """
        summary = {
            'text_length': len(result.original_text),
            'total_segments': result.total_segments,
            'dialogue_ratio': result.dialogue_count / result.total_segments if result.total_segments > 0 else 0,
            'narration_ratio': result.narration_count / result.total_segments if result.total_segments > 0 else 0,
            'unique_speakers': len(result.speakers_detected),
            'unique_emotions': len(result.emotions_detected),
            'average_confidence': result.average_confidence,
            'quality_score': result.get_quality_score(),
            'processing_time': result.total_processing_time
        }
        
        if self.config.include_speaker_profiles:
            summary['speaker_profiles'] = {}
            for speaker in result.speakers_detected:
                speaker_segments = result.get_segments_by_speaker(speaker)
                summary['speaker_profiles'][speaker] = {
                    'segment_count': len(speaker_segments),
                    'dialogue_count': len([s for s in speaker_segments if s.type == SegmentType.DIALOGUE]),
                    'avg_confidence': sum(s.confidence for s in speaker_segments) / len(speaker_segments) if speaker_segments else 0,
                    'emotions': list(set(s.emotion.value for s in speaker_segments if s.emotion))
                }
        
        return summary
    
    def get_performance_report(self) -> Dict[str, Any]:
        """
        获取性能报告
        
        Returns:
            Dict[str, Any]: 性能报告
        """
        coordinator_stats = self.coordinator.get_statistics()
        
        return {
            'analyzer_stats': self.analysis_stats.copy(),
            'coordinator_stats': coordinator_stats,
            'performance_metrics': {
                'efficiency_score': self._calculate_efficiency_score(),
                'reliability_score': self.analysis_stats['success_rate'],
                'throughput': self._calculate_throughput(),
                'average_latency': self.analysis_stats['average_analysis_time']
            }
        }
    
    def optimize_for_use_case(self, use_case: str):
        """
        根据使用场景优化分析器
        
        Args:
            use_case: 使用场景 ('real_time', 'batch_processing', 'high_accuracy', 'conversational')
        """
        logger.info(f"优化分析器用于场景: {use_case}")
        
        if use_case == 'real_time':
            # 实时场景：速度优先
            self.config.default_priority = AnalysisPriority.SPEED
            self.config.coordinator_config.max_processing_time = 2.0
            self.config.enable_context_tracking = False
            
        elif use_case == 'batch_processing':
            # 批量处理：平衡模式
            self.config.default_priority = AnalysisPriority.BALANCED
            self.config.coordinator_config.enable_parallel_processing = True
            self.config.coordinator_config.max_workers = 8
            
        elif use_case == 'high_accuracy':
            # 高准确性：准确性优先
            self.config.default_priority = AnalysisPriority.ACCURACY
            self.config.coordinator_config.enable_quality_validation = True
            self.config.coordinator_config.min_confidence_threshold = 0.8
            
        elif use_case == 'conversational':
            # 对话场景：上下文感知
            self.config.default_priority = AnalysisPriority.COMPREHENSIVE
            self.config.enable_context_tracking = True
            self.config.coordinator_config.context_window_size = 20
        
        # 重新优化协调器
        self.coordinator.optimize_performance()
        
        logger.info(f"分析器已优化用于 {use_case} 场景")
    
    def _select_strategy_by_priority(self, priority: AnalysisPriority, text: str) -> AnalysisStrategy:
        """根据优先级选择分析策略"""
        if priority == AnalysisPriority.SPEED:
            return AnalysisStrategy.RULE_BASED
        elif priority == AnalysisPriority.ACCURACY:
            return AnalysisStrategy.CONTEXT_AWARE
        elif priority == AnalysisPriority.BALANCED:
            return self.coordinator.get_optimal_strategy(text)
        elif priority == AnalysisPriority.COMPREHENSIVE:
            return AnalysisStrategy.HYBRID
        else:
            return AnalysisStrategy.RULE_BASED
    
    def _post_process_result(self, result: AnalysisResult, priority: AnalysisPriority) -> AnalysisResult:
        """后处理分析结果"""
        # 根据配置决定是否包含原始分析数据
        if not self.config.include_raw_analysis:
            for segment in result.segments:
                segment.raw_analysis = None
        
        # 根据配置决定是否包含性能指标
        if not self.config.include_performance_metrics:
            result.analysis_metadata.pop('coordinator_metrics', None)
            result.analysis_metadata.pop('performance_stats', None)
        
        # 添加优先级信息
        result.analysis_metadata['analysis_priority'] = priority.value
        
        return result
    
    def _update_analysis_stats(self, result: AnalysisResult, processing_time: float):
        """更新分析统计信息"""
        self.analysis_stats['total_texts_analyzed'] += 1
        self.analysis_stats['total_characters_processed'] += len(result.original_text)
        
        # 更新平均分析时间
        if self.analysis_stats['total_texts_analyzed'] == 1:
            self.analysis_stats['average_analysis_time'] = processing_time
        else:
            # 使用滑动平均
            current_avg = self.analysis_stats['average_analysis_time']
            self.analysis_stats['average_analysis_time'] = current_avg * 0.9 + processing_time * 0.1
        
        # 更新成功率
        if not result.is_successful():
            current_success_rate = self.analysis_stats['success_rate']
            total_analyses = self.analysis_stats['total_texts_analyzed']
            self.analysis_stats['success_rate'] = (current_success_rate * (total_analyses - 1)) / total_analyses
    
    def _update_priority_usage(self, priority: AnalysisPriority):
        """更新优先级使用统计"""
        priority_name = priority.value
        self.analysis_stats['priority_usage'][priority_name] = (
            self.analysis_stats['priority_usage'].get(priority_name, 0) + 1
        )
    
    def _calculate_efficiency_score(self) -> float:
        """计算效率分数"""
        if self.analysis_stats['total_texts_analyzed'] == 0:
            return 0.0
        
        # 综合考虑成功率、处理时间和资源利用率
        success_rate = self.analysis_stats['success_rate']
        avg_time = self.analysis_stats['average_analysis_time']
        
        # 时间效率分数（处理时间越短分数越高）
        time_score = max(0, 1.0 - avg_time / 5.0)  # 5秒为基准
        
        # 综合效率分数
        efficiency_score = (success_rate * 0.7 + time_score * 0.3)
        
        return min(1.0, max(0.0, efficiency_score))
    
    def _calculate_throughput(self) -> float:
        """计算吞吐量（字符/秒）"""
        if self.analysis_stats['total_texts_analyzed'] == 0:
            return 0.0
        
        total_chars = self.analysis_stats['total_characters_processed']
        total_time = self.analysis_stats['total_texts_analyzed'] * self.analysis_stats['average_analysis_time']
        
        return total_chars / total_time if total_time > 0 else 0.0
    
    def _create_error_result(self, text: str, error_message: str) -> AnalysisResult:
        """创建错误结果"""
        return AnalysisResult(
            original_text=text,
            segments=[],
            total_processing_time=0.0,
            average_confidence=0.0,
            analysis_metadata={
                'error': error_message,
                'error_type': 'analysis_error'
            }
        )
    
    def reset_statistics(self):
        """重置统计信息"""
        self.analysis_stats = {
            'total_texts_analyzed': 0,
            'total_characters_processed': 0,
            'average_analysis_time': 0.0,
            'success_rate': 1.0,
            'strategy_usage': {},
            'priority_usage': {}
        }
        
        self.coordinator.reset_statistics()
        
        logger.info("分析器统计信息已重置")
    
    def __str__(self) -> str:
        """字符串表示"""
        return (
            f"UnifiedTextAnalyzer(texts_analyzed={self.analysis_stats['total_texts_analyzed']}, "
            f"success_rate={self.analysis_stats['success_rate']:.2%}, "
            f"avg_time={self.analysis_stats['average_analysis_time']:.3f}s)"
        )
    
    def __repr__(self) -> str:
        """对象表示"""
        return f"UnifiedTextAnalyzer(config={self.config}, stats={self.analysis_stats})"