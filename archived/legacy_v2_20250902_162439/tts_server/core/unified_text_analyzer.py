# -*- coding: utf-8 -*-
"""
统一文本分析器
整合基于规则和基于LLM的分析器，提供统一的分析接口
"""

import time
import asyncio
from typing import List, Dict, Any, Optional, Union
from tts_server.core.data_models import TextSegment, ContextInfo, SegmentType, EmotionType, AnalysisConfig, AnalysisResult
from tts_server.core.analysis_strategies import (
    AnalysisStrategy, AnalysisMode,
    BaseAnalyzer, AnalyzerCapability
)
from tts_server.core.rule_based_analyzer import RuleBasedAnalyzer
from tts_server.core.advanced_rule_analyzer import AdvancedRuleBasedAnalyzer
from tts_server.core.llm_based_analyzer import LLMBasedAnalyzer
from tts_server.core.text_analysis_logger import (
    get_text_analysis_logger, 
    AnalysisStage, 
    TextAnalysisCategory,
    create_analysis_session,
    log_analysis_stage,
    close_analysis_session
)
from tts_server.logger_config import (
    get_logger, get_structured_logger, log_structured, log_performance_structured,
    log_process_status, log_error_structured, performance_monitor,
    create_request_context, LogCategory
)

logger = get_logger("tts_server.unified_text_analyzer")


