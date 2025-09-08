# -*- coding: utf-8 -*-
"""
增强的基于规则的文本分析器
支持voice_map.json角色名智能匹配，提升说话人识别准确率
"""

import re
import time
import json
import os
from typing import List, Dict, Any, Optional, Tuple, Set
from pathlib import Path
from tts_server.core.data_models import TextSegment, SegmentType, EmotionType, ContextInfo, AnalysisResult
from tts_server.core.analysis_strategies import BaseAnalyzer, AnalyzerCapability
from tts_server.logger_config import get_logger

logger = get_logger("tts_server.enhanced_rule_analyzer")


class VoiceMapSpeakerRecognizer:
    """基于voice_map.json的智能说话人识别器"""
    
    def __init__(self, voice_map_path: str = None):
        self.logger = get_logger("tts_server.enhanced_rule_analyzer.voice_map")
        
        # 加载voice_map.json
        self.voice_map_path = voice_map_path or self._get_default_voice_map_path()
        self.known_speakers = self._load_known_speakers()
        
        logger.info(f"已加载{len(self.known_speakers)}个已知角色: {list(self.known_speakers)[:10]}")
        
        # 基础说话人模式
        self.base_patterns = [
            r'([\u4e00-\u9fa5]{2,4})(?:说道|回答道|问道|答道|叫道|喊道|笑道|哭道|怒道|惊道|叹道|接着说|继续说|说|道|问|答|叫|喊|笑|哭|叹|怒|惊)[:：]',
            r'([\u4e00-\u9fa5]{2,4})[:：]',
            r'"[^"]*"([\u4e00-\u9fa5]{2,4})(?:说道|问道|答道|说)[。！？\.]',
        ]
        
        self.compiled_base_patterns = [re.compile(pattern) for pattern in self.base_patterns]
        
        # 为每个已知角色生成专用模式
        self.speaker_specific_patterns = self._generate_speaker_patterns()
        
    def _get_default_voice_map_path(self) -> str:
        """获取默认voice_map.json路径"""
        config_dir = Path(__file__).parent.parent / "config"
        return str(config_dir / "voice_map.json")
        
    def _load_known_speakers(self) -> Set[str]:
        """从voice_map.json加载已知角色名"""
        try:
            if not os.path.exists(self.voice_map_path):
                logger.warning(f"voice_map.json不存在: {self.voice_map_path}")
                return set()
                
            with open(self.voice_map_path, 'r', encoding='utf-8') as f:
                voice_map = json.load(f)
                
            # 提取所有角色名（排除特殊键）
            speakers = set()
            special_keys = {'default', 'narration', 'unknown', 'None', 'test', '...'}
            
            for key in voice_map.keys():
                if key not in special_keys and len(key) >= 2:
                    speakers.add(key)
                    
            return speakers
            
        except Exception as e:
            logger.error(f"加载voice_map.json失败: {e}")
            return set()
    
    def _generate_speaker_patterns(self) -> List[re.Pattern]:
        """为已知角色生成专用匹配模式"""
        patterns = []
        
        for speaker in self.known_speakers:
            # 转义特殊字符
            escaped_speaker = re.escape(speaker)
            
            # 生成多种匹配模式
            speaker_patterns = [
                f'({escaped_speaker})(?:说道|问道|答道|叫道|喊道|说|道|问|答)[:：]',
                f'({escaped_speaker})[:：]',
                f'"[^"]*"({escaped_speaker})(?:说道|问道|答道|说)[。！？\\.]',
                f'({escaped_speaker})(?:激动地|愤怒地|平静地|冷静地|大声|小声|轻声)(?:说|道|问|答)[:：]',
            ]
            
            for pattern in speaker_patterns:
                try:
                    patterns.append(re.compile(pattern))
                except re.error as e:
                    logger.warning(f"角色{speaker}的模式编译失败: {e}")
        
        logger.info(f"为{len(self.known_speakers)}个角色生成了{len(patterns)}个专用匹配模式")
        return patterns
    
    def find_speakers_in_text(self, text: str) -> List[Tuple[str, int, int, float]]:
        """
        在文本中查找说话人
        Returns: List[Tuple[speaker_name, start_pos, end_pos, confidence]]
        """
        matches = []
        
        # 1. 优先使用已知角色的专用模式（高置信度）
        for pattern in self.speaker_specific_patterns:
            for match in pattern.finditer(text):
                speaker = match.group(1)
                if speaker in self.known_speakers:
                    matches.append((speaker, match.start(), match.end(), 0.9))
                    
        # 2. 使用基础模式查找其他可能的说话人（中等置信度）
        for pattern in self.compiled_base_patterns:
            for match in pattern.finditer(text):
                speaker = match.group(1)
                # 检查是否已被高置信度匹配覆盖
                is_covered = any(
                    existing[1] <= match.start() <= existing[2] 
                    for existing in matches if existing[3] > 0.8
                )
                if not is_covered and len(speaker) >= 2:
                    # 根据是否在voice_map中调整置信度
                    confidence = 0.7 if speaker in self.known_speakers else 0.5
                    matches.append((speaker, match.start(), match.end(), confidence))
        
        # 3. 按位置排序并去重
        matches.sort(key=lambda x: x[1])  # 按start_pos排序
        
        # 去重：保留置信度最高的匹配
        deduplicated = []
        for match in matches:
            is_duplicate = any(
                abs(existing[1] - match[1]) < 10 and existing[0] == match[0]
                for existing in deduplicated
            )
            if not is_duplicate:
                deduplicated.append(match)
        
        logger.debug(f"文本中找到{len(deduplicated)}个说话人: {[m[0] for m in deduplicated]}")
        return deduplicated
    
    def reload_voice_map(self):
        """重新加载voice_map.json"""
        old_count = len(self.known_speakers)
        self.known_speakers = self._load_known_speakers()
        self.speaker_specific_patterns = self._generate_speaker_patterns()
        new_count = len(self.known_speakers)
        logger.info(f"voice_map重新加载完成: {old_count} -> {new_count}个角色")


