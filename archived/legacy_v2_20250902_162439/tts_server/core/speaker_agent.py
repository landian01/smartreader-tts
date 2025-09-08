# -*- coding: utf-8 -*-
"""
说话人识别智能体
专门负责从对话文本中识别说话人，并映射到音色ID
支持新角色的智能语音分配
"""

import json
import time
from typing import Optional, Dict
from tts_server.logger_config import get_logger
from tts_server.core.data_models import TextSegment
from tts_server.debug.events import SpeakerRecognitionEvent, PerformanceEvent, ErrorDetailEvent
from tts_server.debug.websocket_manager import DebugWebSocketManager

# 导入智能语音分配器
try:
    from tts_server.core.smart_voice_allocator import SmartVoiceAllocator
    SMART_ALLOCATOR_AVAILABLE = True
except ImportError as e:
    logger.warning(f"智能语音分配器不可用: {e}")
    SMART_ALLOCATOR_AVAILABLE = False

logger = get_logger("tts_server.speaker_agent")

class SpeakerAgent:
    """说话人代理类 - 负责从说话人名称到声音模型的灵活映射。"""
    
    def __init__(self, voice_map_path: Optional[str] = None):
        """初始化说话人代理。

        Args:
            voice_map_path (Optional[str]): 声音映射文件路径。
        """
        self.voice_map_path = voice_map_path
        self.character_map: Dict[str, dict] = {}
        self.role_map: Dict[str, dict] = {}
        self.default_voice: Optional[dict] = None
        
        # === 智能语音分配器 ===
        self.smart_allocator = None
        if SMART_ALLOCATOR_AVAILABLE and voice_map_path:
            try:
                self.smart_allocator = SmartVoiceAllocator(voice_map_path)
                logger.info("智能语音分配器初始化成功")
            except Exception as e:
                logger.warning(f"智能语音分配器初始化失败: {e}")
                self.smart_allocator = None
        
        # === 调试事件系统 ===
        self.debug_manager = DebugWebSocketManager()
        self._current_session_id = 'default'
        
        # === 新角色检测统计 ===
        self.new_speakers_detected = set()
        self.voice_allocation_stats = {
            "total_allocations": 0,
            "successful_allocations": 0,
            "failed_allocations": 0
        }
        
        if voice_map_path:
            self._load_voice_map()
    
    def set_debug_session(self, session_id: str):
        """设置当前调试会话ID"""
        self._current_session_id = session_id
    
    def _load_voice_map(self):
        """加载并处理声音映射文件，支持角色、别名和角色类型。"""
        try:
            logger.debug(f"尝试加载声音映射文件: {self.voice_map_path}")
            with open(self.voice_map_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 处理角色映射，包括别名
            self.character_map = {}
            
            # 支持新的扁平格式（如果没有'characters'字段，直接使用根级键值）
            if 'characters' in data and isinstance(data['characters'], dict):
                # 原有的嵌套格式
                for name, details in data['characters'].items():
                    # 主名
                    self.character_map[name] = details
                    # 别名
                    if 'aliases' in details and isinstance(details['aliases'], list):
                        for alias in details['aliases']:
                            self.character_map[alias] = details
            else:
                # 扁平格式：直接将所有根级键值作为角色映射
                for name, details in data.items():
                    if isinstance(details, dict) and 'model' in details:
                        self.character_map[name] = details
            
            # 处理角色类型映射
            self.role_map = data.get('roles', {})
            
            # 处理默认声音（扁平格式优先）
            self.default_voice = data.get('default') or self.character_map.get('default')

            logger.info(f"声音映射文件 '{self.voice_map_path}' 加载成功.")
            logger.debug(f"加载了 {len(self.character_map)} 个角色/别名映射, {len(self.role_map)} 个角色类型映射.")

        except FileNotFoundError:
            logger.error(f"声音映射文件未找到: {self.voice_map_path}")
        except json.JSONDecodeError:
            logger.error(f"解析声音映射文件失败: {self.voice_map_path}")
        except Exception as e:
            logger.error(f"加载声音映射文件时发生未知错误: {e}")

    def get_voice_id(self, speaker: str) -> Optional[str]:
        """根据说话人名称获取声音模型ID，按 角色/别名 -> 角色类型 -> 默认 的顺序查找。

        Args:
            speaker (str): 说话人的名称或角色类型。

        Returns:
            Optional[str]: 匹配的声音模型ID，否则为None。
        """
        if not speaker:
            logger.warning("尝试获取声音ID时，说话人名称为空。")
            return None

        details = self.get_speaker_details(speaker)
        if details and 'model' in details:
            logger.debug(f"为 '{speaker}' 找到声音ID: {details['model']}")
            return details['model']
        
        logger.warning(f"无法为 '{speaker}' 找到任何匹配的声音ID。")
        return None

    def get_speaker_details(self, speaker: str) -> Optional[dict]:
        """根据说话人名称获取完整的详细信息，按 角色/别名 -> 角色类型 -> 默认 的顺序查找。

        Args:
            speaker (str): 说话人的名称或角色类型。

        Returns:
            Optional[dict]: 匹配的说话人详细信息字典，否则为None。
        """
        if not speaker:
            return None

        # 1. 在角色/别名映射中查找
        if speaker in self.character_map:
            logger.debug(f"在角色映射中找到 '{speaker}'。")
            return self.character_map[speaker]

        # 2. 在角色类型映射中查找
        if speaker in self.role_map:
            logger.debug(f"'{speaker}' 未在角色映射中找到，但在角色类型映射中找到。")
            return self.role_map[speaker]

        # 3. 回退到默认声音
        if self.default_voice:
            logger.debug(f"'{speaker}' 未找到匹配，使用默认声音。")
            return self.default_voice
            
        return None

    async def assign_voice_id(self, segment: TextSegment) -> TextSegment:
        """为文本片段分配声音ID。

        Args:
            segment (TextSegment): 文本片段对象。

        Returns:
            TextSegment: 更新了 'voice_id' 属性的文本片段对象。
        """
        start_time = time.time()
        original_speaker = segment.speaker
        
        try:
            if segment.speaker:
                voice_id = self.get_voice_id(segment.speaker)
                segment.voice_id = voice_id
                recognition_method = "character_mapping"
            else:
                # 为旁白也尝试获取默认声音
                voice_id = self.get_voice_id('narration')
                segment.voice_id = voice_id
                recognition_method = "default_narration"
            
            processing_time = time.time() - start_time
            
            # 推送角色识别事件
            recognition_event = SpeakerRecognitionEvent(
                session_id=self._current_session_id,
                input_text=segment.text,
                recognized_speaker=segment.speaker or "narration",
                confidence=1.0 if segment.speaker else 0.5,
                recognition_method=recognition_method,
                duration_ms=processing_time * 1000
            )
            await self.debug_manager.push_event(recognition_event)
            
            # 推送性能指标事件
            perf_event = PerformanceEvent(
                session_id=self._current_session_id,
                operation_name="speaker_voice_assignment",
                duration_ms=processing_time * 1000
            )
            await self.debug_manager.push_event(perf_event)
            
            return segment
            
        except Exception as e:
            # 推送错误事件
            error_event = ErrorDetailEvent(
                session_id=self._current_session_id,
                error_type=type(e).__name__,
                error_message=str(e),
                error_location="SpeakerAgent.assign_voice_id",
                context_data={
                    "original_speaker": original_speaker,
                    "segment_text": segment.text[:100]
                }
            )
            await self.debug_manager.push_event(error_event)
            raise
