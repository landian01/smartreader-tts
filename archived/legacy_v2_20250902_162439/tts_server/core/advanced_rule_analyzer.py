# -*- coding: utf-8 -*-
"""
高级规则分析器 - 基于参考代码优化
融合JavaScript规则引擎的核心思路，实现更准确的说话人识别
"""

import re
import json
import time
from typing import List, Dict, Any, Optional, Tuple, Set
from pathlib import Path
from tts_server.core.data_models import TextSegment, SegmentType, EmotionType, ContextInfo, AnalysisResult
from tts_server.core.analysis_strategies import BaseAnalyzer, AnalyzerCapability
from tts_server.logger_config import (
    get_logger, get_structured_logger, log_structured, log_performance_structured,
    log_process_status, log_error_structured, performance_monitor,
    create_request_context, LogCategory
)

logger = get_logger("tts_server.advanced_rule_analyzer")


class AdvancedSpeakerRecognizer:
    """高级说话人识别器 - 基于参考代码的思路"""
    
    def __init__(self, voice_map_path: str = None):
        self.logger = get_logger("tts_server.advanced_rule_analyzer.speaker")
        
        # 加载voice_map.json
        self.voice_map_path = voice_map_path or self._get_default_voice_map_path()
        self.known_speakers = self._load_known_speakers()
        
        # 历史对话记录（参考JS代码思路）
        self.dialogue_history = []
        self.max_history_size = 10
        
        # 预定义角色模式（类似JS代码中的角色规则）
        self.speaker_patterns = self._build_speaker_patterns()
        
        logger.info(f"高级规则分析器初始化完成，已知角色: {len(self.known_speakers)}个")
    
    def _get_default_voice_map_path(self) -> str:
        config_dir = Path(__file__).parent.parent / "config"
        return str(config_dir / "voice_map.json")
    
    def _load_known_speakers(self) -> Set[str]:
        """加载已知角色名"""
        try:
            if not Path(self.voice_map_path).exists():
                return set()
            
            with open(self.voice_map_path, 'r', encoding='utf-8') as f:
                voice_map = json.load(f)
            
            speakers = set()
            special_keys = {'default', 'narration', 'unknown', 'None', 'test', '...'}
            
            for key in voice_map.keys():
                if key not in special_keys and len(key) >= 2:
                    speakers.add(key)
            
            return speakers
        except Exception as e:
            logger.error(f"加载voice_map失败: {e}")
            return set()
    
    def _build_speaker_patterns(self) -> List[Dict]:
        """构建说话人匹配模式"""
        patterns = []
        
        # 1. 已知角色的精确匹配（最高优先级）
        for speaker in self.known_speakers:
            escaped_speaker = re.escape(speaker)
            patterns.append({
                'pattern': re.compile(f'({escaped_speaker})(?:说道|问道|答道|叫道|喊道|说|道|问|答)[:：]'),
                'speaker': speaker,
                'confidence': 0.9,
                'type': 'exact_known'
            })
            patterns.append({
                'pattern': re.compile(f'({escaped_speaker})[:：]'),
                'speaker': speaker, 
                'confidence': 0.85,
                'type': 'exact_known'
            })
        
        # 参考JavaScript代码的精确匹配逻辑
        # 1. 优先匹配voice_map中的已知角色（最高优先级）
        voice_map_patterns = []
        for speaker in sorted(self.known_speakers, key=len, reverse=True):  # 长名称优先
            if len(speaker) >= 2:  # 至少2个字符的角色名
                # 为每个已知角色创建精确匹配模式
                escaped_speaker = re.escape(speaker)
                voice_map_patterns.extend([
                    {
                        'pattern': re.compile(rf'({escaped_speaker})(?:说道|回答道|问道|答道|叫道|喊道|笑道|哭道|怒道|惊道|叹道)[:：]'),
                        'confidence': 0.95,  # 已知角色高置信度
                        'type': 'voice_map_exact'
                    },
                    {
                        'pattern': re.compile(rf'({escaped_speaker})(?:激动地|愤怒地|平静地|冷静地|大声|小声|轻声|温柔地|严肃地|摊手|点头|摇头|皱眉)(?:说|道|问|答|笑道)[:：]'),
                        'confidence': 0.90,  # 已知角色+动作描述
                        'type': 'voice_map_action'
                    },
                    {
                        'pattern': re.compile(rf'({escaped_speaker})[:：]'),
                        'confidence': 0.85,  # 已知角色简单冒号
                        'type': 'voice_map_simple'
                    }
                ])
        
        patterns.extend(voice_map_patterns)
        
        # 2. 通用识别模式（但严格限制长度，避免匹配动作描述）
        generic_patterns = [
            # 严格限制为2-3个字符，避免匹配到"关兴摊手"这样的长串
            (r'([\u4e00-\u9fa5]{2})(?:说道|问道|答道|叫道|喊道|笑道|哭道|怒道|惊道|叹道)[:：]', 0.75),
            # 简单冒号模式（更严格）
            (r'([\u4e00-\u9fa5]{2})[:：]', 0.5),
            # 后置说话人模式
            (r'"[^"]*"([\u4e00-\u9fa5]{2,3})(?:说道|问道|答道|说)[。！？\.]', 0.6),
        ]
        
        for pattern_str, confidence in generic_patterns:
            patterns.append({
                'pattern': re.compile(pattern_str),
                'confidence': confidence,
                'type': 'generic'
            })
        
        # 3. 基于JavaScript参考代码的全面排除词汇集合
        self.excluded_words = {
            # 动作描述词（防止"关兴摊手"中的"摊手"被识别）
            '摊手', '点头', '摇头', '皱眉', '挥手', '拍手', '鼓掌', '叹气', '深呼吸',
            '起身', '坐下', '站起', '蹲下', '跪下', '趴下', '躺下', '转身', '回头',
            '走向', '跑向', '冲向', '奔向', '靠近', '远离', '停下', '前进', '后退',
            
            # 说话方式词（防止误匹配）
            '大声', '小声', '轻声', '高声', '低声', '悄声', '窃窃', '喃喃', '嘟囔',
            '激动', '愤怒', '平静', '冷静', '温柔', '严肃', '紧张', '放松', '兴奋',
            
            # 时间连接词
            '然后', '接着', '随后', '之后', '后来', '最后', '终于', '忽然', '突然',
            '刚才', '现在', '马上', '立刻', '顿时', '瞬间', '片刻', '一会', '不久',
            
            # 逻辑连接词
            '但是', '然而', '不过', '可是', '而且', '并且', '或者', '还是', '因此',
            '所以', '于是', '因为', '由于', '既然', '虽然', '尽管', '无论', '不管',
            
            # 声音相关词
            '声音', '话音', '语音', '音调', '语调', '口音', '嗓音', '音色', '回音',
            '噪音', '杂音', '笑声', '哭声', '叹声', '呻吟', '咆哮', '呐喊', '尖叫',
            
            # 地点时间词
            '时候', '地方', '位置', '方向', '左边', '右边', '前面', '后面', '上面', '下面',
            '东边', '西边', '南边', '北边', '这里', '那里', '哪里', '何处', '远处', '近处',
            
            # 程度副词
            '很是', '十分', '非常', '特别', '格外', '相当', '颇为', '极为', '异常',
            '稍微', '略微', '有点', '一些', '一点', '些许', '几分', '多少', '何等',
            
            # 其他容易误匹配的词
            '样子', '模样', '神情', '表情', '脸色', '神色', '眼神', '目光', '视线',
            '心里', '心中', '脑中', '想到', '觉得', '感到', '意识', '发现', '注意'
        }
        
        return patterns
    
    def analyze_text_structure(self, text: str) -> Dict[str, Any]:
        """分析文本结构（参考JS代码的textStructure逻辑）"""
        # 简单的对话/叙述结构识别
        dialogue_markers = ['"', '"', ':', '：']
        structure = ""
        
        # 按句子分割并分析
        sentences = re.split(r'[。！？.!?]', text)
        
        for sentence in sentences:
            if not sentence.strip():
                continue
                
            has_dialogue = any(marker in sentence for marker in dialogue_markers)
            if has_dialogue:
                structure += "d"  # dialogue
            else:
                structure += "n"  # narration
        
        return {
            'structure': structure,
            'sentence_count': len([s for s in sentences if s.strip()]),
            'has_dialogue': 'd' in structure,
            'has_narration': 'n' in structure
        }
    
    def extract_speaker_from_previous_narration(self, segments: List[TextSegment], current_index: int) -> Optional[str]:
        """
        从前文旁白中提取说话人信息
        用于处理nd结构：前面的旁白包含说话人，后面的对话需要继承该说话人
        """
        if current_index <= 0:
            return None
        
        # 向前搜索最近的旁白片段（最多搜索3个片段，避免过度搜索）
        search_limit = min(3, current_index)
        for i in range(1, search_limit + 1):
            prev_index = current_index - i
            if prev_index >= 0 and prev_index < len(segments):
                prev_segment = segments[prev_index]
                
                # 只从旁白中提取说话人信息
                if prev_segment.type == SegmentType.NARRATION:
                    speaker = self.extract_speaker_from_narration(prev_segment.text)
                    if speaker:
                        # 使用结构化日志记录成功提取
                        structured_logger = get_structured_logger("structured")
                        log_structured(
                            structured_logger, LogCategory.PROCESS.value,
                            "speaker_extraction", "completed", 
                            "从前文旁白提取说话人成功", {
                                "extracted_speaker": speaker,
                                "source_text_preview": prev_segment.text[:30] + "...",
                                "search_distance": i,
                                "current_index": current_index,
                                "prev_index": prev_index
                            }
                        )
                        logger.info(f"从前文旁白提取说话人: '{speaker}' <- '{prev_segment.text[:30]}...'")
                        return speaker
                        
                # 如果遇到对话片段，停止搜索（避免跨对话查找）
                elif prev_segment.type == SegmentType.DIALOGUE:
                    break
        
        return None
        
    def extract_speaker_from_narration(self, text: str) -> Optional[str]:
        """
        从旁白中智能提取说话人 - 简洁高效的voice_map匹配
        优先匹配已知角色，无法匹配的复杂情况留给LLM处理
        """
        if not text or len(text.strip()) < 3:
            return None
        
        # 核心逻辑：只处理voice_map中的已知角色
        # 按长度降序排序，确保长角色名优先匹配，避免短名称误匹配
        candidate_matches = []
        
        for speaker in sorted(self.known_speakers, key=len, reverse=True):
            if len(speaker) >= 2:
                # 直接冒号匹配：角色名 + 冒号（最高优先级）
                colon_match = re.search(rf'{re.escape(speaker)}[:：]', text)
                if colon_match:
                    candidate_matches.append((speaker, colon_match.start(), 'colon'))
                    
                # 说话动词匹配：角色名 + 各种说话词汇
                # 允许角色名和说话词之间有适度的文本（限制在50个字符内避免过度匹配）
                speech_pattern = rf'{re.escape(speaker)}.{{0,50}}?(?:说道|问道|答道|叫道|喊道|笑道|道|说|问|答)[:：]?'
                speech_match = re.search(speech_pattern, text)
                if speech_match:
                    candidate_matches.append((speaker, speech_match.start(), 'speech'))
        
        if not candidate_matches:
            return None
            
        # 选择匹配策略：
        # 1. 优先选择冒号匹配
        # 2. 其次选择出现位置最靠前的匹配（避免后续动作词干扰）
        # 3. 最后选择角色名最长的匹配
        colon_matches = [m for m in candidate_matches if m[2] == 'colon']
        if colon_matches:
            return min(colon_matches, key=lambda x: x[1])[0]
            
        speech_matches = [m for m in candidate_matches if m[2] == 'speech']
        if speech_matches:
            # 选择位置最靠前的匹配
            best_match = min(speech_matches, key=lambda x: x[1])
            return best_match[0]
        
        return None
    
    def find_speakers_with_context(self, text: str, context: Optional[ContextInfo] = None) -> List[Tuple[str, float, str]]:
        """使用上下文信息查找说话人（增强版：支持已知角色+新角色检测）"""
        matches = []
        
        # 第一步：智能提取已知角色
        intelligent_speaker = self.extract_speaker_from_narration(text)
        if intelligent_speaker:
            # 计算置信度
            confidence = 0.85  # 基础置信度
            if intelligent_speaker in self.known_speakers:
                confidence = min(confidence + 0.1, 1.0)  # 已知角色加分
            if self._is_in_dialogue_history(intelligent_speaker):
                confidence = min(confidence + 0.05, 1.0)  # 历史记录加分
            
            matches.append((intelligent_speaker, confidence, 'voice_map_match'))
            logger.info(f"✅ voice_map匹配角色: '{intelligent_speaker}' (置信度: {confidence:.2f})")
            return matches  # 找到已知角色就直接返回
        
        # 第二步：新角色检测（如果没找到已知角色）
        detected_new_speaker = self._detect_potential_new_speaker(text)
        if detected_new_speaker:
            # 新角色的置信度设置稍低，便于LLM进一步确认
            new_speaker_confidence = 0.70
            matches.append((detected_new_speaker, new_speaker_confidence, 'new_speaker_detected'))
            
            # 记录新角色检测事件
            logger.info(f"🆕 检测到新角色: '{detected_new_speaker}' (置信度: {new_speaker_confidence:.2f})")
            
            # 自动处理新角色
            self._handle_new_speaker(detected_new_speaker, text)
            return matches
        
        # 第三步：如果既没有已知角色也没检测到新角色，返回空让LLM处理
        logger.debug(f"未在文本中检测到任何角色，文本: '{text[:50]}...'")
        return matches
    
    def _is_in_dialogue_history(self, speaker: str) -> bool:
        """检查角色是否在对话历史中"""
        return any(h.get('speaker') == speaker for h in self.dialogue_history[-5:])
    
    def update_dialogue_history(self, speaker: str, text: str):
        """更新对话历史（参考JS代码思路）"""
        self.dialogue_history.append({
            'speaker': speaker,
            'text': text[:50],  # 只保存前50字符
            'timestamp': time.time()
        })
        
        # 维护历史大小
        if len(self.dialogue_history) > self.max_history_size:
            self.dialogue_history.pop(0)
    
    def get_fallback_speaker(self, text: str) -> str:
        """获取降级的说话人（增强版 - 支持新角色检测）"""
        # 1. 尝试检测可能的新角色名
        detected_new_speaker = self._detect_potential_new_speaker(text)
        if detected_new_speaker:
            self.logger.info(f"检测到疑似新角色: '{detected_new_speaker}' 在文本: '{text[:30]}...'")
            # 将新角色添加到临时speakers列表中
            self._handle_new_speaker(detected_new_speaker, text)
            return detected_new_speaker
        
        # 2. 使用最近的对话角色
        if self.dialogue_history:
            recent_speaker = self.dialogue_history[-1]['speaker']
            if recent_speaker != 'unknown':
                return recent_speaker
        
        # 3. 基于文本特征推测
        if any(word in text for word in ['男', '他', '先生', '哥', '弟']):
            return '男性角色'
        elif any(word in text for word in ['女', '她', '小姐', '姐', '妹']):
            return '女性角色'
        
        return 'unknown'
    
    def _detect_potential_new_speaker(self, text: str) -> Optional[str]:
        """检测可能的新角色名（专门针对voicemap中没有的角色）"""
        # 新角色检测模式 - 更宽松但精确的匹配
        new_speaker_patterns = [
            # 2-4个中文字符 + 常见说话词汇
            r'([\u4e00-\u9fa5]{2,4})(?:说道|问道|答道|叫道|喊道|笑道|哭道|怒道|惊道|叹道)[:：]',
            # 2-4个中文字符 + 冒号（但要排除已知角色）
            r'([\u4e00-\u9fa5]{2,4})[:：]',
        ]
        
        for pattern_str in new_speaker_patterns:
            matches = re.finditer(pattern_str, text)
            for match in matches:
                candidate = match.group(1)
                
                # 排除已知角色（已经在voicemap中）
                if candidate in self.known_speakers:
                    continue
                
                # 排除常见的动作词和修饰词
                if candidate in self.excluded_words:
                    continue
                
                # 排除过于通用的词汇
                if self._is_generic_word(candidate):
                    continue
                
                # 检查是否符合角色名的特征
                if self._looks_like_character_name(candidate):
                    return candidate
        
        return None
    
    def _is_generic_word(self, word: str) -> bool:
        """判断是否为过于通用的词汇，不太可能是角色名"""
        generic_words = {
            '这个', '那个', '什么', '怎么', '为什么', '哪里', '谁的', '多少',
            '今天', '明天', '昨天', '现在', '以后', '之前', '时候', '地方',
            '东西', '事情', '问题', '情况', '结果', '原因', '方法', '机会'
        }
        return word in generic_words
    
    def _looks_like_character_name(self, word: str) -> bool:
        """判断是否像是角色名"""
        # 角色名通常的特征：
        # 1. 2-4个字符长度
        if not (2 <= len(word) <= 4):
            return False
        
        # 2. 包含常见的姓氏字符（提高角色名识别的准确性）
        common_surnames = {
            '李', '王', '张', '刘', '陈', '杨', '赵', '黄', '周', '吴', '徐', '孙',
            '马', '朱', '胡', '郭', '林', '何', '高', '梁', '郑', '罗', '宋', '谢',
            '唐', '韩', '冯', '于', '董', '萧', '程', '曹', '袁', '邓', '许', '傅',
            '沈', '曾', '彭', '吕', '苏', '卢', '蒋', '蔡', '贾', '丁', '魏', '薛',
            '叶', '阎', '余', '潘', '杜', '戴', '夏', '钟', '汪', '田', '任', '姜',
            '范', '方', '石', '姚', '谭', '廖', '邹', '熊', '金', '陆', '郝', '孔',
            # 小说中常见的特殊姓氏
            '欧阳', '司马', '上官', '诸葛', '东方', '南宫', '西门', '北冥', '慕容', '轩辕'
        }
        
        # 检查是否以常见姓氏开头
        for surname in common_surnames:
            if word.startswith(surname):
                return True
        
        # 3. 如果不是常见姓氏，检查是否为小说/游戏中常见的特殊名字模式
        # 检查是否包含常见的名字字符
        name_chars = {
            '奇', '蟠', '龙', '飞', '云', '天', '星', '月', '雪', '风', '雨', '霜',
            '剑', '刀', '枪', '盾', '弓', '箭', '琴', '棋', '书', '画', '诗', '词',
            '花', '草', '树', '山', '水', '火', '土', '金', '木', '石', '冰', '雷'
        }
        
        # 如果包含这些特殊字符，可能是小说角色名
        if any(char in word for char in name_chars):
            return True
        
        # 4. 基本的中文人名模式检查
        # 避免明显的非人名词汇
        non_name_patterns = [
            '说道', '问道', '答道', '然后', '但是', '因为', '所以', '如果', '虽然'
        ]
        
        for pattern in non_name_patterns:
            if pattern in word:
                return False
        
        # 如果通过了所有检查，认为可能是角色名
        return True
    
    def _handle_new_speaker(self, new_speaker: str, context_text: str):
        """处理新检测到的角色（增强版 - 集成动态语音管理）"""
        self.logger.info(f"处理新检测角色: {new_speaker}")
        
        # 将新角色临时添加到known_speakers中，供后续使用
        self.known_speakers.add(new_speaker)
        
        # 记录新角色检测事件（用于监控和统计）
        structured_logger = get_structured_logger("business")
        log_structured(
            structured_logger, LogCategory.BUSINESS.value,
            "new_speaker_detected", "info", "检测到新角色", {
                "speaker_name": new_speaker,
                "context_preview": context_text[:50] + "...",
                "detection_source": "advanced_rule_analyzer"
            }
        )
        
        # 🆕 集成动态语音管理器
        if self.dynamic_voice_manager:
            try:
                # 检测新角色
                detection_result = self.dynamic_voice_manager.detect_new_speaker(
                    speaker_name=new_speaker,
                    context_text=context_text
                )
                
                # 如果是新角色，自动分配语音
                if detection_result.get("is_new"):
                    assigned_voice = self.dynamic_voice_manager.auto_assign_voice(
                        speaker_name=new_speaker,
                        speaker_analysis=detection_result.get("analysis")
                    )
                    
                    # 提交语音分配
                    if assigned_voice:
                        success = self.dynamic_voice_manager.commit_voice_assignment(
                            speaker_name=new_speaker,
                            voice_name=assigned_voice
                        )
                        
                        if success:
                            self.stats["auto_voice_assignments"] += 1
                            self.logger.info(f"✅ 新角色语音自动分配成功: {new_speaker} -> {assigned_voice}")
                        else:
                            self.logger.warning(f"⚠️ 新角色语音分配失败: {new_speaker}")
                    
                    self.stats["new_speakers_detected"] += 1
                    
            except Exception as e:
                self.logger.error(f"动态语音管理器处理失败: {e}")
        
        # 更新统计信息
        if not hasattr(self, '_new_speakers_detected'):
            self._new_speakers_detected = set()
        self._new_speakers_detected.add(new_speaker)


