# -*- coding: utf-8 -*-
"""
Rule Engine
规则引擎，提供规则管理和匹配功能
"""

import re
import time
import logging
from typing import List, Dict, Any, Optional, Tuple, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
from concurrent.futures import ThreadPoolExecutor, as_completed

from .rules.dialogue_rules import DialogueRules, DialogueRule, DialoguePatternType
from .rules.emotion_rules import EmotionRules, EmotionRule
from .rules.character_rules import CharacterRules, CharacterRule
from ..models.text_segment import TextSegment, SegmentType, EmotionType
from ..models.speaker import Speaker, GenderType, AgeGroup, VoiceCharacteristicType

logger = logging.getLogger(__name__)


class RulePriority(Enum):
    """规则优先级"""
    HIGH = 1
    MEDIUM = 2
    LOW = 3


@dataclass
class RuleMatch:
    """规则匹配结果"""
    rule_id: str
    rule_type: str
    match_text: str
    start_pos: int
    end_pos: int
    confidence: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    processing_time: float = 0.0


@dataclass
class RuleEngineConfig:
    """规则引擎配置"""
    # 性能配置
    max_workers: int = 4
    timeout_per_rule: float = 1.0
    max_matches_per_rule: int = 100
    
    # 规则过滤配置
    min_confidence_threshold: float = 0.3
    enable_rule_prioritization: bool = True
    
    # 调试配置
    enable_debug_logging: bool = False
    collect_statistics: bool = True
    
    # 规则热重载配置
    enable_hot_reload: bool = True
    rule_file_paths: List[str] = field(default_factory=list)


