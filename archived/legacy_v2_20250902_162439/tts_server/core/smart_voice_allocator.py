#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能语音分配器
为新检测到的角色智能分配合适的语音模型
支持基于角色特征、上下文信息和可用模型的智能匹配
"""

import json
import random
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass
from tts_server.logger_config import get_logger

logger = get_logger("tts_server.smart_voice_allocator")

@dataclass
class VoiceProfile:
    """语音配置文件"""
    model_name: str
    gender: str  # 'male', 'female', 'neutral'
    age_range: str  # 'young', 'adult', 'mature'
    characteristics: List[str]  # ['gentle', 'strong', 'lively', etc.]
    usage_count: int = 0  # 使用次数，用于负载均衡

class SmartVoiceAllocator:
    """智能语音分配器"""
    
    def __init__(self, voice_map_path: str = None, models_path: str = None):
        self.logger = get_logger("tts_server.smart_voice_allocator")
        
        # 路径配置
        self.voice_map_path = voice_map_path or self._get_default_voice_map_path()
        self.models_path = models_path
        
        # 加载现有语音映射和模型信息
        self.voice_map = self._load_voice_map()
        self.available_models = self._load_available_models()
        self.voice_profiles = self._build_voice_profiles()
        
        # 新角色的临时映射（运行时动态分配）
        self.temporary_mappings = {}
        
        # 角色特征推断规则
        self.character_inference_rules = self._build_character_inference_rules()
        
        self.logger.info(f"智能语音分配器初始化完成，可用模型: {len(self.available_models)}个")
    
    def _get_default_voice_map_path(self) -> str:
        """获取默认voice_map路径"""
        config_dir = Path(__file__).parent.parent / "config"
        return str(config_dir / "voice_map.json")
    
    def _load_voice_map(self) -> Dict[str, Dict]:
        """加载现有的语音映射"""
        try:
            if not Path(self.voice_map_path).exists():
                return {}
            
            with open(self.voice_map_path, 'r', encoding='utf-8') as f:
                voice_map = json.load(f)
            
            self.logger.info(f"成功加载语音映射，共 {len(voice_map)} 个映射")
            return voice_map
        except Exception as e:
            self.logger.error(f"加载语音映射失败: {e}")
            return {}
    
    def _load_available_models(self) -> List[str]:
        """加载可用的模型列表"""
        try:
            # 从voice_map中提取所有使用的模型
            models = set()
            for speaker, config in self.voice_map.items():
                if isinstance(config, dict) and 'model' in config:
                    models.add(config['model'])
            
            # 排除特殊键
            special_keys = {'default', 'narration', 'unknown'}
            available_models = list(models - special_keys)
            
            self.logger.info(f"检测到 {len(available_models)} 个可用模型")
            return available_models
        except Exception as e:
            self.logger.error(f"加载可用模型失败: {e}")
            return []
    
    def _build_voice_profiles(self) -> Dict[str, VoiceProfile]:
        """构建语音配置文件（基于模型名称推断特征）"""
        profiles = {}
        
        for model_name in self.available_models:
            profile = self._infer_voice_profile(model_name)
            profiles[model_name] = profile
        
        return profiles
    
    def _infer_voice_profile(self, model_name: str) -> VoiceProfile:
        """基于模型名称推断语音特征"""
        # 基于常见角色名推断性别和特征
        gender = 'neutral'
        age_range = 'adult'
        characteristics = []
        
        # 性别推断
        male_indicators = ['钟离', '迪卢克', '阿尔卡米', '达达利亚', '提纳里', '白术', '神里绫人', '莱欧斯利', 
                          '德沃沙克', '泽维尔', '查尔斯', '田铁嘴', '赛诺', '空']
        female_indicators = ['胡桃', '甘雨', '雷电将军', '八重神子', '纳西妲', '芙宁娜', '希诺宁',
                            '刻晴', '琴', '温迪', '迪奥娜', '可莉', '七七']
        
        if any(indicator in model_name for indicator in male_indicators):
            gender = 'male'
        elif any(indicator in model_name for indicator in female_indicators):
            gender = 'female'
        
        # 年龄推断
        young_indicators = ['可莉', '七七', '迪奥娜', '纳西妲']
        mature_indicators = ['钟离', '迪卢克', '琴', '德沃沙克']
        
        if any(indicator in model_name for indicator in young_indicators):
            age_range = 'young'
        elif any(indicator in model_name for indicator in mature_indicators):
            age_range = 'mature'
        
        # 特征推断
        if '钟离' in model_name:
            characteristics = ['deep', 'mature', 'authoritative']
        elif '胡桃' in model_name:
            characteristics = ['lively', 'playful', 'energetic']
        elif '甘雨' in model_name:
            characteristics = ['gentle', 'soft', 'elegant']
        elif '雷电将军' in model_name:
            characteristics = ['strong', 'authoritative', 'regal']
        elif '温迪' in model_name:
            characteristics = ['light', 'cheerful', 'musical']
        else:
            characteristics = ['balanced']
        
        return VoiceProfile(
            model_name=model_name,
            gender=gender,
            age_range=age_range,
            characteristics=characteristics
        )
    
    def _build_character_inference_rules(self) -> Dict:
        """构建角色特征推断规则"""
        return {
            # 基于角色名推断性别
            'gender_inference': {
                'male_suffixes': ['哥', '兄', '叔', '伯', '爷', '公', '王', '侯', '帝'],
                'female_suffixes': ['姐', '妹', '嫂', '姨', '姑', '婶', '女', '妃', '后'],
                'male_prefixes': ['老', '大', '二', '三'],
                'female_prefixes': ['小', '阿']
            },
            
            # 基于角色名推断年龄
            'age_inference': {
                'young_indicators': ['小', '少', '童', '儿', '妹', '弟'],
                'mature_indicators': ['老', '长', '师', '尊', '王', '帝', '后']
            },
            
            # 基于角色名推断特征
            'characteristic_inference': {
                'strong_indicators': ['龙', '虎', '狼', '鹰', '剑', '刀', '雷', '火'],
                'gentle_indicators': ['雪', '月', '花', '云', '水', '风', '柔', '轻'],
                'mysterious_indicators': ['夜', '影', '暗', '幽', '冥', '玄', '神秘']
            }
        }
    
    def allocate_voice_for_new_speaker(self, speaker_name: str, context: str = "") -> str:
        """为新角色分配语音"""
        self.logger.info(f"为新角色 '{speaker_name}' 分配语音")
        
        # 1. 检查是否已有临时分配
        if speaker_name in self.temporary_mappings:
            existing_voice = self.temporary_mappings[speaker_name]
            self.logger.info(f"使用已有临时分配: {speaker_name} -> {existing_voice}")
            return existing_voice
        
        # 2. 推断角色特征
        character_traits = self._infer_character_traits(speaker_name, context)
        
        # 3. 查找最匹配的语音
        best_match = self._find_best_voice_match(character_traits)
        
        # 4. 创建临时映射
        self.temporary_mappings[speaker_name] = best_match
        
        # 5. 更新模型使用计数（负载均衡）
        if best_match in self.voice_profiles:
            self.voice_profiles[best_match].usage_count += 1
        
        self.logger.info(f"为新角色 '{speaker_name}' 分配语音: {best_match}")
        return best_match
    
    def _infer_character_traits(self, speaker_name: str, context: str = "") -> Dict:
        """推断角色特征"""
        traits = {
            'gender': 'neutral',
            'age_range': 'adult',
            'characteristics': [],
            'preference_score': {}
        }
        
        rules = self.character_inference_rules
        
        # 性别推断
        for suffix in rules['gender_inference']['male_suffixes']:
            if speaker_name.endswith(suffix):
                traits['gender'] = 'male'
                break
        
        for suffix in rules['gender_inference']['female_suffixes']:
            if speaker_name.endswith(suffix):
                traits['gender'] = 'female'
                break
        
        for prefix in rules['gender_inference']['male_prefixes']:
            if speaker_name.startswith(prefix):
                traits['gender'] = 'male'
                break
        
        for prefix in rules['gender_inference']['female_prefixes']:
            if speaker_name.startswith(prefix):
                traits['gender'] = 'female'
                break
        
        # 年龄推断
        for indicator in rules['age_inference']['young_indicators']:
            if indicator in speaker_name:
                traits['age_range'] = 'young'
                break
        
        for indicator in rules['age_inference']['mature_indicators']:
            if indicator in speaker_name:
                traits['age_range'] = 'mature'
                break
        
        # 特征推断
        for indicator in rules['characteristic_inference']['strong_indicators']:
            if indicator in speaker_name:
                traits['characteristics'].append('strong')
                break
        
        for indicator in rules['characteristic_inference']['gentle_indicators']:
            if indicator in speaker_name:
                traits['characteristics'].append('gentle')
                break
        
        for indicator in rules['characteristic_inference']['mysterious_indicators']:
            if indicator in speaker_name:
                traits['characteristics'].append('mysterious')
                break
        
        # 基于上下文的额外推断
        if context:
            if any(word in context for word in ['愤怒', '怒', '吼', '大声']):
                traits['characteristics'].append('strong')
            elif any(word in context for word in ['温柔', '轻声', '柔和']):
                traits['characteristics'].append('gentle')
        
        return traits
    
    def _find_best_voice_match(self, character_traits: Dict) -> str:
        """查找最匹配的语音"""
        best_matches = []
        
        for model_name, profile in self.voice_profiles.items():
            score = self._calculate_match_score(character_traits, profile)
            if score > 0:
                best_matches.append((model_name, score, profile.usage_count))
        
        if not best_matches:
            # 如果没有匹配，使用默认语音
            return self.voice_map.get('default', {}).get('model', '钟离')
        
        # 按匹配分数排序，使用次数作为次要排序（负载均衡）
        best_matches.sort(key=lambda x: (x[1], -x[2]), reverse=True)
        
        # 从最高分的模型中随机选择一个（增加多样性）
        top_score = best_matches[0][1]
        top_matches = [match for match in best_matches if match[1] == top_score]
        
        selected_match = random.choice(top_matches)
        return selected_match[0]
    
    def _calculate_match_score(self, traits: Dict, profile: VoiceProfile) -> float:
        """计算匹配分数"""
        score = 0.0
        
        # 性别匹配 (权重: 3.0)
        if traits['gender'] == profile.gender:
            score += 3.0
        elif traits['gender'] == 'neutral' or profile.gender == 'neutral':
            score += 1.0
        
        # 年龄匹配 (权重: 2.0)
        if traits['age_range'] == profile.age_range:
            score += 2.0
        elif traits['age_range'] == 'adult' or profile.age_range == 'adult':
            score += 1.0
        
        # 特征匹配 (权重: 1.0 per match)
        for trait_char in traits.get('characteristics', []):
            if trait_char in profile.characteristics:
                score += 1.0
        
        return score
    
    def get_voice_for_speaker(self, speaker_name: str) -> Optional[str]:
        """获取指定角色的语音（优先使用已分配的）"""
        # 1. 检查原始voice_map
        if speaker_name in self.voice_map:
            model_config = self.voice_map[speaker_name]
            if isinstance(model_config, dict) and 'model' in model_config:
                return model_config['model']
            elif isinstance(model_config, str):
                return model_config
        
        # 2. 检查临时映射
        if speaker_name in self.temporary_mappings:
            return self.temporary_mappings[speaker_name]
        
        # 3. 返回None，表示需要分配
        return None
    
    def get_temporary_mappings(self) -> Dict[str, str]:
        """获取所有临时映射"""
        return self.temporary_mappings.copy()
    
    def clear_temporary_mappings(self):
        """清除所有临时映射"""
        self.temporary_mappings.clear()
        self.logger.info("已清除所有临时语音映射")
    
    def export_temporary_mappings_to_voice_map(self) -> bool:
        """将临时映射导出到voice_map文件"""
        if not self.temporary_mappings:
            self.logger.info("没有临时映射需要导出")
            return True
        
        try:
            # 更新voice_map
            for speaker, model in self.temporary_mappings.items():
                self.voice_map[speaker] = {"model": model}
            
            # 保存到文件
            with open(self.voice_map_path, 'w', encoding='utf-8') as f:
                json.dump(self.voice_map, f, ensure_ascii=False, indent=4)
            
            self.logger.info(f"成功导出 {len(self.temporary_mappings)} 个临时映射到voice_map")
            
            # 清除临时映射
            self.temporary_mappings.clear()
            return True
            
        except Exception as e:
            self.logger.error(f"导出临时映射失败: {e}")
            return False
    
    def get_allocation_stats(self) -> Dict:
        """获取分配统计信息"""
        return {
            "total_models": len(self.available_models),
            "voice_profiles": len(self.voice_profiles),
            "original_mappings": len(self.voice_map),
            "temporary_mappings": len(self.temporary_mappings),
            "model_usage": {model: profile.usage_count 
                           for model, profile in self.voice_profiles.items()},
            "most_used_models": sorted(
                [(model, profile.usage_count) for model, profile in self.voice_profiles.items()],
                key=lambda x: x[1], reverse=True
            )[:5]
        }