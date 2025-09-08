# -*- coding: utf-8 -*-
"""
基于LLM的文本分析器
只负责业务流程调度：PromptBuilder只拼Prompt，LLMService只发请求，ResultParser只解析响应。
"""

import logging
import asyncio
import re
import json
import time
import os
import yaml
from typing import Dict, List, Optional, Tuple, Any
from .data_models import (
    TextSegment, SegmentType, EmotionType, AnalysisResult, 
    ContextInfo, VoiceCharacteristicType, SpeakerDetail
)
from .analysis_strategies import BaseAnalyzer, AnalyzerCapability
from tts_server.core.llm_service import LLMService
from tts_server.logger_config import (
    get_logger, get_structured_logger, log_structured, log_performance_structured,
    log_process_status, log_error_structured, performance_monitor,
    create_request_context, LogCategory, log_api_call
)
from .text_analysis_logger import (
    get_text_analysis_logger, TextAnalysisCategory, AnalysisStage,
    create_analysis_session, log_analysis_stage, close_analysis_session
)
from tts_server.debug.events import AnalysisStepEvent, DataConversionEvent, PerformanceEvent, ErrorDetailEvent

logger = get_logger("tts_server.llm_based_analyzer")


class PromptBuilder:
    """LLM Prompt构建器，支持灵活模板，可从配置文件加载"""
    def __init__(self, config_path: str = None):
        self.logger = get_logger("tts_server.llm_based_analyzer.prompt")
        self.analysis_template = None
        self.output_format = None
        # 优先从配置文件加载
        config_loaded = False
        config_path = config_path or os.path.join(os.path.dirname(__file__), 'prompt_config.yaml')
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    cfg = yaml.safe_load(f)
                    self.analysis_template = cfg.get('analysis_template')
                    self.output_format = cfg.get('output_format')
                    config_loaded = True
                    self.logger.info(f"已从{config_path}加载Prompt模板配置")
            except Exception as e:
                self.logger.warning(f"加载Prompt模板配置失败: {e}")
        # 若未加载成功，使用默认
        if not config_loaded:
            # 优化: 模板更简洁、直接
            self.analysis_template = (
                "你是一个小说分析AI，任务是分析文本片段，识别说话人、情感。\n"
                "规则:\n"
                "- 结合上下文和已知角色推断说话人。\n"
                "- 为新角色或信息不全的角色生成详细画像(speaker_detail)。\n"
                "- **不要解释，**只返回JSON，不要包含\"```json\"标记或任何其他文字。\n"
            )
            # 优化: 大幅缩短格式要求，只提供核心结构
            self.output_format = (
                '请严格按以下JSON结构输出，不要添加任何额外解释或Markdown标记:\n'
                '{\n'
                '  "segments": [\n'
                '    {"text": "...", "speaker": "...", "emotion": "...", "speaker_detail": {"name": "...", "gender": "...", "age_group": "...", "voice_characteristic": "...", "personality": [...]}}\n'
                '  ]\n'
                '}'
            )

    def build_analysis_prompt(self, segments, context=None):
        """
        构建分析Prompt，上下文信息结构化展开，便于LLM理解。
        
        新增数据预处理阶段，确保进入格式化逻辑的数据都是正确类型。
        """
        logger.debug(f"🔍 开始数据预处理阶段: segments={len(segments) if segments else 0}, context={bool(context)}")
        
        # === 数据预处理阶段 ===
        preprocessed_context = None
        if context:
            try:
                # 确保 context 是正确的类型
                if hasattr(context, 'previous_segments'):
                    preprocessed_context = context
                    logger.debug(f"✅ Context已是正确对象类型")
                elif isinstance(context, dict):
                    # 如果是字典，使用 ContextInfo.from_mixed_data 转换
                    logger.info(f"🔄 预处理: 转换字典格式context为ContextInfo")
                    from .data_models import ContextInfo
                    preprocessed_context = ContextInfo.from_mixed_data(context)
                    logger.debug(f"✅ 成功转换context字典为ContextInfo对象")
                else:
                    logger.warning(f"⚠️ 预处理: context类型异常: {type(context)}")
                    preprocessed_context = None
                    
            except Exception as e:
                logger.error(f"❌ 预处理context失败: {e}")
                preprocessed_context = None
        
        # 验证 segments 数据
        validated_segments = []
        if segments:
            for i, seg in enumerate(segments):
                try:
                    if hasattr(seg, 'text') and hasattr(seg, 'type'):
                        validated_segments.append(seg)
                    elif isinstance(seg, dict) and 'text' in seg:
                        logger.warning(f"⚠️ 预处理: segments[{i}]是字典格式")
                        # 在这个阶段通常segments应该已经是正确格式，但为了稳健性还是处理
                        from .data_models import TextSegment
                        converted = TextSegment.model_validate(seg)
                        validated_segments.append(converted)
                        logger.debug(f"✅ 预处理转换segment[{i}]成功")
                    else:
                        logger.error(f"❌ 预处理: segments[{i}]格式无效: {type(seg)}")
                except Exception as e:
                    logger.error(f"❌ 预处理segments[{i}]失败: {e}")
        
        # 预处理统计
        preprocess_stats = {
            'original_segments': len(segments) if segments else 0,
            'validated_segments': len(validated_segments),
            'context_type': type(preprocessed_context).__name__ if preprocessed_context else 'None',
            'has_previous_segments': bool(preprocessed_context and getattr(preprocessed_context, 'previous_segments', None))
        }
        logger.debug(f"📊 预处理完成: {preprocess_stats}")
        
        # 使用预处理后的数据继续构建prompt
        segments = validated_segments
        context = preprocessed_context
        
        # === 原有的Prompt构建逻辑 ===
        # 使用列表存储prompt的各个部分，最后用\n连接，提高可读性
        prompt_parts = [self.analysis_template]

        # 结构化展开上下文
        if context:
            context_parts = []
            # 历史片段 (只展示最近的几个，防止过长)
            if getattr(context, 'previous_segments', None):
                history_limit = 5 # 限制最多显示5条历史
                limited_history = context.previous_segments[-history_limit:]
                
                # 增强的类型验证和自动修复
                validated_segments = []
                conversion_stats = {'textsegment': 0, 'dict_converted': 0, 'dict_failed': 0, 'invalid_skipped': 0}
                
                for i, seg in enumerate(limited_history):
                    try:
                        if hasattr(seg, 'to_context_string'):
                            # 理想情况：已经是 TextSegment 对象
                            validated_segments.append(seg)
                            conversion_stats['textsegment'] += 1
                            logger.debug(f"✅ 片段{i+1}已是TextSegment: {seg.text[:30]}...")
                            
                        elif isinstance(seg, dict):
                            # 自动修复：将字典转换为 TextSegment 对象（使用缓存）
                            cache_key = self._generate_cache_key(seg)
                            cached_result = self._get_from_cache(cache_key)
                            
                            if cached_result is not None:
                                logger.debug(f"🎯 使用缓存转换片段{i+1}")
                                validated_segments.append(cached_result)
                                conversion_stats['dict_converted'] += 1
                            else:
                                logger.info(f"🔄 自动修复片段{i+1}: 字典 -> TextSegment")
                                try:
                                    from .data_models import TextSegment, SegmentType
                                    # 尝试转换字典为 TextSegment
                                    converted_seg = TextSegment.model_validate(seg)
                                    
                                    # 存入缓存
                                    self._put_to_cache(cache_key, converted_seg)
                                    
                                    validated_segments.append(converted_seg)
                                    conversion_stats['dict_converted'] += 1
                                    logger.debug(f"✅ 成功转换并缓存字典片段{i+1}: {seg.get('text', '')[:30]}...")
                                    
                                    # 记录转换事件用于统计
                                    self._conversion_events.append({
                                        'timestamp': time.time(),
                                        'type': 'dict_to_textsegment',
                                        'source': 'llm_analyzer_input',
                                        'text_preview': seg.get('text', '')[:50],
                                        'cache_key': cache_key
                                    })
                                    
                                    # 推送实时数据转换事件
                                    conversion_event = DataConversionEvent(
                                        session_id=getattr(self, '_current_session_id', 'default'),
                                        conversion_type="dict_to_textsegment",
                                        input_type="dict",
                                        output_type="TextSegment",
                                        conversion_count=1,
                                        success_count=1,
                                        error_count=0,
                                        duration_ms=0  # 这里可以记录具体转换时间
                                    )
                                    if self.debug_manager:
                                        asyncio.create_task(self.debug_manager.push_event(conversion_event))
                                    
                                except Exception as convert_error:
                                    logger.error(f"❌ 转换字典失败片段{i+1}: {convert_error}")
                                    conversion_stats['dict_failed'] += 1
                                    
                                    # 推送转换失败事件
                                    error_conversion_event = DataConversionEvent(
                                        session_id=getattr(self, '_current_session_id', 'default'),
                                        conversion_type="dict_to_textsegment_failed",
                                        input_type="dict",
                                        output_type="TextSegment",
                                        conversion_count=1,
                                        success_count=0,
                                        error_count=1,
                                        duration_ms=0
                                    )
                                    if self.debug_manager:
                                        asyncio.create_task(self.debug_manager.push_event(error_conversion_event))
                                    
                                    # 降级处理：如果转换失败但有text属性，仍然保留
                                    if hasattr(seg, 'text') or 'text' in seg:
                                        validated_segments.append(seg)
                                        logger.warning(f"⚠️ 降级保留有问题的片段{i+1}")
                                    
                        elif hasattr(seg, 'text'):
                            # 有text属性但不是标准对象的情况
                            logger.warning(f"⚠️ 片段{i+1}类型异常但有text属性: {type(seg)}")
                            validated_segments.append(seg)
                            
                        else:
                            # 完全无效的片段
                            logger.error(f"❌ 跳过无效片段{i+1}: {type(seg)}, 缺少text属性")
                            conversion_stats['invalid_skipped'] += 1
                            
                    except Exception as e:
                        logger.error(f"❌ 处理片段{i+1}时发生异常: {e}")
                        conversion_stats['invalid_skipped'] += 1
                
                # 记录转换统计
                logger.info(f"📊 LLM输入数据处理统计: {conversion_stats}")
                if conversion_stats['dict_converted'] > 0 or conversion_stats['dict_failed'] > 0:
                    logger.warning(f"🔧 数据修复完成: {conversion_stats['dict_converted']} 个字典已转换, {conversion_stats['dict_failed']} 个转换失败")
                    
                    # 如果有大量转换，记录数据质量摘要
                    if conversion_stats['dict_converted'] + conversion_stats['dict_failed'] >= 5:
                        self.log_data_quality_summary()
                
                # 统一的 TextSegment 对象处理逻辑
                try:
                    logger.debug(f"🔧 开始格式化 {len(validated_segments)} 个历史片段")
                    formatted_segments = []
                    for i, seg in enumerate(validated_segments):
                        if hasattr(seg, 'to_context_string'):
                            formatted_text = seg.to_context_string()
                        else:
                            # 降级处理非TextSegment对象
                            text = getattr(seg, 'text', '')
                            speaker = getattr(seg, 'speaker', None)
                            if speaker:
                                formatted_text = f"{text} (说话人: {speaker})"
                            else:
                                formatted_text = text  # 旁白不需要说话人标注
                        
                        formatted_segments.append(f"- {formatted_text}")
                        logger.debug(f"🔧 历史片段{i+1}: {formatted_text[:50]}...")
                    
                    history_str = "\n".join(formatted_segments)
                    logger.debug(f"🔧 历史片段格式化完成，总长度: {len(history_str)} 字符")
                except Exception as e:
                    # 最终降级处理：如果所有格式化都失败，使用最基本的逻辑
                    logger.error(f"❌ 历史片段格式化失败: {str(e)}")
                
                if history_str:
                    context_parts.append(history_str)
                
                # 添加当前分析的原始文本到上下文中（保持原始段落划分）
                current_text = "".join([seg.text for seg in segments])
                if current_text:
                    context_parts.append(current_text)

            # 角色列表 - 移动到单独的部分
            character_list_str = None
            if getattr(context, 'character_list', None):
                character_list_str = f"\n---已知角色---\n {', '.join(context.character_list)}"
            
            # 场景信息
            scene_context_str = None
            if getattr(context, 'scene_context', None):
                scene_context_str = f"当前场景: {context.scene_context}"
            
            if context_parts:
                prompt_parts.append("\n--- 上下文 ---\n" + "\n".join(context_parts))
                
            # 添加角色列表到上下文之后
            if character_list_str:
                prompt_parts.append(character_list_str)
                
            # 添加场景信息到上下文之后
            if scene_context_str:
                prompt_parts.append(scene_context_str)

        
        # 当前待分析片段 - 简化格式，移除类型标注
        segment_texts = []
        for seg in segments:
            segment_texts.append(seg.text)
        prompt_parts.append("\n--- 待分析片段 ---\n" + "\n".join(segment_texts))
        
        # 输出格式要求
        prompt_parts.append("\n--- 输出要求 ---\n" + self.output_format)
        
        # === 最终提示词内容验证 ===
        final_prompt = "\n".join(prompt_parts)
        
        # 检查是否包含对象表示污染
        validation_issues = []
        
        # 检查 TextSegment 对象泄露
        if "TextSegment(" in final_prompt:
            validation_issues.append("发现TextSegment对象表示")
        
        # 检查字典格式泄露
        if "'text':" in final_prompt or '"text":' in final_prompt:
            # 但排除正常的JSON格式要求
            if not ("格式" in final_prompt):
                validation_issues.append("发现可能的字典格式泄露")
        
        # 检查 pydantic 相关对象泄露
        pydantic_patterns = ["<class '", "BaseModel(", "SegmentType.", "EmotionType."]
        for pattern in pydantic_patterns:
            if pattern in final_prompt:
                validation_issues.append(f"发现pydantic对象泄露: {pattern}")
        
        # 检查过长的prompt
        if len(final_prompt) > 50000:  # 50k字符限制
            validation_issues.append(f"Prompt过长: {len(final_prompt)} 字符")
        
        # 记录验证结果
        if validation_issues:
            logger.error(f"❌ Prompt验证失败: {validation_issues}")
            for issue in validation_issues:
                logger.error(f"  - {issue}")
            
            # 尝试自动清理（基础清理）
            cleaned_prompt = final_prompt
            cleaned_prompt = re.sub(r'TextSegment\([^)]+\)', '[清理的TextSegment对象]', cleaned_prompt)
            cleaned_prompt = re.sub(r'<class \'[^\']+\'>', '[清理的类表示]', cleaned_prompt)
            
            if cleaned_prompt != final_prompt:
                logger.warning(f"🔧 已自动清理Prompt污染，长度: {len(final_prompt)} -> {len(cleaned_prompt)}")
                final_prompt = cleaned_prompt
        else:
            logger.debug(f"✅ Prompt验证通过，长度: {len(final_prompt)} 字符")
        
        # 记录prompt质量指标
        quality_metrics = {
            'length': len(final_prompt),
            'segments_count': len(segments),
            'has_context': bool(context),
            'context_segments': len(getattr(context, 'previous_segments', [])) if context else 0,
            'validation_issues': len(validation_issues)
        }
        logger.debug(f"📊 Prompt质量指标: {quality_metrics}")
        
        return final_prompt

