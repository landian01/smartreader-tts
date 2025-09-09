# -*- coding: utf-8 -*-
"""
Emotion Recognition Rules
情感识别规则，用于识别文本中的情感类型和强度
"""

import re
from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass
from enum import Enum

from ..models.text_segment import EmotionType


@dataclass
class EmotionRule:
    """情感规则定义"""
    emotion_type: EmotionType
    keywords: Set[str]
    patterns: List[str]
    weight: float  # 权重 0.0-1.0
    context_sensitive: bool = False  # 是否需要上下文判断
    description: str = ""


class EmotionRules:
    """情感识别规则管理器"""
    
    def __init__(self):
        """初始化情感规则"""
        self.rules = self._create_default_rules()
        self.compiled_patterns: Dict[EmotionType, List[re.Pattern]] = {}
        self._compile_patterns()
        
        # 情感强度修饰词
        self.intensity_modifiers = {
            '非常': 1.5,
            '特别': 1.4,
            '极其': 1.6,
            '十分': 1.3,
            '相当': 1.2,
            '很': 1.2,
            '挺': 1.1,
            '有点': 0.7,
            '稍微': 0.6,
            '略微': 0.5,
            '比较': 0.8,
            '还算': 0.7,
            '不算': 0.4,
            '不太': 0.3,
            '不': 0.2,
        }
        
        # 情感转折词
        self.emotion_turning_words = {
            '但是', '然而', '不过', '可是', '只是', '但是', '但', '却',
            '反而', '偏偏', '反倒', '实际上', '事实上', '其实', '本来'
        }
    
    def _create_default_rules(self) -> List[EmotionRule]:
        """创建默认的情感规则"""
        return [
            # 高兴情感
            EmotionRule(
                emotion_type=EmotionType.HAPPY,
                keywords={
                    '高兴', '开心', '快乐', '兴奋', '愉快', '欢喜', '喜悦', '愉悦',
                    '满足', '幸福', '甜美', '舒畅', '欢快', '欢乐', '雀跃', '兴高采烈',
                    '笑', '笑哈哈', '笑眯眯', '笑嘻嘻', '眉开眼笑', '喜笑颜开', '捧腹大笑',
                    '哈哈', '嘻嘻', '呵呵', '哈哈哈', '太好了', '太棒了', '太好了', '太棒了',
                    '完美', '棒极了', '好极了', '不错', '很好', '非常好', '相当不错'
                },
                patterns=[
                    r'太[好棒厉害牛][了啊呀]?',
                    r'真[好棒厉害牛][啊呀]?',
                    r'[开高兴][心快][啊呀]?',
                    r'笑[哈哈嘻嘻嘻呵]',
                    r'喜[笑悦欢]',
                    r'满[足意]',
                    r'幸[福运]',
                    r'兴[奋高采烈]',
                    r'欢[喜快乐]',
                    r'棒极[了啊]'
                ],
                weight=1.0,
                description="高兴情感规则"
            ),
            
            # 悲伤情感
            EmotionRule(
                emotion_type=EmotionType.SAD,
                keywords={
                    '悲伤', '伤心', '难过', '痛苦', '沮丧', '失望', '绝望', '哀伤',
                    '忧愁', '忧虑', '担忧', '苦恼', '悲伤', '伤感', '悲伤', '心痛',
                    '哭', '哭泣', '泪', '眼泪', '落泪', '流泪', '哽咽', '抽泣',
                    '唉', '唉声叹气', '叹气', '沮丧', '消沉', '失落', '无助', '孤独'
                },
                patterns=[
                    r'太[难惨伤][心惨痛][了啊呀]?',
                    r'真[难惨伤][心惨痛][啊呀]?',
                    r'[伤悲难][心惨痛][啊呀]?',
                    r'哭[泣泣]',
                    r'眼[泪泪]',
                    r'唉[声叹气]?',
                    r'悲[伤哀]',
                    r'失[望落]',
                    r'痛[苦楚]',
                    r'沮[丧丧]'
                ],
                weight=1.0,
                description="悲伤情感规则"
            ),
            
            # 愤怒情感
            EmotionRule(
                emotion_type=EmotionType.ANGRY,
                keywords={
                    '愤怒', '生气', '恼火', '愤慨', '愤恨', '恼怒', '暴怒', '震怒',
                    '发火', '发怒', '发脾气', '怒火', '怒气', '怒不可遏', '怒发冲冠',
                    '恨', '憎恨', '厌恶', '讨厌', '烦躁', '烦躁不安', '心烦意乱',
                    '气', '气死', '气炸', '气疯了', '气坏了', '气愤', '气急败坏'
                },
                patterns=[
                    r'太[气烦][死啊呀]?',
                    r'真[气烦][死啊呀]?',
                    r'[气恼愤][怒火][啊呀]?',
                    r'发[脾气火怒]',
                    r'怒[火气不可遏发冲冠]',
                    r'憎[恨恶]',
                    r'厌[恶烦]',
                    r'烦[躁躁]',
                    r'气[死炸疯坏了]'
                ],
                weight=1.0,
                description="愤怒情感规则"
            ),
            
            # 兴奋情感
            EmotionRule(
                emotion_type=EmotionType.EXCITED,
                keywords={
                    '兴奋', '激动', '振奋', '热情', '热切', '迫切', '渴望', '期盼',
                    '紧张', '焦急', '焦虑', '不安', '坐立不安', '心跳加速', '血脉偾张',
                    '热血沸腾', '摩拳擦掌', '跃跃欲试', '迫不及待', '急不可耐',
                    '太棒了', '太好了', '太厉害了', '太牛了', '太强了'
                },
                patterns=[
                    r'太[激动兴奋][啊呀]?',
                    r'真[激动兴奋][啊呀]?',
                    r'[兴激][奋动][啊呀]?',
                    r'热[血情沸切腾]',
                    r'迫[不及待及]',
                    r'急[不可耐]',
                    r'跃[跃欲试]',
                    r'摩[拳擦掌]',
                    r'坐[立不安]',
                    r'心[跳加速]'
                ],
                weight=1.0,
                description="兴奋情感规则"
            ),
            
            # 平静情感
            EmotionRule(
                emotion_type=EmotionType.CALM,
                keywords={
                    '平静', '冷静', '镇定', '沉着', '安定', '安宁', '安静', '宁静',
                    '祥和', '平和', '温和', '温柔', '和缓', '舒缓', '放松', '轻松',
                    '淡定', '从容', '坦然', '泰然', '安然', '坦然自若', '泰然自若',
                    '心平气和', '平心静气', '从容不迫', '镇定自若'
                },
                patterns=[
                    r'心[平气和]',
                    r'平[心静气]',
                    r'从[容不迫]',
                    r'镇[定自若]',
                    r'泰[然自若]',
                    r'坦[然自若]',
                    r'安[然宁详和静]',
                    r'平[静静和]',
                    r'冷[静定]',
                    r'温[和柔]'
                ],
                weight=1.0,
                description="平静情感规则"
            ),
            
            # 惊讶情感
            EmotionRule(
                emotion_type=EmotionType.SURPRISED,
                keywords={
                    '惊讶', '吃惊', '惊奇', '震惊', '诧异', '意外', '吃惊', '惊奇',
                    '吓', '吓一跳', '惊吓', '震惊', '目瞪口呆', '呆若木鸡', '瞠目结舌',
                    '难以置信', '不敢相信', '出乎意料', '意外', '突然', '忽然',
                    '天哪', '天啊', '我的天', '不会吧', '真的吗', '怎么可能'
                },
                patterns=[
                    r'太[惊讶意外][了啊呀]?',
                    r'真[惊讶意外][了啊呀]?',
                    r'[惊吓诧][讶异奇呆][啊呀]?',
                    r'目[瞪口呆]',
                    r'呆[若木鸡]',
                    r'瞠[目结舌]',
                    r'难[以置信]',
                    r'不[敢相信]',
                    r'出[乎意料]',
                    r'天[哪啊]'
                ],
                weight=1.0,
                description="惊讶情感规则"
            ),
            
            # 恐惧情感
            EmotionRule(
                emotion_type=EmotionType.FEARFUL,
                keywords={
                    '恐惧', '害怕', '恐惧', '惊恐', '恐慌', '畏惧', '胆怯', '胆小',
                    '担心', '忧虑', '担忧', '不安', '焦虑', '紧张', '心慌', '心悸',
                    '颤抖', '发抖', '哆嗦', '战栗', '毛骨悚然', '不寒而栗', '胆战心惊',
                    '提心吊胆', '心惊胆战', '惊慌失措', '手足无措'
                },
                patterns=[
                    r'太[害怕恐惧][了啊呀]?',
                    r'真[害怕恐惧][了啊呀]?',
                    r'[害恐][怕惧惊慌][啊呀]?',
                    r'胆[怯小战心惊]',
                    r'心[慌悸惊胆战]',
                    r'提[心吊胆]',
                    r'手[足无措]',
                    r'毛[骨悚然]',
                    r'不[寒而栗]',
                    r'战[栗栗]'
                ],
                weight=1.0,
                description="恐惧情感规则"
            )
        ]
    
    def _compile_patterns(self):
        """编译正则表达式模式"""
        for rule in self.rules:
            if rule.emotion_type not in self.compiled_patterns:
                self.compiled_patterns[rule.emotion_type] = []
            
            for pattern in rule.patterns:
                try:
                    compiled_pattern = re.compile(pattern)
                    self.compiled_patterns[rule.emotion_type].append(compiled_pattern)
                except re.error as e:
                    print(f"编译正则表达式失败: {pattern}, 错误: {e}")
    
    def analyze_emotion(self, text: str) -> Dict[str, float]:
        """
        分析文本的情感
        
        Args:
            text: 输入文本
            
        Returns:
            Dict[str, float]: 情感类型到得分的映射
        """
        emotion_scores = {emotion_type.value: 0.0 for emotion_type in EmotionType}
        
        # 分析关键词
        for rule in self.rules:
            score = self._calculate_keyword_score(text, rule)
            emotion_scores[rule.emotion_type.value] += score
        
        # 分析模式匹配
        for rule in self.rules:
            score = self._calculate_pattern_score(text, rule)
            emotion_scores[rule.emotion_type.value] += score
        
        # 应用情感转折词
        emotion_scores = self._apply_turning_words(text, emotion_scores)
        
        # 归一化得分
        max_score = max(emotion_scores.values()) if emotion_scores.values() else 0
        if max_score > 0:
            for emotion_type in emotion_scores:
                emotion_scores[emotion_type] /= max_score
        
        return emotion_scores
    
    def _calculate_keyword_score(self, text: str, rule: EmotionRule) -> float:
        """
        计算关键词得分
        
        Args:
            text: 输入文本
            rule: 情感规则
            
        Returns:
            float: 得分
        """
        score = 0.0
        text_lower = text.lower()
        
        for keyword in rule.keywords:
            if keyword in text_lower:
                # 检查强度修饰词
                intensity = self._check_intensity_modifier(text, keyword)
                score += rule.weight * intensity
        
        return score
    
    def _calculate_pattern_score(self, text: str, rule: EmotionRule) -> float:
        """
        计算模式匹配得分
        
        Args:
            text: 输入文本
            rule: 情感规则
            
        Returns:
            float: 得分
        """
        score = 0.0
        
        if rule.emotion_type not in self.compiled_patterns:
            return score
        
        for pattern in self.compiled_patterns[rule.emotion_type]:
            matches = pattern.findall(text)
            for match in matches:
                # 检查强度修饰词
                intensity = self._check_intensity_modifier(text, match)
                score += rule.weight * intensity
        
        return score
    
    def _check_intensity_modifier(self, text: str, keyword: str) -> float:
        """
        检查强度修饰词
        
        Args:
            text: 输入文本
            keyword: 关键词
            
        Returns:
            float: 强度倍数
        """
        # 查找关键词在文本中的位置
        keyword_pos = text.find(keyword)
        if keyword_pos == -1:
            return 1.0
        
        # 检查前面的修饰词
        preceding_text = text[:keyword_pos]
        for modifier, intensity in self.intensity_modifiers.items():
            if modifier in preceding_text:
                return intensity
        
        return 1.0
    
    def _apply_turning_words(self, text: str, emotion_scores: Dict[str, float]) -> Dict[str, float]:
        """
        应用情感转折词
        
        Args:
            text: 输入文本
            emotion_scores: 情感得分
            
        Returns:
            Dict[str, float]: 调整后的情感得分
        """
        for turning_word in self.emotion_turning_words:
            if turning_word in text:
                # 简单的处理：降低所有情感得分
                for emotion_type in emotion_scores:
                    emotion_scores[emotion_type] *= 0.5
        
        return emotion_scores
    
    def get_dominant_emotion(self, text: str) -> Tuple[EmotionType, float]:
        """
        获取主导情感
        
        Args:
            text: 输入文本
            
        Returns:
            Tuple[EmotionType, float]: 主导情感类型和置信度
        """
        emotion_scores = self.analyze_emotion(text)
        
        # 找到最高分
        max_score = 0.0
        dominant_emotion = EmotionType.NEUTRAL
        
        for emotion_type, score in emotion_scores.items():
            if score > max_score:
                max_score = score
                dominant_emotion = EmotionType(emotion_type)
        
        # 如果最高分太低，返回中性情感
        if max_score < 0.3:
            return EmotionType.NEUTRAL, 1.0 - max_score
        
        return dominant_emotion, max_score
    
    def get_emotion_intensity(self, text: str, emotion_type: EmotionType) -> float:
        """
        获取特定情感的强度
        
        Args:
            text: 输入文本
            emotion_type: 情感类型
            
        Returns:
            float: 情感强度 0.0-1.0
        """
        emotion_scores = self.analyze_emotion(text)
        return emotion_scores.get(emotion_type.value, 0.0)
    
    def add_emotion_rule(self, rule: EmotionRule):
        """
        添加情感规则
        
        Args:
            rule: 情感规则
        """
        self.rules.append(rule)
        self._compile_patterns()
    
    def remove_emotion_rule(self, emotion_type: EmotionType, description: str):
        """
        移除情感规则
        
        Args:
            emotion_type: 情感类型
            description: 规则描述
        """
        self.rules = [rule for rule in self.rules if not (rule.emotion_type == emotion_type and rule.description == description)]
        self._compile_patterns()
    
    def get_rule_statistics(self) -> Dict:
        """
        获取规则统计信息
        
        Returns:
            Dict: 统计信息
        """
        stats = {
            'total_rules': len(self.rules),
            'rules_by_emotion': {},
            'total_keywords': 0,
            'total_patterns': 0,
            'intensity_modifiers_count': len(self.intensity_modifiers),
            'turning_words_count': len(self.emotion_turning_words)
        }
        
        for rule in self.rules:
            emotion_type = rule.emotion_type.value
            if emotion_type not in stats['rules_by_emotion']:
                stats['rules_by_emotion'][emotion_type] = 0
            stats['rules_by_emotion'][emotion_type] += 1
            stats['total_keywords'] += len(rule.keywords)
            stats['total_patterns'] += len(rule.patterns)
        
        return stats