class EnhancedRuleBasedAnalyzer(BaseAnalyzer):
    """增强的基于规则的文本分析器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config or {})
        self.config = config or {}
        self.logger = get_logger("tts_server.enhanced_rule_analyzer")
        
        # 初始化智能说话人识别器
        voice_map_path = self.config.get('voice_map_path')
        self.speaker_recognizer = VoiceMapSpeakerRecognizer(voice_map_path)
        
        # 情感分析相关
        self.emotion_patterns = self._compile_emotion_patterns()
        
        # 统计信息
        self.stats = {
            "total_analyzed": 0,
            "speakers_found": 0,
            "emotions_detected": 0,
            "voice_map_matches": 0  # 新增：voice_map匹配次数
        }
        
        self.capabilities = {
            AnalyzerCapability.SPEAKER_DETECTION,
            AnalyzerCapability.EMOTION_DETECTION,
            AnalyzerCapability.FAST_PROCESSING,
            AnalyzerCapability.OFFLINE_MODE
        }
        
        logger.info("增强规则分析器初始化完成，支持voice_map智能匹配")
    
    def _compile_emotion_patterns(self) -> Dict[EmotionType, List[re.Pattern]]:
        """编译情感识别模式"""
        emotion_keywords = {
            EmotionType.HAPPY: ["高兴", "开心", "快乐", "兴奋", "激动", "笑", "哈哈", "嘿嘿"],
            EmotionType.ANGRY: ["愤怒", "生气", "怒", "愤慨", "暴怒", "咆哮", "怒吼"],
            EmotionType.SAD: ["伤心", "难过", "悲伤", "痛苦", "哭", "流泪", "哽咽"],
            EmotionType.SURPRISED: ["惊讶", "震惊", "吃惊", "惊呆", "目瞪口呆"],
            EmotionType.CALM: ["平静", "冷静", "淡定", "从容", "镇定"],
        }
        
        patterns = {}
        for emotion, keywords in emotion_keywords.items():
            patterns[emotion] = [
                re.compile(f'({"|".join(keywords)})[地的]?(?:说|道|问|答|叫|喊)'),
                re.compile(f'(?:说|道|问|答|叫|喊)[^，。！？]*({"|".join(keywords)})')
            ]
        
        return patterns
    
    async def analyze_segments(self, segments: List[TextSegment], context: Optional[ContextInfo] = None) -> AnalysisResult:
        """分析文本段落"""
        start_time = time.time()
        analyzed_segments = []
        
        for segment in segments:
            analyzed_segment = await self._analyze_single_segment(segment, context)
            analyzed_segments.append(analyzed_segment)
        
        analysis_time = time.time() - start_time
        self.stats["total_analyzed"] += len(segments)
        
        return AnalysisResult(
            segments=analyzed_segments,
            success_rate=1.0,  # 规则分析器总是成功
            analysis_time=analysis_time,
            strategy_used="enhanced_rule_based",
            confidence_score=0.8,  # 规则分析器中等置信度
            metadata={
                "analyzer_type": "enhanced_rule_based",
                "voice_map_enabled": True,
                "known_speakers_count": len(self.speaker_recognizer.known_speakers),
                "stats": self.stats.copy()
            }
        )
    
    async def _analyze_single_segment(self, segment: TextSegment, context: Optional[ContextInfo] = None) -> TextSegment:
        """分析单个文本段落"""
        text = segment.text
        
        # 1. 说话人识别（优先使用voice_map）
        speaker_matches = self.speaker_recognizer.find_speakers_in_text(text)
        
        if speaker_matches:
            # 选择置信度最高的匹配
            best_match = max(speaker_matches, key=lambda x: x[3])
            speaker_name, _, _, confidence = best_match
            
            if confidence >= 0.7:  # 高置信度匹配
                segment.speaker = speaker_name
                if speaker_name in self.speaker_recognizer.known_speakers:
                    self.stats["voice_map_matches"] += 1
                self.stats["speakers_found"] += 1
            else:
                segment.speaker = "unknown"
        else:
            segment.speaker = "unknown"
        
        # 2. 情感分析
        detected_emotion = self._detect_emotion(text)
        if detected_emotion:
            segment.emotion = detected_emotion
            self.stats["emotions_detected"] += 1
        
        # 3. 设置段落类型
        if segment.speaker != "unknown":
            segment.segment_type = SegmentType.DIALOGUE
        else:
            segment.segment_type = SegmentType.NARRATION
        
        return segment
    
    def _detect_emotion(self, text: str) -> Optional[EmotionType]:
        """检测文本情感"""
        for emotion, patterns in self.emotion_patterns.items():
            for pattern in patterns:
                if pattern.search(text):
                    return emotion
        return None
    
    async def is_available(self) -> bool:
        """检查分析器是否可用"""
        return True  # 规则分析器总是可用
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            **self.stats,
            "voice_map_coverage": len(self.speaker_recognizer.known_speakers),
            "success_rate": 1.0
        }
    
    def reload_voice_map(self):
        """重新加载voice_map配置"""
        self.speaker_recognizer.reload_voice_map()
        logger.info("voice_map配置已重新加载")


# 保持向后兼容
class RuleBasedAnalyzer(EnhancedRuleBasedAnalyzer):
    """向后兼容的规则分析器别名"""
    pass