class ResultParser:
    """LLM结果解析器，健壮处理多种LLM输出，情感映射可配置"""
    def __init__(self, emotion_map_path: str = None, voice_char_map_path: str = None):
        self.logger = get_logger("tts_server.llm_based_analyzer.parser")
        # 优先从配置文件加载情感映射
        self.emotion_mapping = None
        emotion_map_loaded = False
        emotion_map_path = emotion_map_path or os.path.join(os.path.dirname(__file__), 'emotion_map.yaml')
        if os.path.exists(emotion_map_path):
            try:
                with open(emotion_map_path, 'r', encoding='utf-8') as f:
                    mapping = yaml.safe_load(f)
                    # 允许配置为 {"高兴": "happy", ...} 或 {"高兴": EmotionType.HAPPY}
                    self.emotion_mapping = {k: getattr(EmotionType, v.upper(), EmotionType.UNKNOWN) if isinstance(v, str) else v for k, v in mapping.items()}
                    emotion_map_loaded = True
                    self.logger.info(f"已从{emotion_map_path}加载情感映射配置")
            except Exception as e:
                self.logger.warning(f"加载情感映射配置失败: {e}")
        if not emotion_map_loaded:
            self.emotion_mapping = {
                "angry": EmotionType.ANGRY,
                "happy": EmotionType.HAPPY,
                "sad": EmotionType.SAD,
                "surprised": EmotionType.SURPRISED,
                "fearful": EmotionType.FEARFUL,
                "disgusted": EmotionType.UNKNOWN,
                "neutral": EmotionType.NEUTRAL,
                "excited": EmotionType.EXCITED,
                "calm": EmotionType.CALM,
                "高兴": EmotionType.HAPPY,
                "伤心": EmotionType.SAD,
                "愤怒": EmotionType.ANGRY,
                "平静": EmotionType.CALM,
                "惊讶": EmotionType.SURPRISED,
                "恐惧": EmotionType.FEARFUL,
                "期待": EmotionType.EXCITED,
                "兴奋": EmotionType.EXCITED,
                "中性": EmotionType.NEUTRAL,
                "思考": EmotionType.NEUTRAL,
                "悲伤": EmotionType.SAD,
                "厌恶": EmotionType.UNKNOWN
            }
        self.voice_char_mapping = {
            "温柔": VoiceCharacteristicType.GENTLE,
            "活泼": VoiceCharacteristicType.LIVELY,
            "沉稳": VoiceCharacteristicType.STEADY,
            "清脆": VoiceCharacteristicType.CLEAR,
            "低沉": VoiceCharacteristicType.DEEP,
            "甜美": VoiceCharacteristicType.SWEET,
            "强势": VoiceCharacteristicType.STRONG,
            "成熟": VoiceCharacteristicType.MATURE,
            "青涩": VoiceCharacteristicType.YOUNG,
            "未知": VoiceCharacteristicType.UNKNOWN,
            "gentle": VoiceCharacteristicType.GENTLE,
            "soft": VoiceCharacteristicType.GENTLE,
            "tender": VoiceCharacteristicType.GENTLE,
            "mild": VoiceCharacteristicType.GENTLE,
            "gentle": VoiceCharacteristicType.GENTLE,
            "soft": VoiceCharacteristicType.GENTLE,
            "tender": VoiceCharacteristicType.GENTLE,
            "mild": VoiceCharacteristicType.GENTLE,
            "lively": VoiceCharacteristicType.LIVELY,
            "cheerful": VoiceCharacteristicType.LIVELY,
            "energetic": VoiceCharacteristicType.LIVELY,
            "steady": VoiceCharacteristicType.STEADY,
            "clear": VoiceCharacteristicType.CLEAR,
            "deep": VoiceCharacteristicType.DEEP,
            "sweet": VoiceCharacteristicType.SWEET,
            "strong": VoiceCharacteristicType.STRONG,
            "mature": VoiceCharacteristicType.MATURE,
            "young": VoiceCharacteristicType.YOUNG,
            "unknown": VoiceCharacteristicType.UNKNOWN
        }

    def _normalize_emotion(self, val):
        from thefuzz import process
        if not val:
            return None
        val = str(val).strip().lower()
        # 完全匹配优先
        if val in self.emotion_mapping:
            return self.emotion_mapping[val]
        # 模糊匹配作为回退
        best_match, score = process.extractOne(val, self.emotion_mapping.keys())
        if score >= 80: # 设定一个置信度阈值
            return self.emotion_mapping[best_match]
        return EmotionType.UNKNOWN

    def _normalize_voice_characteristic(self, val):
        if not val:
            return None
        if isinstance(val, list) and val:
            val = val[0]  # 如果是列表，取第一个值
        val = str(val).strip().lower()
        return self.voice_char_mapping.get(val, VoiceCharacteristicType.UNKNOWN)

    def _create_text_segment(self, segment_data: dict, original_segments: List['TextSegment'], index: int) -> 'TextSegment':
        """从解析的数据创建TextSegment对象"""
        from .data_models import TextSegment, SegmentType, EmotionType
        
        # 获取原始segment作为基础
        original_segment = original_segments[index] if index < len(original_segments) else original_segments[0]
        
        # 解析类型
        segment_type_str = segment_data.get('type', original_segment.type.value)
        if segment_type_str == 'dialogue':
            segment_type = SegmentType.DIALOGUE
        elif segment_type_str == 'narration':
            segment_type = SegmentType.NARRATION
        else:
            segment_type = original_segment.type
        
        # 解析说话人
        speaker = segment_data.get('speaker', None)
        if speaker == "null" or speaker == "":
            speaker = None
        
        # 解析情感
        emotion_str = segment_data.get('emotion', 'neutral')
        try:
            if emotion_str and hasattr(EmotionType, emotion_str.upper()):
                emotion = getattr(EmotionType, emotion_str.upper())
            else:
                emotion = EmotionType.NEUTRAL
        except:
            emotion = EmotionType.NEUTRAL
        
        # 使用原始文本，除非解析出的文本更合适
        parsed_text = segment_data.get('text', '').strip('"').strip()
        if parsed_text and (parsed_text in original_segment.text or original_segment.text in parsed_text):
            text = original_segment.text  # 保持原始文本
        else:
            text = original_segment.text  # 默认使用原始文本
        
        return TextSegment(
            text=text,
            type=segment_type,
            speaker=speaker,
            emotion=emotion,
            confidence=0.8,  # 解析成功的置信度
            index=original_segment.index
        )

    def _create_default_segment(self, original_segment: 'TextSegment') -> 'TextSegment':
        """为原始segment创建默认的分析结果"""
        from .data_models import TextSegment, EmotionType
        
        if original_segment.type.value == 'narration':
            speaker = None
            emotion = EmotionType.NEUTRAL
        else:
            speaker = "unknown"
            emotion = EmotionType.NEUTRAL
        
        return TextSegment(
            text=original_segment.text,
            type=original_segment.type,
            speaker=speaker,
            emotion=emotion,
            confidence=0.3,  # 默认分析的置信度很低
            index=original_segment.index
        )

    def parse_llm_response(self, response: str, original_segments: List['TextSegment']) -> tuple:
        """
        解析LLM响应，支持多层fallback策略
        1. 尝试解析完整的segments数组
        2. 如果失败，尝试解析单个对象并重建segments
        3. 如果仍失败，使用增强的容错解析
        """
        try:
            # 第一层：尝试标准解析
            try:
                return self._parse_standard_response(response, original_segments)
            except Exception as e:
                self.logger.debug(f"标准解析失败: {e}")
            
            # 第二层：尝试重建segments结构
            try:
                return self._parse_and_rebuild_segments(response, original_segments)
            except Exception as e:
                self.logger.debug(f"segments重建失败: {e}")
            
            # 第三层：容错解析
            try:
                return self._parse_with_fallback(response, original_segments)
            except Exception as e:
                self.logger.debug(f"容错解析失败: {e}")
            
            # 最后：返回原始segments作为fallback
            self.logger.warning("所有解析策略都失败，返回原始segments")
            return original_segments, {"parsing_method": "ultimate_fallback", "confidence": 0.1}
            
        except Exception as e:
            self.logger.error(f"LLM响应解析出现未预期错误: {e}")
            return original_segments, {"parsing_method": "error_fallback", "error": str(e)}

    def _parse_standard_response(self, response: str, original_segments: List['TextSegment']) -> tuple:
        """标准解析：期望完整的segments数组结构"""
        import json
        
        # 提取JSON - 增强容错性
        # 1. 首先尝试提取完整JSON
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if not json_match:
            # 2. 如果没找到，尝试从自然语言中提取JSON片段
            json_match = re.search(r'```json\s*(\{.*?\})\s*```', response, re.DOTALL)
            if json_match:
                response = json_match.group(1)
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
        
        if not json_match:
            raise ValueError("未找到JSON结构")
        
        json_str = json_match.group()
        parsed_data = json.loads(json_str)
        
        # 验证必须有segments字段
        if "segments" not in parsed_data:
            raise ValueError("缺少segments字段")
        
        segments_data = parsed_data["segments"]
        if not isinstance(segments_data, list):
            raise ValueError("segments字段不是数组")
        
        # 解析segments
        analyzed_segments = []
        for i, segment_data in enumerate(segments_data):
            analyzed_segment = self._create_text_segment(segment_data, original_segments, i)
            analyzed_segments.append(analyzed_segment)
        
        return analyzed_segments, {"parsing_method": "standard", "confidence": 0.9}

    def _parse_and_rebuild_segments(self, response: str, original_segments: List['TextSegment']) -> tuple:
        """重建segments：从单个对象或不完整结构重建完整的segments数组"""
        import json
        
        # 提取JSON
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if not json_match:
            raise ValueError("未找到JSON结构")
        
        json_str = json_match.group()
        parsed_data = json.loads(json_str)
        
        analyzed_segments = []
        
        # 情况1：单个对象，需要映射到原始segments
        if "segments" not in parsed_data and any(key in parsed_data for key in ["type", "text", "speaker", "emotion"]):
            # 这是单个segment对象，需要映射到原始segments
            target_segment = self._find_matching_segment(parsed_data, original_segments)
            if target_segment:
                analyzed_segment = self._create_text_segment(parsed_data, [target_segment], 0)
                analyzed_segments.append(analyzed_segment)
                
                # 为其他segments创建默认分析
                for orig_seg in original_segments:
                    if orig_seg != target_segment:
                        default_segment = self._create_default_segment(orig_seg)
                        analyzed_segments.append(default_segment)
            else:
                raise ValueError("无法匹配单个对象到原始segments")
        
        # 情况2：segments数组存在但格式有问题
        elif "segments" in parsed_data:
            segments_data = parsed_data["segments"]
            if isinstance(segments_data, list):
                for i, segment_data in enumerate(segments_data):
                    if i < len(original_segments):
                        analyzed_segment = self._create_text_segment(segment_data, original_segments, i)
                        analyzed_segments.append(analyzed_segment)
            else:
                raise ValueError("segments字段格式错误")
        
        else:
            raise ValueError("无法识别JSON结构")
        
        # 确保数量匹配
        while len(analyzed_segments) < len(original_segments):
            missing_index = len(analyzed_segments)
            default_segment = self._create_default_segment(original_segments[missing_index])
            analyzed_segments.append(default_segment)
        
        return analyzed_segments, {"parsing_method": "rebuild", "confidence": 0.7}

    def _parse_with_fallback(self, response: str, original_segments: List['TextSegment']) -> tuple:
        """容错解析：尽力从响应中提取有用信息"""
        analyzed_segments = []
        
        # 尝试提取任何可能的字段信息
        speaker_match = re.search(r'"?speaker"?\s*:\s*"([^"]*)"', response, re.IGNORECASE)
        emotion_match = re.search(r'"?emotion"?\s*:\s*"([^"]*)"', response, re.IGNORECASE)
        
        extracted_speaker = speaker_match.group(1) if speaker_match else "unknown"
        extracted_emotion = emotion_match.group(1) if emotion_match else "neutral"
        
        # 为每个原始segment创建分析结果
        for i, orig_segment in enumerate(original_segments):
            # 优先为对话类型应用提取的信息
            if orig_segment.type.value == 'dialogue':
                speaker = extracted_speaker if extracted_speaker != "unknown" else None
                emotion_str = extracted_emotion
            else:
                speaker = None
                emotion_str = "neutral"
            
            # 解析情感
            from .data_models import EmotionType
            try:
                if hasattr(EmotionType, emotion_str.upper()):
                    emotion = getattr(EmotionType, emotion_str.upper())
                else:
                    emotion = EmotionType.NEUTRAL
            except:
                emotion = EmotionType.NEUTRAL
            
            # 创建分析后的segment
            analyzed_segment = TextSegment(
                text=orig_segment.text,
                type=orig_segment.type,
                speaker=speaker,
                emotion=emotion,
                confidence=0.5,  # 容错解析的置信度较低
                index=orig_segment.index
            )
            analyzed_segments.append(analyzed_segment)
        
        return analyzed_segments, {"parsing_method": "fallback", "confidence": 0.5}

    def _find_matching_segment(self, parsed_data: dict, original_segments: List['TextSegment']) -> 'TextSegment':
        """找到与解析数据最匹配的原始segment"""
        parsed_text = parsed_data.get('text', '').strip('"').strip()
        
        # 直接文本匹配
        for segment in original_segments:
            if parsed_text in segment.text or segment.text in parsed_text:
                return segment
        
        # 如果是对话类型，优先匹配对话segments
        if parsed_data.get('type') == 'dialogue':
            for segment in original_segments:
                if segment.type.value == 'dialogue':
                    return segment
        
        # 返回第一个对话segment，或第一个segment
        for segment in original_segments:
            if segment.type.value == 'dialogue':
                return segment
        
        return original_segments[0] if original_segments else None