class UnifiedTextAnalyzer:
    """统一文本分析器"""
    
    def __init__(self, config: Dict[str, Any]):
        # 初始化函数，接收配置字典
        self.logger = get_logger("tts_server.unified_text_analyzer")
        
        # 调试：检查配置类型
        self.logger.debug(f"UnifiedTextAnalyzer配置类型: {type(config)}")
        self.logger.debug(f"UnifiedTextAnalyzer配置内容: {config}")
        
        # 确保配置是字典类型
        if not isinstance(config, dict):
            self.logger.error(f"配置不是字典类型而是 {type(config)}，使用默认配置")
            config = {}
        
        self.config = config  # 直接使用传入的配置
        
        # 初始化文本分析专用日志记录器
        self.text_analysis_logger = get_text_analysis_logger()
        
        # 初始化分析器实例变量
        self.rule_analyzer: Optional[RuleBasedAnalyzer] = None
        self.advanced_rule_analyzer: Optional[AdvancedRuleBasedAnalyzer] = None
        self.llm_analyzer: Optional[LLMBasedAnalyzer] = None
        
        # 从配置中获取默认策略和模式
        # 注意：这里的 'analysis_strategy' 等键名是期望在传入的 config 字典的顶层
        self.default_strategy = AnalysisStrategy(config.get('analysis_strategy', 'rule_only'))
        self.default_mode = AnalysisMode(config.get('default_mode', 'single'))
        self.enable_fallback = config.get('enable_fallback', True)
        self.fallback_strategy = AnalysisStrategy(config.get('fallback_strategy', 'rule_only'))
        
        # 性能相关配置
        self.max_concurrent_batches = config.get('max_concurrent_batches', 3)
        
        # 初始化具体的分析器
        self._initialize_analyzers()
        
        # 使用结构化日志记录初始化完成
        structured_logger = get_structured_logger("structured")
        log_process_status(
            structured_logger, "unified_analyzer_init", "completed",
            "统一文本分析器初始化完成", {
                "default_strategy": self.default_strategy.value,
                "default_mode": self.default_mode.value,
                "enable_fallback": self.enable_fallback,
                "max_concurrent_batches": self.max_concurrent_batches
            }
        )
        self.logger.info(f"统一文本分析器初始化完成，默认策略: {self.default_strategy.value}")
    
    def _initialize_analyzers(self):
        """初始化分析器"""
        
        # 1. 检查是否启用本地LLM集成（已移除混合分析器功能）
        self.enable_local_llm = False  # 强制禁用，因为混合分析器已移除
        
        # 2. 总是初始化传统分析器作为备用
        try:
            # 初始化规则分析器
            rule_config = self.config.get('rule_analyzer', {})
            if rule_config:
                self.rule_analyzer = RuleBasedAnalyzer(rule_config)
                structured_logger = get_structured_logger("structured")
                log_process_status(
                    structured_logger, "rule_analyzer_init", "completed",
                    "规则分析器初始化成功", {"analyzer_type": "rule_based"}
                )
                self.logger.info("规则分析器初始化成功")
            else:
                self.logger.warning("规则分析器配置为空或未找到，跳过初始化")
                self.rule_analyzer = None
        except Exception as e:
            self.logger.error(f"规则分析器初始化失败: {e}")
            self.rule_analyzer = None
        
        try:
            # 初始化高级规则分析器
            advanced_rule_config = self.config.get('advanced_rule_analyzer', {})
            self.advanced_rule_analyzer = AdvancedRuleBasedAnalyzer(advanced_rule_config)
            structured_logger = get_structured_logger("structured")
            log_process_status(
                structured_logger, "advanced_rule_analyzer_init", "completed",
                "高级规则分析器初始化成功", {"analyzer_type": "advanced_rule_based"}
            )
            self.logger.info("高级规则分析器初始化成功")
        except Exception as e:
            self.logger.error(f"高级规则分析器初始化失败: {e}")
        
        try:
            # 初始化LLM分析器
            llm_analyzer_config = self.config.get('llm_analyzer', {})
            if llm_analyzer_config:
                # 为LLMBasedAnalyzer准备配置，它期望接收包含'llm_config'的配置字典
                analyzer_config = {
                    'llm_config': llm_analyzer_config,
                    'max_segments_per_batch': self.config.get('max_segments_per_batch', 20),
                    'max_retries': self.config.get('max_retries', 3),
                    'timeout': self.config.get('timeout', 30)
                }
                self.llm_analyzer = LLMBasedAnalyzer(analyzer_config) 
                structured_logger = get_structured_logger("structured")
                log_process_status(
                    structured_logger, "llm_analyzer_init", "completed",
                    "LLM分析器初始化成功", {"analyzer_type": "llm_based"}
                )
                self.logger.info("LLM分析器初始化成功")
            else:
                self.logger.warning("LLM分析器配置为空或未找到，跳过初始化")
                self.llm_analyzer = None
        except Exception as e:
            self.logger.error(f"LLM分析器初始化失败: {e}")
            self.llm_analyzer = None
    
    async def _get_hybrid_analyzer(self):
        """混合分析器已移除，返回None"""
        self.logger.warning("混合分析器功能已移除，使用EnhancedLLMService替代")
        return None
    
    @performance_monitor("text_analysis", "PERFORMANCE")
    async def analyze_segments(self, segments: List[TextSegment], context: Optional[ContextInfo] = None, analysis_config: Optional[AnalysisConfig] = None) -> AnalysisResult:
        if not segments:
            # 修正：返回必填字段
            return AnalysisResult(
                segments=[],
                original_text="",
                total_segments=0
            )
            
        # 合并所有文本段用于日志记录
        original_text = " ".join([seg.text for seg in segments])
        
        # 创建文本分析会话
        session_id = create_analysis_session(
            original_text=original_text,
            strategy="pending",  # 稍后确定策略
            metadata={
                "segments_count": len(segments),
                "has_context": context is not None,
                "context_id": getattr(context, 'additional_context', {}).get('session_id') if context else None
            }
        )
        
        start_time = time.time()
        
        if analysis_config is None:
            config = AnalysisConfig()
            # 使用data_models版本的AnalysisConfig字段
            config.dialogue_analysis_strategy = self.default_strategy.value
            # mode字段在新版本中没有直接对应，不设置
        else:
            config = analysis_config
            
        # 从配置中提取策略并转换为AnalysisStrategy枚举
        strategy_str = config.dialogue_analysis_strategy
        try:
            current_strategy = AnalysisStrategy(strategy_str)
        except ValueError:
            self.logger.warning(f"无效的分析策略字符串: {strategy_str}，使用默认策略")
            current_strategy = self.default_strategy
        
        # 更新会话策略
        if session_id in self.text_analysis_logger.active_sessions:
            self.text_analysis_logger.active_sessions[session_id].strategy = current_strategy.value
        
        # 记录策略选择
        self.text_analysis_logger.log_strategy_selection(
            session_id=session_id,
            selected_strategy=current_strategy.value,
            available_strategies=[s.value for s in AnalysisStrategy],
            selection_reason=f"配置指定策略: {strategy_str}",
            confidence=1.0
        )
            
        # 使用结构化日志记录分析开始
        structured_logger = get_structured_logger("structured")
        request_context = create_request_context()
        
        log_process_status(
            structured_logger, "text_analysis", "started",
            "开始文本分析", {
                "session_id": session_id,
                "segments_count": len(segments),
                "strategy": current_strategy.value,
                "has_context": context is not None,
                "request_id": request_context["request_id"]
            }
        )
        
        self.logger.info(f"开始分析 {len(segments)} 个片段，策略: {current_strategy.value}，会话: {session_id}")
        
        try:
            result = None
            fallback_used = False
            
            # 记录文本预处理阶段
            preprocessed_segments = [
                {
                    "text": seg.text,
                    "type": seg.type.value if seg.type else "unknown",
                    "index": i,
                    "length": len(seg.text)
                } 
                for i, seg in enumerate(segments)
            ]
            
            self.text_analysis_logger.log_preprocessing(
                session_id=session_id,
                original_text=original_text,
                preprocessed_segments=preprocessed_segments
            )
            
            # 使用策略值而不是config.strategy来决定分支
            if current_strategy == AnalysisStrategy.AUTO:
                # AUTO模式：智能分流 - 先尝试高级规则分析器，失败时使用LLM
                log_process_status(
                    structured_logger, "auto_strategy", "started",
                    "AUTO模式智能分流开始", {
                        "session_id": session_id,
                        "phase": "advanced_rule_first",
                        "segments_count": len(segments),
                        "request_id": request_context["request_id"]
                    }
                )
                self.logger.info("AUTO模式：智能分流 - 先尝试高级规则分析器")
                
                # 第一阶段：尝试高级规则分析器
                advanced_rule_success = False
                advanced_rule_result = None
                
                if self.advanced_rule_analyzer:
                    try:
                        self.logger.info("第一阶段：使用高级规则分析器处理完整片段序列")
                        advanced_rule_result = await self._analyze_single_strategy(
                            all_segments=segments,  # 传递完整片段序列
                            context=context,
                            config=config,
                            strategy=AnalysisStrategy.ADVANCED_RULE
                        )
                        
                        # 检查高级规则分析器是否成功处理了所有片段
                        if self._is_advanced_rule_result_satisfactory(advanced_rule_result, segments):
                            log_process_status(
                                structured_logger, "advanced_rule_analysis", "completed", 
                                "高级规则分析器成功处理所有片段", {
                                    "success_rate": 1.0,
                                    "segments_processed": len(advanced_rule_result.segments) if advanced_rule_result else 0,
                                    "request_id": request_context["request_id"]
                                }
                            )
                            self.logger.info("高级规则分析器成功处理所有片段，无需LLM介入")
                            advanced_rule_success = True
                        else:
                            log_process_status(
                                structured_logger, "advanced_rule_analysis", "partial_success", 
                                "高级规则分析器部分成功，需要LLM介入", {
                                    "segments_processed": len(advanced_rule_result.segments) if advanced_rule_result else 0,
                                    "total_segments": len(segments),
                                    "request_id": request_context["request_id"]
                                }
                            )
                            self.logger.info("高级规则分析器部分成功，需要LLM介入处理剩余片段")
                            
                    except Exception as advanced_error:
                        log_error_structured(
                            structured_logger, "advanced_rule_analysis", 
                            type(advanced_error).__name__, str(advanced_error), {
                                "segments_count": len(segments),
                                "request_id": request_context["request_id"]
                            }
                        )
                        self.logger.warning(f"高级规则分析器失败: {advanced_error}")
                        
                # 第二阶段：如果高级规则分析器完全成功，直接返回结果
                if advanced_rule_success and advanced_rule_result:
                    return advanced_rule_result
                    
                # 第三阶段：LLM介入处理未能处理的片段
                log_process_status(
                    structured_logger, "llm_analysis", "started", 
                    "LLM介入处理复杂片段", {
                        "fallback_from": "advanced_rule" if not advanced_rule_success else None,
                        "request_id": request_context["request_id"]
                    }
                )
                self.logger.info("第二阶段：LLM介入处理复杂片段")
                try:
                    llm_result = await self._analyze_single_strategy(
                        all_segments=segments,  # 传递完整片段序列
                        context=context,
                        config=config,
                        strategy=AnalysisStrategy.LLM_ONLY
                    )
                    
                    # 如果有高级规则分析器的部分结果，需要合并结果
                    if advanced_rule_result and not advanced_rule_success:
                        self.logger.info("合并高级规则分析器和LLM的结果")
                        merged_result = self._merge_analysis_results(advanced_rule_result, llm_result, segments)
                        return merged_result
                    else:
                        return llm_result
                        
                except Exception as llm_error:
                    log_error_structured(
                        structured_logger, "llm_analysis", 
                        type(llm_error).__name__, str(llm_error), {
                            "segments_count": len(segments),
                            "had_advanced_rule_result": advanced_rule_result is not None,
                            "request_id": request_context["request_id"]
                        }
                    )
                    self.logger.error(f"LLM分析器也失败: {llm_error}")
                    
                    # 如果有高级规则分析器的部分结果，返回它
                    if advanced_rule_result:
                        self.logger.info("返回高级规则分析器的部分结果")
                        return advanced_rule_result
                    
                    # 最后的回退：使用基础规则分析器
                    self.logger.info("最后回退：使用基础规则分析器")
                    try:
                        return await self._analyze_single_strategy(
                            all_segments=segments,
                            context=context,
                            config=config,
                            strategy=AnalysisStrategy.RULE_ONLY
                        )
                    except Exception as rule_error:
                        self.logger.error(f"基础规则分析器也失败: {rule_error}")
                        # 返回原始片段，保持类型和基本信息
                        return AnalysisResult(
                            segments=segments,
                            original_text=''.join(seg.text for seg in segments),
                            total_segments=len(segments),
                            analysis_metadata={
                                "strategy_used": "auto_complete_fallback",
                                "processing_time": 0,
                                "success_rate": 0.0,
                                "error_message": f"所有分析器都失败: 高级规则={advanced_error}, LLM={llm_error}, 基础规则={rule_error}",
                            }
                        )
        except Exception as e:
            self.logger.error(f"分析失败: {e}")
            # 返回原始片段，保持完整性
            return AnalysisResult(
                segments=segments,  # 直接返回原始segments，避免片段丢失
                original_text=''.join(seg.text for seg in segments if hasattr(seg, 'text')),
                total_segments=len(segments),
                analysis_metadata={
                    "strategy_used": "error_fallback",
                    "error_message": str(e),
                    "success_rate": 0.0,
                    "narration_count": len([s for s in segments if getattr(s, 'type', None) == SegmentType.NARRATION]),
                    "dialogue_count": len([s for s in segments if getattr(s, 'type', None) == SegmentType.DIALOGUE])
                }
            )
    
    @performance_monitor("single_strategy_analysis", "PERFORMANCE")
    async def _analyze_single_strategy(
        self, 
        all_segments: List[TextSegment],
        context: Optional[ContextInfo],
        config: AnalysisConfig,
        strategy: AnalysisStrategy
    ) -> AnalysisResult:
        """单一策略分析（处理完整片段序列）"""
        self.logger.debug(f"使用单一策略进行分析: {strategy.value}，片段数: {len(all_segments)}")
        analyzer = self._get_analyzer(strategy)

        if not analyzer:
            self.logger.warning(f"找不到策略 {strategy.value} 对应的分析器")
            if self.enable_fallback and config.enable_fallback:
                # 尝试回退分析
                try:
                    fallback_result = await self._analyze_fallback_mode(all_segments, context, config)
                    return fallback_result
                except Exception as e:
                    self.logger.warning(f"回退分析也失败: {e}")
            
            # 回退失败，返回原始片段
            return AnalysisResult(
                segments=all_segments,
                original_text=''.join(seg.text for seg in all_segments),
                total_segments=len(all_segments),
                analysis_metadata={
                    "strategy_used": f"{strategy.value}_failed",
                    "success_rate": 0.5,
                    "processing_time": 0.1,
                    "error": "分析器不可用"
                }
            )

        # 检查分析器可用性
        try:
            if hasattr(analyzer, 'is_available'):
                # 确保异步方法被正确调用
                if asyncio.iscoroutinefunction(analyzer.is_available):
                    is_available = await analyzer.is_available()
                else:
                    is_available = analyzer.is_available()
                
                self.logger.debug(f"分析器 {strategy.value} 可用性检查结果: {is_available}")
                
                if not is_available:
                    self.logger.warning(f"分析器 {strategy.value} 不可用")
                    if self.enable_fallback:
                        return await self._analyze_fallback_mode(all_segments, context, config)
                    else:
                        # 当回退被禁用且分析器不可用时，返回原始片段
                        return AnalysisResult(
                            segments=all_segments,
                            original_text=''.join(seg.text for seg in all_segments),
                            total_segments=len(all_segments),
                            analysis_metadata={
                                "strategy_used": strategy.value,
                                "success_rate": 0.0,
                                "error": f"分析器 {strategy.value} 不可用"
                            }
                        )
        except Exception as e:
            self.logger.error(f"检查分析器可用性时出错: {e}")
            if self.enable_fallback:
                return await self._analyze_fallback_mode(all_segments, context, config)
            else:
                # 当检查可用性出错且回退禁用时，返回原始片段
                return AnalysisResult(
                    segments=all_segments,
                    original_text=''.join(seg.text for seg in all_segments),
                    total_segments=len(all_segments),
                    analysis_metadata={
                        "strategy_used": strategy.value,
                        "success_rate": 0.0,
                        "error": f"检查分析器可用性时出错: {str(e)}"
                    }
                )
        
        # 执行分析
        try:
            result = await analyzer.analyze_segments(all_segments, context)  # 传递完整片段序列
            
            # 检查分析结果是否有效
            if not result:
                self.logger.warning(f"分析器 {strategy.value} 返回空结果")
                if self.enable_fallback and config.enable_fallback:
                    return await self._analyze_fallback_mode(all_segments, context, config)
                else:
                    return AnalysisResult(
                        segments=all_segments,
                        original_text=''.join(seg.text for seg in all_segments),
                        total_segments=len(all_segments),
                        analysis_metadata={
                            "strategy_used": strategy.value,
                            "success_rate": 0.0,
                            "error": "分析器返回空结果"
                        }
                    )
            
            if not hasattr(result, 'segments') or result.segments is None:
                self.logger.warning(f"分析器 {strategy.value} 结果缺少segments字段")
                if self.enable_fallback and config.enable_fallback:
                    return await self._analyze_fallback_mode(all_segments, context, config)
                else:
                    return AnalysisResult(
                        segments=all_segments,
                        original_text=''.join(seg.text for seg in all_segments),
                        total_segments=len(all_segments),
                        analysis_metadata={
                            "strategy_used": strategy.value,
                            "success_rate": 0.0,
                            "error": "分析器结果缺少segments字段"
                        }
                    )
            
            self.logger.debug(f"分析完成，策略: {strategy.value}，片段数: {len(result.segments)}")
            
            return result  # 直接返回完整结果
            
        except Exception as e:
            self.logger.error(f"分析过程中出错: {e}")
            if self.enable_fallback:
                return await self._analyze_fallback_mode(all_segments, context, config)
            else:
                # 分析出错且回退禁用时，返回原始片段
                return AnalysisResult(
                    segments=all_segments,
                    original_text=''.join(seg.text for seg in all_segments),
                    total_segments=len(all_segments),
                    analysis_metadata={
                        "strategy_used": strategy.value,
                        "success_rate": 0.0,
                        "error": str(e)
                    }
                )

    async def _analyze_fallback_mode(self, 
                                  segments: List[TextSegment], 
                                  context: Optional[ContextInfo],
                                  config: AnalysisConfig) -> AnalysisResult:
        """降级模式分析
        当主要策略失败或不可用时，尝试使用备用策略
        """
        # 确定降级策略
        if config.enable_fallback:  # 使用data_models中的AnalysisConfig字段
            # 获取当前策略
            current_strategy_str = config.dialogue_analysis_strategy
            try:
                current_strategy = AnalysisStrategy(current_strategy_str)
            except ValueError:
                current_strategy = self.default_strategy
                
            # 确定备用策略
            if current_strategy == AnalysisStrategy.LLM_ONLY:
                fallback_strategy = AnalysisStrategy.RULE_ONLY
            else:
                # 如果当前是RULE_ONLY或者AUTO，备用策略用LLM_ONLY
                fallback_strategy = AnalysisStrategy.LLM_ONLY
            
            self.logger.info(f"进入降级模式: {current_strategy.value} -> {fallback_strategy.value}")
            
            # 获取备用分析器
            fallback_analyzer = self._get_analyzer(fallback_strategy)
            
            if fallback_analyzer:
                # 检查备用分析器可用性
                try:
                    # 确保异步方法被正确调用
                    if asyncio.iscoroutinefunction(fallback_analyzer.is_available):
                        is_available = await fallback_analyzer.is_available()
                    else:
                        is_available = fallback_analyzer.is_available()
                    
                    if is_available:
                        self.logger.info(f"使用备用策略 {fallback_strategy.value} 进行分析")
                        try:
                            # 创建一个修改后的配置用于备用分析
                            fallback_config = AnalysisConfig(
                                dialogue_analysis_strategy=fallback_strategy.value,
                                enable_fallback=False,  # 禁用二次降级
                                use_llm=fallback_strategy == AnalysisStrategy.LLM_ONLY
                            )
                            result = await fallback_analyzer.analyze_segments(segments, context)
                            
                            # 如果结果已经满足要求，直接返回
                            if self._is_result_satisfactory(result):
                                return result
                            
                            self.logger.warning(f"降级分析结果不满足要求，返回原始文本")
                        except Exception as e:
                            self.logger.error(f"降级分析失败: {e}")
                    else:
                        self.logger.warning(f"降级分析器 {fallback_strategy.value} 不可用")
                except Exception as e:
                    self.logger.error(f"检查降级分析器可用性时出错: {e}")
        
        # 如果降级分析也失败或不可用，返回原始文本段落
        original_text_str = ''.join(seg.text for seg in segments)
        
        return AnalysisResult(
            segments=segments,  # 使用原始文本段落
            original_text=original_text_str,
            total_segments=len(segments),
            analysis_metadata={
                "strategy_used": "fallback_failed",
                "success_rate": 0.0,
                "error": "所有分析策略均失败"
            }
        )
        
    async def _analyze_batch_mode(self, 
                               segments: List[TextSegment], 
                               context: Optional[ContextInfo],
                               config: AnalysisConfig) -> AnalysisResult:
        """批处理模式分析（不再使用）"""
        self.logger.warning("批处理模式已弃用，转为单一策略模式")
        # 提取当前策略
        strategy_str = config.dialogue_analysis_strategy
        try:
            current_strategy = AnalysisStrategy(strategy_str)
        except ValueError:
            current_strategy = self.default_strategy
            
        return await self._analyze_single_strategy(segments, context, config, current_strategy)
        
    async def _analyze_contextual_mode(self, 
                                     segments: List[TextSegment], 
                                     context: Optional[ContextInfo],
                                     config: AnalysisConfig) -> AnalysisResult:
        """上下文感知模式分析（不再使用）"""
        self.logger.warning("上下文感知模式已被整合到单一策略模式，转为单一策略模式")
        # 提取当前策略
        strategy_str = config.dialogue_analysis_strategy
        try:
            current_strategy = AnalysisStrategy(strategy_str)
        except ValueError:
            current_strategy = self.default_strategy
            
        return await self._analyze_single_strategy(segments, context, config, current_strategy)

    def _get_analyzer(self, strategy: AnalysisStrategy) -> Optional[BaseAnalyzer]:
        """获取指定策略的分析器"""
        self.logger.debug(f"正在获取策略 {strategy.value} 的分析器")
        if strategy == AnalysisStrategy.RULE_ONLY:
            return self.rule_analyzer
        elif strategy == AnalysisStrategy.ADVANCED_RULE:
            return self.advanced_rule_analyzer
        elif strategy == AnalysisStrategy.LLM_ONLY:
            return self.llm_analyzer
        elif strategy == AnalysisStrategy.AUTO:
            # AUTO模式不直接用此方法
            return None
        else:
            self.logger.error(f"未知的分析策略: {strategy}")
            return None
    
    def _is_result_satisfactory(self, result: AnalysisResult) -> bool:
        """检查分析结果是否满意"""
        if not result.segments:
            return False
        
        # 检查成功率
        success_rate = result.analysis_metadata.get('success_rate', 0.0)
        if success_rate < 0.5:  # 成功率低于50%
            return False
        
        # 检查是否有足够的分析结果
        analyzed_count = sum(1 for seg in result.segments 
                           if seg.speaker or seg.emotion)
        analysis_rate = analyzed_count / len(result.segments)
        
        return analysis_rate >= 0.3  # 至少30%的片段有分析结果
    
    def get_analyzer_capabilities(self) -> Dict[str, AnalyzerCapability]:
        """获取分析器能力"""
        capabilities = {}
        
        if self.rule_analyzer:
            capabilities["rule_based"] = self.rule_analyzer.capability
        
        if self.llm_analyzer:
            capabilities["llm_based"] = self.llm_analyzer.capability
        
        return capabilities
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        health_status = {
            "unified_analyzer": "healthy",
            "analyzers": {}
        }
        
        # 检查规则分析器
        if self.rule_analyzer:
            try:
                health_status["analyzers"]["rule_based"] = {
                    "status": "healthy" if self.rule_analyzer.is_available() else "unhealthy",
                    "capability": self.rule_analyzer.capability.__dict__
                }
            except Exception as e:
                health_status["analyzers"]["rule_based"] = {
                    "status": "error",
                    "error": str(e)
                }
        
        # 检查LLM分析器
        if self.llm_analyzer:
            try:
                is_available = await self.llm_analyzer.is_available()
                health_status["analyzers"]["llm_based"] = {
                    "status": "healthy" if is_available else "unhealthy",
                    "capability": self.llm_analyzer.capability.__dict__
                }
            except Exception as e:
                health_status["analyzers"]["llm_based"] = {
                    "status": "error",
                    "error": str(e)
                }
        
        # 检查整体状态
        analyzer_statuses = [info.get("status") for info in health_status["analyzers"].values()]
        if not analyzer_statuses or all(status != "healthy" for status in analyzer_statuses):
            health_status["unified_analyzer"] = "unhealthy"
        
        return health_status
    
    def get_config_summary(self) -> Dict[str, Any]:
        """获取配置摘要"""
        return {
            "default_strategy": self.default_strategy.value,
            "default_mode": self.default_mode.value,
            "enable_fallback": self.enable_fallback,
            "fallback_strategy": self.fallback_strategy.value,
            "max_concurrent_batches": self.max_concurrent_batches,
            "available_analyzers": list(self.get_analyzer_capabilities().keys())
        }

    def _should_use_llm(self, segments: List[TextSegment]) -> bool:
        # 判断是否应该使用LLM分析器
        # 例如，如果所有片段都是旁白，则不使用LLM
        return not all(getattr(s, 'type', None) == SegmentType.NARRATION for s in segments)

    def update_config(self, config_options: dict):
        """动态更新分析器的配置"""
        if 'analysis_strategy' in config_options:
            strategy = config_options['analysis_strategy']
            if strategy in [e.value for e in AnalysisStrategy]:
                self.default_strategy = AnalysisStrategy(strategy)
                logger.info(f"Updated default_strategy to {self.default_strategy}")

        # Update other parameters if needed
        # For example, update llm_based_analyzer if it has configurable properties
        if self.llm_analyzer:
            # Assuming llm_based_analyzer has a method to update its config
            # self.llm_analyzer.update_config(config_options)
            pass
    
    def _is_advanced_rule_result_satisfactory(self, result: AnalysisResult, original_segments: List[TextSegment]) -> bool:
        """检查高级规则分析器的结果是否满意（是否成功识别了所有说话人）"""
        if not result or not result.segments:
            return False
        
        # 检查是否所有对话片段都成功识别了说话人
        dialogue_segments = [seg for seg in result.segments if seg.type == SegmentType.DIALOGUE]
        if not dialogue_segments:
            return False
        
        # 计算成功识别说话人的比例
        identified_speakers = [seg for seg in dialogue_segments if seg.speaker and seg.speaker != "unknown"]
        success_rate = len(identified_speakers) / len(dialogue_segments) if dialogue_segments else 0
        
        # 如果成功率超过80%，认为满意
        satisfactory = success_rate >= 0.8
        self.logger.info(f"高级规则分析器成功率: {success_rate:.2f} ({len(identified_speakers)}/{len(dialogue_segments)})")
        
        return satisfactory
    
    def _merge_analysis_results(self, advanced_result: AnalysisResult, llm_result: AnalysisResult, original_segments: List[TextSegment]) -> AnalysisResult:
        """合并高级规则分析器和LLM的分析结果"""
        self.logger.info("开始合并高级规则分析器和LLM的结果")
        
        # 获取高级规则分析器已经成功识别的片段
        advanced_segments = {}
        for seg in advanced_result.segments:
            if seg.speaker and seg.speaker != "unknown":
                advanced_segments[seg.index] = seg
        
        # 使用LLM结果补充未能识别的片段
        merged_segments = []
        for seg in llm_result.segments:
            if seg.index in advanced_segments:
                # 使用高级规则分析器的结果
                merged_segments.append(advanced_segments[seg.index])
                self.logger.debug(f"使用高级规则结果: 索引{seg.index}, 说话人={advanced_segments[seg.index].speaker}")
            else:
                # 使用LLM的结果
                merged_segments.append(seg)
                self.logger.debug(f"使用LLM结果: 索引{seg.index}, 说话人={seg.speaker}")
        
        # 按索引排序
        merged_segments.sort(key=lambda x: getattr(x, 'index', 0))
        
        # 计算合并后的统计信息
        advanced_count = len(advanced_segments)
        llm_count = len(merged_segments) - advanced_count
        
        return AnalysisResult(
            segments=merged_segments,
            original_text=llm_result.original_text,
            total_segments=len(merged_segments),
            analysis_metadata={
                "strategy_used": "auto_hybrid",
                "processing_time": advanced_result.analysis_metadata.get('processing_time', 0) + llm_result.analysis_metadata.get('processing_time', 0),
                "success_rate": 1.0,  # 合并结果认为是完全成功
                "advanced_rule_segments": advanced_count,
                "llm_segments": llm_count,
                "hybrid_efficiency": advanced_count / len(merged_segments) if merged_segments else 0,
                "narration_count": len([s for s in merged_segments if s.type == SegmentType.NARRATION]),
                "dialogue_count": len([s for s in merged_segments if s.type == SegmentType.DIALOGUE])
            }
        )