class RuleEngine:
    """规则引擎"""
    
    def __init__(self, config: Optional[RuleEngineConfig] = None):
        """
        初始化规则引擎
        
        Args:
            config: 规则引擎配置
        """
        self.config = config or RuleEngineConfig()
        
        # 初始化规则管理器
        self.dialogue_rules = DialogueRules()
        self.emotion_rules = EmotionRules()
        self.character_rules = CharacterRules()
        
        # 规则注册表
        self.custom_rules: Dict[str, Any] = {}
        
        # 统计信息
        self.statistics = {
            'total_matches': 0,
            'total_processing_time': 0.0,
            'rule_usage_count': {},
            'average_confidence': 0.0,
            'matches_by_type': {}
        }
        
        # 性能监控
        self.performance_metrics = {
            'rule_execution_times': {},
            'memory_usage': {},
            'throughput': 0.0
        }
        
        # 设置日志级别
        if self.config.enable_debug_logging:
            logging.getLogger().setLevel(logging.DEBUG)
    
    def analyze_text(self, text: str, rule_types: Optional[List[str]] = None) -> List[RuleMatch]:
        """
        分析文本，应用规则
        
        Args:
            text: 输入文本
            rule_types: 要应用的规则类型列表
            
        Returns:
            List[RuleMatch]: 匹配结果列表
        """
        start_time = time.time()
        matches = []
        
        # 确定要应用的规则类型
        if rule_types is None:
            rule_types = ['dialogue', 'emotion', 'character']
        
        # 并行执行规则匹配
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            futures = []
            
            if 'dialogue' in rule_types:
                futures.append(executor.submit(self._apply_dialogue_rules, text))
            
            if 'emotion' in rule_types:
                futures.append(executor.submit(self._apply_emotion_rules, text))
            
            if 'character' in rule_types:
                futures.append(executor.submit(self._apply_character_rules, text))
            
            # 应用自定义规则
            for rule_id, rule_func in self.custom_rules.items():
                futures.append(executor.submit(self._apply_custom_rule, text, rule_id, rule_func))
            
            # 收集结果
            for future in as_completed(futures, timeout=self.config.timeout_per_rule * len(futures)):
                try:
                    rule_matches = future.result()
                    matches.extend(rule_matches)
                except Exception as e:
                    logger.error(f"规则执行失败: {e}")
        
        # 后处理匹配结果
        processed_matches = self._post_process_matches(matches)
        
        # 更新统计信息
        processing_time = time.time() - start_time
        self._update_statistics(processed_matches, processing_time)
        
        return processed_matches
    
    def _apply_dialogue_rules(self, text: str) -> List[RuleMatch]:
        """应用对话规则"""
        matches = []
        start_time = time.time()
        
        try:
            dialogue_patterns = self.dialogue_rules.find_dialogue_patterns(text)
            
            for pattern_match in dialogue_patterns:
                rule = pattern_match['rule']
                
                match = RuleMatch(
                    rule_id=f"dialogue_{rule.pattern_type.value}",
                    rule_type="dialogue",
                    match_text=pattern_match.get('dialogue', ''),
                    start_pos=pattern_match['start'],
                    end_pos=pattern_match['end'],
                    confidence=pattern_match['confidence'],
                    metadata={
                        'speaker': pattern_match.get('speaker'),
                        'pattern_type': rule.pattern_type.value,
                        'rule_description': rule.description
                    },
                    processing_time=time.time() - start_time
                )
                
                matches.append(match)
                
        except Exception as e:
            logger.error(f"对话规则应用失败: {e}")
        
        return matches
    
    def _apply_emotion_rules(self, text: str) -> List[RuleMatch]:
        """应用情感规则"""
        matches = []
        start_time = time.time()
        
        try:
            emotion_scores = self.emotion_rules.analyze_emotion(text)
            
            for emotion_type, score in emotion_scores.items():
                if score >= self.config.min_confidence_threshold:
                    match = RuleMatch(
                        rule_id=f"emotion_{emotion_type}",
                        rule_type="emotion",
                        match_text=text,
                        start_pos=0,
                        end_pos=len(text),
                        confidence=score,
                        metadata={
                            'emotion_type': emotion_type,
                            'emotion_score': score
                        },
                        processing_time=time.time() - start_time
                    )
                    
                    matches.append(match)
                
        except Exception as e:
            logger.error(f"情感规则应用失败: {e}")
        
        return matches
    
    def _apply_character_rules(self, text: str) -> List[RuleMatch]:
        """应用角色规则"""
        matches = []
        start_time = time.time()
        
        try:
            # 查找文本中的角色
            character_names = self.character_rules.find_characters_in_text(text)
            
            for character_name in character_names:
                speaker = self.character_rules.analyze_character(text, character_name)
                
                match = RuleMatch(
                    rule_id=f"character_{character_name}",
                    rule_type="character",
                    match_text=character_name,
                    start_pos=text.find(character_name),
                    end_pos=text.find(character_name) + len(character_name),
                    confidence=speaker.confidence,
                    metadata={
                        'character_name': character_name,
                        'gender': speaker.gender.value if speaker.gender else None,
                        'age_group': speaker.age_group.value if speaker.age_group else None,
                        'voice_characteristic': speaker.voice_characteristic.value if speaker.voice_characteristic else None,
                        'personality': speaker.personality
                    },
                    processing_time=time.time() - start_time
                )
                
                matches.append(match)
                
        except Exception as e:
            logger.error(f"角色规则应用失败: {e}")
        
        return matches
    
    def _apply_custom_rule(self, text: str, rule_id: str, rule_func: Callable) -> List[RuleMatch]:
        """应用自定义规则"""
        matches = []
        start_time = time.time()
        
        try:
            custom_matches = rule_func(text)
            
            if isinstance(custom_matches, list):
                for custom_match in custom_matches:
                    if isinstance(custom_match, dict):
                        match = RuleMatch(
                            rule_id=rule_id,
                            rule_type="custom",
                            match_text=custom_match.get('text', ''),
                            start_pos=custom_match.get('start', 0),
                            end_pos=custom_match.get('end', 0),
                            confidence=custom_match.get('confidence', 0.5),
                            metadata=custom_match.get('metadata', {}),
                            processing_time=time.time() - start_time
                        )
                        matches.append(match)
                        
        except Exception as e:
            logger.error(f"自定义规则 {rule_id} 应用失败: {e}")
        
        return matches
    
    def _post_process_matches(self, matches: List[RuleMatch]) -> List[RuleMatch]:
        """后处理匹配结果"""
        if not matches:
            return []
        
        # 按置信度过滤
        filtered_matches = [
            match for match in matches 
            if match.confidence >= self.config.min_confidence_threshold
        ]
        
        # 按优先级排序
        if self.config.enable_rule_prioritization:
            filtered_matches.sort(key=lambda x: (x.start_pos, -x.confidence))
        
        # 限制匹配数量
        if len(filtered_matches) > self.config.max_matches_per_rule:
            filtered_matches = filtered_matches[:self.config.max_matches_per_rule]
        
        # 解决重叠匹配
        filtered_matches = self._resolve_overlaps(filtered_matches)
        
        return filtered_matches
    
    def _resolve_overlaps(self, matches: List[RuleMatch]) -> List[RuleMatch]:
        """解决重叠匹配"""
        if not matches:
            return []
        
        # 按开始位置排序
        sorted_matches = sorted(matches, key=lambda x: x.start_pos)
        
        resolved_matches = []
        last_end = -1
        
        for match in sorted_matches:
            if match.start_pos >= last_end:
                resolved_matches.append(match)
                last_end = match.end_pos
            elif match.confidence > resolved_matches[-1].confidence:
                # 替换置信度较低的匹配
                resolved_matches[-1] = match
                last_end = match.end_pos
        
        return resolved_matches
    
    def register_custom_rule(self, rule_id: str, rule_func: Callable[[str], List[Dict[str, Any]]]):
        """
        注册自定义规则
        
        Args:
            rule_id: 规则ID
            rule_func: 规则函数
        """
        self.custom_rules[rule_id] = rule_func
        logger.info(f"注册自定义规则: {rule_id}")
    
    def unregister_custom_rule(self, rule_id: str):
        """
        注销自定义规则
        
        Args:
            rule_id: 规则ID
        """
        if rule_id in self.custom_rules:
            del self.custom_rules[rule_id]
            logger.info(f"注销自定义规则: {rule_id}")
    
    def get_rule_statistics(self) -> Dict[str, Any]:
        """
        获取规则统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        stats = {
            'rule_engine': self.statistics.copy(),
            'dialogue_rules': self.dialogue_rules.get_rule_statistics(),
            'emotion_rules': self.emotion_rules.get_rule_statistics(),
            'character_rules': self.character_rules.get_rule_statistics(),
            'custom_rules_count': len(self.custom_rules),
            'performance_metrics': self.performance_metrics.copy()
        }
        
        return stats
    
    def _update_statistics(self, matches: List[RuleMatch], processing_time: float):
        """更新统计信息"""
        self.statistics['total_matches'] += len(matches)
        self.statistics['total_processing_time'] += processing_time
        
        # 更新规则使用计数
        for match in matches:
            rule_type = match.rule_type
            if rule_type not in self.statistics['rule_usage_count']:
                self.statistics['rule_usage_count'][rule_type] = 0
            self.statistics['rule_usage_count'][rule_type] += 1
            
            # 更新按类型统计
            if rule_type not in self.statistics['matches_by_type']:
                self.statistics['matches_by_type'][rule_type] = 0
            self.statistics['matches_by_type'][rule_type] += 1
        
        # 更新平均置信度
        if matches:
            avg_confidence = sum(match.confidence for match in matches) / len(matches)
            self.statistics['average_confidence'] = (
                self.statistics['average_confidence'] * 0.9 + avg_confidence * 0.1
            )
    
    def reload_rules(self):
        """重新加载规则"""
        logger.info("重新加载规则")
        
        # 重新初始化规则管理器
        self.dialogue_rules = DialogueRules()
        self.emotion_rules = EmotionRules()
        self.character_rules = CharacterRules()
        
        # 重置统计信息
        self.statistics = {
            'total_matches': 0,
            'total_processing_time': 0.0,
            'rule_usage_count': {},
            'average_confidence': 0.0,
            'matches_by_type': {}
        }
        
        logger.info("规则重新加载完成")
    
    def validate_rules(self) -> Dict[str, List[str]]:
        """
        验证规则
        
        Returns:
            Dict[str, List[str]]: 验证结果
        """
        validation_results = {
            'valid_rules': [],
            'invalid_rules': [],
            'warnings': []
        }
        
        # 验证对话规则
        try:
            self.dialogue_rules.get_rule_statistics()
            validation_results['valid_rules'].append('dialogue_rules')
        except Exception as e:
            validation_results['invalid_rules'].append(f'dialogue_rules: {e}')
        
        # 验证情感规则
        try:
            self.emotion_rules.get_rule_statistics()
            validation_results['valid_rules'].append('emotion_rules')
        except Exception as e:
            validation_results['invalid_rules'].append(f'emotion_rules: {e}')
        
        # 验证角色规则
        try:
            self.character_rules.get_rule_statistics()
            validation_results['valid_rules'].append('character_rules')
        except Exception as e:
            validation_results['invalid_rules'].append(f'character_rules: {e}')
        
        return validation_results
    
    def optimize_rules(self):
        """优化规则"""
        logger.info("开始优化规则")
        
        # 分析规则使用情况
        usage_stats = self.statistics.get('rule_usage_count', {})
        
        # 建议优化
        if usage_stats:
            logger.info(f"规则使用统计: {usage_stats}")
            
            # 找出使用频率低的规则
            low_usage_rules = [
                rule_type for rule_type, count in usage_stats.items()
                if count < self.statistics['total_matches'] * 0.1
            ]
            
            if low_usage_rules:
                logger.warning(f"低使用率规则: {low_usage_rules}")
                validation_results = self.validate_rules()
                validation_results['warnings'].extend([f"低使用率: {rule}" for rule in low_usage_rules])
        
        logger.info("规则优化完成")
    
    def export_rules(self, file_path: str):
        """
        导出规则到文件
        
        Args:
            file_path: 文件路径
        """
        import json
        
        export_data = {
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
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"规则已导出到: {file_path}")
    
    def import_rules(self, file_path: str):
        """
        从文件导入规则
        
        Args:
            file_path: 文件路径
        """
        import json
        
        with open(file_path, 'r', encoding='utf-8') as f:
            import_data = json.load(f)
        
        # 导入对话规则
        if 'dialogue_rules' in import_data:
            self.dialogue_rules.rules = []
            for rule_data in import_data['dialogue_rules']:
                rule = DialogueRule(
                    pattern=rule_data['pattern'],
                    pattern_type=DialoguePatternType(rule_data['pattern_type']),
                    priority=rule_data['priority'],
                    confidence=rule_data['confidence'],
                    description=rule_data['description']
                )
                self.dialogue_rules.add_rule(rule)
        
        # 导入情感规则
        if 'emotion_rules' in import_data:
            self.emotion_rules.rules = []
            for rule_data in import_data['emotion_rules']:
                rule = EmotionRule(
                    emotion_type=EmotionType(rule_data['emotion_type']),
                    keywords=set(rule_data['keywords']),
                    patterns=rule_data['patterns'],
                    weight=rule_data['weight'],
                    description=rule_data['description']
                )
                self.emotion_rules.add_emotion_rule(rule)
        
        # 导入角色规则
        if 'character_rules' in import_data:
            self.character_rules.rules = []
            for rule_data in import_data['character_rules']:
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
        
        logger.info(f"规则已从 {file_path} 导入")
    
    def __str__(self) -> str:
        """字符串表示"""
        return f"RuleEngine(rules={len(self.dialogue_rules.rules) + len(self.emotion_rules.rules) + len(self.character_rules.rules)}, custom={len(self.custom_rules)})"
    
    def __repr__(self) -> str:
        """对象表示"""
        return f"RuleEngine(dialogue_rules={len(self.dialogue_rules.rules)}, emotion_rules={len(self.emotion_rules.rules)}, character_rules={len(self.character_rules.rules)}, custom_rules={len(self.custom_rules)})"