class AdvancedRuleBasedAnalyzer(BaseAnalyzer):
    """高级基于规则的文本分析器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        # 不调用 super().__init__(config) 因为BaseAnalyzer没有构造函数
        self.config = config or {}
        self.logger = get_logger("tts_server.advanced_rule_analyzer")
        
        # 调试：检查配置类型
        self.logger.debug(f"AdvancedRuleBasedAnalyzer配置类型: {type(self.config)}")
        self.logger.debug(f"AdvancedRuleBasedAnalyzer配置内容: {self.config}")
        
        # 确保配置是字典类型
        if not isinstance(self.config, dict):
            self.logger.error(f"配置不是字典类型而是 {type(self.config)}，使用默认配置")
            self.config = {}
        
        # 初始化高级说话人识别器
        voice_map_path = self.config.get('voice_map_path')
        self.speaker_recognizer = AdvancedSpeakerRecognizer(voice_map_path)
        
        # 🆕 初始化动态语音管理器
        try:
            from tts_server.core.dynamic_voice_manager import DynamicVoiceManager
            self.dynamic_voice_manager = DynamicVoiceManager(
                voice_map_path=voice_map_path,
                models_config_path=self.config.get('models_config_path')
            )
            self.logger.info("动态语音管理器初始化成功")
        except Exception as e:
            self.logger.error(f"动态语音管理器初始化失败: {e}")
            self.dynamic_voice_manager = None
        
        # 情感分析模式（简化版）
        self.emotion_keywords = {
            EmotionType.HAPPY: re.compile(r'(高兴|开心|快乐|兴奋|激动|笑|哈哈)[地的]?(?:说|道|问|答)'),
            EmotionType.ANGRY: re.compile(r'(愤怒|生气|怒|暴怒|咆哮|怒吼)[地的]?(?:说|道|问|答)'),
            EmotionType.SAD: re.compile(r'(伤心|难过|悲伤|痛苦|哭|流泪|哽咽)[地的]?(?:说|道|问|答)'),
            EmotionType.SURPRISED: re.compile(r'(惊讶|震惊|吃惊|惊呆|目瞪口呆)[地的]?(?:说|道|问|答)'),
            EmotionType.CALM: re.compile(r'(平静|冷静|淡定|从容|镇定)[地的]?(?:说|道|问|答)'),
        }
        
        # 统计信息
        self.stats = {
            "total_analyzed": 0,
            "speakers_found": 0,
            "voice_map_matches": 0,
            "high_confidence_matches": 0,
            "fallback_used": 0,
            "new_speakers_detected": 0,  # 🆕
            "auto_voice_assignments": 0  # 🆕
        }
        
        self.capabilities = AnalyzerCapability(
            supports_speaker_recognition=True,
            supports_emotion_analysis=True,
            supports_context_awareness=True,
            supports_batch_processing=True,
            max_segments_per_batch=50,
            available=True
        )
        
        logger.info("高级规则分析器初始化完成")
    
    @performance_monitor("advanced_rule_analysis", "PERFORMANCE")
    async def analyze_segments(self, segments: List[TextSegment], context: Optional[ContextInfo] = None) -> AnalysisResult:
        """分析文本段落 - 支持跨片段的上下文分析"""
        # 创建请求上下文和结构化日志
        request_context = create_request_context()
        structured_logger = get_structured_logger("structured")
        
        # 记录高级规则分析开始
        log_process_status(
            structured_logger, "advanced_rule_analysis", "started",
            "高级规则文本分析开始", {
                "segments_count": len(segments),
                "has_context": context is not None,
                "known_speakers_count": len(self.speaker_recognizer.known_speakers),
                "request_id": request_context["request_id"]
            }
        )
        
        start_time = time.time()
        analyzed_segments = []
        
        for index, segment in enumerate(segments):
            analyzed_segment = await self._analyze_single_segment(segment, context, segments, index)
            analyzed_segments.append(analyzed_segment)
        
        analysis_time = time.time() - start_time
        self.stats["total_analyzed"] += len(segments)
        
        # 统计分析结果 - 修正逻辑：只有真正识别出说话人的才算成功
        dialogue_segments = [seg for seg in analyzed_segments if seg.type == SegmentType.DIALOGUE]
        # 成功识别：有具体说话人名称（不是None，不是"unknown"）
        identified_speakers = [seg for seg in dialogue_segments if seg.speaker and seg.speaker != "unknown"]
        # 需要LLM处理：speaker为None的对话片段
        needs_llm_processing = [seg for seg in dialogue_segments if seg.speaker is None]
        
        # 成功率：已识别的 / 总对话片段
        success_rate = len(identified_speakers) / len(dialogue_segments) if dialogue_segments else 1.0
        # LLM需求率：需要LLM处理的 / 总对话片段  
        llm_needed_rate = len(needs_llm_processing) / len(dialogue_segments) if dialogue_segments else 0.0
        
        # 记录高级规则分析完成 - 更新日志信息
        log_process_status(
            structured_logger, "advanced_rule_analysis", "completed",
            "高级规则文本分析完成", {
                "total_segments": len(analyzed_segments),
                "dialogue_segments": len(dialogue_segments),
                "identified_speakers": len(identified_speakers),
                "needs_llm_processing": len(needs_llm_processing),
                "success_rate": success_rate,
                "llm_needed_rate": llm_needed_rate,
                "processing_time_ms": analysis_time * 1000,
                "request_id": request_context["request_id"]
            }
        )
        
        # 记录业务指标
        business_logger = get_structured_logger("business")
        log_structured(
            business_logger, LogCategory.BUSINESS.value,
            "advanced_rule_analysis", "completed", "高级规则分析业务指标", {
                "speaker_recognition_rate": success_rate,
                "avg_time_per_segment_ms": (analysis_time * 1000) / max(len(segments), 1),
                "voice_map_matches": self.stats.get("voice_map_matches", 0),
                "context_extractions": self.stats.get("context_extractions", 0),
                "request_id": request_context["request_id"]
            }
        )
        
        analysis_time = time.time() - start_time
        self.stats["total_analyzed"] += len(segments)
        
        # 返回AnalysisResult - 更新success_rate逻辑
        return AnalysisResult(
            segments=analyzed_segments,
            original_text=" ".join(segment.text for segment in segments),
            total_segments=len(analyzed_segments),
            analysis_metadata={
                "strategy_used": "advanced_rule_based",
                "analyzer_type": "advanced_rule_based",
                "success_rate": success_rate,  # 使用真实的成功率
                "llm_needed_rate": llm_needed_rate,  # 需要LLM处理的比例
                "processing_time": analysis_time,
                "confidence_score": 0.85 if success_rate > 0 else 0.0,
                "voice_map_enabled": True,
                "known_speakers_count": len(self.speaker_recognizer.known_speakers),
                "dialogue_history_size": len(self.speaker_recognizer.dialogue_history),
                "needs_llm_segments": len(needs_llm_processing),  # 需要LLM处理的片段数
                "stats": self.stats.copy()
            }
        )
    
    async def _analyze_single_segment(self, segment: TextSegment, context: Optional[ContextInfo] = None, 
                                     all_segments: Optional[List[TextSegment]] = None, current_index: int = 0) -> TextSegment:
        """分析单个文本段落 - 支持跨片段上下文"""
        text = segment.text
        
        # 1. 对话片段的说话人识别策略
        if segment.type == SegmentType.DIALOGUE:
            speaker_found = False
            
            # 1.1 首先在当前对话文本中查找说话人
            speaker_matches = self.speaker_recognizer.find_speakers_with_context(text, context)
            
            if speaker_matches:
                best_match = speaker_matches[0]  # 已按置信度排序
                speaker_name, confidence, pattern_type = best_match
                
                if confidence >= 0.6:  # 可接受的置信度阈值
                    segment.speaker = speaker_name
                    speaker_found = True
                    self.stats["speakers_found"] += 1
                    
                    if speaker_name in self.speaker_recognizer.known_speakers:
                        self.stats["voice_map_matches"] += 1
                        self.logger.info(f"在对话中找到说话人: '{speaker_name}' (置信度: {confidence:.2f})")
                    
                    if confidence >= 0.8:
                        self.stats["high_confidence_matches"] += 1
            
            # 1.2 如果对话中没找到说话人，尝试从前文旁白提取
            if not speaker_found and all_segments is not None:
                previous_speaker = self.speaker_recognizer.extract_speaker_from_previous_narration(all_segments, current_index)
                if previous_speaker:
                    segment.speaker = previous_speaker
                    speaker_found = True
                    self.stats["speakers_found"] += 1
                    if previous_speaker in self.speaker_recognizer.known_speakers:
                        self.stats["voice_map_matches"] += 1
            
            # 1.3 如果仍未找到说话人，标记为需要进一步处理（交给LLM）
            if not speaker_found:
                # 不设置speaker，保持为None，让统一分析器知道需要LLM处理
                segment.speaker = None  # 标记为需要LLM处理
                self.stats["fallback_used"] += 1
                self.logger.debug(f"规则分析器无法识别说话人，交给LLM处理: '{text[:30]}...'")
        
        # 2. 旁白片段保持为旁白（不分析说话人）
        elif segment.type == SegmentType.NARRATION:
            segment.speaker = None  # 旁白无说话人
            
        # 3. 情感分析
        detected_emotion = self._detect_emotion(text)
        if detected_emotion:
            segment.emotion = detected_emotion
        
        # 4. 更新对话历史（如果找到了说话人）
        if segment.speaker and segment.speaker != "unknown":
            self.speaker_recognizer.update_dialogue_history(segment.speaker, text)
        
        return segment
    
    def _detect_emotion(self, text: str) -> Optional[EmotionType]:
        """检测文本情感"""
        for emotion, pattern in self.emotion_keywords.items():
            if pattern.search(text):
                return emotion
        return None
    
    def get_strategy_name(self) -> str:
        """获取分析器策略名称"""
        return "advanced_rule_based"
    
    def get_capabilities(self) -> List[AnalyzerCapability]:
        """获取分析器能力"""
        return [self.capabilities]
    
    async def is_available(self) -> bool:
        """检查分析器是否可用"""
        return True
    
    def get_stats(self) -> Dict[str, Any]:
        """获取详细统计信息"""
        total_calls = self.stats["total_analyzed"] 
        return {
            **self.stats,
            "voice_map_coverage": len(self.speaker_recognizer.known_speakers),
            "success_rate": 1.0,
            "average_confidence": 0.85,
            "voice_map_hit_rate": self.stats["voice_map_matches"] / max(total_calls, 1),
            "high_confidence_rate": self.stats["high_confidence_matches"] / max(total_calls, 1),
            "fallback_rate": self.stats["fallback_used"] / max(total_calls, 1)
        }
    
    def reload_voice_map(self):
        """重新加载voice_map配置"""
        self.speaker_recognizer.known_speakers = self.speaker_recognizer._load_known_speakers()
        self.speaker_recognizer.speaker_patterns = self.speaker_recognizer._build_speaker_patterns()
        logger.info("voice_map配置已重新加载")