# -*- coding: utf-8 -*-
"""
Rule-based Text Analyzer
基于规则的文本分析器，提供智能文本分析功能
"""

import time
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from .models.text_segment import TextSegment, SegmentType, EmotionType
from .models.speaker import Speaker, GenderType, AgeGroup, VoiceCharacteristicType
from .models.analysis_result import AnalysisResult
from .rule_engine import RuleEngine, RuleEngineConfig, RuleMatch
from .preprocessor import TextPreprocessor, PreprocessingConfig
from .rules.dialogue_rules import DialogueRules
from .rules.emotion_rules import EmotionRules
from .rules.character_rules import CharacterRules

logger = logging.getLogger(__name__)


@dataclass
class RuleAnalyzerConfig:
    """规则分析器配置"""
    # 规则引擎配置
    rule_engine_config: RuleEngineConfig = None
    
    # 预处理器配置
    preprocessing_config: PreprocessingConfig = None
    
    # 分析配置
    enable_dialogue_detection: bool = True
    enable_emotion_detection: bool = True
    enable_character_detection: bool = True
    
    # 置信度阈值
    dialogue_confidence_threshold: float = 0.7
    emotion_confidence_threshold: float = 0.5
    character_confidence_threshold: float = 0.6
    
    # 性能配置
    max_processing_time: float = 5.0
    enable_parallel_processing: bool = True
    
    # 调试配置
    enable_debug_logging: bool = False
    save_intermediate_results: bool = False


