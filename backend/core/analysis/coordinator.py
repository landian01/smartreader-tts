# -*- coding: utf-8 -*-
"""
Analysis Coordinator
分析协调器，统筹整个文本分析流程，整合预处理器、规则分析器和上下文管理器
"""

import time
import logging
import asyncio
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .preprocessor import TextPreprocessor, PreprocessingConfig, TextFeatures
from .rule_analyzer import RuleAnalyzer, RuleAnalyzerConfig
from .context_manager import ContextManager, ContextManagerConfig
from .models.text_segment import TextSegment, SegmentType, EmotionType
from .models.analysis_result import AnalysisResult
from .models.speaker import Speaker, GenderType, AgeGroup
from .models.context_models import DialogueContext, SpeakerContext, ContextScope

logger = logging.getLogger(__name__)


class AnalysisStrategy(Enum):
    """分析策略枚举"""
    RULE_BASED = "rule_based"          # 基于规则的分析
    LLM_ENHANCED = "llm_enhanced"      # LLM增强分析
    HYBRID = "hybrid"                  # 混合分析策略
    CONTEXT_AWARE = "context_aware"    # 上下文感知分析


class AnalysisMode(Enum):
    """分析模式枚举"""
    SINGLE_PASS = "single_pass"        # 单次分析
    MULTI_PASS = "multi_pass"          # 多次分析
    ITERATIVE = "iterative"            # 迭代优化
    BATCH = "batch"                    # 批量分析


@dataclass
class CoordinatorConfig:
    """分析协调器配置"""
    # 分析策略配置
    default_strategy: AnalysisStrategy = AnalysisStrategy.HYBRID
    analysis_mode: AnalysisMode = AnalysisMode.SINGLE_PASS
    
    # 组件配置
    preprocessing_config: Optional[PreprocessingConfig] = None
    rule_analyzer_config: Optional[RuleAnalyzerConfig] = None
    context_manager_config: Optional[ContextManagerConfig] = None
    
    # 性能配置
    max_processing_time: float = 10.0
    enable_parallel_processing: bool = True
    max_workers: int = 4
    batch_size: int = 1000
    
    # 质量控制配置
    min_confidence_threshold: float = 0.6
    enable_quality_validation: bool = True
    enable_auto_correction: bool = True
    max_correction_iterations: int = 3
    
    # 策略特定配置
    llm_fallback_threshold: float = 0.5
    context_window_size: int = 10
    hybrid_weight_rule: float = 0.7
    hybrid_weight_llm: float = 0.3
    
    # 调试配置
    enable_debug_logging: bool = False
    save_intermediate_results: bool = False
    enable_performance_monitoring: bool = True


@dataclass
class AnalysisMetrics:
    """分析性能指标"""
    total_analyses: int = 0
    total_processing_time: float = 0.0
    average_processing_time: float = 0.0
    average_confidence: float = 0.0
    quality_score: float = 0.0
    
    # 策略使用统计
    strategy_usage: Dict[str, int] = field(default_factory=dict)
    fallback_count: int = 0
    correction_count: int = 0
    
    # 组件性能统计
    preprocessing_time: float = 0.0
    rule_analysis_time: float = 0.0
    context_processing_time: float = 0.0
    llm_analysis_time: float = 0.0
    
    def update_strategy_usage(self, strategy: str):
        """更新策略使用统计"""
        self.strategy_usage[strategy] = self.strategy_usage.get(strategy, 0) + 1


