#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分析协调器模块（重构版）
负责统筹整个文本分析流程，支持多种分析模式
"""

import logging
import time
from typing import List, Optional, Dict, Any
from tts_server.core.data_models import TextSegment, SegmentType, ContextInfo, AnalysisConfig
from tts_server.core.text_preprocessor import TextPreprocessor
from tts_server.core.unified_text_analyzer import UnifiedTextAnalyzer
from tts_server.core.analysis_strategies import AnalysisStrategy, AnalysisMode
from tts_server.core.speaker_agent import SpeakerAgent
from tts_server.core.context_manager import ContextManager
from tts_server.core.llm_service import LLMService
from tts_server.core.text_analysis_logger import (
    get_text_analysis_logger, TextAnalysisCategory, AnalysisStage,
    create_analysis_session, log_analysis_stage, close_analysis_session
)

# 配置日志记录器
logger = logging.getLogger(__name__)

class AnalysisCoordinator:
    """
    分析协调器（重构版）
    负责统筹整个文本分析流程，使用统一文本分析器
    支持多种分析策略：基于规则、基于LLM、自动模式
    """
    
    def __init__(self, 
                 config: Dict[str, Any] = None,
                 preprocessor: TextPreprocessor = None,
                 speaker_agent: SpeakerAgent = None,
                 context_manager: ContextManager = None,
                 llm_service: LLMService = None):
        """
        初始化分析协调器
        
        Args:
            config: 配置字典
            preprocessor: 文本预处理器
            speaker_agent: 说话人代理
            context_manager: 上下文管理器
            llm_service: LLM服务（向后兼容）
        """
        self.config = config or {}
        self.preprocessor = preprocessor or TextPreprocessor()
        self.speaker_agent = speaker_agent or SpeakerAgent()
        self.context_manager = context_manager or ContextManager()
        self.llm_service = llm_service  # 向后兼容
        self.text_analysis_logger = get_text_analysis_logger()
        
        # 从配置中读取上下文窗口大小并设置到context_manager
        if self.config.get('text_parsing', {}).get('context_window_size'):
            context_window_size = self.config['text_parsing']['context_window_size']
            self.context_manager.set_context_window_size(context_window_size)
            logger.info(f"从配置中读取上下文窗口大小: {context_window_size}")
        
        # 初始化统一文本分析器
        analyzer_config = self._build_analyzer_config()
        self.unified_analyzer = UnifiedTextAnalyzer(analyzer_config)
        
        # 分析配置
        strategy_value = self.config.get('analysis_strategy', 'auto')
        strategy_map = {
            'auto': AnalysisStrategy.AUTO,
            'rule_only': AnalysisStrategy.RULE_ONLY,
            'advanced_rule': AnalysisStrategy.ADVANCED_RULE,
            'llm_only': AnalysisStrategy.LLM_ONLY
        }
        self.default_strategy = strategy_map.get(strategy_value, AnalysisStrategy.AUTO)
        self.default_mode = AnalysisMode(self.config.get('default_mode', 'single'))
        
        # 统计信息
        self.stats = {
            "total_requests": 0,
            "successful_analyses": 0,
            "failed_analyses": 0,
            "total_processing_time": 0.0,
            "average_processing_time": 0.0
        }
        
        logger.info(f"分析协调器初始化完成，默认策略: {self.default_strategy.value}")
    
    async def analyze_text(self, 
                         text: str, 
                         strategy: Optional[AnalysisStrategy] = None,
                         mode: Optional[AnalysisMode] = None,
                         context: Optional[ContextInfo] = None) -> List[TextSegment]:
        """
        分析文本，返回分析后的文本片段列表
        支持外部传入上下文（如无则自动构建）
        """
        start_time = time.time()
        if not text or not text.strip():
            logger.warning("输入文本为空")
            self._update_stats(False, time.time() - start_time)
            return []
        
        analysis_strategy = strategy or self.default_strategy
        analysis_mode = mode or self.default_mode
        
        # 创建文本分析会话
        session_id = create_analysis_session(
            original_text=text,
            strategy=analysis_strategy.value,
            metadata={
                'text_length': len(text),
                'mode': analysis_mode.value,
                'has_context': context is not None,
                'coordinator': True
            }
        )
        
        logger.info(f"开始分析文本，长度: {len(text)} 字符，策略: {analysis_strategy.value}，模式: {analysis_mode.value}")
        
        try:
            # 记录预处理阶段
            log_analysis_stage(
                session_id=session_id,
                stage=AnalysisStage.PREPROCESSING,
                category=TextAnalysisCategory.PREPROCESSING,
                message="开始文本预处理",
                data={'original_text_length': len(text)}
            )
            
            preprocess_result = await self.preprocessor.preprocess(text)
            segments = preprocess_result.segments
            logger.debug(f"预处理完成，生成 {len(segments)} 个初始片段")
            
            # 记录预处理完成
            self.text_analysis_logger.log_preprocessing(
                session_id=session_id,
                original_text=text,
                preprocessed_segments=[{
                    'text': seg.text,
                    'type': seg.type.value if hasattr(seg.type, 'value') else str(seg.type),
                    'index': getattr(seg, 'index', -1)
                } for seg in segments],
                preprocessing_config=getattr(preprocess_result, 'metadata', {})
            )
            
            # 优先用外部传入的context
            if context is None:
                context = self._build_context_info()
            
            # 记录策略选择
            self.text_analysis_logger.log_strategy_selection(
                session_id=session_id,
                selected_strategy=analysis_strategy.value,
                available_strategies=[s.value for s in AnalysisStrategy],
                selection_reason=f"用户指定策略: {analysis_strategy.value}" if strategy else f"使用默认策略: {analysis_strategy.value}",
                confidence=1.0 if strategy else 0.8
            )
            
            # 使用data_models中的AnalysisConfig格式
            analysis_config = AnalysisConfig(
                dialogue_analysis_strategy=analysis_strategy.value if hasattr(analysis_strategy, 'value') else str(analysis_strategy),
                enable_fallback=True,
                use_llm=True if analysis_strategy == AnalysisStrategy.LLM_ONLY or analysis_strategy == AnalysisStrategy.AUTO else False
            )
            
            analysis_result = await self.unified_analyzer.analyze_segments(
                segments, context, analysis_config
            )
            analyzed_segments = analysis_result.segments
            
            # 记录语音映射阶段
            log_analysis_stage(
                session_id=session_id,
                stage=AnalysisStage.VOICE_MAPPING,
                category=TextAnalysisCategory.VOICE_MAPPING,
                message="开始语音映射",
                data={'segments_count': len(analyzed_segments)}
            )
            
            logger.debug("分配音色ID")
            speaker_mappings = []
            for segment in analyzed_segments:
                old_voice_id = getattr(segment, 'voice_id', None)
                self.speaker_agent.assign_voice_id(segment) # 先分配voice_id
                new_voice_id = getattr(segment, 'voice_id', None)
                
                speaker_mappings.append({
                    'speaker': segment.speaker,
                    'old_voice_id': old_voice_id,
                    'new_voice_id': new_voice_id,
                    'text_preview': segment.text[:50] + '...' if len(segment.text) > 50 else segment.text
                })
                
                self.context_manager.add_segment(segment) # 再添加到上下文
            
            # 记录语音映射完成
            self.text_analysis_logger.log_voice_mapping(
                session_id=session_id,
                speaker_mappings=speaker_mappings,
                mapping_stats={
                    'total_segments': len(analyzed_segments),
                    'dialogue_segments': len([s for s in analyzed_segments if s.type == SegmentType.DIALOGUE]),
                    'narration_segments': len([s for s in analyzed_segments if s.type == SegmentType.NARRATION])
                }
            )
            
            processing_time = time.time() - start_time
            self._update_stats(True, processing_time)
            
            if analysis_result.analysis_metadata:
                logger.info(f"分析完成: {analysis_result.analysis_metadata}")
                
            # 记录最终结果
            self.text_analysis_logger.log_final_result(
                session_id=session_id,
                final_segments=[{
                    'text': seg.text,
                    'speaker': seg.speaker,
                    'emotion': seg.emotion.value if hasattr(seg.emotion, 'value') else str(seg.emotion),
                    'type': seg.type.value if hasattr(seg.type, 'value') else str(seg.type),
                    'voice_id': getattr(seg, 'voice_id', None),
                    'confidence': getattr(seg, 'confidence', None)
                } for seg in analyzed_segments],
                result_metadata={
                    **analysis_result.analysis_metadata,
                    'voice_mapping_time': processing_time,
                    'coordinator_processing_time': processing_time
                }
            )
            
            # 记录性能指标
            self.text_analysis_logger.log_performance_metrics(
                session_id=session_id,
                metrics={
                    'total_processing_time_ms': processing_time * 1000,
                    'preprocessing_time_ms': 0,  # 可以在预处理器中记录具体时间
                    'analysis_time_ms': analysis_result.analysis_metadata.get('processing_time', 0) * 1000 if analysis_result.analysis_metadata else 0,
                    'voice_mapping_time_ms': 0,  # 可以记录具体的语音映射时间
                    'chars_per_second': len(text) / processing_time if processing_time > 0 else 0,
                    'segments_per_second': len(analyzed_segments) / processing_time if processing_time > 0 else 0
                }
            )
            
            logger.info(f"文本分析完成，共生成 {len(analyzed_segments)} 个片段，耗时: {processing_time:.2f}秒")
            
            # 关闭文本分析会话
            close_analysis_session(session_id)
            
            return analyzed_segments
        except Exception as e:
            processing_time = time.time() - start_time
            self._update_stats(False, processing_time)
            
            # 记录错误到文本分析日志
            self.text_analysis_logger.log_error(
                session_id=session_id,
                error_type=type(e).__name__,
                error_message=str(e),
                recovery_action="返回基础旁白片段",
                error_context={
                    'text_length': len(text),
                    'strategy': analysis_strategy.value,
                    'mode': analysis_mode.value,
                    'processing_time_ms': processing_time * 1000
                }
            )
            
            logger.error(f"文本分析过程中发生异常: {e}")
            
            # 关闭文本分析会话
            close_analysis_session(session_id)
            
            return [TextSegment(
                type=SegmentType.NARRATION,
                text=text,
                speaker=None,
                emotion=None,
                voice_id=None
            )]
    
    def _build_analyzer_config(self) -> Dict[str, Any]:
        """
        构建统一分析器配置
        
        Returns:
            分析器配置字典
        """
        # 提取auto_rule_length_threshold
        auto_rule_length_threshold = 50
        if 'text_parsing' in self.config and 'auto_rule_length_threshold' in self.config['text_parsing']:
            auto_rule_length_threshold = self.config['text_parsing']['auto_rule_length_threshold']
        return {
            'analysis_strategy': self.config.get('analysis_strategy', 'auto'),
            'default_mode': self.config.get('default_mode', 'single'),
            'enable_fallback': self.config.get('enable_fallback', True),
            'fallback_strategy': self.config.get('fallback_strategy', 'rule_only'),
            'auto_rule_length_threshold': auto_rule_length_threshold,  # 新增：传递到顶层
            'enable_local_llm': self.config.get('enable_local_llm', True),  # 🚀 启用本地LLM
            # 规则分析器配置
            'rule_analyzer': {
                'speaker_recognition_enabled': self.config.get('speaker_recognition_enabled', True),
                'emotion_analysis_enabled': self.config.get('emotion_analysis_enabled', True),
                'narration_style_analysis_enabled': self.config.get('narration_style_analysis_enabled', True)
            },
            # 高级规则分析器配置
            'advanced_rule_analyzer': {
                'voice_map_path': self.config.get('voice_map_path', None),
                'speaker_recognition_enabled': self.config.get('speaker_recognition_enabled', True),
                'emotion_analysis_enabled': self.config.get('emotion_analysis_enabled', True)
            },
            # LLM分析器配置 - 修复配置传递
            'llm_analyzer': {
                'llm_config': self.config,  # 直接传递完整配置，让LLM分析器自己提取
                'max_segments_per_batch': self.config.get('max_segments_per_batch', 20),
                'max_retries': self.config.get('max_retries', 3),
                'timeout': self.config.get('timeout', 30)
            }
        }
    
    def _build_context_info(self) -> Optional[ContextInfo]:
        """
        构建上下文信息
        
        Returns:
            上下文信息对象
        """
        try:
            # 获取上下文摘要（结构化）
            context_summary = self.context_manager.summary()  # 不再指定max_segments参数，使用context_manager中的配置值
            
            # 使用 ContextInfo.from_mixed_data 确保数据类型一致性
            context_data = {
                'previous_segments': context_summary.get('previous_segments', []),
                'character_list': context_summary.get('character_list', []),
                'scene_context': context_summary.get('scene_context', None),
                'additional_context': context_summary.get('additional_context', {}),
            }
            
            # 使用我们新的安全构建方法
            context_info = ContextInfo.from_mixed_data(context_data)
            
            # 添加长期摘要（不在from_mixed_data中处理）
            context_info.additional_context['long_term_summary'] = self.context_manager.long_term_summary
            
            logger.debug(f"🔧 AnalysisCoordinator 构建ContextInfo: {len(context_info.previous_segments)} 个片段")
            return context_info
        except Exception as e:
            logger.warning(f"构建上下文信息失败: {e}")
            return None
    
    def _update_stats(self, success: bool, processing_time: float):
        """
        更新统计信息
        
        Args:
            success: 是否成功
            processing_time: 处理时间
        """
        self.stats["total_requests"] += 1
        self.stats["total_processing_time"] += processing_time
        
        if success:
            self.stats["successful_analyses"] += 1
        else:
            self.stats["failed_analyses"] += 1
        
        # 计算平均处理时间
        if self.stats["total_requests"] > 0:
            self.stats["average_processing_time"] = (
                self.stats["total_processing_time"] / self.stats["total_requests"]
            )
    
    def set_analysis_strategy(self, strategy: str):
        """
        设置默认分析策略
        
        Args:
            strategy: 分析策略 ("rule_only", "llm_only", "auto")
        """
        try:
            self.default_strategy = AnalysisStrategy(strategy)
            logger.info(f"默认分析策略已设置为: {strategy}")
        except ValueError:
            logger.warning(f"无效的分析策略: {strategy}，保持当前策略: {self.default_strategy.value}")
    
    def set_analysis_mode(self, mode: str):
        """
        设置默认分析模式
        
        Args:
            mode: 分析模式 ("single", "hybrid", "fallback")
        """
        try:
            self.default_mode = AnalysisMode(mode)
            logger.info(f"默认分析模式已设置为: {mode}")
        except ValueError:
            logger.warning(f"无效的分析模式: {mode}，保持当前模式: {self.default_mode.value}")
    
    def get_analysis_stats(self) -> Dict[str, Any]:
        """
        获取分析统计信息
        
        Returns:
            包含各种统计信息的字典
        """
        return {
            "default_strategy": self.default_strategy.value,
            "default_mode": self.default_mode.value,
            "has_llm_service": self.llm_service is not None,
            "context_summary": self.context_manager.get_context_summary(),
            "voice_map_size": len(self.speaker_agent.voice_map) if hasattr(self.speaker_agent, 'voice_map') else 0,
            "analyzer_capabilities": self.unified_analyzer.get_analyzer_capabilities(),
            "analyzer_config": self.unified_analyzer.get_config_summary(),
            "stats": self.stats.copy()
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """
        健康检查
        
        Returns:
            健康状态信息
        """
        health_info = {
            "coordinator": "healthy",
            "components": {}
        }
        
        try:
            # 检查统一分析器
            analyzer_health = await self.unified_analyzer.health_check()
            health_info["components"]["unified_analyzer"] = analyzer_health
            
            # 检查其他组件
            health_info["components"]["preprocessor"] = "healthy" if self.preprocessor else "missing"
            health_info["components"]["speaker_agent"] = "healthy" if self.speaker_agent else "missing"
            health_info["components"]["context_manager"] = "healthy" if self.context_manager else "missing"
            
            return health_info
            
        except Exception as e:
            logger.error(f"健康检查失败: {e}")
            health_info["coordinator"] = "unhealthy"
            health_info["error"] = str(e)
            return health_info
    
    def clear_context(self):
        """
        清空上下文和历史记录
        """
        self.context_manager.clear_context()
        self.context_manager.clear_dialogue_history()
        if hasattr(self.speaker_agent, 'clear_speaker_details_cache'):
            self.speaker_agent.clear_speaker_details_cache()
        logger.info("已清空所有上下文和缓存")

    def update_analysis_config(self, config_options: dict):
        """动态更新分析配置"""
        if self.unified_analyzer:
            self.unified_analyzer.update_config(config_options)

    # 向后兼容属性
    @property
    def analysis_mode(self):
        """向后兼容的 analysis_mode 属性"""
        return self.default_mode

    @analysis_mode.setter
    def analysis_mode(self, value):
        """设置分析模式"""
        try:
            self.default_mode = AnalysisMode(value)
            logger.info(f"默认分析模式已设置为: {value}")
        except ValueError:
            logger.warning(f"无效的分析模式: {value}，保持当前模式: {self.default_mode.value}")

    @property
    def dialogue_analyzer(self):
        """向后兼容的 dialogue_analyzer 属性"""
        logger.warning("属性 'dialogue_analyzer' 已废弃，请使用 'unified_analyzer'")
        return self.unified_analyzer

    @property
    def narration_analyzer(self):
        """向后兼容的 narration_analyzer 属性"""
        logger.warning("属性 'narration_analyzer' 已废弃，请使用 'unified_analyzer'")
        return self.unified_analyzer

    def __getattr__(self, name):
        """处理已废弃的属性访问"""
        deprecated_attrs = {
            'analysis_mode': 'default_mode',
            'dialogue_analyzer': 'unified_analyzer', 
            'narration_analyzer': 'unified_analyzer'
        }
        
        if name in deprecated_attrs:
            new_name = deprecated_attrs[name]
            logger.warning(f"属性 '{name}' 已废弃，请使用 '{new_name}'")
            return getattr(self, new_name)
        
        raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")