class RuleAnalyzer:
    """基于规则的文本分析器"""
    
    def __init__(self, config: Optional[RuleAnalyzerConfig] = None):
        """
        初始化规则分析器
        
        Args:
            config: 分析器配置
        """
        self.config = config or RuleAnalyzerConfig()
        
        # 初始化规则引擎
        self.rule_engine = RuleEngine(self.config.rule_engine_config)
        
        # 初始化预处理器
        self.preprocessor = TextPreprocessor(self.config.preprocessing_config)
        
        # 初始化规则管理器
        self.dialogue_rules = DialogueRules()
        self.emotion_rules = EmotionRules()
        self.character_rules = CharacterRules()
        
        # 性能统计
        self.performance_stats = {
            'total_analyses': 0,
            'total_processing_time': 0.0,
            'average_processing_time': 0.0,
            'dialogue_detection_accuracy': 0.0,
            'emotion_detection_accuracy': 0.0,
            'character_detection_accuracy': 0.0
        }
        
        # 设置日志级别
        if self.config.enable_debug_logging:
            logging.getLogger().setLevel(logging.DEBUG)
            logger.debug("规则分析器调试模式已启用")
    
    def analyze_text(self, text: str, context: str = "") -> AnalysisResult:
        """
        分析文本，返回分析结果
        
        Args:
            text: 要分析的文本
            context: 上下文信息
            
        Returns:
            AnalysisResult: 分析结果
        """
        start_time = time.time()
        
        try:
            logger.debug(f"开始分析文本，长度: {len(text)}")
            
            # 预处理文本
            preprocessed_segments = self.preprocessor.preprocess_text(text, context)
            logger.debug(f"预处理完成，得到 {len(preprocessed_segments)} 个片段")
            
            # 分析每个片段
            analyzed_segments = []
            for segment in preprocessed_segments:
                analyzed_segment = self._analyze_segment(segment, context)
                analyzed_segments.append(analyzed_segment)
            
            # 构建分析结果
            analysis_result = AnalysisResult(
                original_text=text,
                segments=analyzed_segments,
                processing_time=time.time() - start_time,
                analyzer_type="rule_based",
                confidence=self._calculate_overall_confidence(analyzed_segments),
                metadata={
                    'preprocessing_stats': self.preprocessor.processing_stats,
                    'rule_engine_stats': self.rule_engine.get_rule_statistics(),
                    'analyzer_stats': self.performance_stats
                }
            )
            
            # 更新性能统计
            self._update_performance_stats(analysis_result.processing_time)
            
            logger.debug(f"文本分析完成，耗时: {analysis_result.processing_time:.3f}秒")
            
            return analysis_result
            
        except Exception as e:
            logger.error(f"文本分析失败: {e}")
            # 返回错误结果
            return AnalysisResult(
                original_text=text,
                segments=[],
                processing_time=time.time() - start_time,
                analyzer_type="rule_based",
                confidence=0.0,
                metadata={'error': str(e)}
            )
    
    def _analyze_segment(self, segment: TextSegment, context: str) -> TextSegment:
        """
        分析单个文本片段
        
        Args:
            segment: 文本片段
            context: 上下文信息
            
        Returns:
            TextSegment: 分析后的文本片段
        """
        start_time = time.time()
        
        try:
            # 应用规则引擎
            rule_types = []
            if self.config.enable_dialogue_detection:
                rule_types.append('dialogue')
            if self.config.enable_emotion_detection:
                rule_types.append('emotion')
            if self.config.enable_character_detection:
                rule_types.append('character')
            
            matches = self.rule_engine.analyze_text(segment.text, rule_types)
            
            # 分析结果
            analyzed_segment = segment.copy()
            
            # 对话分析
            if self.config.enable_dialogue_detection:
                self._analyze_dialogue(analyzed_segment, matches)
            
            # 情感分析
            if self.config.enable_emotion_detection:
                self._analyze_emotion(analyzed_segment, matches)
            
            # 角色分析
            if self.config.enable_character_detection:
                self._analyze_character(analyzed_segment, matches)
            
            # 设置处理时间
            analyzed_segment.processing_time = time.time() - start_time
            
            # 保存中间结果
            if self.config.save_intermediate_results:
                analyzed_segment.raw_analysis = {
                    'rule_matches': [match.__dict__ for match in matches],
                    'analysis_time': analyzed_segment.processing_time
                }
            
            return analyzed_segment
            
        except Exception as e:
            logger.error(f"片段分析失败: {e}")
            return segment
    
    def _analyze_dialogue(self, segment: TextSegment, matches: List[RuleMatch]):
        """
        分析对话
        
        Args:
            segment: 文本片段
            matches: 规则匹配结果
        """
        dialogue_matches = [match for match in matches if match.rule_type == 'dialogue']
        
        if dialogue_matches:
            # 找到置信度最高的对话匹配
            best_match = max(dialogue_matches, key=lambda x: x.confidence)
            
            if best_match.confidence >= self.config.dialogue_confidence_threshold:
                segment.type = SegmentType.DIALOGUE
                
                # 设置说话人
                speaker = best_match.metadata.get('speaker')
                if speaker and self.dialogue_rules.is_valid_speaker(speaker):
                    segment.speaker = speaker
                
                # 设置置信度
                segment.confidence = best_match.confidence
                
                logger.debug(f"检测到对话: {speaker} - {segment.text[:50]}...")
        
        # 如果没有匹配到对话，检查是否为旁白
        if segment.type == SegmentType.UNKNOWN:
            # 简单的旁白判断：不包含对话特征
            if not self._contains_dialogue_markers(segment.text):
                segment.type = SegmentType.NARRATION
                segment.confidence = 0.8
    
    def _analyze_emotion(self, segment: TextSegment, matches: List[RuleMatch]):
        """
        分析情感
        
        Args:
            segment: 文本片段
            matches: 规则匹配结果
        """
        emotion_matches = [match for match in matches if match.rule_type == 'emotion']
        
        if emotion_matches:
            # 找到置信度最高的情感匹配
            best_match = max(emotion_matches, key=lambda x: x.confidence)
            
            if best_match.confidence >= self.config.emotion_confidence_threshold:
                emotion_type = best_match.metadata.get('emotion_type')
                if emotion_type:
                    try:
                        segment.emotion = EmotionType(emotion_type)
                        # 调整整体置信度
                        segment.confidence = max(segment.confidence, best_match.confidence * 0.8)
                        logger.debug(f"检测到情感: {emotion_type} - {segment.text[:30]}...")
                    except ValueError:
                        logger.warning(f"无效的情感类型: {emotion_type}")
        
        # 如果没有匹配到情感，使用情感规则的直接分析
        if not segment.emotion:
            emotion_type, confidence = self.emotion_rules.get_dominant_emotion(segment.text)
            if confidence >= self.config.emotion_confidence_threshold:
                segment.emotion = emotion_type
                segment.confidence = max(segment.confidence, confidence * 0.7)
    
    def _analyze_character(self, segment: TextSegment, matches: List[RuleMatch]):
        """
        分析角色
        
        Args:
            segment: 文本片段
            matches: 规则匹配结果
        """
        character_matches = [match for match in matches if match.rule_type == 'character']
        
        # 角色分析主要用于为已识别的说话人添加特征
        if segment.speaker and character_matches:
            # 找到与当前说话人相关的角色匹配
            relevant_matches = [
                match for match in character_matches
                if match.metadata.get('character_name') == segment.speaker
            ]
            
            if relevant_matches:
                best_match = max(relevant_matches, key=lambda x: x.confidence)
                
                if best_match.confidence >= self.config.character_confidence_threshold:
                    # 这里可以添加角色特征信息
                    # 目前角色特征主要通过voice_id来体现
                    logger.debug(f"检测到角色特征: {segment.speaker} - {best_match.metadata}")
    
    def _contains_dialogue_markers(self, text: str) -> bool:
        """
        检查文本是否包含对话标记
        
        Args:
            text: 输入文本
            
        Returns:
            bool: 是否包含对话标记
        """
        dialogue_markers = ['"', '"', ''', ''', '「', '」', '『', '』']
        return any(marker in text for marker in dialogue_markers)
    
    def _calculate_overall_confidence(self, segments: List[TextSegment]) -> float:
        """
        计算整体置信度
        
        Args:
            segments: 文本片段列表
            
        Returns:
            float: 整体置信度
        """
        if not segments:
            return 0.0
        
        # 计算平均置信度
        total_confidence = sum(segment.confidence for segment in segments)
        avg_confidence = total_confidence / len(segments)
        
        # 考虑片段类型识别的准确性
        dialogue_segments = [s for s in segments if s.type == SegmentType.DIALOGUE]
        narration_segments = [s for s in segments if s.type == SegmentType.NARRATION]
        
        # 如果有对话片段，检查说话人识别率
        if dialogue_segments:
            speaker_identified_rate = sum(1 for s in dialogue_segments if s.speaker) / len(dialogue_segments)
            avg_confidence = avg_confidence * 0.7 + speaker_identified_rate * 0.3
        
        return min(avg_confidence, 1.0)
    
    def _update_performance_stats(self, processing_time: float):
        """
        更新性能统计
        
        Args:
            processing_time: 处理时间
        """
        self.performance_stats['total_analyses'] += 1
        self.performance_stats['total_processing_time'] += processing_time
        
        # 计算平均处理时间
        total_analyses = self.performance_stats['total_analyses']
        total_time = self.performance_stats['total_processing_time']
        self.performance_stats['average_processing_time'] = total_time / total_analyses
    
    def analyze_dialogue_only(self, text: str) -> List[TextSegment]:
        """
        仅分析对话
        
        Args:
            text: 输入文本
            
        Returns:
            List[TextSegment]: 对话片段列表
        """
        result = self.analyze_text(text)
        dialogue_segments = [segment for segment in result.segments if segment.type == SegmentType.DIALOGUE]
        return dialogue_segments
    
    def analyze_emotion_only(self, text: str) -> Dict[str, float]:
        """
        仅分析情感
        
        Args:
            text: 输入文本
            
        Returns:
            Dict[str, float]: 情感得分
        """
        return self.emotion_rules.analyze_emotion(text)
    
    def analyze_characters_only(self, text: str) -> List[Speaker]:
        """
        仅分析角色
        
        Args:
            text: 输入文本
            
        Returns:
            List[Speaker]: 角色列表
        """
        character_names = self.character_rules.find_characters_in_text(text)
        speakers = []
        
        for name in character_names:
            speaker = self.character_rules.analyze_character(text, name)
            speakers.append(speaker)
        
        return speakers
    
    def get_speaker_info(self, speaker_name: str, text: str) -> Optional[Speaker]:
        """
        获取说话人信息
        
        Args:
            speaker_name: 说话人名称
            text: 文本上下文
            
        Returns:
            Optional[Speaker]: 说话人信息
        """
        if not speaker_name or not speaker_name.strip():
            return None
        
        return self.character_rules.analyze_character(text, speaker_name.strip())
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取分析器统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        return {
            'analyzer_stats': self.performance_stats.copy(),
            'rule_engine_stats': self.rule_engine.get_rule_statistics(),
            'dialogue_rules_stats': self.dialogue_rules.get_rule_statistics(),
            'emotion_rules_stats': self.emotion_rules.get_rule_statistics(),
            'character_rules_stats': self.character_rules.get_rule_statistics()
        }
    
    def optimize_performance(self):
        """优化性能"""
        logger.info("开始优化规则分析器性能")
        
        # 优化规则引擎
        self.rule_engine.optimize_rules()
        
        # 验证规则
        validation_results = self.rule_engine.validate_rules()
        
        if validation_results['invalid_rules']:
            logger.warning(f"发现无效规则: {validation_results['invalid_rules']}")
        
        if validation_results['warnings']:
            logger.warning(f"性能警告: {validation_results['warnings']}")
        
        logger.info("规则分析器性能优化完成")
    
    def export_configuration(self, file_path: str):
        """
        导出配置
        
        Args:
            file_path: 文件路径
        """
        import json
        
        config_data = {
            'analyzer_config': {
                'enable_dialogue_detection': self.config.enable_dialogue_detection,
                'enable_emotion_detection': self.config.enable_emotion_detection,
                'enable_character_detection': self.config.enable_character_detection,
                'dialogue_confidence_threshold': self.config.dialogue_confidence_threshold,
                'emotion_confidence_threshold': self.config.emotion_confidence_threshold,
                'character_confidence_threshold': self.config.character_confidence_threshold,
                'max_processing_time': self.config.max_processing_time,
                'enable_parallel_processing': self.config.enable_parallel_processing
            },
            'rules': {
                'dialogue_rules': [
                    {
                        'pattern': rule.pattern,
                        'pattern_type': rule.pattern_type.value,
                        'priority': rule.priority,
                        'confidence': rule.confidence,
                        'description': rule.description
                    }
                    for rule in self.dialogue_rules.rules
                ],
                'emotion_rules': [
                    {
                        'emotion_type': rule.emotion_type.value,
                        'keywords': list(rule.keywords),
                        'patterns': rule.patterns,
                        'weight': rule.weight,
                        'description': rule.description
                    }
                    for rule in self.emotion_rules.rules
                ],
                'character_rules': [
                    {
                        'rule_type': rule.rule_type,
                        'pattern': rule.pattern,
                        'gender': rule.gender.value if rule.gender else None,
                        'age_group': rule.age_group.value if rule.age_group else None,
                        'voice_characteristic': rule.voice_characteristic.value if rule.voice_characteristic else None,
                        'personality_traits': rule.personality_traits,
                        'confidence': rule.confidence,
                        'description': rule.description
                    }
                    for rule in self.character_rules.rules
                ]
            }
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"配置已导出到: {file_path}")
    
    def import_configuration(self, file_path: str):
        """
        导入配置
        
        Args:
            file_path: 文件路径
        """
        import json
        
        with open(file_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
        
        # 导入分析器配置
        if 'analyzer_config' in config_data:
            analyzer_config = config_data['analyzer_config']
            for key, value in analyzer_config.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)
        
        # 导入规则
        if 'rules' in config_data:
            rules_data = config_data['rules']
            
            # 重建规则
            self.dialogue_rules = DialogueRules()
            self.emotion_rules = EmotionRules()
            self.character_rules = CharacterRules()
            
            # 导入对话规则
            if 'dialogue_rules' in rules_data:
                from .rules.dialogue_rules import DialogueRule, DialoguePatternType
                for rule_data in rules_data['dialogue_rules']:
                    rule = DialogueRule(
                        pattern=rule_data['pattern'],
                        pattern_type=DialoguePatternType(rule_data['pattern_type']),
                        priority=rule_data['priority'],
                        confidence=rule_data['confidence'],
                        description=rule_data['description']
                    )
                    self.dialogue_rules.add_rule(rule)
            
            # 导入情感规则
            if 'emotion_rules' in rules_data:
                from .rules.emotion_rules import EmotionRule
                for rule_data in rules_data['emotion_rules']:
                    rule = EmotionRule(
                        emotion_type=EmotionType(rule_data['emotion_type']),
                        keywords=set(rule_data['keywords']),
                        patterns=rule_data['patterns'],
                        weight=rule_data['weight'],
                        description=rule_data['description']
                    )
                    self.emotion_rules.add_emotion_rule(rule)
            
            # 导入角色规则
            if 'character_rules' in rules_data:
                from .rules.character_rules import CharacterRule
                for rule_data in rules_data['character_rules']:
                    rule = CharacterRule(
                        rule_type=rule_data['rule_type'],
                        pattern=rule_data['pattern'],
                        gender=GenderType(rule_data['gender']) if rule_data['gender'] else None,
                        age_group=AgeGroup(rule_data['age_group']) if rule_data['age_group'] else None,
                        voice_characteristic=VoiceCharacteristicType(rule_data['voice_characteristic']) if rule_data['voice_characteristic'] else None,
                        personality_traits=rule_data['personality_traits'],
                        confidence=rule_data['confidence'],
                        description=rule_data['description']
                    )
                    self.character_rules.add_character_rule(rule)
        
        logger.info(f"配置已从 {file_path} 导入")
    
    def reset_statistics(self):
        """重置统计信息"""
        self.performance_stats = {
            'total_analyses': 0,
            'total_processing_time': 0.0,
            'average_processing_time': 0.0,
            'dialogue_detection_accuracy': 0.0,
            'emotion_detection_accuracy': 0.0,
            'character_detection_accuracy': 0.0
        }
        
        # 重置规则引擎统计
        self.rule_engine.statistics = {
            'total_matches': 0,
            'total_processing_time': 0.0,
            'rule_usage_count': {},
            'average_confidence': 0.0,
            'matches_by_type': {}
        }
        
        logger.info("统计信息已重置")
    
    def __str__(self) -> str:
        """字符串表示"""
        return f"RuleAnalyzer(analyses={self.performance_stats['total_analyses']}, avg_time={self.performance_stats['average_processing_time']:.3f}s)"
    
    def __repr__(self) -> str:
        """对象表示"""
        return f"RuleAnalyzer(config={self.config}, performance_stats={self.performance_stats})"