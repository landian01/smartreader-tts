# -*- coding: utf-8 -*-
"""
Dialogue Recognition Rules
对话识别规则，用于识别文本中的对话片段和说话人
"""

import re
from typing import List, Dict, Tuple, Optional, Pattern
from dataclasses import dataclass
from enum import Enum


class DialoguePatternType(Enum):
    """对话模式类型"""
    PREFIX_COLON = "prefix_colon"  # 前置冒号模式：张三说："..."
    PREFIX_ACTION = "prefix_action"  # 前置动作模式：张三笑着说道："..."
    SUFFIX_ACTION = "suffix_action"  # 后置动作模式："..."张三说道
    MIDDLE_ACTION = "middle_action"  # 中间动作模式："..."张三说道，"..."
    QUOTE_ONLY = "quote_only"  # 纯引号模式："..."
    DASH_PREFIX = "dash_prefix"  # 破折号前缀模式：——张三："


@dataclass
class DialogueRule:
    """对话规则定义"""
    pattern: str
    pattern_type: DialoguePatternType
    priority: int  # 优先级，数字越小优先级越高
    confidence: float  # 置信度 0.0-1.0
    description: str  # 规则描述


class DialogueRules:
    """对话识别规则管理器"""
    
    def __init__(self):
        """初始化对话规则"""
        self.rules = self._create_default_rules()
        self.compiled_patterns: Dict[DialoguePatternType, Pattern] = {}
        self._compile_patterns()
        
        # 排除词列表 - 这些词不是说话人
        self.excluded_words = {
            '然后', '接着', '随后', '之后', '后来', '最后', '终于', '忽然', '突然',
            '但是', '然而', '不过', '可是', '而且', '并且', '或者', '还是',
            '声音', '话音', '语音', '音调', '语调', '口音', '嗓音', '语气',
            '这个', '那个', '这样', '那样', '什么', '怎么', '为什么', '哪里',
            '因为', '所以', '虽然', '但是', '如果', '要是', '除非', '直到',
            '一边', '一面', '一面', '一面', '一面', '一边', '一边',
        }
        
        # 说话人后缀词
        self.speaker_suffixes = {
            '博士', '教授', '医生', '律师', '工程师', '分析师', '总经理', '主任', 
            '经理', '先生', '女士', '同学', '老师', '学生', '同事', '朋友',
            '爸爸', '妈妈', '儿子', '女儿', '哥哥', '姐姐', '弟弟', '妹妹',
            '爷爷', '奶奶', '外公', '外婆', '叔叔', '阿姨', '舅舅', '舅妈'
        }
        
        # 对话动词
        self.dialogue_verbs = {
            '说道', '回答道', '问道', '答道', '叫道', '喊道', '笑道', '哭道',
            '怒道', '惊道', '叹道', '嘀咕道', '喃喃道', '低语道', '高声道',
            '接着说', '接着道', '继续说', '继续道', '思考着说', '兴奋地说',
            '愤怒的说', '平静的说', '冷静的说', '大声说', '小声说', '轻声说',
            '高声说', '说', '道', '问', '答', '叫', '喊', '笑', '哭', '叹', '怒', '惊'
        }
    
    def _create_default_rules(self) -> List[DialogueRule]:
        """创建默认的对话规则"""
        return [
            # 高精度规则 - 带动作词的说话人识别
            DialogueRule(
                pattern=r'([\u4e00-\u9fa5]{2,4})(?:博士|教授|医生|律师|工程师|分析师|总经理|主任|经理|先生|女士|同学|老师)?(?:说道|回答道|问道|答道|叫道|喊道|笑道|哭道|怒道|惊道|叹道|嘀咕道|喃喃道|低语道|高声道|接着说|接着道|继续说|继续道|思考着说|兴奋地说|愤怒的说|平静的说|冷静的说|大声说|小声说|轻声说|高声说|说|道|问|答|叫|喊|笑|哭|叹|怒|惊)[:：]',
                pattern_type=DialoguePatternType.PREFIX_ACTION,
                priority=1,
                confidence=0.95,
                description="高精度前置动作模式"
            ),
            
            # 简单冒号模式
            DialogueRule(
                pattern=r'([\u4e00-\u9fa5]{2,4})(?:博士|教授|医生|律师|工程师|分析师|总经理|主任|经理|先生|女士|同学|老师)?[:：]',
                pattern_type=DialoguePatternType.PREFIX_COLON,
                priority=2,
                confidence=0.85,
                description="简单前置冒号模式"
            ),
            
            # 后置说话人模式
            DialogueRule(
                pattern=r'"[^"]*"([\u4e00-\u9fa5]{2,4})(?:博士|教授|医生|律师|工程师|分析师|总经理|主任|经理|先生|女士|同学|老师)?(?:说道|回答道|问道|答道|叫道|喊道|笑道|哭道|怒道|惊道|叹道|嘀咕道|喃喃道|低语道|高声道|接着说|接着道|继续说|继续道|思考着说|兴奋地说|愤怒的说|平静的说|冷静的说|大声说|小声说|轻声说|高声说|说|道|问|答|叫|喊|笑|哭|叹|怒|惊)[。！？\.]',
                pattern_type=DialoguePatternType.SUFFIX_ACTION,
                priority=3,
                confidence=0.90,
                description="后置动作模式"
            ),
            
            # 中间说话人模式
            DialogueRule(
                pattern=r'"[^"]*"\s*([\u4e00-\u9fa5]{2,4})(?:博士|教授|医生|律师|工程师|分析师|总经理|主任|经理|先生|女士|同学|老师)?(?:说道|回答道|问道|答道|叫道|喊道|笑道|哭道|怒道|惊道|叹道|嘀咕道|喃喃道|低语道|高声道|接着说|接着道|继续说|继续道|思考着说|兴奋地说|愤怒的说|平静的说|冷静的说|大声说|小声说|轻声说|高声说|说|道|问|答|叫|喊|笑|哭|叹|怒|惊)\s*[，,]',
                pattern_type=DialoguePatternType.MIDDLE_ACTION,
                priority=4,
                confidence=0.88,
                description="中间动作模式"
            ),
            
            # 补充模式 - 短名称模式
            DialogueRule(
                pattern=r'([^：:，,。.！!？?\s]{1,10})[：:]',
                pattern_type=DialoguePatternType.PREFIX_COLON,
                priority=5,
                confidence=0.75,
                description="短名称前置冒号模式"
            ),
            
            # 对话动词模式
            DialogueRule(
                pattern=r'([^，,。.！!？?\s]{1,10})说道?[：:]?',
                pattern_type=DialoguePatternType.PREFIX_ACTION,
                priority=6,
                confidence=0.80,
                description="说道动词模式"
            ),
            
            # 问答模式
            DialogueRule(
                pattern=r'([^，,。.！!？?\s]{1,10})问道?[：:]?',
                pattern_type=DialoguePatternType.PREFIX_ACTION,
                priority=7,
                confidence=0.82,
                description="问答动词模式"
            ),
            
            # 感叹词模式
            DialogueRule(
                pattern=r'([^，,。.！!？?\s]{1,10})喊道?[：:]?',
                pattern_type=DialoguePatternType.PREFIX_ACTION,
                priority=8,
                confidence=0.80,
                description="感叹动词模式"
            ),
            
            # 破折号模式
            DialogueRule(
                pattern=r'—[—]*([^：:，,。.！!？?\s]{1,10})[：:]',
                pattern_type=DialoguePatternType.DASH_PREFIX,
                priority=9,
                confidence=0.85,
                description="破折号前缀模式"
            ),
            
            # 纯引号模式 - 需要上下文判断
            DialogueRule(
                pattern=r'"[^"]+"',
                pattern_type=DialoguePatternType.QUOTE_ONLY,
                priority=10,
                confidence=0.60,
                description="纯引号模式"
            )
        ]
    
    def _compile_patterns(self):
        """编译正则表达式模式"""
        for rule in self.rules:
            if rule.pattern_type not in self.compiled_patterns:
                try:
                    self.compiled_patterns[rule.pattern_type] = re.compile(rule.pattern)
                except re.error as e:
                    print(f"编译正则表达式失败: {rule.pattern}, 错误: {e}")
    
    def is_valid_speaker(self, speaker_name: str) -> bool:
        """
        判断是否为有效的说话人名称
        
        Args:
            speaker_name: 说话人名称
            
        Returns:
            bool: 是否有效
        """
        if not speaker_name or not speaker_name.strip():
            return False
        
        cleaned_name = speaker_name.strip()
        
        # 检查是否在排除词列表中
        if cleaned_name in self.excluded_words:
            return False
        
        # 检查是否包含标点符号
        if re.search(r'[，,。.！!？?；;：:""\'()\[\]{}]', cleaned_name):
            return False
        
        # 检查长度是否合理
        if len(cleaned_name) > 10 or len(cleaned_name) < 1:
            return False
        
        # 检查是否为纯中文（允许常见后缀）
        if not re.match(r'^[\u4e00-\u9fa5]+(?:博士|教授|医生|律师|工程师|分析师|总经理|主任|经理|先生|女士|同学|老师)?$', cleaned_name):
            return False
        
        return True
    
    def find_dialogue_patterns(self, text: str) -> List[Dict]:
        """
        在文本中查找对话模式
        
        Args:
            text: 输入文本
            
        Returns:
            List[Dict]: 匹配的对话模式列表
        """
        matches = []
        
        # 按优先级排序规则
        sorted_rules = sorted(self.rules, key=lambda x: x.priority)
        
        for rule in sorted_rules:
            if rule.pattern_type not in self.compiled_patterns:
                continue
            
            pattern = self.compiled_patterns[rule.pattern_type]
            for match in pattern.finditer(text):
                match_dict = {
                    'rule': rule,
                    'match': match,
                    'start': match.start(),
                    'end': match.end(),
                    'speaker': None,
                    'dialogue': None,
                    'confidence': rule.confidence
                }
                
                # 提取说话人和对话内容
                speaker, dialogue = self._extract_speaker_and_dialogue(match, rule.pattern_type, text)
                if speaker and self.is_valid_speaker(speaker):
                    match_dict['speaker'] = speaker
                    match_dict['dialogue'] = dialogue
                    matches.append(match_dict)
        
        return matches
    
    def _extract_speaker_and_dialogue(self, match: re.Match, pattern_type: DialoguePatternType, text: str) -> Tuple[Optional[str], Optional[str]]:
        """
        从匹配结果中提取说话人和对话内容
        
        Args:
            match: 正则匹配结果
            pattern_type: 模式类型
            text: 原始文本
            
        Returns:
            Tuple[Optional[str], Optional[str]]: 说话人和对话内容
        """
        try:
            if pattern_type == DialoguePatternType.PREFIX_ACTION:
                # 前置动作模式：张三说道："..."
                speaker = match.group(1)
                dialogue_start = match.end()
                dialogue_text = text[dialogue_start:].strip()
                
                # 提取引号内的内容
                quote_match = re.search(r'"([^"]*)"', dialogue_text)
                if quote_match:
                    return speaker, quote_match.group(1)
                
            elif pattern_type == DialoguePatternType.PREFIX_COLON:
                # 前置冒号模式：张三："..."
                speaker = match.group(1)
                dialogue_start = match.end()
                dialogue_text = text[dialogue_start:].strip()
                
                # 提取引号内的内容
                quote_match = re.search(r'"([^"]*)"', dialogue_text)
                if quote_match:
                    return speaker, quote_match.group(1)
                
                # 如果没有引号，取到下一个标点符号
                next_punct = re.search(r'[。！？.!?]', dialogue_text)
                if next_punct:
                    return speaker, dialogue_text[:next_punct.start()].strip()
                
            elif pattern_type == DialoguePatternType.SUFFIX_ACTION:
                # 后置动作模式："..."张三说道
                dialogue_match = re.search(r'"([^"]*)"', match.group(0))
                if dialogue_match:
                    dialogue = dialogue_match.group(1)
                    speaker = match.group(1)
                    return speaker, dialogue
                
            elif pattern_type == DialoguePatternType.MIDDLE_ACTION:
                # 中间动作模式："..."张三说道，"..."
                parts = match.group(0).split('"')
                if len(parts) >= 3:
                    dialogue = parts[1]  # 第一个引号对的内容
                    speaker = match.group(1)
                    return speaker, dialogue
                
            elif pattern_type == DialoguePatternType.DASH_PREFIX:
                # 破折号模式：——张三："..."
                speaker = match.group(1)
                dialogue_start = match.end()
                dialogue_text = text[dialogue_start:].strip()
                
                # 提取引号内的内容
                quote_match = re.search(r'"([^"]*)"', dialogue_text)
                if quote_match:
                    return speaker, quote_match.group(1)
                
            elif pattern_type == DialoguePatternType.QUOTE_ONLY:
                # 纯引号模式：需要上下文判断
                dialogue = match.group(0).strip('"')
                return None, dialogue
            
        except Exception as e:
            print(f"提取说话人和对话失败: {e}")
        
        return None, None
    
    def get_rules_by_type(self, pattern_type: DialoguePatternType) -> List[DialogueRule]:
        """
        根据类型获取规则
        
        Args:
            pattern_type: 模式类型
            
        Returns:
            List[DialogueRule]: 规则列表
        """
        return [rule for rule in self.rules if rule.pattern_type == pattern_type]
    
    def add_rule(self, rule: DialogueRule):
        """
        添加新规则
        
        Args:
            rule: 对话规则
        """
        self.rules.append(rule)
        # 重新编译模式
        self._compile_patterns()
    
    def remove_rule(self, pattern_type: DialoguePatternType, pattern: str):
        """
        移除规则
        
        Args:
            pattern_type: 模式类型
            pattern: 规则模式
        """
        self.rules = [rule for rule in self.rules if not (rule.pattern_type == pattern_type and rule.pattern == pattern)]
        # 重新编译模式
        self._compile_patterns()
    
    def get_rule_statistics(self) -> Dict:
        """
        获取规则统计信息
        
        Returns:
            Dict: 统计信息
        """
        stats = {
            'total_rules': len(self.rules),
            'rules_by_type': {},
            'excluded_words_count': len(self.excluded_words),
            'speaker_suffixes_count': len(self.speaker_suffixes),
            'dialogue_verbs_count': len(self.dialogue_verbs)
        }
        
        for rule in self.rules:
            pattern_type = rule.pattern_type.value
            if pattern_type not in stats['rules_by_type']:
                stats['rules_by_type'][pattern_type] = 0
            stats['rules_by_type'][pattern_type] += 1
        
        return stats