# -*- coding: utf-8 -*-
"""
动态语音管理器
自动处理新角色检测、语音分配和voicemap更新
"""

import json
import os
import time
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional, List, Set, Tuple
from tts_server.logger_config import get_logger, get_structured_logger, log_structured, LogCategory

logger = get_logger("tts_server.dynamic_voice_manager")


class DynamicVoiceManager:
    """动态语音管理器 - 处理新角色的自动语音分配"""
    
    def __init__(self, voice_map_path: str = None, models_config_path: str = None):
        self.logger = get_logger("tts_server.dynamic_voice_manager")
        
        # 配置路径
        self.voice_map_path = voice_map_path or self._get_default_voice_map_path()
        self.models_config_path = models_config_path or self._get_default_models_path()
        
        # 加载当前配置
        self.voice_map = self._load_voice_map()
        self.available_models = self._load_available_models()
        
        # 新角色管理
        self.new_speakers_session = {}  # 当前会话中检测到的新角色
        self.pending_assignments = {}    # 待分配的角色-语音对
        
        # 智能分配策略
        self.assignment_strategies = self._initialize_assignment_strategies()
        
        # 统计信息
        self.stats = {
            "new_speakers_detected": 0,
            "auto_assignments_made": 0,
            "voice_map_updates": 0,
            "assignment_failures": 0
        }
        
        self.logger.info(f"动态语音管理器初始化完成，当前角色数: {len(self.voice_map)}")
    
    def _get_default_voice_map_path(self) -> str:
        """获取默认voice_map路径"""
        config_dir = Path(__file__).parent.parent / "config"
        return str(config_dir / "voice_map.json")
    
    def _get_default_models_path(self) -> str:
        """获取默认models配置路径"""
        config_dir = Path(__file__).parent.parent / "config"
        return str(config_dir / "models.json")
    
    def _load_voice_map(self) -> Dict[str, Any]:
        """加载语音映射配置"""
        try:
            if os.path.exists(self.voice_map_path):
                with open(self.voice_map_path, 'r', encoding='utf-8') as f:
                    voice_map = json.load(f)
                self.logger.info(f"成功加载voice_map: {len(voice_map)}个角色配置")
                return voice_map
            else:
                self.logger.warning(f"voice_map文件不存在: {self.voice_map_path}")
                return {}
        except Exception as e:
            self.logger.error(f"加载voice_map失败: {e}")
            return {}
    
    def _load_available_models(self) -> List[Dict[str, Any]]:
        """加载可用的语音模型"""
        try:
            if os.path.exists(self.models_config_path):
                with open(self.models_config_path, 'r', encoding='utf-8') as f:
                    models_data = json.load(f)
                models = models_data.get('models', [])
                self.logger.info(f"成功加载可用模型: {len(models)}个")
                return models
            else:
                self.logger.warning(f"模型配置文件不存在: {self.models_config_path}")
                return []
        except Exception as e:
            self.logger.error(f"加载模型配置失败: {e}")
            return []
    
    def _initialize_assignment_strategies(self) -> Dict[str, Any]:
        """初始化智能分配策略"""
        return {
            # 性别推断策略
            "gender_inference": {
                "male_indicators": ["男", "他", "先生", "哥", "弟", "公子", "少爷", "大人"],
                "female_indicators": ["女", "她", "小姐", "姐", "妹", "姑娘", "夫人", "公主"]
            },
            
            # 角色类型推断
            "character_type_inference": {
                "noble": ["公子", "少爷", "公主", "夫人", "大人", "殿下"],
                "young": ["少年", "少女", "小", "童"],
                "mature": ["老", "长老", "前辈", "师父", "师傅"]
            },
            
            # 默认语音分配策略
            "default_voice_assignment": {
                "male_default": "钟离",        # 默认男性语音
                "female_default": "甘雨",      # 默认女性语音
                "unknown_default": "钟离",     # 未知性别默认语音
                "narration_voice": "钟离"      # 旁白语音
            }
        }
    
    def detect_new_speaker(self, speaker_name: str, context_text: str = "", session_id: str = None) -> Dict[str, Any]:
        """检测并记录新角色"""
        if speaker_name in self.voice_map:
            return {"is_new": False, "speaker": speaker_name, "existing_config": self.voice_map[speaker_name]}
        
        # 记录新角色
        if session_id:
            if session_id not in self.new_speakers_session:
                self.new_speakers_session[session_id] = set()
            self.new_speakers_session[session_id].add(speaker_name)
        
        # 分析角色特征
        speaker_analysis = self._analyze_speaker_characteristics(speaker_name, context_text)
        
        # 统计更新
        self.stats["new_speakers_detected"] += 1
        
        # 记录结构化日志
        structured_logger = get_structured_logger("business")
        log_structured(
            structured_logger, LogCategory.BUSINESS.value,
            "new_speaker_detected", "info", "检测到新角色", {
                "speaker_name": speaker_name,
                "context_preview": context_text[:100] if context_text else "",
                "session_id": session_id,
                "analysis": speaker_analysis,
                "total_new_speakers": self.stats["new_speakers_detected"]
            }
        )
        
        self.logger.info(f"🆕 检测到新角色: {speaker_name} | 特征: {speaker_analysis}")
        
        return {
            "is_new": True,
            "speaker": speaker_name,
            "analysis": speaker_analysis,
            "session_id": session_id
        }
    
    def _analyze_speaker_characteristics(self, speaker_name: str, context_text: str) -> Dict[str, Any]:
        """分析角色特征以便智能分配语音"""
        analysis = {
            "inferred_gender": "unknown",
            "character_type": "normal",
            "confidence": 0.5,
            "context_clues": []
        }
        
        # 性别推断
        gender_strategies = self.assignment_strategies["gender_inference"]
        male_score = sum(1 for indicator in gender_strategies["male_indicators"] 
                        if indicator in speaker_name or indicator in context_text)
        female_score = sum(1 for indicator in gender_strategies["female_indicators"] 
                          if indicator in speaker_name or indicator in context_text)
        
        if male_score > female_score:
            analysis["inferred_gender"] = "male"
            analysis["confidence"] = min(0.8, 0.5 + male_score * 0.1)
        elif female_score > male_score:
            analysis["inferred_gender"] = "female"
            analysis["confidence"] = min(0.8, 0.5 + female_score * 0.1)
        
        # 角色类型推断
        type_strategies = self.assignment_strategies["character_type_inference"]
        for char_type, indicators in type_strategies.items():
            if any(indicator in speaker_name for indicator in indicators):
                analysis["character_type"] = char_type
                analysis["confidence"] = min(analysis["confidence"] + 0.2, 0.9)
                break
        
        return analysis
    
    def auto_assign_voice(self, speaker_name: str, speaker_analysis: Dict[str, Any] = None) -> Optional[str]:
        """为新角色自动分配语音"""
        if not speaker_analysis:
            speaker_analysis = self._analyze_speaker_characteristics(speaker_name, "")
        
        # 获取分配策略
        assignment_config = self.assignment_strategies["default_voice_assignment"]
        
        # 根据推断的性别分配语音
        assigned_voice = None
        if speaker_analysis["inferred_gender"] == "male":
            assigned_voice = assignment_config["male_default"]
        elif speaker_analysis["inferred_gender"] == "female":
            assigned_voice = assignment_config["female_default"]
        else:
            assigned_voice = assignment_config["unknown_default"]
        
        # 验证分配的语音是否可用
        if not self._is_voice_available(assigned_voice):
            assigned_voice = assignment_config["unknown_default"]
            self.logger.warning(f"首选语音不可用，使用默认语音: {assigned_voice}")
        
        # 记录分配结果
        self.pending_assignments[speaker_name] = {
            "voice": assigned_voice,
            "analysis": speaker_analysis,
            "timestamp": time.time(),
            "auto_assigned": True
        }
        
        self.stats["auto_assignments_made"] += 1
        self.logger.info(f"🎯 自动分配语音: {speaker_name} -> {assigned_voice} (性别: {speaker_analysis['inferred_gender']})")
        
        return assigned_voice
    
    def _is_voice_available(self, voice_name: str) -> bool:
        """检查指定语音是否可用"""
        # 检查是否在可用模型列表中
        return any(model.get('character_name') == voice_name or model.get('name') == voice_name 
                  for model in self.available_models)
    
    def commit_voice_assignment(self, speaker_name: str, voice_name: str = None, 
                               emotion_config: Dict[str, Any] = None) -> bool:
        """提交语音分配到voice_map"""
        try:
            # 使用待分配的语音或指定的语音
            if voice_name is None:
                if speaker_name not in self.pending_assignments:
                    self.logger.warning(f"没有为角色 {speaker_name} 找到待分配的语音")
                    return False
                voice_name = self.pending_assignments[speaker_name]["voice"]
            
            # 构建角色配置
            character_config = {
                "character": voice_name,
                "emotion": emotion_config or {"default": "default"},
                "auto_assigned": True,
                "assignment_timestamp": int(time.time()),
                "assignment_method": "dynamic_auto"
            }
            
            # 更新voice_map
            self.voice_map[speaker_name] = character_config
            
            # 保存到文件
            success = self._save_voice_map()
            if success:
                self.stats["voice_map_updates"] += 1
                
                # 从待分配列表中移除
                if speaker_name in self.pending_assignments:
                    del self.pending_assignments[speaker_name]
                
                # 记录成功事件
                structured_logger = get_structured_logger("business")
                log_structured(
                    structured_logger, LogCategory.BUSINESS.value,
                    "voice_assignment_committed", "info", "语音分配已提交", {
                        "speaker_name": speaker_name,
                        "assigned_voice": voice_name,
                        "total_assignments": self.stats["voice_map_updates"]
                    }
                )
                
                self.logger.info(f"✅ 语音分配已提交: {speaker_name} -> {voice_name}")
                return True
            else:
                self.stats["assignment_failures"] += 1
                return False
                
        except Exception as e:
            self.logger.error(f"提交语音分配失败: {speaker_name} -> {voice_name}, 错误: {e}")
            self.stats["assignment_failures"] += 1
            return False
    
    def _save_voice_map(self) -> bool:
        """保存voice_map到文件"""
        try:
            # 创建备份
            backup_path = f"{self.voice_map_path}.backup.{int(time.time())}"
            if os.path.exists(self.voice_map_path):
                os.copyfile(self.voice_map_path, backup_path)
            
            # 保存新配置
            with open(self.voice_map_path, 'w', encoding='utf-8') as f:
                json.dump(self.voice_map, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"voice_map已保存，备份: {backup_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"保存voice_map失败: {e}")
            return False
    
    def get_pending_assignments(self) -> Dict[str, Any]:
        """获取待分配的角色列表"""
        return self.pending_assignments.copy()
    
    def get_session_new_speakers(self, session_id: str) -> Set[str]:
        """获取指定会话中的新角色"""
        return self.new_speakers_session.get(session_id, set()).copy()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            **self.stats,
            "current_speakers_count": len(self.voice_map),
            "pending_assignments_count": len(self.pending_assignments),
            "session_count": len(self.new_speakers_session),
            "available_models_count": len(self.available_models)
        }
    
    def suggest_voice_for_speaker(self, speaker_name: str, context_text: str = "") -> List[Tuple[str, float]]:
        """为角色推荐合适的语音（返回排序的推荐列表）"""
        analysis = self._analyze_speaker_characteristics(speaker_name, context_text)
        suggestions = []
        
        # 基于性别推荐
        if analysis["inferred_gender"] == "male":
            # 查找男性语音模型
            male_voices = ["钟离", "迪卢克", "阿贝多", "魈"]  # 可以从模型配置中动态获取
            for voice in male_voices:
                if self._is_voice_available(voice):
                    confidence = analysis["confidence"] * 0.8
                    suggestions.append((voice, confidence))
        
        elif analysis["inferred_gender"] == "female":
            # 查找女性语音模型
            female_voices = ["甘雨", "胡桃", "可莉", "琴"]  # 可以从模型配置中动态获取
            for voice in female_voices:
                if self._is_voice_available(voice):
                    confidence = analysis["confidence"] * 0.8
                    suggestions.append((voice, confidence))
        
        # 通用推荐
        default_voices = self.assignment_strategies["default_voice_assignment"]
        suggestions.append((default_voices["unknown_default"], 0.5))
        
        # 去重并排序
        unique_suggestions = list(set(suggestions))
        unique_suggestions.sort(key=lambda x: x[1], reverse=True)
        
        return unique_suggestions[:5]  # 返回前5个推荐
    
    def reload_configuration(self):
        """重新加载配置"""
        self.voice_map = self._load_voice_map()
        self.available_models = self._load_available_models()
        self.logger.info("动态语音管理器配置已重新加载")