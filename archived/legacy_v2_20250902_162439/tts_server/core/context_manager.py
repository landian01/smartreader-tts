#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
上下文管理模块
负责维护文本分析的上下文信息和对话历史
"""

import time
import logging
from collections import deque
from typing import List, Optional, Dict, Any, Tuple, Union
from dataclasses import dataclass
import collections

from tts_server.core.data_models import TextSegment, ContextInfo, SegmentType, EmotionType

# 配置日志记录器
logger = logging.getLogger(__name__)

# 全局默认上下文窗口大小，可通过配置文件覆盖
DEFAULT_CONTEXT_WINDOW_SIZE = 10

@dataclass
class ContextEntry:
    """上下文条目"""
    segment: TextSegment
    timestamp: float
    analysis_confidence: float = 0.0
    


class ContextManager:
    """上下文管理器
    
    负责维护文本分析的上下文信息，包括：
    1. 短期滚动窗口：存储最近N个处理过的文本片段
    2. 长期摘要：存储从短期窗口滑出的关键信息
    3. 角色记忆：记录已识别的角色及其特征
    4. 情感趋势：跟踪情感变化趋势
    5. 场景上下文：维护当前场景信息
    """
    
    def __init__(self, 
                 window_size: int = 50,
                 max_character_memory: int = 50,
                 enable_emotion_tracking: bool = True):
        """初始化上下文管理器
        
        Args:
            window_size: 滚动窗口大小
            max_character_memory: 最大角色记忆数量
            enable_emotion_tracking: 是否启用情感跟踪
        """
        self._window_size = window_size
        self.max_character_memory = max_character_memory
        self.enable_emotion_tracking = enable_emotion_tracking
        
        # 短期滚动窗口
        self.context_window: deque[ContextEntry] = deque(maxlen=window_size)
        
        # 长期摘要
        self.long_term_summary: str = ""

        # 角色记忆：角色名 -> 角色信息
        self.character_memory: Dict[str, Dict[str, Any]] = {}
        
        # 情感趋势跟踪
        self.emotion_history: deque[Tuple[float, EmotionType]] = deque(maxlen=20)
        
        # 场景上下文
        self.scene_context: Optional[str] = None
        self.current_scene_context = {
            "location": None,
            "time_period": None,
            "atmosphere": None,
            "participants": set()
        }
        
        # 统计信息
        self.stats = {
            "total_segments_processed": 0,
            "dialogue_segments": 0,
            "narration_segments": 0,
            "unique_speakers": 0,
            "context_hits": 0,
            "last_update_time": time.time()
        }
        
        self.last_active_time = time.time()
        
        # 上下文窗口大小（用于LLM分析）
        self.context_window_size = DEFAULT_CONTEXT_WINDOW_SIZE
        
        logger.info(f"ContextManager初始化完成，窗口大小: {window_size}")
        
        self.CHAPTER_SCENE_KEYWORDS = ["第", "章", "场景切换", "章节", "Scene", "scene"]

    def set_context_window_size(self, window_size: int) -> None:
        """设置上下文窗口大小（用于LLM分析）
        
        Args:
            window_size: 窗口大小
        """
        self.context_window_size = window_size
        logger.info(f"上下文窗口大小已设置为: {window_size}")

    def add_segment(self, segment_or_segments, confidence: float = 0.0) -> None:
        """
        添加新的文本片段到上下文，支持单条或批量
        Args:
            segment_or_segments: TextSegment 或 List[TextSegment]
            confidence: 分析置信度
        """
        try:
            segments = segment_or_segments
            if not isinstance(segments, list):
                segments = [segments]
            for segment in segments:
                # 检查章节/场景切换关键词
                if any(kw in segment.text for kw in self.CHAPTER_SCENE_KEYWORDS):
                    logger.info(f"检测到章节/场景切换关键词，自动重置上下文: {segment.text[:30]}")
                    self.clear_context()
                # 检查窗口是否已满，若满则将滑出片段归纳到summary
                if len(self.context_window) == self._window_size:
                    removed_entry = self.context_window[0]
                    self._summarize_and_store(removed_entry.segment)
                entry = ContextEntry(
                    segment=segment,
                    timestamp=time.time(),
                    analysis_confidence=confidence
                )
                self.context_window.append(entry);
                if segment.speaker and segment.type == SegmentType.DIALOGUE:
                    self._update_character_memory(segment)
                if self.enable_emotion_tracking and segment.emotion:
                    self.emotion_history.append((time.time(), segment.emotion))
                self._update_scene_context(segment)
                self._update_stats(segment)
                logger.debug(f"添加上下文片段: {segment.text[:30]}...")
            self.last_active_time = time.time()
        except Exception as e:
            logger.error(f"添加上下文片段失败: {e}")

    def _summarize_and_store(self, segment: TextSegment):
        """将滑出窗口的片段进行摘要并存入长期记忆。"""
        # 简单的实现：只记录有说话人的对话片段
        if segment.speaker and segment.type == SegmentType.DIALOGUE:
            summary_text = f"[{segment.speaker}]: {segment.text} ({segment.emotion.value if segment.emotion else '未知情感'})" + "\n"
            self.long_term_summary += summary_text
            # 限制长期摘要的长度，防止无限增长
            if len(self.long_term_summary) > 10000:
                self.long_term_summary = self.long_term_summary[-10000:]
    
    def get_context_info(self, 
                        include_recent_segments: bool = True,
                        include_character_info: bool = True,
                        include_emotion_trend: bool = True,
                        max_segments: int = None) -> ContextInfo:
        """
        获取当前上下文信息，max_segments可外部灵活指定
        """
        try:
            # 如果未指定max_segments，使用配置的context_window_size
            if max_segments is None:
                max_segments = self.context_window_size
                
            recent_segments = []
            if include_recent_segments and self.context_window:
                # 优先选择对话片段，然后是旁白
                dialogue_segments = [entry.segment for entry in reversed(self.context_window) if entry.segment.type == SegmentType.DIALOGUE]
                narration_segments = [entry.segment for entry in reversed(self.context_window) if entry.segment.type == SegmentType.NARRATION]
                
                # 组合片段，对话优先，并限制总数
                combined_segments = []
                dialogue_idx = 0
                narration_idx = 0
                
                while len(combined_segments) < max_segments and (dialogue_idx < len(dialogue_segments) or narration_idx < len(narration_segments)):
                    if dialogue_idx < len(dialogue_segments):
                        combined_segments.append(dialogue_segments[dialogue_idx])
                        dialogue_idx += 1
                    if len(combined_segments) < max_segments and narration_idx < len(narration_segments):
                        combined_segments.append(narration_segments[narration_idx])
                        narration_idx += 1
                
                recent_segments = list(reversed(combined_segments)) # 保持时间顺序

            character_list = list(self.character_memory.keys()) if include_character_info else []
            additional_context = {}
            if include_character_info:
                additional_context["character_info"] = self.character_memory
                additional_context["scene_participants"] = list(self.current_scene_context["participants"])
            if include_emotion_trend and self.emotion_history:
                recent_emotions = list(self.emotion_history)[-5:]
                emotion_trend = self._analyze_emotion_trend(recent_emotions)
                additional_context["emotion_trend"] = emotion_trend
            additional_context["scene_context"] = self.current_scene_context.copy()
            additional_context["context_stats"] = self.stats.copy()
            additional_context["summary"] = self.summary
            # 统计窗口内活跃角色
            speaker_counter = collections.Counter()
            for entry in list(self.context_window)[-max_segments:]: # 这里仍然使用原始的context_window来统计活跃角色
                if entry.segment.speaker:
                    speaker_counter[entry.segment.speaker] += 1
            active_characters = [name for name, _ in speaker_counter.most_common(3)]
            additional_context["active_characters"] = active_characters
            # 验证数据类型一致性
            for i, segment in enumerate(recent_segments):
                if not isinstance(segment, TextSegment):
                    logger.error(f"❌ get_context_info 发现非TextSegment对象[{i}]: {type(segment)}")
            
            context_info = ContextInfo(
                previous_segments=recent_segments,
                character_list=character_list,
                scene_context=self.scene_context,
                additional_context=additional_context
            )
            self.stats["context_hits"] += 1
            logger.debug(f"📊 get_context_info: {len(recent_segments)} 个TextSegment片段，{len(character_list)} 个角色")
            return context_info
        except Exception as e:
            logger.error(f"获取上下文信息失败: {e}")
            return ContextInfo()
    
    def find_speaker_by_pattern(self, text: str) -> Optional[str]:
        """根据文本模式查找可能的说话人
        
        Args:
            text: 对话文本
            
        Returns:
            可能的说话人名称
        """
        try:
            # 检查最近的对话中是否有相似的表达方式
            for entry in reversed(self.context_window):
                if (entry.segment.type == SegmentType.DIALOGUE and 
                    entry.segment.speaker and
                    self._is_similar_speaking_style(text, entry.segment.text)):
                    logger.debug(f"根据说话风格匹配到说话人: {entry.segment.speaker}")
                    return entry.segment.speaker
            
            # 检查角色记忆中的常用表达
            for speaker, info in self.character_memory.items():
                if "common_phrases" in info:
                    for phrase in info["common_phrases"]:
                        if phrase.lower() in text.lower():
                            logger.debug(f"根据常用表达匹配到说话人: {speaker}")
                            return speaker
            
            return None
            
        except Exception as e:
            logger.error(f"查找说话人失败: {e}")
            return None
    
    def get_dominant_emotion(self, window_size: int = 3) -> Optional[EmotionType]:
        """获取最近的主导情感
        
        Args:
            window_size: 分析窗口大小
            
        Returns:
            主导情感类型
        """
        if not self.emotion_history or len(self.emotion_history) < window_size:
            return None
        
        try:
            # 获取最近的情感
            recent_emotions = list(self.emotion_history)[-window_size:]
            emotion_counts = {}
            
            for _, emotion in recent_emotions:
                emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
            
            # 返回出现次数最多的情感
            if emotion_counts:
                dominant_emotion = max(emotion_counts, key=emotion_counts.get)
                logger.debug(f"主导情感: {dominant_emotion}")
                return dominant_emotion
            
            return None
            
        except Exception as e:
            logger.error(f"获取主导情感失败: {e}")
            return None
    
    def clear_context(self) -> None:
        """清空所有上下文"""
        self.context_window.clear()
        self.character_memory.clear()
        self.emotion_history.clear()
        self.scene_context = None
        self.current_scene_context = {
            "location": None,
            "time_period": None,
            "atmosphere": None,
            "participants": set()
        }
        self.stats = {
            "total_segments_processed": 0,
            "dialogue_segments": 0,
            "narration_segments": 0,
            "unique_speakers": 0,
            "context_hits": 0,
            "last_update_time": time.time()
        }
        self.last_active_time = time.time()
        
        logger.info("上下文信息已清空")
    
    def get_emotion_trend(self, max_emotions: int = 10) -> List[str]:
        """获取情感趋势
        
        Args:
            max_emotions: 返回的最大情感数量
            
        Returns:
            List[str]: 情感趋势列表（按时间顺序）
        """
        if not self.enable_emotion_tracking:
            return []
        
        # 提取情感字符串，忽略时间戳
        recent_emotions = list(self.emotion_history)[-max_emotions:]
        return [emotion.value for _, emotion in recent_emotions]
    
    def update_scene_context(self, scene_info: str):
        """更新场景上下文
        
        Args:
            scene_info: 场景信息描述
        """
        self.scene_context = scene_info
    
    def get_context_summary(self) -> dict:
        """
        获取上下文摘要，包含appearances字段，防止KeyError
        """
        info = self._gather_context_info() if hasattr(self, '_gather_context_info') else {}
        # 保证appearances字段存在
        if 'appearances' not in info:
            info['appearances'] = []
        return info
    
    def _update_character_memory(self, segment: TextSegment) -> None:
        """
        更新角色记忆，记录出现次数、最近说话时间、最近情感
        """
        name = segment.speaker
        if not name:
            return
        now = time.time()
        mem = self.character_memory.setdefault(name, {
            "count": 0,
            "last_active_time": None,
            "last_emotion": None,
            "common_phrases": []  # 确保初始化时创建common_phrases列表
        })
        mem["count"] += 1
        mem["last_active_time"] = now
        mem["last_emotion"] = segment.emotion
        
        # 更新音色ID
        if segment.voice_id:
            mem["voice_id"] = segment.voice_id
        
        # 提取常用短语（简单实现）
        if len(segment.text) < 50:  # 只记录较短的表达
            if segment.text not in mem["common_phrases"]:
                mem["common_phrases"].append(segment.text)
                # 限制常用短语数量
                if len(mem["common_phrases"]) > 10:
                    mem["common_phrases"].pop(0)
        
        # 限制角色记忆数量
        if len(self.character_memory) > self.max_character_memory:
            # 移除最久未出现的角色
            oldest_speaker = min(self.character_memory.keys(), 
                               key=lambda x: self.character_memory[x]["last_active_time"])
            del self.character_memory[oldest_speaker]
            self.stats["unique_speakers"] -= 1
    
    def _update_scene_context(self, segment: TextSegment) -> None:
        """更新场景上下文。"""
        logger.debug(f"[DEBUG] _update_scene_context: Initial current_scene_context: {self.current_scene_context}")
        logger.debug(f"[DEBUG] _update_scene_context: Processing segment text: {segment.text[:50]}...")

        # 添加参与者
        if segment.speaker:
            self.current_scene_context["participants"].add(segment.speaker)
        elif segment.speaker_detail and segment.speaker_detail.name:
            self.current_scene_context["participants"].add(segment.speaker_detail.name)

        # 简单的场景信息提取（可以进一步完善）
        text_lower = segment.text.lower()
        
        # 检测地点关键词
        location_keywords = ["房间", "客厅", "卧室", "厨房", "办公室", "学校", "公园", "街道", "森林", "城堡", "城市", "乡村"]
        new_location = None
        for keyword in location_keywords:
            if keyword in text_lower:
                new_location = keyword
                break
        
        # 检测时间关键词
        time_keywords = ["早上", "中午", "下午", "晚上", "深夜", "黎明", "黄昏", "白天", "黑夜"]
        new_time_period = None
        for keyword in time_keywords:
            if keyword in text_lower:
                new_time_period = keyword
                break

        logger.debug(f"[DEBUG] _update_scene_context: new_location={new_location}, new_time_period={new_time_period}")

        # 更新场景信息
        if new_location:
            self.current_scene_context["location"] = new_location
        if new_time_period:
            self.current_scene_context["time_period"] = new_time_period
        
        logger.debug(f"[DEBUG] _update_scene_context: Final current_scene_context: {self.current_scene_context}")
    
    def _update_stats(self, segment: TextSegment) -> None:
        """更新统计信息"""
        self.stats["total_segments_processed"] += 1
        self.stats["last_update_time"] = time.time()
        
        if segment.type == SegmentType.DIALOGUE:
            self.stats["dialogue_segments"] += 1
        elif segment.type == SegmentType.NARRATION:
            self.stats["narration_segments"] += 1
    
    def _analyze_emotion_trend(self, emotion_history: List[Tuple[float, EmotionType]]) -> Dict[str, Any]:
        """分析情感趋势"""
        if not emotion_history:
            return {"trend": "stable", "dominant_emotion": None}
        
        emotions = [emotion for _, emotion in emotion_history]
        
        # 计算情感分布
        emotion_counts = {}
        for emotion in emotions:
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
        
        # 确定主导情感
        dominant_emotion = max(emotion_counts, key=emotion_counts.get) if emotion_counts else None
        
        # 简单的趋势分析
        if len(emotions) >= 3:
            recent_emotions = emotions[-3:]
            if len(set(recent_emotions)) == 1:
                trend = "stable"
            elif all(e == emotions[0] for e in emotions):
                trend = "consistent"
            else:
                trend = "changing"
        else:
            trend = "insufficient_data"
        
        return {
            "trend": trend,
            "dominant_emotion": str(dominant_emotion) if dominant_emotion else None,
            "emotion_distribution": {str(k): v for k, v in emotion_counts.items()},
            "recent_emotions": [str(e) for e in emotions[-3:]]
        }
    
    def _is_similar_speaking_style(self, text1: str, text2: str) -> bool:
        """判断两段文本是否有相似的说话风格"""
        # 简单的相似度判断（可以进一步完善）
        text1_lower = text1.lower()
        text2_lower = text2.lower()
        
        # 检查常见的语气词
        style_markers = ["啊", "呢", "吧", "哦", "嗯", "哈", "呵", "嘿"]
        
        text1_markers = [marker for marker in style_markers if marker in text1_lower]
        text2_markers = [marker for marker in style_markers if marker in text2_lower]
        
        # 如果有共同的语气词，认为风格相似
        return len(set(text1_markers) & set(text2_markers)) > 0
    
    def _get_recent_speakers(self, count: int) -> List[str]:
        """获取最近出现的说话人"""
        speakers = []
        for entry in reversed(self.context_window):
            if (entry.segment.speaker and 
                entry.segment.speaker not in speakers and 
                len(speakers) < count):
                speakers.append(entry.segment.speaker)
        return speakers

    def get_dialogue_history(self, max_history: int = 5) -> List[str]:
        """获取最近的对话历史

        Args:
            max_history: 最大返回的对话数量

        Returns:
            List[str]: 对话文本列表
        """
        dialogue_texts = []
        try:
            for entry in reversed(self.context_window):
                if entry.segment.type == SegmentType.DIALOGUE:
                    dialogue_texts.append(entry.segment.text)
                if len(dialogue_texts) >= max_history:
                    break
            logger.debug(f"获取到 {len(dialogue_texts)} 条对话历史")
            return list(reversed(dialogue_texts))  # 返回按时间顺序的对话
        except Exception as e:
            logger.error(f"获取对话历史失败: {e}")
            return []

    def summary(self, max_segments: int = None) -> dict:
        """
        返回当前上下文摘要，供LLM prompt使用
        注意：为保持与 get_context_info() 的一致性，previous_segments 现在返回 TextSegment 对象列表
        """
        # 如果未指定max_segments，使用配置的context_window_size
        if max_segments is None:
            max_segments = self.context_window_size
            
        # 获取最近的片段
        recent_entries = list(self.context_window)[-max_segments:] if self.context_window else []
        
        # 修改：直接返回 TextSegment 对象，而不是字典
        previous_segments = [entry.segment for entry in recent_entries]
        
        # 验证数据类型一致性
        for i, segment in enumerate(previous_segments):
            if not isinstance(segment, TextSegment):
                logger.error(f"❌ summary 发现非TextSegment对象[{i}]: {type(segment)}")
        
        logger.debug(f"📊 summary: 返回 {len(previous_segments)} 个TextSegment对象")
        
        # 角色列表
        character_list = list(self.character_memory.keys())
        # 场景信息
        scene_context = self.scene_context
        # 额外上下文
        additional_context = {
            "scene_context": self.current_scene_context.copy(),
            "active_characters": character_list,
            "context_stats": self.stats.copy()
        }
        return {
            "previous_segments": previous_segments,
            "character_list": character_list,
            "scene_context": scene_context,
            "additional_context": additional_context
        }

    def _summarize_segments(self, segments):
        """
        片段滑出窗口时的摘要处理（可扩展）
        """
        # 目前简单跳过，可扩展为写入摘要、统计等
        pass
        
    # 会话管理相关方法
    def create_session(self, session_name: str) -> str:
        """
        创建新的会话
        
        Args:
            session_name: 会话名称
            
        Returns:
            str: 会话ID
        """
        try:
            # 这里简单地使用会话名称作为ID
            # 实际应用中可能需要生成唯一ID并保存更多元数据
            session_id = session_name
            
            # 初始化会话存储（如果尚未初始化）
            if not hasattr(self, 'sessions'):
                self.sessions = {}
                self.current_session_id = "default"
                # 将当前上下文保存为默认会话
                self.sessions["default"] = {
                    "context_window": list(self.context_window),
                    "character_memory": self.character_memory.copy(),
                    "emotion_history": list(self.emotion_history),
                    "scene_context": self.scene_context,
                    "current_scene_context": self.current_scene_context.copy(),
                    "stats": self.stats.copy(),
                    "created_at": time.time(),
                    "last_active": time.time()
                }
            
            # 检查会话是否已存在
            if session_id in self.sessions:
                logger.warning(f"会话 '{session_id}' 已存在，将被覆盖")
            
            # 创建新会话（初始为空）
            self.sessions[session_id] = {
                "context_window": [],
                "character_memory": {},
                "emotion_history": [],
                "scene_context": None,
                "current_scene_context": {
                    "location": None,
                    "time_period": None,
                    "atmosphere": None,
                    "participants": set()
                },
                "stats": {
                    "total_segments_processed": 0,
                    "dialogue_segments": 0,
                    "narration_segments": 0,
                    "unique_speakers": 0,
                    "context_hits": 0,
                    "last_update_time": time.time()
                },
                "created_at": time.time(),
                "last_active": time.time()
            }
            
            logger.info(f"创建会话 '{session_id}' 成功")
            return session_id
        except Exception as e:
            logger.error(f"创建会话失败: {e}")
            raise
    
    def switch_session(self, session_id: str) -> bool:
        """
        切换到指定会话
        
        Args:
            session_id: 会话ID
            
        Returns:
            bool: 是否切换成功
        """
        try:
            # 检查会话存储是否初始化
            if not hasattr(self, 'sessions'):
                logger.warning("会话存储尚未初始化，初始化默认会话")
                self.sessions = {}
                self.current_session_id = "default"
                self.sessions["default"] = {
                    "context_window": list(self.context_window),
                    "character_memory": self.character_memory.copy(),
                    "emotion_history": list(self.emotion_history),
                    "scene_context": self.scene_context,
                    "current_scene_context": self.current_scene_context.copy(),
                    "stats": self.stats.copy(),
                    "created_at": time.time(),
                    "last_active": time.time()
                }
            
            # 检查会话是否存在
            if session_id not in self.sessions:
                logger.error(f"会话 '{session_id}' 不存在")
                return False
            
            # 保存当前会话状态
            current_id = getattr(self, 'current_session_id', "default")
            self.sessions[current_id] = {
                "context_window": list(self.context_window),
                "character_memory": self.character_memory.copy(),
                "emotion_history": list(self.emotion_history),
                "scene_context": self.scene_context,
                "current_scene_context": self.current_scene_context.copy(),
                "stats": self.stats.copy(),
                "created_at": self.sessions[current_id].get("created_at", time.time()) if current_id in self.sessions else time.time(),
                "last_active": time.time()
            }
            
            # 加载目标会话状态
            session_data = self.sessions[session_id]
            self.context_window.clear()
            for entry in session_data["context_window"]:
                self.context_window.append(entry)
            self.character_memory = session_data["character_memory"].copy()
            self.emotion_history.clear()
            for emotion in session_data["emotion_history"]:
                self.emotion_history.append(emotion)
            self.scene_context = session_data["scene_context"]
            self.current_scene_context = session_data["current_scene_context"].copy()
            self.stats = session_data["stats"].copy()
            
            # 更新当前会话ID和活动时间
            self.current_session_id = session_id
            self.sessions[session_id]["last_active"] = time.time()
            
            logger.info(f"切换到会话 '{session_id}' 成功")
            return True
        except Exception as e:
            logger.error(f"切换会话失败: {e}")
            return False
    
    def delete_session(self, session_id: str) -> bool:
        """
        删除指定会话
        
        Args:
            session_id: 会话ID
            
        Returns:
            bool: 是否删除成功
        """
        try:
            # 检查会话存储是否初始化
            if not hasattr(self, 'sessions') or session_id not in self.sessions:
                logger.error(f"会话 '{session_id}' 不存在")
                return False
            
            # 不允许删除默认会话
            if session_id == "default":
                logger.error("不能删除默认会话")
                return False
            
            # 如果要删除当前会话，先切换到默认会话
            if session_id == getattr(self, 'current_session_id', None):
                self.switch_session("default")
            
            # 删除会话
            del self.sessions[session_id]
            
            logger.info(f"删除会话 '{session_id}' 成功")
            return True
        except Exception as e:
            logger.error(f"删除会话失败: {e}")
            return False
    
    def get_sessions(self, with_details: bool = False) -> List[Union[str, Dict]]:
        """
        获取所有会话ID列表，支持返回详细信息
        
        Args:
            with_details: 是否返回详细信息，如果为True则返回字典格式
            
        Returns:
            List[Union[str, Dict]]: 会话列表，如果with_details为True则包含详细信息
        """
        try:
            # 检查会话存储是否初始化
            if not hasattr(self, 'sessions'):
                logger.warning("会话存储尚未初始化，初始化默认会话")
                self.sessions = {}
                self.current_session_id = "default"
                self.sessions["default"] = {
                    "context_window": list(self.context_window),
                    "character_memory": self.character_memory.copy(),
                    "emotion_history": list(self.emotion_history),
                    "scene_context": self.scene_context,
                    "current_scene_context": self.current_scene_context.copy(),
                    "stats": self.stats.copy(),
                    "created_at": time.time(),
                    "last_active": time.time()
                }
            
            if with_details:
                # 返回带详细信息的会话列表
                result = []
                current_id = self.get_current_session_id()
                
                for session_id, session_data in self.sessions.items():
                    session_info = {
                        "id": session_id,
                        "name": session_id,  # 可以从元数据中获取更友好的名称
                        "is_current": session_id == current_id,
                        "created_at": session_data.get("created_at", time.time()),
                        "last_used": session_data.get("last_active", time.time()),
                        "segments_count": len(session_data.get("context_window", [])),
                        "speakers_count": len(session_data.get("character_memory", {}))
                    }
                    result.append(session_info)
                
                return result
            else:
                # 返回简单的会话ID列表
                return list(self.sessions.keys())
        except Exception as e:
            logger.error(f"获取会话列表失败: {e}")
            if with_details:
                return [{"id": "default", "name": "默认会话", "is_current": True, 
                         "created_at": time.time(), "last_used": time.time(),
                         "segments_count": 0, "speakers_count": 0}]
            else:
                return ["default"]
    
    def get_current_session_id(self) -> str:
        """
        获取当前会话ID
        
        Returns:
            str: 当前会话ID
        """
        return getattr(self, 'current_session_id', "default")