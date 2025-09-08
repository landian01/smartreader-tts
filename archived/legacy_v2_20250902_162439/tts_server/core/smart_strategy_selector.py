# -*- coding: utf-8 -*-
"""
优化的智能策略选择器
基于多维度特征分析，更准确地选择规则分析 vs API LLM
"""

import re
from typing import List, Dict, Any, Optional
from enum import Enum
from tts_server.core.data_models import TextSegment, ContextInfo
from tts_server.core.analysis_strategies import AnalysisStrategy
from tts_server.logger_config import get_logger

logger = get_logger("tts_server.smart_strategy_selector")


class TextComplexity(Enum):
    """文本复杂度等级"""
    SIMPLE = "simple"       # 简单文本，规则足够
    MODERATE = "moderate"   # 中等复杂度，优先规则
    COMPLEX = "complex"     # 复杂文本，需要LLM
    VERY_COMPLEX = "very_complex"  # 极复杂，必须LLM


class SmartStrategySelector:
    """智能策略选择器"""
    
    def __init__(self, config: Dict[str, Any], known_speakers: set = None):
        self.config = config
        self.known_speakers = known_speakers or set()
        self.logger = get_logger("tts_server.smart_strategy_selector")
        
        # 可配置的阈值
        self.thresholds = {
            'short_text_length': config.get('short_text_threshold', 50),
            'medium_text_length': config.get('medium_text_threshold', 150),  
            'long_text_length': config.get('long_text_threshold', 300),
            'simple_dialogue_count': config.get('simple_dialogue_threshold', 2),
            'complex_dialogue_count': config.get('complex_dialogue_threshold', 4),
            'rule_confidence_threshold': config.get('rule_confidence_threshold', 0.7),
        }
        
        # 策略选择的历史统计
        self.strategy_stats = {
            'rule_success_rate': 0.85,  # 初始假设成功率
            'llm_success_rate': 0.95,
            'rule_speed_advantage': 10.0,  # 规则分析速度优势（倍数）
        }
    
    def select_strategy(self, segments: List[TextSegment], context: Optional[ContextInfo] = None) -> AnalysisStrategy:
        """智能选择分析策略"""
        
        # 1. 分析文本特征
        text_features = self._analyze_text_features(segments)
        
        # 2. 评估复杂度
        complexity = self._evaluate_complexity(text_features)
        
        # 3. 基于复杂度选择策略
        strategy = self._select_by_complexity(complexity, text_features)
        
        # 4. 应用上下文调整
        final_strategy = self._apply_context_adjustments(strategy, text_features, context)
        
        self.logger.info(f"🎯 智能策略选择: {complexity.value} → {final_strategy.value}")
        reasoning = self._explain_reasoning(complexity, text_features, final_strategy)
        self.logger.debug(f"决策依据: {reasoning}")
        
        return final_strategy
    
    def _analyze_text_features(self, segments: List[TextSegment]) -> Dict[str, Any]:
        """分析文本特征"""
        total_text = " ".join(segment.text for segment in segments)
        
        features = {
            # 基础特征
            'total_length': len(total_text),
            'segment_count': len(segments),
            'average_segment_length': len(total_text) / len(segments) if segments else 0,
            
            # 对话特征
            'dialogue_markers': self._count_dialogue_markers(total_text),
            'speaker_patterns': self._count_speaker_patterns(total_text),
            'known_speakers': self._find_known_speakers(total_text),
            
            # 语言复杂度特征
            'punctuation_complexity': self._analyze_punctuation(total_text),
            'sentence_structure_complexity': self._analyze_sentence_structure(total_text),
            'emotion_indicators': self._count_emotion_indicators(total_text),
            
            # 对话结构特征  
            'dialogue_density': self._calculate_dialogue_density(total_text),
            'speaker_changes': self._count_speaker_changes(total_text),
            'nested_dialogues': self._detect_nested_dialogues(total_text),
        }
        
        return features
    
    def _count_dialogue_markers(self, text: str) -> Dict[str, int]:
        """统计对话标识"""
        markers = {
            'basic': len(re.findall(r'[：:]', text)),
            'advanced': len(re.findall(r'(?:说道|问道|答道|叫道|喊道|回答道)', text)),
            'quotes': len(re.findall(r'["""]', text)),
            'emotional': len(re.findall(r'(?:激动地|愤怒地|高兴地|悲伤地|冷静地)(?:说|道)', text)),
        }
        markers['total'] = sum(markers.values())
        return markers
    
    def _count_speaker_patterns(self, text: str) -> Dict[str, int]:
        """统计说话人模式"""
        patterns = {
            'direct_naming': len(re.findall(r'[\u4e00-\u9fa5]{2,4}(?:说道|问道|答道)', text)),
            'pronoun_reference': len(re.findall(r'[他她它们](?:说道|问道|答道)', text)),
            'descriptive': len(re.findall(r'(?:男子|女子|老人|年轻人|孩子)(?:说道|问道)', text)),
        }
        patterns['total'] = sum(patterns.values())
        return patterns
    
    def _find_known_speakers(self, text: str) -> List[str]:
        """查找已知说话人"""
        found_speakers = []
        for speaker in self.known_speakers:
            if speaker in text:
                found_speakers.append(speaker)
        return found_speakers
    
    def _analyze_punctuation(self, text: str) -> float:
        """分析标点符号复杂度"""
        complex_punctuation = len(re.findall(r'[；;、，。！？…—–]', text))
        return complex_punctuation / len(text) if text else 0
    
    def _analyze_sentence_structure(self, text: str) -> Dict[str, Any]:
        """分析句子结构复杂度"""
        sentences = re.split(r'[。！？.!?]', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return {'complexity_score': 0, 'avg_length': 0, 'max_length': 0}
        
        lengths = [len(s) for s in sentences]
        
        return {
            'sentence_count': len(sentences),
            'avg_length': sum(lengths) / len(lengths),
            'max_length': max(lengths),
            'complexity_score': sum(lengths) / len(sentences) / 20,  # 归一化复杂度
        }
    
    def _count_emotion_indicators(self, text: str) -> int:
        """统计情感指示词"""
        emotion_patterns = [
            r'(?:高兴|开心|快乐|兴奋|激动)',
            r'(?:愤怒|生气|愤慨|暴怒)',
            r'(?:伤心|难过|悲伤|痛苦)',
            r'(?:惊讶|震惊|吃惊|惊呆)',
            r'(?:平静|冷静|淡定|从容)',
        ]
        
        count = 0
        for pattern in emotion_patterns:
            count += len(re.findall(pattern, text))
        return count
    
    def _calculate_dialogue_density(self, text: str) -> float:
        """计算对话密度"""
        if not text:
            return 0
        
        dialogue_chars = len(re.findall(r'["""][^"""]*["""]', text))
        return dialogue_chars / len(text)
    
    def _count_speaker_changes(self, text: str) -> int:
        """统计说话人变化次数"""
        # 简化实现：统计引号对数量作为说话人变化的近似
        quotes = re.findall(r'["""]', text)
        return len(quotes) // 2  # 每对引号代表一次对话
    
    def _detect_nested_dialogues(self, text: str) -> bool:
        """检测嵌套对话"""
        # 检查是否存在引号内的引号或复杂的对话结构
        nested_patterns = [
            r'"[^"]*"[^"]*"[^"]*"',  # 多层引号
            r'[说道]：[^，。]*，[^，。]*[说道]',  # 对话中的插话
        ]
        
        return any(re.search(pattern, text) for pattern in nested_patterns)
    
    def _evaluate_complexity(self, features: Dict[str, Any]) -> TextComplexity:
        """评估文本复杂度"""
        
        # 计算复杂度分数
        complexity_score = 0
        
        # 长度因子 (0-3分)
        if features['total_length'] > self.thresholds['long_text_length']:
            complexity_score += 3
        elif features['total_length'] > self.thresholds['medium_text_length']:
            complexity_score += 2
        elif features['total_length'] > self.thresholds['short_text_length']:
            complexity_score += 1
        
        # 对话复杂度 (0-4分)
        dialogue_total = features['dialogue_markers']['total']
        if dialogue_total >= self.thresholds['complex_dialogue_count']:
            complexity_score += 4
        elif dialogue_total >= self.thresholds['simple_dialogue_count']:
            complexity_score += 2
        elif dialogue_total > 0:
            complexity_score += 1
        
        # 说话人复杂度 (0-3分)
        if features['speaker_changes'] >= 4:
            complexity_score += 3
        elif features['speaker_changes'] >= 2:
            complexity_score += 2
        elif features['speaker_changes'] >= 1:
            complexity_score += 1
        
        # 语言结构复杂度 (0-2分)
        if features['sentence_structure_complexity']['complexity_score'] > 2:
            complexity_score += 2
        elif features['sentence_structure_complexity']['complexity_score'] > 1:
            complexity_score += 1
        
        # 嵌套对话 (+2分)
        if features['nested_dialogues']:
            complexity_score += 2
        
        # 已知说话人 (-2分，降低复杂度)
        if features['known_speakers']:
            complexity_score -= 2
        
        # 根据总分确定复杂度等级
        complexity_score = max(0, complexity_score)  # 确保非负
        
        if complexity_score <= 2:
            return TextComplexity.SIMPLE
        elif complexity_score <= 5:
            return TextComplexity.MODERATE
        elif complexity_score <= 8:
            return TextComplexity.COMPLEX
        else:
            return TextComplexity.VERY_COMPLEX
    
    def _select_by_complexity(self, complexity: TextComplexity, features: Dict[str, Any]) -> AnalysisStrategy:
        """根据复杂度选择策略"""
        
        # 如果有已知说话人，优先规则
        if features['known_speakers']:
            if complexity in [TextComplexity.SIMPLE, TextComplexity.MODERATE]:
                return AnalysisStrategy.RULE_ONLY
            else:
                return AnalysisStrategy.AUTO  # 复杂情况使用自动模式
        
        # 根据复杂度选择
        strategy_map = {
            TextComplexity.SIMPLE: AnalysisStrategy.RULE_ONLY,
            TextComplexity.MODERATE: AnalysisStrategy.RULE_ONLY,  
            TextComplexity.COMPLEX: AnalysisStrategy.AUTO,  # 复杂文本使用自动模式
            TextComplexity.VERY_COMPLEX: AnalysisStrategy.LLM_ONLY,
        }
        
        return strategy_map[complexity]
    
    def _apply_context_adjustments(self, strategy: AnalysisStrategy, features: Dict[str, Any], context: Optional[ContextInfo]) -> AnalysisStrategy:
        """应用上下文调整"""
        
        # 如果上下文表明最近的规则分析效果不好，倾向LLM
        if context and hasattr(context, 'recent_failures'):
            recent_failures = getattr(context, 'recent_failures', 0)
            if recent_failures >= 2 and strategy == AnalysisStrategy.RULE_ONLY:
                self.logger.warning(f"🔄 策略调整: 规则分析连续失败{recent_failures}次 → 切换到自动模式")
                return AnalysisStrategy.AUTO
        
        # 基于历史统计调整
        if (self.strategy_stats['rule_success_rate'] < 0.6 and 
            strategy == AnalysisStrategy.RULE_ONLY):
            self.logger.warning(f"🔄 策略调整: 规则分析成功率{self.strategy_stats['rule_success_rate']:.1%} → 切换到自动模式")
            return AnalysisStrategy.AUTO
        
        return strategy
    
    def update_strategy_stats(self, strategy: str, success: bool, response_time: float):
        """更新策略统计信息"""
        # 简化的统计更新逻辑
        if 'rule' in strategy.lower():
            if success:
                self.strategy_stats['rule_success_rate'] = min(0.98, self.strategy_stats['rule_success_rate'] + 0.01)
            else:
                self.strategy_stats['rule_success_rate'] = max(0.5, self.strategy_stats['rule_success_rate'] - 0.02)
        elif 'llm' in strategy.lower():
            if success:
                self.strategy_stats['llm_success_rate'] = min(0.99, self.strategy_stats['llm_success_rate'] + 0.005)
            else:
                self.strategy_stats['llm_success_rate'] = max(0.7, self.strategy_stats['llm_success_rate'] - 0.01)
    
    def get_strategy_recommendation(self, segments: List[TextSegment]) -> Dict[str, Any]:
        """获取策略推荐详情"""
        features = self._analyze_text_features(segments)
        complexity = self._evaluate_complexity(features)
        strategy = self._select_by_complexity(complexity, features)
        
        return {
            'recommended_strategy': strategy,
            'complexity_level': complexity,
            'text_features': features,
            'reasoning': self._explain_reasoning(complexity, features, strategy)
        }
    
    def _explain_reasoning(self, complexity: TextComplexity, features: Dict[str, Any], strategy: AnalysisStrategy) -> str:
        """解释选择原因"""
        reasons = []
        
        if features['known_speakers']:
            reasons.append(f"包含已知角色: {', '.join(features['known_speakers'])}")
        
        if features['total_length'] < self.thresholds['short_text_length']:
            reasons.append("文本较短，规则分析足够")
        elif features['total_length'] > self.thresholds['long_text_length']:
            reasons.append("文本较长，可能需要复杂分析")
        
        dialogue_count = features['dialogue_markers']['total']
        if dialogue_count == 0:
            reasons.append("无对话内容，使用规则分析")
        elif dialogue_count >= self.thresholds['complex_dialogue_count']:
            reasons.append(f"对话复杂度高({dialogue_count}个标识)")
        
        if features['nested_dialogues']:
            reasons.append("检测到嵌套对话结构")
        
        return "; ".join(reasons) if reasons else "基于默认规则选择"