class AnalysisCoordinator:
    """分析协调器，统筹整个文本分析流程"""
    
    def __init__(self, config: Optional[CoordinatorConfig] = None):
        """
        初始化分析协调器
        
        Args:
            config: 协调器配置
        """
        self.config = config or CoordinatorConfig()
        
        # 初始化组件
        self.preprocessor = TextPreprocessor(self.config.preprocessing_config)
        self.rule_analyzer = RuleAnalyzer(self.config.rule_analyzer_config)
        self.context_manager = ContextManager(self.config.context_manager_config)
        
        # 性能指标
        self.metrics = AnalysisMetrics()
        
        # 初始化策略使用统计
        for strategy in AnalysisStrategy:
            self.metrics.strategy_usage[strategy.value] = 0
        
        # 设置日志级别
        if self.config.enable_debug_logging:
            logging.getLogger().setLevel(logging.DEBUG)
            logger.debug("分析协调器调试模式已启用")
    
    def analyze_text(self, text: str, context: str = "", 
                    strategy: Optional[AnalysisStrategy] = None) -> AnalysisResult:
        """
        分析文本主入口
        
        Args:
            text: 要分析的文本
            context: 上下文信息
            strategy: 分析策略（可选，默认使用配置的策略）
            
        Returns:
            AnalysisResult: 分析结果
        """
        start_time = time.time()
        
        try:
            logger.info(f"开始分析文本，长度: {len(text)} 字符，策略: {strategy or self.config.default_strategy}")
            
            # 1. 预处理文本
            preprocessing_start = time.time()
            preprocessed_segments = self.preprocessor.preprocess_text(text, context)
            preprocessing_time = time.time() - preprocessing_start
            self.metrics.preprocessing_time += preprocessing_time
            
            logger.debug(f"预处理完成，得到 {len(preprocessed_segments)} 个片段，耗时: {preprocessing_time:.3f}s")
            
            # 2. 选择分析策略
            selected_strategy = strategy or self.config.default_strategy
            self.metrics.update_strategy_usage(selected_strategy.value)
            
            # 3. 执行分析
            if selected_strategy == AnalysisStrategy.RULE_BASED:
                analysis_result = self._analyze_with_rules(preprocessed_segments, context)
            elif selected_strategy == AnalysisStrategy.LLM_ENHANCED:
                analysis_result = self._analyze_with_llm(preprocessed_segments, context)
            elif selected_strategy == AnalysisStrategy.HYBRID:
                analysis_result = self._analyze_with_hybrid(preprocessed_segments, context)
            elif selected_strategy == AnalysisStrategy.CONTEXT_AWARE:
                analysis_result = self._analyze_with_context(preprocessed_segments, context)
            else:
                raise ValueError(f"不支持的分析策略: {selected_strategy}")
            
            # 4. 质量验证和后处理
            if self.config.enable_quality_validation:
                analysis_result = self._validate_and_correct(analysis_result)
            
            # 5. 更新元数据
            total_time = time.time() - start_time
            analysis_result.total_processing_time = total_time
            analysis_result.analysis_metadata.update({
                'strategy_used': selected_strategy.value,
                'preprocessing_time': preprocessing_time,
                'coordinator_metrics': self.metrics.__dict__,
                'performance_stats': self._get_performance_stats()
            })
            
            # 6. 更新性能指标
            self._update_metrics(analysis_result, total_time)
            
            logger.info(f"文本分析完成，耗时: {total_time:.3f}s，置信度: {analysis_result.average_confidence:.3f}")
            
            return analysis_result
            
        except Exception as e:
            logger.error(f"文本分析失败: {e}")
            # 返回错误结果
            return AnalysisResult(
                original_text=text,
                segments=[],
                total_processing_time=time.time() - start_time,
                average_confidence=0.0,
                analysis_metadata={'error': str(e)}
            )
    
    def _analyze_with_rules(self, segments: List[TextSegment], context: str) -> AnalysisResult:
        """基于规则的分析"""
        logger.debug("执行基于规则的分析")
        
        start_time = time.time()
        
        # 使用规则分析器
        analysis_result = self.rule_analyzer.analyze_text(
            segments[0].text if segments else "", 
            context
        )
        
        self.metrics.rule_analysis_time += time.time() - start_time
        
        return analysis_result
    
    def _analyze_with_llm(self, segments: List[TextSegment], context: str) -> AnalysisResult:
        """LLM增强分析"""
        logger.debug("执行LLM增强分析")
        
        start_time = time.time()
        
        # 这里应该调用LLM分析器，但目前项目还没有实现
        # 暂时使用规则分析器作为fallback
        logger.warning("LLM分析器尚未实现，使用规则分析器作为fallback")
        
        analysis_result = self.rule_analyzer.analyze_text(
            segments[0].text if segments else "", 
            context
        )
        
        self.metrics.llm_analysis_time += time.time() - start_time
        self.metrics.fallback_count += 1
        
        return analysis_result
    
    def _analyze_with_hybrid(self, segments: List[TextSegment], context: str) -> AnalysisResult:
        """混合分析策略"""
        logger.debug("执行混合分析策略")
        
        start_time = time.time()
        
        # 1. 基于规则的分析
        rule_result = self.rule_analyzer.analyze_text(
            segments[0].text if segments else "", 
            context
        )
        
        # 2. 如果规则分析置信度足够高，直接返回
        if rule_result.average_confidence >= self.config.llm_fallback_threshold:
            self.metrics.rule_analysis_time += time.time() - start_time
            return rule_result
        
        # 3. 否则尝试LLM分析（暂时还是用规则分析器）
        logger.debug("规则分析置信度不足，尝试增强分析")
        llm_result = self.rule_analyzer.analyze_text(
            segments[0].text if segments else "", 
            context
        )
        
        # 4. 合并结果
        merged_result = self._merge_analysis_results(rule_result, llm_result)
        
        self.metrics.rule_analysis_time += time.time() - start_time
        
        return merged_result
    
    def _analyze_with_context(self, segments: List[TextSegment], context: str) -> AnalysisResult:
        """上下文感知分析"""
        logger.debug("执行上下文感知分析")
        
        start_time = time.time()
        
        # 1. 更新上下文
        self.context_manager.update_context(segments)
        
        # 2. 获取上下文信息
        dialogue_context = self.context_manager.get_dialogue_context()
        speaker_contexts = self.context_manager.get_speaker_contexts()
        
        # 3. 使用上下文增强规则分析
        context_enhanced = self._enhance_with_context(context, dialogue_context, speaker_contexts)
        
        analysis_result = self.rule_analyzer.analyze_text(
            segments[0].text if segments else "", 
            context_enhanced
        )
        
        # 4. 标记使用了上下文
        analysis_result.context_used = True
        
        self.metrics.context_processing_time += time.time() - start_time
        
        return analysis_result
    
    def _enhance_with_context(self, base_context: str, dialogue_context: DialogueContext, 
                            speaker_contexts: Dict[str, SpeakerContext]) -> str:
        """使用上下文信息增强分析"""
        enhanced_context = base_context
        
        # 添加对话历史上下文
        if dialogue_context.recent_segments:
            enhanced_context += "\n\n对话历史:\n"
            for segment in dialogue_context.recent_segments[-self.config.context_window_size:]:
                enhanced_context += f"{segment.to_context_string()}\n"
        
        # 添加说话人上下文
        if speaker_contexts:
            enhanced_context += "\n\n说话人信息:\n"
            for speaker_name, speaker_context in speaker_contexts.items():
                if speaker_context.total_segments > 0:
                    enhanced_context += f"{speaker_name}: {speaker_context.total_segments} 个片段"
                    if speaker_context.dominant_emotion:
                        enhanced_context += f", 主要情感: {speaker_context.dominant_emotion.value}"
                    enhanced_context += "\n"
        
        return enhanced_context
    
    def _merge_analysis_results(self, result1: AnalysisResult, result2: AnalysisResult) -> AnalysisResult:
        """合并两个分析结果"""
        # 简单的合并策略：选择置信度更高的结果
        if result1.average_confidence >= result2.average_confidence:
            return result1
        else:
            return result2
    
    def _validate_and_correct(self, result: AnalysisResult) -> AnalysisResult:
        """验证和纠正分析结果"""
        if not self.config.enable_quality_validation:
            return result
        
        quality_score = result.get_quality_score()
        
        # 如果质量分数低于阈值，尝试纠正
        if quality_score < self.config.min_confidence_threshold and self.config.enable_auto_correction:
            logger.debug(f"分析质量分数较低 ({quality_score:.3f})，尝试自动纠正")
            
            for iteration in range(self.config.max_correction_iterations):
                corrected_result = self._correct_analysis_result(result)
                corrected_quality = corrected_result.get_quality_score()
                
                if corrected_quality > quality_score:
                    result = corrected_result
                    quality_score = corrected_quality
                    self.metrics.correction_count += 1
                    logger.debug(f"纠正成功，质量分数提升至: {corrected_quality:.3f}")
                else:
                    logger.debug("纠正未改善质量，停止纠正")
                    break
        
        return result
    
    def _correct_analysis_result(self, result: AnalysisResult) -> AnalysisResult:
        """纠正分析结果"""
        # 创建结果的副本
        corrected_result = AnalysisResult(
            original_text=result.original_text,
            segments=[segment.model_copy() for segment in result.segments],
            total_processing_time=result.total_processing_time,
            average_confidence=result.average_confidence,
            analysis_metadata=result.analysis_metadata.copy()
        )
        
        # 纠正逻辑：为低置信度的片段重新分析
        for segment in corrected_result.segments:
            if segment.confidence < self.config.min_confidence_threshold:
                # 尝试使用不同的分析策略
                if segment.type == SegmentType.UNKNOWN:
                    # 尝试判断为旁白
                    segment.type = SegmentType.NARRATION
                    segment.confidence = 0.6
                
                # 为没有说话人的对话片段添加默认说话人
                if segment.type == SegmentType.DIALOGUE and not segment.speaker:
                    segment.speaker = "未知说话人"
                    segment.confidence *= 0.9  # 稍微降低置信度
        
        # 重新计算统计信息
        corrected_result.update_statistics()
        
        return corrected_result
    
    def _update_metrics(self, result: AnalysisResult, processing_time: float):
        """更新性能指标"""
        self.metrics.total_analyses += 1
        self.metrics.total_processing_time += processing_time
        self.metrics.average_processing_time = (
            self.metrics.total_processing_time / self.metrics.total_analyses
        )
        
        # 更新平均置信度
        if result.segments:
            total_confidence = sum(segment.confidence for segment in result.segments)
            new_avg_confidence = total_confidence / len(result.segments)
            
            if self.metrics.total_analyses == 1:
                self.metrics.average_confidence = new_avg_confidence
            else:
                # 滑动平均
                self.metrics.average_confidence = (
                    self.metrics.average_confidence * 0.9 + new_avg_confidence * 0.1
                )
        
        # 更新质量分数
        self.metrics.quality_score = result.get_quality_score()
    
    def _get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计信息"""
        return {
            'total_analyses': self.metrics.total_analyses,
            'total_processing_time': self.metrics.total_processing_time,
            'average_processing_time': self.metrics.average_processing_time,
            'average_confidence': self.metrics.average_confidence,
            'quality_score': self.metrics.quality_score,
            'strategy_usage': self.metrics.strategy_usage.copy(),
            'fallback_count': self.metrics.fallback_count,
            'correction_count': self.metrics.correction_count,
            'component_times': {
                'preprocessing': self.metrics.preprocessing_time,
                'rule_analysis': self.metrics.rule_analysis_time,
                'context_processing': self.metrics.context_processing_time,
                'llm_analysis': self.metrics.llm_analysis_time
            }
        }
    
    def analyze_batch(self, texts: List[str], strategy: Optional[AnalysisStrategy] = None) -> List[AnalysisResult]:
        """
        批量分析文本
        
        Args:
            texts: 文本列表
            strategy: 分析策略
            
        Returns:
            List[AnalysisResult]: 分析结果列表
        """
        if not self.config.enable_parallel_processing or len(texts) <= 1:
            return [self.analyze_text(text, strategy=strategy) for text in texts]
        
        logger.info(f"开始批量分析 {len(texts)} 个文本")
        
        results = []
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            # 提交任务
            future_to_text = {
                executor.submit(self.analyze_text, text, "", strategy): text 
                for text in texts
            }
            
            # 收集结果
            for future in as_completed(future_to_text):
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    text = future_to_text[future]
                    logger.error(f"批量分析失败: {text[:50]}... - {e}")
                    # 创建错误结果
                    results.append(AnalysisResult(
                        original_text=text,
                        segments=[],
                        total_processing_time=0.0,
                        average_confidence=0.0,
                        analysis_metadata={'error': str(e)}
                    ))
        
        logger.info(f"批量分析完成，成功处理 {len(results)} 个文本")
        return results
    
    async def analyze_batch_async(self, texts: List[str], strategy: Optional[AnalysisStrategy] = None) -> List[AnalysisResult]:
        """
        异步批量分析文本
        
        Args:
            texts: 文本列表
            strategy: 分析策略
            
        Returns:
            List[AnalysisResult]: 分析结果列表
        """
        if not self.config.enable_parallel_processing or len(texts) <= 1:
            return [self.analyze_text(text, strategy=strategy) for text in texts]
        
        logger.info(f"开始异步批量分析 {len(texts)} 个文本")
        
        # 创建异步任务
        tasks = []
        for text in texts:
            # 在线程池中执行同步分析
            task = asyncio.get_event_loop().run_in_executor(
                None, self.analyze_text, text, "", strategy
            )
            tasks.append(task)
        
        # 等待所有任务完成
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理结果
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                text = texts[i]
                logger.error(f"异步批量分析失败: {text[:50]}... - {result}")
                # 创建错误结果
                processed_results.append(AnalysisResult(
                    original_text=text,
                    segments=[],
                    total_processing_time=0.0,
                    average_confidence=0.0,
                    analysis_metadata={'error': str(result)}
                ))
            else:
                processed_results.append(result)
        
        logger.info(f"异步批量分析完成，成功处理 {len(processed_results)} 个文本")
        return processed_results
    
    def get_optimal_strategy(self, text: str) -> AnalysisStrategy:
        """
        根据文本特征获取最优分析策略
        
        Args:
            text: 输入文本
            
        Returns:
            AnalysisStrategy: 推荐的分析策略
        """
        # 简单的策略选择逻辑
        text_length = len(text)
        
        # 短文本使用规则分析
        if text_length < 100:
            return AnalysisStrategy.RULE_BASED
        
        # 中等长度文本使用混合策略
        elif text_length < 1000:
            return AnalysisStrategy.HYBRID
        
        # 长文本使用上下文感知分析
        else:
            return AnalysisStrategy.CONTEXT_AWARE
    
    def optimize_performance(self):
        """优化分析协调器性能"""
        logger.info("开始优化分析协调器性能")
        
        # 优化规则分析器
        self.rule_analyzer.optimize_performance()
        
        # 清理上下文管理器
        self.context_manager.cleanup_old_context()
        
        # 重置性能指标
        self.metrics = AnalysisMetrics()
        
        logger.info("分析协调器性能优化完成")
    
    def export_configuration(self, file_path: str):
        """
        导出协调器配置
        
        Args:
            file_path: 文件路径
        """
        import json
        
        config_data = {
            'coordinator_config': {
                'default_strategy': self.config.default_strategy.value,
                'analysis_mode': self.config.analysis_mode.value,
                'max_processing_time': self.config.max_processing_time,
                'enable_parallel_processing': self.config.enable_parallel_processing,
                'max_workers': self.config.max_workers,
                'batch_size': self.config.batch_size,
                'min_confidence_threshold': self.config.min_confidence_threshold,
                'enable_quality_validation': self.config.enable_quality_validation,
                'enable_auto_correction': self.config.enable_auto_correction,
                'max_correction_iterations': self.config.max_correction_iterations,
                'llm_fallback_threshold': self.config.llm_fallback_threshold,
                'context_window_size': self.config.context_window_size,
                'hybrid_weight_rule': self.config.hybrid_weight_rule,
                'hybrid_weight_llm': self.config.hybrid_weight_llm,
                'enable_debug_logging': self.config.enable_debug_logging,
                'save_intermediate_results': self.config.save_intermediate_results,
                'enable_performance_monitoring': self.config.enable_performance_monitoring
            },
            'metrics': self.metrics.__dict__,
            'rule_analyzer_config': self.rule_analyzer.config.__dict__ if hasattr(self.rule_analyzer, 'config') else {}
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"协调器配置已导出到: {file_path}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取协调器统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        return {
            'coordinator_metrics': self._get_performance_stats(),
            'rule_analyzer_stats': self.rule_analyzer.get_statistics(),
            'preprocessor_stats': self.preprocessor.get_stats(),
            'context_manager_stats': self.context_manager.get_statistics()
        }
    
    def reset_statistics(self):
        """重置统计信息"""
        self.metrics = AnalysisMetrics()
        self.rule_analyzer.reset_statistics()
        
        # 重新初始化策略使用统计
        for strategy in AnalysisStrategy:
            self.metrics.strategy_usage[strategy.value] = 0
        
        logger.info("协调器统计信息已重置")
    
    def __str__(self) -> str:
        """字符串表示"""
        return (
            f"AnalysisCoordinator(analyses={self.metrics.total_analyses}, "
            f"avg_time={self.metrics.average_processing_time:.3f}s, "
            f"avg_confidence={self.metrics.average_confidence:.3f})"
        )
    
    def __repr__(self) -> str:
        """对象表示"""
        return f"AnalysisCoordinator(config={self.config}, metrics={self.metrics})"