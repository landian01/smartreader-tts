# -*- coding: utf-8 -*-
"""
简化统一文本分析器
API LLM + 增强规则分析器的混合策略
完全移除本地LLM相关逻辑
"""

import time
import asyncio
from typing import List, Dict, Any, Optional, Union
from tts_server.core.data_models import TextSegment, ContextInfo, SegmentType, EmotionType, AnalysisConfig, AnalysisResult
from tts_server.core.analysis_strategies import (
    AnalysisStrategy, AnalysisMode,
    BaseAnalyzer, AnalyzerCapability
)
from tts_server.core.advanced_rule_analyzer import AdvancedRuleBasedAnalyzer
from tts_server.core.llm_based_analyzer import LLMBasedAnalyzer
from tts_server.core.simplified_llm_service import SimplifiedLLMService
from tts_server.logger_config import get_logger

logger = get_logger("tts_server.simplified_text_analyzer")


class SimplifiedTextAnalyzer:
    """简化统一文本分析器，支持API LLM + 智能规则混合策略"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = get_logger("tts_server.simplified_text_analyzer")
        
        # 分析器实例
        self.rule_analyzer: Optional[AdvancedRuleBasedAnalyzer] = None
        self.llm_analyzer: Optional[LLMBasedAnalyzer] = None
        
        # 分析策略配置
        self.default_strategy = self._get_strategy_from_config()
        self.enable_fallback = config.get('enable_fallback', True)
        self.fallback_strategy = AnalysisStrategy.RULE_ONLY
        
        # 智能切换阈值
        self.rule_confidence_threshold = config.get('rule_confidence_threshold', 0.7)
        self.text_complexity_threshold = config.get('text_complexity_threshold', 100)
        
        # 初始化分析器
        self._initialize_analyzers()
        
        self.logger.info(f"简化文本分析器初始化完成，策略: {self.default_strategy.value}")
    
    def _get_strategy_from_config(self) -> AnalysisStrategy:
        """从配置获取分析策略"""
        mode = self.config.get('text_parsing', {}).get('mode', 'auto')
        strategy_map = {
            'rule_only': AnalysisStrategy.RULE_ONLY,
            'llm_only': AnalysisStrategy.LLM_ONLY, 
            'auto': AnalysisStrategy.AUTO,
            'hybrid_auto': AnalysisStrategy.AUTO  # hybrid_auto 映射到 AUTO
        }
        return strategy_map.get(mode, AnalysisStrategy.AUTO)
    
    def _initialize_analyzers(self):
        """初始化分析器"""
        
        # 1. 初始化高级规则分析器（基于参考代码优化）
        try:
            rule_config = self.config.get('rule_analyzer', {})
            self.rule_analyzer = AdvancedRuleBasedAnalyzer(rule_config)
            self.logger.info("✅ 高级规则分析器初始化成功（基于参考代码优化）")
        except Exception as e:
            self.logger.error(f"❌ 增强规则分析器初始化失败: {e}")
        
        # 2. 初始化LLM分析器（使用简化LLM服务）
        try:
            # 使用简化LLM服务替换增强LLM服务
            simplified_llm = SimplifiedLLMService(self.config)
            llm_config = self.config.get('llm_analyzer', {})
            llm_config['llm_service'] = simplified_llm  # 注入简化LLM服务
            
            self.llm_analyzer = LLMBasedAnalyzer(llm_config)
            self.logger.info("✅ LLM分析器初始化成功（使用简化API服务）")
        except Exception as e:
            self.logger.error(f"❌ LLM分析器初始化失败: {e}")
    
    async def analyze_segments(self, segments: List[TextSegment], context: Optional[ContextInfo] = None, analysis_config: Optional[AnalysisConfig] = None) -> AnalysisResult:
        """分析文本段落"""
        if not segments:
            return AnalysisResult(
                segments=[],
                original_text="",
                total_segments=0,
                analysis_metadata={
                    "strategy_used": "empty_input",
                    "success_rate": 1.0,
                    "processing_time": 0.0,
                    "confidence_score": 1.0
                }
            )
        
        start_time = time.time()
        
        # 选择分析策略
        strategy = self._choose_analysis_strategy(segments, analysis_config)
        
        try:
            result = await self._execute_analysis_strategy(segments, context, strategy)
            result.total_processing_time = time.time() - start_time
            return result
        except Exception as e:
            self.logger.error(f"❌ {strategy.value}分析失败: {e}")
            
            # 降级到规则分析器
            if strategy != AnalysisStrategy.RULE_ONLY and self.rule_analyzer:
                self.logger.warning(f"🔄 策略降级: {strategy.value} → 规则分析器")
                try:
                    result = await self.rule_analyzer.analyze_segments(segments, context)
                    result.analysis_metadata["strategy_used"] = "fallback_rule"
                    result.total_processing_time = time.time() - start_time
                    return result
                except Exception as fallback_error:
                    self.logger.error(f"❌ 降级分析也失败: {fallback_error}")
            
            # 最终降级：返回原始段落
            return self._create_fallback_result(segments, time.time() - start_time)
    
    def _choose_analysis_strategy(self, segments: List[TextSegment], analysis_config: Optional[AnalysisConfig]) -> AnalysisStrategy:
        """智能选择分析策略"""
        
        # 1. 如果指定了配置，使用配置的策略
        if analysis_config and hasattr(analysis_config, 'preferred_strategy'):
            return analysis_config.preferred_strategy
        
        # 2. 如果是强制模式，直接使用
        if self.default_strategy in [AnalysisStrategy.RULE_ONLY, AnalysisStrategy.LLM_ONLY]:
            return self.default_strategy
        
        # 3. 智能模式：根据文本特征选择
        if self.default_strategy == AnalysisStrategy.AUTO:
            return self._smart_strategy_selection(segments)
        
        return self.default_strategy
    
    def _smart_strategy_selection(self, segments: List[TextSegment]) -> AnalysisStrategy:
        """智能策略选择"""
        total_text = " ".join(segment.text for segment in segments)
        
        # 1. 检查是否包含voice_map中的已知角色
        if self.rule_analyzer:
            known_speakers = self.rule_analyzer.speaker_recognizer.known_speakers
            has_known_speakers = any(speaker in total_text for speaker in known_speakers)
            
            if has_known_speakers:
                matched_speakers = [speaker for speaker in known_speakers if speaker in total_text]
                self.logger.info(f"🎭 检测到已知角色: {', '.join(matched_speakers[:3])}{'...' if len(matched_speakers) > 3 else ''} → 优先使用规则分析器")
                return AnalysisStrategy.RULE_ONLY
        
        # 2. 文本复杂度判断
        if len(total_text) < self.text_complexity_threshold:
            self.logger.info(f"📜 文本较短({len(total_text)}字符) → 使用规则分析器")
            return AnalysisStrategy.RULE_ONLY
        
        # 3. 检查对话密度
        dialogue_markers = ["说道", "问道", "答道", "：", ":"]
        dialogue_count = sum(total_text.count(marker) for marker in dialogue_markers)
        
        if dialogue_count >= 3:  # 多对话场景
            self.logger.info(f"💬 多对话场景({dialogue_count}个标识) → 使用LLM分析器")
            return AnalysisStrategy.LLM_ONLY
        elif dialogue_count >= 1:  # 简单对话
            self.logger.info(f"💭 简单对话场景({dialogue_count}个标识) → 使用规则分析器") 
            return AnalysisStrategy.RULE_ONLY
        else:  # 纯叙述
            self.logger.info("📚 叙述文本 → 使用规则分析器")
            return AnalysisStrategy.RULE_ONLY
    
    async def _execute_analysis_strategy(self, segments: List[TextSegment], context: Optional[ContextInfo], strategy: AnalysisStrategy) -> AnalysisResult:
        """执行分析策略"""
        
        if strategy == AnalysisStrategy.RULE_ONLY:
            if not self.rule_analyzer:
                raise Exception("规则分析器不可用")
            result = await self.rule_analyzer.analyze_segments(segments, context)
            result.analysis_metadata["strategy_used"] = "enhanced_rule"
            return result
        
        elif strategy == AnalysisStrategy.LLM_ONLY:
            if not self.llm_analyzer:
                raise Exception("LLM分析器不可用")
            result = await self.llm_analyzer.analyze_segments(segments, context)
            result.analysis_metadata["strategy_used"] = "api_llm"
            return result
        
        elif strategy == AnalysisStrategy.AUTO:
            # 先尝试规则分析器，如果置信度不够再用LLM
            if self.rule_analyzer:
                rule_result = await self.rule_analyzer.analyze_segments(segments, context)
                
                # 评估规则分析器结果的置信度
                if self._evaluate_rule_result_confidence(rule_result) >= self.rule_confidence_threshold:
                    rule_result.analysis_metadata["strategy_used"] = "auto_rule_preferred"
                    self.logger.info(f"✅ 自动模式: 规则分析置信度{rule_result.confidence_score:.2f} ≥ {self.rule_confidence_threshold:.2f} → 使用规则结果")
                    return rule_result
                else:
                    self.logger.info(f"⚠️ 自动模式: 规则分析置信度{rule_result.confidence_score:.2f} < {self.rule_confidence_threshold:.2f} → 切换到LLM")
            
            # 降级到LLM
            if self.llm_analyzer:
                self.logger.info("🤖 自动模式: 使用LLM分析")
                llm_result = await self.llm_analyzer.analyze_segments(segments, context)  
                llm_result.analysis_metadata["strategy_used"] = "auto_llm_fallback"
                return llm_result
            
            raise Exception("所有分析器都不可用")
        
        else:
            raise Exception(f"不支持的分析策略: {strategy}")
    
    def _evaluate_rule_result_confidence(self, result: AnalysisResult) -> float:
        """评估规则分析器结果的置信度"""
        if not result.segments:
            return 0.0
        
        # 统计成功识别的说话人数量
        identified_speakers = sum(1 for seg in result.segments if seg.speaker and seg.speaker != "unknown")
        total_segments = len(result.segments)
        
        # 基于识别率计算置信度
        identification_rate = identified_speakers / total_segments if total_segments > 0 else 0
        
        # 如果有voice_map匹配加分
        voice_map_bonus = 0.0
        if hasattr(result, 'metadata') and result.metadata:
            stats = result.metadata.get('stats', {})
            if stats.get('voice_map_matches', 0) > 0:
                voice_map_bonus = 0.2
        
        confidence = min(identification_rate + voice_map_bonus, 1.0)
        
        self.logger.info(f"📊 规则分析置信度: {confidence:.2f} (识别率: {identification_rate:.2f}, 已知角色匹配: {voice_map_bonus:.2f})")
        return confidence
    
    def _create_fallback_result(self, segments: List[TextSegment], analysis_time: float) -> AnalysisResult:
        """创建降级结果"""
        fallback_segments = []
        for segment in segments:
            fallback_segment = TextSegment(
                text=segment.text,
                type=SegmentType.NARRATION,  # 添加缺少的type参数
                speaker="unknown",
                emotion=EmotionType.NEUTRAL
            )
            fallback_segments.append(fallback_segment)
        
        return AnalysisResult(
            segments=fallback_segments,
            original_text=" ".join(segment.text for segment in segments),  # 添加缺少字段
            total_segments=len(fallback_segments),  # 添加缺少字段
            analysis_metadata={
                "strategy_used": "fallback_failed",
                "success_rate": 0.0,
                "processing_time": analysis_time,
                "confidence_score": 0.0,
                "error": "所有分析策略均失败"
            }
        )
    
    async def is_available(self) -> bool:
        """检查分析器是否可用"""
        return (self.rule_analyzer is not None) or (self.llm_analyzer is not None)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        stats = {"simplified_analyzer": True}
        
        if self.rule_analyzer:
            stats["rule_analyzer"] = self.rule_analyzer.get_stats()
        
        if self.llm_analyzer and hasattr(self.llm_analyzer, 'get_stats'):
            stats["llm_analyzer"] = self.llm_analyzer.get_stats()
        
        return stats
    
    def reload_voice_map(self):
        """重新加载voice_map配置"""
        if self.rule_analyzer:
            self.rule_analyzer.reload_voice_map()
            self.logger.info("voice_map配置已重新加载")


# 向后兼容别名
UnifiedTextAnalyzer = SimplifiedTextAnalyzer