class LLMBasedAnalyzer(BaseAnalyzer):
    """基于LLM的文本分析器，只做业务流程调度，支持批量并发"""
    def __init__(self, config: Dict[str, Any]):
        self.config = config or {}
        self.logger = get_logger("tts_server.llm_based_analyzer")
        
        # 调试：检查配置类型
        self.logger.debug(f"LLMBasedAnalyzer配置类型: {type(self.config)}")
        self.logger.debug(f"LLMBasedAnalyzer配置内容: {self.config}")
        
        # 确保配置是字典类型
        if not isinstance(self.config, dict):
            self.logger.error(f"配置不是字典类型而是 {type(self.config)}，使用默认配置")
            self.config = {}
        
        self.text_analysis_logger = get_text_analysis_logger()
        # 使用增强LLM服务（本地LLM优先，API兜底）
        try:
            # 将相对导入改为绝对导入，增强健壮性
            from tts_server.core.simplified_llm_service import SimplifiedLLMService
            self.llm_client = SimplifiedLLMService(config.get('llm_config', config))
            self.logger.info("使用简化LLM服务（纯API模式）")
        except ImportError as e:
            # 记录详细的导入错误
            self.logger.error(f"导入 EnhancedLLMService 失败: {e}", exc_info=True)
            # 回退到原有LLM服务
            from .llm_service import LLMService # 保留原有逻辑以防万一
            self.llm_client = LLMService(config.get('llm_config', config))
            self.logger.warning("增强LLM服务不可用，回退到原有LLM服务")

        self.prompt_builder = PromptBuilder(config.get('prompt_config_path'))
        self.result_parser = ResultParser(config.get('emotion_map_path'), config.get('voice_char_map_path'))
        self.capability = AnalyzerCapability(
            supports_speaker_recognition=True,
            supports_emotion_analysis=True,
            supports_narration_style=True,
            supports_context_awareness=True,
            supports_batch_processing=True,
            max_segments_per_batch=config.get('max_segments_per_batch', 20)
        )
        self.max_retries = config.get('max_retries', 3)
        
        # === 数据转换缓存系统 ===
        self._conversion_cache = {}  # 缓存转换结果
        self._cache_stats = {
            'hits': 0,
            'misses': 0,
            'size': 0,
            'max_size': config.get('conversion_cache_size', 1000)
        }
        self._conversion_events = []  # 转换事件记录
        self.logger.debug(f"🗄️ 初始化转换缓存: 最大条目数={self._cache_stats['max_size']}")
        self.timeout = config.get('timeout', 30)
        
        # === 调试事件系统 ===
        try:
            from tts_server.debug.websocket_manager import DebugWebSocketManager
            self.debug_manager = DebugWebSocketManager()
        except ImportError:
            # 使用简单的日志记录替代WebSocket调试
            self.debug_manager = None
            self.logger.warning("调试WebSocket管理器不可用，使用日志记录替代")
        
        self.logger.info("基于LLM的分析器初始化完成")
    
    def set_debug_session(self, session_id: str):
        """设置当前调试会话ID"""
        self._current_session_id = session_id
    
    def _generate_cache_key(self, data: Any) -> str:
        """
        为数据生成缓存键
        
        Args:
            data: 需要缓存的数据
            
        Returns:
            str: 缓存键
        """
        import hashlib
        
        if isinstance(data, dict):
            # 对字典按键排序后生成hash
            sorted_items = sorted(data.items()) if data else []
            key_content = str(sorted_items)
        elif hasattr(data, 'text'):
            # 对于有text属性的对象，使用text和type生成键
            type_str = str(getattr(data, 'type', ''))
            key_content = f"{data.text}_{type_str}"
        else:
            # 其他情况直接字符串化
            key_content = str(data)
        
        # 使用md5生成短键（注意：这里只是为了缓存，不是安全用途）
        return hashlib.md5(key_content.encode('utf-8')).hexdigest()[:16]
    
    def _get_from_cache(self, cache_key: str):
        """
        从缓存获取数据
        
        Args:
            cache_key: 缓存键
            
        Returns:
            Any: 缓存的数据，如果未找到返回None
        """
        if cache_key in self._conversion_cache:
            self._cache_stats['hits'] += 1
            cached_data = self._conversion_cache[cache_key]
            self.logger.debug(f"🎯 缓存命中: {cache_key}")
            return cached_data
        else:
            self._cache_stats['misses'] += 1
            return None
    
    def _put_to_cache(self, cache_key: str, data: Any):
        """
        将数据放入缓存
        
        Args:
            cache_key: 缓存键
            data: 要缓存的数据
        """
        # 检查缓存大小限制
        if len(self._conversion_cache) >= self._cache_stats['max_size']:
            # 简单的LRU：删除一半最旧的条目
            keys_to_remove = list(self._conversion_cache.keys())[:len(self._conversion_cache)//2]
            for key in keys_to_remove:
                del self._conversion_cache[key]
            self.logger.debug(f"🗑️ 缓存清理: 删除 {len(keys_to_remove)} 个条目")
        
        self._conversion_cache[cache_key] = data
        self._cache_stats['size'] = len(self._conversion_cache)
        self.logger.debug(f"💾 缓存存储: {cache_key}, 当前大小: {self._cache_stats['size']}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息
        
        Returns:
            Dict[str, Any]: 缓存统计信息
        """
        hit_rate = self._cache_stats['hits'] / (self._cache_stats['hits'] + self._cache_stats['misses']) if (self._cache_stats['hits'] + self._cache_stats['misses']) > 0 else 0
        
        return {
            **self._cache_stats,
            'hit_rate': hit_rate,
            'conversion_events_count': len(self._conversion_events)
        }
    
    def clear_cache(self):
        """清空缓存"""
        self._conversion_cache.clear()
        self._cache_stats['size'] = 0
        self._cache_stats['hits'] = 0
        self._cache_stats['misses'] = 0
        self.logger.info("🗑️ 转换缓存已清空")
    
    def generate_data_quality_report(self) -> Dict[str, Any]:
        """
        生成详细的数据质量报告
        
        Returns:
            Dict[str, Any]: 数据质量报告
        """
        # 分析转换事件
        conversion_patterns = {}
        error_patterns = {}
        data_sources = {}
        
        for event in self._conversion_events:
            # 统计转换模式
            event_type = event.get('type', 'unknown')
            conversion_patterns[event_type] = conversion_patterns.get(event_type, 0) + 1
            
            # 统计数据来源
            source = event.get('source', 'unknown')
            data_sources[source] = data_sources.get(source, 0) + 1
        
        # 计算时间窗口内的活动
        current_time = time.time()
        recent_events = [e for e in self._conversion_events if current_time - e.get('timestamp', 0) < 3600]  # 最近1小时
        
        # 缓存效率分析
        cache_stats = self.get_cache_stats()
        
        report = {
            'timestamp': current_time,
            'summary': {
                'total_conversion_events': len(self._conversion_events),
                'recent_events_1h': len(recent_events),
                'conversion_patterns': conversion_patterns,
                'data_sources': data_sources,
                'cache_efficiency': cache_stats
            },
            'quality_indicators': {
                'dict_conversion_rate': conversion_patterns.get('dict_to_textsegment', 0) / max(len(self._conversion_events), 1),
                'cache_hit_rate': cache_stats.get('hit_rate', 0),
                'data_consistency_score': self._calculate_consistency_score(),
            },
            'recommendations': self._generate_recommendations(conversion_patterns, cache_stats)
        }
        
        return report
    
    def _calculate_consistency_score(self) -> float:
        """
        计算数据一致性评分 (0-1)
        
        Returns:
            float: 一致性评分
        """
        if not self._conversion_events:
            return 1.0  # 没有转换事件表示数据一致
        
        # 基于转换类型分布计算
        total_events = len(self._conversion_events)
        dict_conversions = sum(1 for e in self._conversion_events if e.get('type') == 'dict_to_textsegment')
        
        # 字典转换越少，一致性越好
        consistency = 1.0 - (dict_conversions / total_events)
        return max(0.0, min(1.0, consistency))
    
    def _generate_recommendations(self, conversion_patterns: Dict[str, int], cache_stats: Dict[str, Any]) -> List[str]:
        """
        基于数据质量分析生成建议
        
        Args:
            conversion_patterns: 转换模式统计
            cache_stats: 缓存统计
            
        Returns:
            List[str]: 建议列表
        """
        recommendations = []
        
        # 字典转换过多的建议
        dict_conversions = conversion_patterns.get('dict_to_textsegment', 0)
        if dict_conversions > 10:
            recommendations.append(f"检测到过多字典转换 ({dict_conversions} 次)，建议检查上游数据源")
        
        # 缓存命中率低的建议
        hit_rate = cache_stats.get('hit_rate', 0)
        if hit_rate < 0.3 and cache_stats.get('hits', 0) + cache_stats.get('misses', 0) > 50:
            recommendations.append(f"缓存命中率较低 ({hit_rate:.2%})，建议增加缓存大小")
        
        # 缓存大小的建议
        cache_size = cache_stats.get('size', 0)
        max_size = cache_stats.get('max_size', 1000)
        if cache_size > max_size * 0.8:
            recommendations.append(f"缓存使用率较高 ({cache_size}/{max_size})，建议增加缓存容量")
        
        # 数据一致性建议
        consistency_score = self._calculate_consistency_score()
        if consistency_score < 0.7:
            recommendations.append(f"数据一致性较低 ({consistency_score:.2%})，建议检查数据流管道")
        
        return recommendations
    
    def log_data_quality_summary(self):
        """记录数据质量摘要到日志"""
        try:
            report = self.generate_data_quality_report()
            summary = report['summary']
            quality = report['quality_indicators']
            
            self.logger.info("📊 数据质量报告摘要:")
            self.logger.info(f"  总转换事件: {summary['total_conversion_events']}")
            self.logger.info(f"  最近1小时: {summary['recent_events_1h']}")
            self.logger.info(f"  缓存命中率: {quality['cache_hit_rate']:.2%}")
            self.logger.info(f"  数据一致性: {quality['data_consistency_score']:.2%}")
            
            if report['recommendations']:
                self.logger.warning("💡 改进建议:")
                for rec in report['recommendations']:
                    self.logger.warning(f"  - {rec}")
                    
        except Exception as e:
            self.logger.error(f"❌ 生成数据质量报告失败: {e}")
    

    async def _analyze_batch_async(self, batch_segments, context, session_id=None):
        try:
            prompt = self.prompt_builder.build_analysis_prompt(batch_segments, context)
            
            # 记录LLM请求详情到文本分析日志
            if session_id:
                self.text_analysis_logger.log_llm_request(
                    session_id=session_id,
                    llm_provider=getattr(self.llm_client, 'provider_name', 'unknown'),
                    prompt=prompt,
                    request_config={
                        'segments_count': len(batch_segments),
                        'has_context': context is not None,
                        'context_segments': len(getattr(context, 'previous_segments', [])) if context else 0
                    }
                )
            
            # 🔍 调试信息：记录prompt和上下文
            self.logger.info(f"🔍 LLM Prompt长度: {len(prompt)}")
            self.logger.info(f"🔍 上下文信息: {context.previous_segments if context else '无上下文'}")
            self.logger.info(f"🔍 LLM原始请求: {prompt[:1000]}...")
            
            start_time = time.time()
            response_text = await self.llm_client.call_llm(prompt)
            duration_ms = (time.time() - start_time) * 1000
            
            # 记录LLM响应详情到文本分析日志
            if session_id:
                self.text_analysis_logger.log_llm_response(
                    session_id=session_id,
                    llm_provider=getattr(self.llm_client, 'provider_name', 'unknown'),
                    raw_response=response_text,
                    response_metadata={
                        'response_time_ms': duration_ms,
                        'response_length': len(response_text)
                    },
                    duration_ms=duration_ms
                )
            
            # 🔍 调试信息：记录LLM原始响应
            self.logger.info(f"🔍 LLM原始响应: {response_text[:1000]}...")
            
            analyzed_batch, batch_metadata = self.result_parser.parse_llm_response(response_text, batch_segments)
            
            # 记录响应解析结果到文本分析日志
            if session_id:
                parsing_success = analyzed_batch is not None and len(analyzed_batch) > 0
                self.text_analysis_logger.log_response_parsing(
                    session_id=session_id,
                    raw_response=response_text,
                    parsed_result={
                        'segments': [{
                            'text': seg.text,
                            'speaker': seg.speaker,
                            'emotion': seg.emotion.value if hasattr(seg.emotion, 'value') else str(seg.emotion),
                            'type': seg.type.value if hasattr(seg.type, 'value') else str(seg.type)
                        } for seg in analyzed_batch] if analyzed_batch else []
                    } if parsing_success else None,
                    parsing_errors=[] if parsing_success else ['解析结果为空或无效'],
                    parsing_method=batch_metadata.get('parsing_method') if batch_metadata else 'unknown'
                )
            
            # 🔍 调试信息：记录解析结果
            if analyzed_batch:
                for i, seg in enumerate(analyzed_batch):
                    self.logger.info(f"🔍 解析结果{i+1}: speaker='{seg.speaker}', type={seg.type}")
            else:
                self.logger.warning(f"🔍 解析结果为空")
            return analyzed_batch, None
        except Exception as e:
            self.logger.error(f"批次分析失败: {e}")
            # 记录错误到文本分析日志
            if session_id:
                self.text_analysis_logger.log_error(
                    session_id=session_id,
                    error_type=type(e).__name__,
                    error_message=str(e),
                    error_context={
                        'batch_size': len(batch_segments),
                        'has_context': context is not None
                    }
                )
            return batch_segments, str(e)

    @performance_monitor("llm_analysis", "PERFORMANCE")
    async def analyze_segments(self, segments: List[TextSegment], context: Optional[ContextInfo] = None) -> AnalysisResult:
        # 创建文本分析会话
        original_text = ''.join(seg.text for seg in segments)
        session_id = create_analysis_session(
            original_text=original_text,
            strategy="llm_based",
            metadata={
                'segments_count': len(segments),
                'has_context': context is not None,
                'analyzer_type': 'llm_based'
            }
        )
        # 创建请求上下文和结构化日志
        request_context = create_request_context()
        structured_logger = get_structured_logger("structured")
        
        # 记录LLM分析开始
        log_process_status(
            structured_logger, "llm_analysis", "started",
            "LLM文本分析开始", {
                "segments_count": len(segments),
                "has_context": context is not None,
                "request_id": request_context["request_id"],
                "llm_service_available": await self.llm_client.is_available() if hasattr(self, 'llm_client') else False
            }
        )
        
        start_time = time.time()
        original_text_str = "".join([s.text for s in segments])
        
        # 记录策略选择
        self.text_analysis_logger.log_strategy_selection(
            session_id=session_id,
            selected_strategy="llm_based",
            available_strategies=["llm_based"],
            selection_reason="直接调用LLM分析器",
            confidence=1.0
        )
        result = AnalysisResult(
            segments=[],
            original_text=original_text_str,
            total_segments=len(segments)
        )
        
        # 推送分析开始事件
        start_event = AnalysisStepEvent(
            session_id=session_id,
            analyzer_type="llm_based",
            step_name="analysis_start",
            input_data={
                "segments_count": len(segments),
                "text_preview": original_text_str[:100] + "..." if len(original_text_str) > 100 else original_text_str,
                "has_context": context is not None
            },
            output_data={},
            step_duration_ms=0
        )
        if self.debug_manager:
            await self.debug_manager.push_event(start_event)
        
        try:
            # 检查LLM服务可用性
            if not await self.llm_client.is_available():
                log_error_structured(
                    structured_logger, "llm_analysis", "ServiceUnavailable",
                    "LLM服务不可用", {
                        "request_id": request_context["request_id"]
                    }
                )
                raise RuntimeError("LLM服务不可用")
                
            self.logger.info(f"开始LLM分析 {len(segments)} 个片段")
            # 批处理LLM分析
            batch_size = self.capability.max_segments_per_batch
            log_structured(
                structured_logger, LogCategory.PROCESS.value,
                "llm_batch_processing", "started", "LLM批处理开始", {
                    "total_segments": len(segments),
                    "batch_size": batch_size,
                    "estimated_batches": (len(segments) + batch_size - 1) // batch_size,
                    "request_id": request_context["request_id"]
                }
            )
            
            tasks = []
            for i in range(0, len(segments), batch_size):
                batch_segments = segments[i:i + batch_size]
                tasks.append(self._analyze_batch_async(batch_segments, context, session_id))
            all_analyzed_segments = []
            total_error_count = 0
            results = await asyncio.gather(*tasks)
            for analyzed_batch, error in results:
                all_analyzed_segments.extend(analyzed_batch)
                if error:
                    total_error_count += 1
            processing_time = time.time() - start_time
            success_rate = 1.0 - (total_error_count / max(len(tasks), 1))
            
            # 记录LLM分析完成
            log_process_status(
                structured_logger, "llm_analysis", "completed",
                "LLM文本分析完成", {
                    "total_segments": len(all_analyzed_segments),
                    "processing_time_ms": processing_time * 1000,
                    "success_rate": success_rate,
                    "error_count": total_error_count,
                    "batch_count": len(tasks),
                    "request_id": request_context["request_id"]
                }
            )
            
            # 记录业务指标
            business_logger = get_structured_logger("business")
            dialogue_count = sum(1 for seg in all_analyzed_segments if seg.type == SegmentType.DIALOGUE)
            narration_count = len(all_analyzed_segments) - dialogue_count
            
            log_structured(
                business_logger, LogCategory.BUSINESS.value,
                "llm_analysis", "completed", "LLM分析业务指标", {
                    "dialogue_segments": dialogue_count,
                    "narration_segments": narration_count,
                    "avg_processing_time_per_segment": (processing_time * 1000) / max(len(segments), 1),
                    "request_id": request_context["request_id"]
                }
            )
            
            result.segments = all_analyzed_segments
            result.analysis_metadata = {
                "strategy_used": "llm_based",
                "processing_time": processing_time,
                "success_rate": success_rate,
                "error_count": total_error_count,
                "batch_count": len(tasks)
            }
            self.logger.info(f"LLM分析完成，处理时间: {processing_time:.2f}s，成功率: {success_rate:.2%}")
            result.original_text = original_text_str
            result.total_segments = len(all_analyzed_segments)
            
            # 记录最终结果到文本分析日志
            self.text_analysis_logger.log_final_result(
                session_id=session_id,
                final_segments=[{
                    'text': seg.text,
                    'speaker': seg.speaker,
                    'emotion': seg.emotion.value if hasattr(seg.emotion, 'value') else str(seg.emotion),
                    'type': seg.type.value if hasattr(seg.type, 'value') else str(seg.type),
                    'confidence': getattr(seg, 'confidence', None),
                    'voice_id': getattr(seg, 'voice_id', None)
                } for seg in all_analyzed_segments],
                result_metadata=result.analysis_metadata
            )
            
            # 记录性能指标
            self.text_analysis_logger.log_performance_metrics(
                session_id=session_id,
                metrics={
                    'total_processing_time_ms': processing_time * 1000,
                    'success_rate': success_rate,
                    'error_count': total_error_count,
                    'batch_count': len(tasks),
                    'segments_per_second': len(segments) / processing_time if processing_time > 0 else 0,
                    'chars_per_second': len(original_text_str) / processing_time if processing_time > 0 else 0
                }
            )
            
            # 推送数据转换统计汇总事件
            conversion_summary_event = DataConversionEvent(
                session_id=session_id,
                conversion_type="analysis_session_summary",
                input_type="mixed",
                output_type="TextSegment",
                conversion_count=len(self._conversion_events),
                success_count=len([e for e in self._conversion_events if e.get('type') != 'failed']),
                error_count=len([e for e in self._conversion_events if e.get('type') == 'failed']),
                duration_ms=processing_time * 1000
            )
            if self.debug_manager:
                await self.debug_manager.push_event(conversion_summary_event)
            
            # 推送分析完成事件
            complete_event = AnalysisStepEvent(
                session_id=session_id,
                analyzer_type="llm_based",
                step_name="analysis_complete",
                input_data={
                    "segments_count": len(segments)
                },
                output_data={
                    "analyzed_segments_count": len(all_analyzed_segments),
                    "success_rate": success_rate,
                    "error_count": total_error_count,
                    "batch_count": len(tasks)
                },
                step_duration_ms=processing_time * 1000
            )
            if self.debug_manager:
                await self.debug_manager.push_event(complete_event)
            
            # 推送性能指标事件
            perf_event = PerformanceEvent(
                session_id=session_id,
                operation_name="llm_analysis",
                duration_ms=processing_time * 1000,
                throughput=len(segments) / processing_time if processing_time > 0 else 0
            )
            if self.debug_manager:
                await self.debug_manager.push_event(perf_event)
            
            # 关闭文本分析会话
            close_analysis_session(session_id)
            
            return result
        except Exception as e:
            # 记录LLM分析错误
            log_error_structured(
                structured_logger, "llm_analysis", 
                type(e).__name__, str(e), {
                    "segments_count": len(segments),
                    "has_context": context is not None,
                    "processing_time_ms": (time.time() - start_time) * 1000,
                    "request_id": request_context["request_id"]
                },
                recovery_action="返回原始片段"
            )
            
            self.logger.error(f"LLM分析失败: {e}")
            
            # 记录错误到文本分析日志
            self.text_analysis_logger.log_error(
                session_id=session_id,
                error_type=type(e).__name__,
                error_message=str(e),
                stack_trace=None,
                recovery_action="返回原始片段",
                error_context={
                    "segments_count": len(segments),
                    "has_context": context is not None,
                    "processing_time_ms": (time.time() - start_time) * 1000
                }
            )
            
            # 推送错误事件
            error_event = ErrorDetailEvent(
                session_id=getattr(self, '_current_session_id', 'default'),
                error_type=type(e).__name__,
                error_message=str(e),
                error_location="LLMBasedAnalyzer.analyze_segments",
                context_data={
                    "segments_count": len(segments),
                    "has_context": context is not None
                }
            )
            if self.debug_manager:
                await self.debug_manager.push_event(error_event)
            
            # 关闭文本分析会话
            close_analysis_session(session_id)
            
            # 修正：返回必填字段
            return AnalysisResult(
                segments=segments,
                original_text=original_text_str,
                total_segments=len(segments),
                analysis_metadata={
                    "strategy_used": "llm_based",
                    "processing_time": time.time() - start_time,
                    "success_rate": 0.0,
                    "error_count": 1,
                    "error_message": str(e)
                }
            )

    def get_strategy_name(self) -> str:
        return "llm_based"

    def get_capabilities(self):
        return [self.capability]

    async def is_available(self) -> bool:
        try:
            return await self.llm_client.is_available()
        except Exception:
            return False