# -*- coding: utf-8 -*-
"""
Character Recognition Rules
角色识别规则，用于识别文本中的角色信息和特征
"""

import re
from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass
from enum import Enum

from ..models.speaker import Speaker, GenderType, AgeGroup, VoiceCharacteristicType


@dataclass
class CharacterRule:
    """角色规则定义"""
    rule_type: str  # 规则类型
    pattern: str
    gender: Optional[GenderType] = None
    age_group: Optional[AgeGroup] = None
    voice_characteristic: Optional[VoiceCharacteristicType] = None
    personality_traits: Optional[List[str]] = None
    confidence: float = 0.8  # 置信度
    description: str = ""


class CharacterRules:
    """角色识别规则管理器"""
    
    def __init__(self):
        """初始化角色规则"""
        self.rules = self._create_default_rules()
        self.compiled_patterns: List[re.Pattern] = []
        self._compile_patterns()
        
        # 常见角色特征词
        self.gender_keywords = {
            GenderType.MALE: {
                '他', '男孩', '男人', '男生', '先生', '爸爸', '儿子', '哥哥', '弟弟',
                '爷爷', '爷爷', '叔叔', '舅舅', '伯父', '叔叔', '男子', '男士'
            },
            GenderType.FEMALE: {
                '她', '女孩', '女人', '女生', '女士', '妈妈', '女儿', '姐姐', '妹妹',
                '奶奶', '外婆', '阿姨', '舅妈', '伯母', '姑姑', '女子', '女士'
            }
        }
        
        self.age_keywords = {
            AgeGroup.CHILD: {'小孩', '孩子', '儿童', '小朋友', '小宝宝', '幼儿', '少年'},
            AgeGroup.TEENAGER: {'少年', '青少年', '青春期', '中学生', '高中生'},
            AgeGroup.YOUNG_ADULT: {'青年', '年轻人', '小伙子', '姑娘', '大学生'},
            AgeGroup.MIDDLE_AGED: {'中年', '中年人', '壮年', '成年人', '大人'},
            AgeGroup.ELDERLY: {'老人', '老年', '老年人', '长者', '老爷爷', '老奶奶'}
        }
        
        self.voice_characteristic_keywords = {
            VoiceCharacteristicType.GENTLE: {'温柔', '温和', '柔和', '轻柔', '细腻', '文静'},
            VoiceCharacteristicType.LIVELY: {'活泼', '开朗', '热情', '活泼', '阳光', '欢快'},
            VoiceCharacteristicType.STEADY: {'沉稳', '稳重', '稳定', '成熟', '可靠', '坚定'},
            VoiceCharacteristicType.CLEAR: {'清脆', '清晰', '清亮', '响亮', '洪亮', '清越'},
            VoiceCharacteristicType.DEEP: {'低沉', '深沉', '浑厚', '低音', '沙哑', '磁性'},
            VoiceCharacteristicType.SWEET: {'甜美', '甜蜜', '甜润', '娇嫩', '可爱', '动听'},
            VoiceCharacteristicType.STRONG: {'强势', '强烈', '有力', '刚强', '坚定', '强硬'},
            VoiceCharacteristicType.MATURE: {'成熟', '老练', '稳重', '深沉', '睿智', '沧桑'},
            VoiceCharacteristicType.YOUNG: {'年轻', '青涩', '稚嫩', '清脆', '活泼', '朝气'}
        }
        
        self.personality_keywords = {
            '勇敢': {'勇敢', '英勇', '无畏', '胆大', '勇气', '英雄', '豪迈'},
            '聪明': {'聪明', '智慧', '机智', '聪慧', '睿智', '才智', '灵敏'},
            '善良': {'善良', '仁慈', '温和', '友善', '和善', '慈悲', '仁爱'},
            '幽默': {'幽默', '风趣', '诙谐', '滑稽', '搞笑', '有趣', '风趣'},
            '严肃': {'严肃', '庄重', '正经', '认真', '严谨', '刻板', '古板'},
            '活泼': {'活泼', '开朗', '外向', '热情', '活泼', '好动', '欢快'},
            '内向': {'内向', '害羞', '腼腆', '拘谨', '文静', '安静', '沉默'},
            '坚强': {'坚强', '坚毅', '坚韧', '顽强', '不屈', '坚定', '刚强'},
            '温柔': {'温柔', '温顺', '柔和', '温暖', '体贴', '关心', '细心'},
            '傲慢': {'傲慢', '自负', '自大', '高傲', '骄傲', '狂妄', '自满'}
        }
    
    def _create_default_rules(self) -> List[CharacterRule]:
        """创建默认的角色规则"""
        return [
            # 性别识别规则
            CharacterRule(
                rule_type="gender",
                pattern=r'(他|男孩|男人|男生|先生|爸爸|儿子|哥哥|弟弟|爷爷|叔叔|舅舅|伯父|男子|男士)',
                gender=GenderType.MALE,
                confidence=0.9,
                description="男性识别规则"
            ),
            
            CharacterRule(
                rule_type="gender",
                pattern=r'(她|女孩|女人|女生|女士|妈妈|女儿|姐姐|妹妹|奶奶|阿姨|舅妈|伯母|姑姑|女子|女士)',
                gender=GenderType.FEMALE,
                confidence=0.9,
                description="女性识别规则"
            ),
            
            # 年龄段识别规则
            CharacterRule(
                rule_type="age_group",
                pattern=r'(小孩|孩子|儿童|小朋友|小宝宝|幼儿|少年)',
                age_group=AgeGroup.CHILD,
                confidence=0.8,
                description="儿童识别规则"
            ),
            
            CharacterRule(
                rule_type="age_group",
                pattern=r'(少年|青少年|青春期|中学生|高中生)',
                age_group=AgeGroup.TEENAGER,
                confidence=0.8,
                description="青少年识别规则"
            ),
            
            CharacterRule(
                rule_type="age_group",
                pattern=r'(青年|年轻人|小伙子|姑娘|大学生)',
                age_group=AgeGroup.YOUNG_ADULT,
                confidence=0.8,
                description="青年识别规则"
            ),
            
            CharacterRule(
                rule_type="age_group",
                pattern=r'(中年|中年人|壮年|成年人|大人)',
                age_group=AgeGroup.MIDDLE_AGED,
                confidence=0.8,
                description="中年识别规则"
            ),
            
            CharacterRule(
                rule_type="age_group",
                pattern=r'(老人|老年|老年人|长者|老爷爷|老奶奶)',
                age_group=AgeGroup.ELDERLY,
                confidence=0.8,
                description="老年识别规则"
            ),
            
            # 音色特征识别规则
            CharacterRule(
                rule_type="voice_characteristic",
                pattern=r'(温柔|温和|柔和|轻柔|细腻|文静)',
                voice_characteristic=VoiceCharacteristicType.GENTLE,
                confidence=0.7,
                description="温柔音色识别规则"
            ),
            
            CharacterRule(
                rule_type="voice_characteristic",
                pattern=r'(活泼|开朗|热情|活泼|阳光|欢快)',
                voice_characteristic=VoiceCharacteristicType.LIVELY,
                confidence=0.7,
                description="活泼音色识别规则"
            ),
            
            CharacterRule(
                rule_type="voice_characteristic",
                pattern=r'(沉稳|稳重|稳定|成熟|可靠|坚定)',
                voice_characteristic=VoiceCharacteristicType.STEADY,
                confidence=0.7,
                description="沉稳音色识别规则"
            ),
            
            CharacterRule(
                rule_type="voice_characteristic",
                pattern=r'(清脆|清晰|清亮|响亮|洪亮|清越)',
                voice_characteristic=VoiceCharacteristicType.CLEAR,
                confidence=0.7,
                description="清脆音色识别规则"
            ),
            
            CharacterRule(
                rule_type="voice_characteristic",
                pattern=r'(低沉|深沉|浑厚|低音|沙哑|磁性)',
                voice_characteristic=VoiceCharacteristicType.DEEP,
                confidence=0.7,
                description="低沉音色识别规则"
            ),
            
            # 性格特征识别规则
            CharacterRule(
                rule_type="personality",
                pattern=r'(勇敢|英勇|无畏|胆大|勇气|英雄|豪迈)',
                personality_traits=['勇敢'],
                confidence=0.6,
                description="勇敢性格识别规则"
            ),
            
            CharacterRule(
                rule_type="personality",
                pattern=r'(聪明|智慧|机智|聪慧|睿智|才智|灵敏)',
                personality_traits=['聪明'],
                confidence=0.6,
                description="聪明性格识别规则"
            ),
            
            CharacterRule(
                rule_type="personality",
                pattern=r'(善良|仁慈|温和|友善|和善|慈悲|仁爱)',
                personality_traits=['善良'],
                confidence=0.6,
                description="善良性格识别规则"
            ),
            
            CharacterRule(
                rule_type="personality",
                pattern=r'(幽默|风趣|诙谐|滑稽|搞笑|有趣|风趣)',
                personality_traits=['幽默'],
                confidence=0.6,
                description="幽默性格识别规则"
            ),
            
            CharacterRule(
                rule_type="personality",
                pattern=r'(严肃|庄重|正经|认真|严谨|刻板|古板)',
                personality_traits=['严肃'],
                confidence=0.6,
                description="严肃性格识别规则"
            ),
            
            CharacterRule(
                rule_type="personality",
                pattern=r'(活泼|开朗|外向|热情|活泼|好动|欢快)',
                personality_traits=['活泼'],
                confidence=0.6,
                description="活泼性格识别规则"
            ),
            
            # 综合角色识别规则
            CharacterRule(
                rule_type="character_profile",
                pattern=r'([\u4e00-\u9fa5]{2,4})是一位(年轻的|成熟的|年老的)(男性|女性)',
                confidence=0.8,
                description="综合角色描述规则"
            ),
            
            CharacterRule(
                rule_type="character_profile",
                pattern=r'([\u4e00-\u9fa5]{2,4})看起来(温柔|活泼|沉稳|严肃|幽默)',
                confidence=0.7,
                description="角色外表描述规则"
            ),
            
            CharacterRule(
                rule_type="character_profile",
                pattern=r'([\u4e00-\u9fa5]{2,4})性格(开朗|内向|外向|活泼|文静)',
                confidence=0.8,
                description="角色性格描述规则"
            )
        ]
    
    def _compile_patterns(self):
        """编译正则表达式模式"""
        self.compiled_patterns = []
        for rule in self.rules:
            try:
                compiled_pattern = re.compile(rule.pattern)
                self.compiled_patterns.append(compiled_pattern)
            except re.error as e:
                print(f"编译正则表达式失败: {rule.pattern}, 错误: {e}")
    
    def analyze_character(self, text: str, character_name: str) -> Speaker:
        """
        分析角色特征
        
        Args:
            text: 输入文本
            character_name: 角色名称
            
        Returns:
            Speaker: 角色信息
        """
        speaker = Speaker(name=character_name)
        
        # 分析性别
        gender, gender_confidence = self._analyze_gender(text)
        if gender and gender_confidence > 0.5:
            speaker.gender = gender
            speaker.confidence = gender_confidence
        
        # 分析年龄段
        age_group, age_confidence = self._analyze_age_group(text)
        if age_group and age_confidence > 0.5:
            speaker.age_group = age_group
            speaker.confidence = max(speaker.confidence, age_confidence)
        
        # 分析音色特征
        voice_characteristic, voice_confidence = self._analyze_voice_characteristic(text)
        if voice_characteristic and voice_confidence > 0.5:
            speaker.voice_characteristic = voice_characteristic
            speaker.confidence = max(speaker.confidence, voice_confidence)
        
        # 分析性格特征
        personality_traits = self._analyze_personality(text)
        if personality_traits:
            speaker.personality = personality_traits
        
        return speaker
    
    def _analyze_gender(self, text: str) -> Tuple[Optional[GenderType], float]:
        """
        分析性别
        
        Args:
            text: 输入文本
            
        Returns:
            Tuple[Optional[GenderType], float]: 性别和置信度
        """
        gender_scores = {GenderType.MALE: 0.0, GenderType.FEMALE: 0.0}
        
        for gender, keywords in self.gender_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    gender_scores[gender] += 1.0
        
        # 使用规则匹配
        for rule in self.rules:
            if rule.rule_type == "gender" and rule.gender:
                matches = re.findall(rule.pattern, text)
                if matches:
                    gender_scores[rule.gender] += len(matches) * rule.confidence
        
        # 找到最高分
        max_score = max(gender_scores.values())
        if max_score > 0:
            dominant_gender = max(gender_scores, key=gender_scores.get)
            return dominant_gender, min(max_score / 3.0, 1.0)  # 归一化
        
        return None, 0.0
    
    def _analyze_age_group(self, text: str) -> Tuple[Optional[AgeGroup], float]:
        """
        分析年龄段
        
        Args:
            text: 输入文本
            
        Returns:
            Tuple[Optional[AgeGroup], float]: 年龄段和置信度
        """
        age_scores = {age_group: 0.0 for age_group in AgeGroup}
        
        for age_group, keywords in self.age_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    age_scores[age_group] += 1.0
        
        # 使用规则匹配
        for rule in self.rules:
            if rule.rule_type == "age_group" and rule.age_group:
                matches = re.findall(rule.pattern, text)
                if matches:
                    age_scores[rule.age_group] += len(matches) * rule.confidence
        
        # 找到最高分
        max_score = max(age_scores.values())
        if max_score > 0:
            dominant_age = max(age_scores, key=age_scores.get)
            return dominant_age, min(max_score / 2.0, 1.0)  # 归一化
        
        return None, 0.0
    
    def _analyze_voice_characteristic(self, text: str) -> Tuple[Optional[VoiceCharacteristicType], float]:
        """
        分析音色特征
        
        Args:
            text: 输入文本
            
        Returns:
            Tuple[Optional[VoiceCharacteristicType], float]: 音色特征和置信度
        """
        voice_scores = {voice_type: 0.0 for voice_type in VoiceCharacteristicType}
        
        for voice_type, keywords in self.voice_characteristic_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    voice_scores[voice_type] += 1.0
        
        # 使用规则匹配
        for rule in self.rules:
            if rule.rule_type == "voice_characteristic" and rule.voice_characteristic:
                matches = re.findall(rule.pattern, text)
                if matches:
                    voice_scores[rule.voice_characteristic] += len(matches) * rule.confidence
        
        # 找到最高分
        max_score = max(voice_scores.values())
        if max_score > 0:
            dominant_voice = max(voice_scores, key=voice_scores.get)
            return dominant_voice, min(max_score / 2.0, 1.0)  # 归一化
        
        return None, 0.0
    
    def _analyze_personality(self, text: str) -> Optional[List[str]]:
        """
        分析性格特征
        
        Args:
            text: 输入文本
            
        Returns:
            Optional[List[str]]: 性格特征列表
        """
        personality_scores = {}
        
        for trait, keywords in self.personality_keywords.items():
            score = 0.0
            for keyword in keywords:
                if keyword in text:
                    score += 1.0
            if score > 0:
                personality_scores[trait] = score
        
        # 使用规则匹配
        for rule in self.rules:
            if rule.rule_type == "personality" and rule.personality_traits:
                matches = re.findall(rule.pattern, text)
                if matches:
                    for trait in rule.personality_traits:
                        if trait not in personality_scores:
                            personality_scores[trait] = 0.0
                        personality_scores[trait] += len(matches) * rule.confidence
        
        # 过滤低分特征
        filtered_traits = [trait for trait, score in personality_scores.items() if score > 1.0]
        
        return filtered_traits if filtered_traits else None
    
    def find_characters_in_text(self, text: str) -> List[str]:
        """
        在文本中查找可能的角色名称
        
        Args:
            text: 输入文本
            
        Returns:
            List[str]: 角色名称列表
        """
        # 使用预处理器或简单的正则表达式查找中文名称
        chinese_name_pattern = r'[\u4e00-\u9fa5]{2,4}(?:先生|女士|同学|老师|博士|教授|医生|律师|工程师|分析师|总经理|主任|经理)?'
        
        potential_names = re.findall(chinese_name_pattern, text)
        
        # 过滤常见的非人名
        excluded_names = {
            '这个', '那个', '什么', '怎么', '为什么', '哪里', '因为', '所以',
            '虽然', '但是', '如果', '要是', '除非', '直到', '然后', '接着',
            '随后', '之后', '后来', '最后', '终于', '忽然', '突然'
        }
        
        filtered_names = [name for name in potential_names if name not in excluded_names]
        
        # 去重
        unique_names = list(set(filtered_names))
        
        return unique_names
    
    def add_character_rule(self, rule: CharacterRule):
        """
        添加角色规则
        
        Args:
            rule: 角色规则
        """
        self.rules.append(rule)
        self._compile_patterns()
    
    def remove_character_rule(self, rule_type: str, description: str):
        """
        移除角色规则
        
        Args:
            rule_type: 规则类型
            description: 规则描述
        """
        self.rules = [rule for rule in self.rules if not (rule.rule_type == rule_type and rule.description == description)]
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
            'gender_keywords_count': sum(len(keywords) for keywords in self.gender_keywords.values()),
            'age_keywords_count': sum(len(keywords) for keywords in self.age_keywords.values()),
            'voice_characteristic_keywords_count': sum(len(keywords) for keywords in self.voice_characteristic_keywords.values()),
            'personality_keywords_count': sum(len(keywords) for keywords in self.personality_keywords.values())
        }
        
        for rule in self.rules:
            rule_type = rule.rule_type
            if rule_type not in stats['rules_by_type']:
                stats['rules_by_type'][rule_type] = 0
            stats['rules_by_type'][rule_type] += 1
        
        return stats