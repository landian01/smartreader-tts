# -*- coding: utf-8 -*-
"""
基于规则的文本分析器
整合说话人识别、情感分析等规则识别逻辑
"""

import re
import time
from typing import List, Dict, Any, Optional, Tuple
from tts_server.core.data_models import TextSegment, SegmentType, EmotionType, ContextInfo, AnalysisResult
from tts_server.core.analysis_strategies import BaseAnalyzer, AnalyzerCapability
from tts_server.logger_config import get_logger

logger = get_logger("tts_server.rule_based_analyzer")


class SpeakerRecognizer:
    """说话人识别器"""
    
    def __init__(self):
        self.logger = get_logger("tts_server.rule_based_analyzer.speaker")
        
        # 统一的说话人识别正则表达式模式
        self.speaker_patterns = [
            # 高精度模式 - 带动作词的说话人识别
            r'([\u4e00-\u9fa5]{2,4})(?:博士|教授|医生|律师|工程师|分析师|总经理|主任|经理|先生|女士|同学|老师)?(?:说道|回答道|问道|答道|叫道|喊道|笑道|哭道|怒道|惊道|叹道|接着说|接着道|继续说|继续道|思考着说|兴奋地说|愤怒的说|平静的说|冷静的说|大声说|小声说|轻声说|高声说|说|道|问|答|叫|喊|笑|哭|叹|怒|惊)[:：]',
            # 简单冒号模式
            r'([\u4e00-\u9fa5]{2,4})(?:博士|教授|医生|律师|工程师|分析师|总经理|主任|经理|先生|女士|同学|老师)?[:：]',
            # 后置说话人模式
            r'"[^"]*"([\u4e00-\u9fa5]{2,4})(?:博士|教授|医生|律师|工程师|分析师|总经理|主任|经理|先生|女士|同学|老师)?(?:说道|回答道|问道|答道|叫道|喊道|笑道|哭道|怒道|惊道|叹道|接着说|接着道|继续说|继续道|思考着说|兴奋地说|愤怒的说|平静的说|冷静的说|大声说|小声说|轻声说|高声说|说|道|问|答|叫|喊|笑|哭|叹|怒|惊)[。！？\.]',
            # 中间说话人模式
            r'"[^"]*"\s*([\u4e00-\u9fa5]{2,4})(?:博士|教授|医生|律师|工程师|分析师|总经理|主任|经理|先生|女士|同学|老师)?(?:说道|回答道|问道|答道|叫道|喊道|笑道|哭道|怒道|惊道|叹道|接着说|接着道|继续说|继续道|思考着说|兴奋地说|愤怒的说|平静的说|冷静的说|大声说|小声说|轻声说|高声说|说|道|问|答|叫|喊|笑|哭|叹|怒|惊)\s*[，,]',
            # 补充模式
            r'([^：:，,。.！!？?\\s]{1,10})[：:]',
            r'([^，,。.！!？?\\s]{1,10})说道?[：:]?',
            r'([^，,。.！!？?\\s]{1,10})问道?[：:]?',
            r'([^，,。.！!？?\\s]{1,10})答道?[：:]?',
            r'([^，,。.！!？?\\s]{1,10})喊道?[：:]?',
            r'([^，,。.！!？?\\s]{1,10})叫道?[：:]?',
            r'([^，,。.！!？?\\s]{1,10})笑道?[：:]?',
            r'([^，,。.！!？?\\s]{1,10})哭道?[：:]?',
        ]
        
        self.compiled_patterns = [re.compile(pattern) for pattern in self.speaker_patterns]
        
        # 排除词列表
        self.excluded_words = {
            '然后', '接着', '随后', '之后', '后来', '最后', '终于', '忽然', '突然',
            '但是', '然而', '不过', '可是', '而且', '并且', '或者', '还是',
            '声音', '话音', '语音', '音调', '语调', '口音', '嗓音',
            '他', '她', '它', '我', '你', '咱', '大家', '众人',
            '有人', '某人', '那人', '此人', '这人', '路人', '行人',
            '听到', '听见', '传来', '发现', '觉得', '难为', '担心', '安慰', '介绍',
            '靠近', '料到', '原来', '清楚', '不知', '不满', '不理', '知道', '难道',
            '阻止', '制止', '废止', '防止', '不禁', '终止', '理会', '理睬'
        }
    
    def extract_speaker_from_text(self, text: str) -> Optional[str]:
        """从文本中提取说话人"""
        text = text.strip()
        self.logger.debug(f"尝试从文本提取说话人: {text[:100]}...")
        
        if not self._has_dialogue_context(text):
            self.logger.debug("文本缺少对话上下文标记，跳过说话人提取")
            return None
        
        for i, pattern in enumerate(self.compiled_patterns):
            match = pattern.search(text)
            if match:
                raw_speaker = match.group(1) if match.groups() else None
                if raw_speaker:
                    speaker = self._clean_speaker_name(raw_speaker)
                    if speaker and self._is_valid_speaker_name(speaker):
                        self.logger.debug(f"模式{i}识别到说话人: {speaker} (原始: {raw_speaker})")
                        return speaker
        return None
    
    def extract_speaker_with_context(self, 
                                   segments: List[TextSegment], 
                                   current_index: int,
                                   context: Optional[ContextInfo] = None) -> Optional[str]:
        """结合上下文提取说话人"""
        current_segment = segments[current_index]
        self.logger.debug(f"开始上下文说话人提取 - 当前片段索引: {current_index}")
        
        # 1. 首先尝试从当前片段提取
        self.logger.debug("步骤1: 从当前片段提取说话人")
        speaker = self.extract_speaker_from_text(current_segment.text)
        if speaker:
            self.logger.debug(f"从当前片段成功提取说话人: {speaker}")
            return speaker
        
        # 2. 从前面的片段中推断
        self.logger.debug("步骤2: 从前面的片段推断说话人")
        for i in range(max(0, current_index - 3), current_index):
            if segments[i].speaker:
                self.logger.debug(f"检查前面片段 {i} 的说话人: {segments[i].speaker}")
                # 检查是否是连续对话
                if self._is_continuous_dialogue(segments[i:current_index + 1]):
                    self.logger.debug(f"检测到连续对话，使用前面片段的说话人: {segments[i].speaker}")
                    return segments[i].speaker
        
        # 3. 从上下文角色列表匹配
        self.logger.debug("步骤3: 从上下文角色列表匹配")
        if context and context.character_list:
            self.logger.debug(f"可用角色列表: {context.character_list}")
            for character in context.character_list:
                if character in current_segment.text:
                    self.logger.debug(f"在当前文本中找到匹配角色: {character}")
                    return character
        
        # 4. 从全局上下文推断
        self.logger.debug("步骤4: 从全局上下文推断")
        if context and context.previous_segments:
            # 验证和处理 previous_segments 数据类型
            validated_segments = []
            for i, seg in enumerate(context.previous_segments[-5:]):
                try:
                    if hasattr(seg, 'speaker') and hasattr(seg, 'type'):
                        # 已经是 TextSegment 对象
                        validated_segments.append(seg)
                    elif isinstance(seg, dict):
                        # 处理遗留的字典格式数据
                        self.logger.warning(f"⚠️ RuleAnalyzer发现字典格式片段[{i}]: {seg.get('text', '')[:30]}...")
                        from .data_models import TextSegment
                        converted_seg = TextSegment.model_validate(seg)
                        validated_segments.append(converted_seg)
                        self.logger.debug(f"✅ 转换字典为TextSegment: {seg.get('text', '')[:20]}...")
                    else:
                        self.logger.warning(f"⚠️ RuleAnalyzer跳过无效片段[{i}]: {type(seg)}")
                except Exception as e:
                    self.logger.error(f"❌ RuleAnalyzer处理片段[{i}]失败: {e}")
            
            # 使用验证后的片段进行推断
            for prev_segment in reversed(validated_segments):
                if prev_segment.speaker and prev_segment.type == SegmentType.DIALOGUE:
                    self.logger.debug(f"从全局上下文找到最近的说话人: {prev_segment.speaker}")
                    return prev_segment.speaker
        
        self.logger.debug("所有提取方法均未找到说话人")
        return None
    
    def _clean_speaker_name(self, speaker: str) -> Optional[str]:
        """清理说话人名称"""
        if not speaker:
            return None
        
        name = speaker.strip()
        
        # 移除引号
        name = re.sub(r'^[""''""]+|[""''""]+$', '', name)
        
        # 移除修饰词
        adverb_pattern = r'^(.{2,4}?)(.+地)$'
        adverb_match = re.match(adverb_pattern, name)
        if adverb_match:
            name_part = adverb_match.group(1)
            if len(name_part) >= 2 and all('\u4e00' <= c <= '\u9fff' for c in name_part):
                name = name_part
        
        # 移除动作词后缀
        action_suffixes = [
            '说道', '回答道', '问道', '答道', '叫道', '喊道', '笑道', '哭道', '怒道', '惊道', '叹道',
            '接着说', '接着道', '继续说', '继续道', '思考着说', '兴奋地说', '愤怒的说', '平静的说',
            '说', '道', '问', '答', '叫', '喊', '笑', '哭', '叹', '怒', '惊'
        ]
        
        action_suffixes.sort(key=len, reverse=True)
        
        changed = True
        while changed and len(name) > 1:
            changed = False
            for suffix in action_suffixes:
                if name.endswith(suffix) and len(name) - len(suffix) >= 1:
                    name = name[:-len(suffix)]
                    changed = True
                    break
        
        # 移除职业后缀
        professional_suffixes = ['博士', '教授', '医生', '律师', '工程师', '分析师', '总经理', '主任', '经理', '先生', '女士', '同学', '老师']
        for suffix in professional_suffixes:
            if name.endswith(suffix) and len(name) - len(suffix) >= 2:
                name = name[:-len(suffix)]
                break
        
        # 移除标点符号
        name = re.sub(r'[：:，,。.！!？?""''()（）\[\]【】]', '', name)
        name = name.strip()
        
        if not (1 <= len(name) <= 8):
            return None
        
        return name if name else None
    
    def _is_valid_speaker_name(self, name: str) -> bool:
        """验证说话人名称是否有效"""
        if not name or not (1 <= len(name) <= 8):
            return False
        
        if name in self.excluded_words:
            return False
        
        action_suffixes = ['地问', '的人来说', '地答', '地叫', '地喊', '地笑', '地哭', '地叹']
        for suffix in action_suffixes:
            if name.endswith(suffix):
                return False
        
        return True
    
    def _has_dialogue_context(self, text: str) -> bool:
        """检查是否有对话上下文"""
        dialogue_markers = ['"', '"', '"', '：', ':']
        has_markers = any(marker in text for marker in dialogue_markers)
        
        dialogue_words = ['说', '道', '问', '答', '叫', '喊', '回答', '开口']
        has_dialogue_words = any(word in text for word in dialogue_words)
        
        return has_markers or has_dialogue_words
    
    def _is_continuous_dialogue(self, segments: List[TextSegment]) -> bool:
        """检查是否是连续对话"""
        dialogue_count = sum(1 for seg in segments if seg.type == SegmentType.DIALOGUE)
        return dialogue_count >= len(segments) * 0.7  # 70%以上是对话


class EmotionAnalyzer:
    """情感分析器"""
    
    def __init__(self):
        self.logger = get_logger("tts_server.rule_based_analyzer.emotion")
        
        # 对话情感关键词
        self.dialogue_emotion_keywords = {
            EmotionType.ANGRY: ["愤怒", "生气", "怒", "气愤", "暴怒", "恼火", "发火", "咆哮", "怒吼", "愤慨"],
            EmotionType.HAPPY: ["高兴", "开心", "快乐", "愉快", "兴奋", "喜悦", "欢乐", "欣喜", "狂欢", "乐"],
            EmotionType.SAD: ["伤心", "难过", "悲伤", "沮丧", "失落", "痛苦", "哀伤", "忧伤", "悲痛", "哭"],
            EmotionType.SURPRISED: ["惊讶", "吃惊", "震惊", "诧异", "惊奇", "意外", "惊愕", "惊异", "惊叹", "惊"],
            EmotionType.FEARFUL: ["害怕", "恐惧", "担心", "紧张", "焦虑", "不安", "惊恐", "畏惧", "胆怯", "怕"],
            EmotionType.UNKNOWN: ["厌恶", "恶心", "讨厌", "反感", "嫌弃", "憎恶", "厌烦", "恶", "烦", "腻"],
            EmotionType.NEUTRAL: ["平静", "冷静", "淡然", "平和", "安静", "沉默", "无表情", "冷漠", "平淡", "静"]
        }
        
        # 旁白情感关键词
        self.narration_emotion_keywords = {
            EmotionType.HAPPY: ["明亮", "温暖", "欢快", "轻松", "愉悦", "舒适", "美好", "灿烂"],
            EmotionType.SAD: ["阴沉", "沉重", "悲凉", "凄凉", "黯淡", "忧郁", "萧瑟", "凄惨"],
            EmotionType.ANGRY: ["激烈", "猛烈", "狂暴", "汹涌", "愤慨", "暴躁", "凶猛", "狂怒"],
            EmotionType.SURPRISED: ["突然", "意外", "猛然", "骤然", "忽然", "陡然", "瞬间", "霎时"],
            EmotionType.FEARFUL: ["阴森", "恐怖", "可怕", "诡异", "阴冷", "毛骨悚然", "胆战心惊", "惊悚"],
            EmotionType.EXCITED: ["激昂", "澎湃", "热烈", "火热", "沸腾", "激情", "狂热", "振奋"],
            EmotionType.CALM: ["平静", "宁静", "安详", "祥和", "淡然", "从容", "悠然", "静谧"]
        }
    
    def analyze_emotion(self, segment: TextSegment) -> Tuple[EmotionType, float]:
        """分析情感"""
        if segment.type == SegmentType.DIALOGUE:
            return self._analyze_dialogue_emotion(segment.text)
        else:
            return self._analyze_narration_emotion(segment.text)
    
    def _analyze_dialogue_emotion(self, text: str) -> Tuple[EmotionType, float]:
        """分析对话情感"""
        return self._analyze_emotion_by_keywords(text, self.dialogue_emotion_keywords)
    
    def _analyze_narration_emotion(self, text: str) -> Tuple[EmotionType, float]:
        """分析旁白情感"""
        return self._analyze_emotion_by_keywords(text, self.narration_emotion_keywords)
    
    def _analyze_emotion_by_keywords(self, text: str, keywords_dict: Dict[EmotionType, List[str]]) -> Tuple[EmotionType, float]:
        """基于关键词分析情感"""
        if not text:
            return EmotionType.NEUTRAL, 0.0
        
        emotion_scores = {}
        
        for emotion, keywords in keywords_dict.items():
            score = 0
            for keyword in keywords:
                count = text.count(keyword)
                score += count
            
            if score > 0:
                emotion_scores[emotion] = score
        
        if not emotion_scores:
            return EmotionType.NEUTRAL, 0.5
        
        best_emotion = max(emotion_scores, key=emotion_scores.get)
        max_score = emotion_scores[best_emotion]
        
        # 计算置信度
        confidence = min(max_score / len(text) * 100, 1.0)
        confidence = max(confidence, 0.3)
        
        return best_emotion, confidence


class NarrationStyleAnalyzer:
    """旁白风格分析器"""
    
    def __init__(self):
        self.logger = get_logger("tts_server.rule_based_analyzer.style")
        
        self.narrative_styles = {
            "描述性": ["描述", "展现", "呈现", "显示", "表现", "刻画", "描绘"],
            "动作性": ["动作", "行动", "移动", "奔跑", "跳跃", "攻击", "防御", "战斗"],
            "心理性": ["思考", "想到", "感觉", "意识到", "察觉", "领悟", "明白", "理解"],
            "环境性": ["环境", "景色", "风景", "氛围", "气氛", "场景", "背景", "周围"],
            "时间性": ["时间", "瞬间", "片刻", "刹那", "此时", "这时", "当时", "随后"]
        }
    
    def analyze_style(self, text: str) -> Dict[str, float]:
        """分析叙述风格"""
        style_scores = {}
        
        for style, keywords in self.narrative_styles.items():
            score = 0
            for keyword in keywords:
                count = text.count(keyword)
                score += count
            
            if len(text) > 0:
                normalized_score = score / len(text) * 100
                style_scores[style] = min(normalized_score, 1.0)
            else:
                style_scores[style] = 0.0
        
        return style_scores


class RuleBasedAnalyzer(BaseAnalyzer):
    """基于规则的文本分析器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config or {}
        self.logger = get_logger("tts_server.rule_based_analyzer")
        
        # 调试：检查配置类型
        self.logger.debug(f"RuleBasedAnalyzer配置类型: {type(self.config)}")
        self.logger.debug(f"RuleBasedAnalyzer配置内容: {self.config}")
        
        # 确保配置是字典类型
        if not isinstance(self.config, dict):
            self.logger.error(f"配置不是字典类型而是 {type(self.config)}，使用默认配置")
            self.config = {}
        
        # 初始化各个组件
        self.speaker_recognizer = SpeakerRecognizer()
        self.emotion_analyzer = EmotionAnalyzer()
        self.style_analyzer = NarrationStyleAnalyzer()
        
        # 能力描述
        self.capability = AnalyzerCapability(
            supports_speaker_recognition=True,
            supports_emotion_analysis=True,
            supports_narration_style=True,
            supports_context_awareness=True,
            supports_batch_processing=True,
            max_segments_per_batch=100
        )
        
        self.logger.info("基于规则的分析器初始化完成")
    
    async def analyze_segments(self, 
                             segments: List[TextSegment], 
                             context: Optional[ContextInfo] = None) -> AnalysisResult:
        """分析文本片段"""
        start_time = time.time()
        # 先准备原始文本
        original_text = ''.join(seg.text for seg in segments)
        result = None
        
        try:
            self.logger.info(f"开始规则分析 {len(segments)} 个片段")
            if context:
                # 验证 previous_segments 数据类型并统计
                segment_type_stats = {'textsegment': 0, 'dict': 0, 'invalid': 0}
                if context.previous_segments:
                    for seg in context.previous_segments:
                        if hasattr(seg, 'speaker') and hasattr(seg, 'type'):
                            segment_type_stats['textsegment'] += 1
                        elif isinstance(seg, dict):
                            segment_type_stats['dict'] += 1
                        else:
                            segment_type_stats['invalid'] += 1
                
                self.logger.debug(f"📊 上下文信息: 角色列表={len(context.character_list) if context.character_list else 0}个, "
                                f"前序片段={len(context.previous_segments) if context.previous_segments else 0}个 "
                                f"(TextSegment={segment_type_stats['textsegment']}, 字典={segment_type_stats['dict']}, 无效={segment_type_stats['invalid']})")
                
                # 如果发现数据类型问题，记录警告
                if segment_type_stats['dict'] > 0 or segment_type_stats['invalid'] > 0:
                    self.logger.warning(f"⚠️ RuleAnalyzer发现数据类型不一致: {segment_type_stats}")
            
            analyzed_segments = []
            character_mapping = {}
            emotion_distribution = {}
            
            for i, segment in enumerate(segments):
                self.logger.debug(f"处理第 {i+1}/{len(segments)} 个片段: 类型={segment.type.value}, 文本='{segment.text[:50]}...'")
                analyzed_segment = segment.copy(deep=True)
                
                # 说话人识别
                if (segment.type == SegmentType.DIALOGUE and 
                    self.config.get('speaker_recognition_enabled', True)):
                    
                    self.logger.debug(f"对话片段 {i+1}: 开始说话人识别")
                    speaker = self.speaker_recognizer.extract_speaker_with_context(
                        segments, i, context
                    )
                    if speaker:
                        self.logger.debug(f"识别到说话人: {speaker}")
                        analyzed_segment.speaker = speaker
                        character_mapping[speaker] = character_mapping.get(speaker, 0) + 1
                    else:
                        self.logger.warning(f"对话片段 {i+1} 未能识别说话人")
                
                # 情感分析
                if self.config.get('emotion_analysis_enabled', True):
                    self.logger.debug(f"片段 {i+1}: 开始情感分析")
                    emotion, confidence = self.emotion_analyzer.analyze_emotion(analyzed_segment)
                    analyzed_segment.emotion = emotion
                    analyzed_segment.confidence = confidence
                    
                    emotion_key = emotion.value
                    emotion_distribution[emotion_key] = emotion_distribution.get(emotion_key, 0) + 1
                    self.logger.debug(f"情感分析结果: {emotion.value}, 置信度: {confidence:.2f}")
                
                # 旁白风格分析
                if (segment.type == SegmentType.NARRATION and 
                    self.config.get('narration_style_analysis_enabled', True)):
                    
                    self.logger.debug(f"旁白片段 {i+1}: 开始风格分析")
                    style_scores = self.style_analyzer.analyze_style(analyzed_segment.text)
                    analyzed_segment.raw_analysis = {
                        'style_scores': style_scores,
                        'primary_style': max(style_scores, key=style_scores.get) if style_scores else None
                    }
                    self.logger.debug(f"风格分析结果: {analyzed_segment.raw_analysis}")
                
                analyzed_segments.append(analyzed_segment)
            
            # 构建结果
            result = AnalysisResult(
                segments=analyzed_segments,
                original_text=original_text,
                total_segments=len(segments),
                character_mapping=character_mapping,
                emotion_distribution=emotion_distribution,
                analysis_metadata={
                    "strategy_used": "rule_based",
                    "processing_time": time.time() - start_time,
                    "success_rate": 1.0,
                    "fallback_count": 0,
                    "error_count": 0
                }
            )
            
            self.logger.info(f"规则分析完成，处理时间: {result.analysis_metadata['processing_time']:.2f}s")
            self.logger.info(f"分析结果统计: 识别角色数={len(character_mapping)}, 情感分布={emotion_distribution}")
            return result
            
        except Exception as e:
            # 记录更详细的错误信息，包括异常类型和堆栈跟踪
            error_type = type(e).__name__
            error_msg = str(e)
            self.logger.error(f"规则分析失败: {error_type} - {error_msg}", exc_info=True)
            # 记录更多错误上下文信息
            self.logger.error(f"错误发生时的状态:")
            self.logger.error(f"- 待分析片段数: {len(segments)}")
            self.logger.error(f"- 已处理片段数: {len(analyzed_segments) if 'analyzed_segments' in locals() else 0}")
            self.logger.error(f"- 已识别角色数: {len(character_mapping) if 'character_mapping' in locals() else 0}")
            self.logger.error(f"- 处理耗时: {time.time() - start_time:.2f}s")
            if context:
                # 安全获取上下文信息，避免因数据类型问题导致错误处理失败
                try:
                    character_count = len(context.character_list) if context.character_list else 0
                    segment_count = len(context.previous_segments) if context.previous_segments else 0
                    self.logger.error(f"- 上下文信息: 角色列表={character_count}个, 前序片段数={segment_count}个")
                except Exception as ctx_error:
                    self.logger.error(f"- 上下文信息获取失败: {ctx_error}")
            # 修正：返回必填字段
            return AnalysisResult(
                segments=segments,
                original_text=original_text,
                total_segments=len(segments),
                analysis_metadata={
                    "strategy_used": "rule_based",
                    "error_type": error_type,
                    "error_message": error_msg,
                    "error_count": 1,
                    "success_rate": 0.0,
                    "processing_time": time.time() - start_time
                }
            )
    
    def get_strategy_name(self) -> str:
        return "rule_based"
    
    def is_available(self) -> bool:
        return True  # 规则分析器总是可用
    
    def get_capabilities(self) -> List[AnalyzerCapability]:
        # 获取分析器能力描述
        capability = AnalyzerCapability(
            supports_speaker_recognition=True,
            supports_emotion_analysis=True,
            supports_narration_style=True,
            supports_context_awareness=True,
            supports_batch_processing=False,
            max_segments_per_batch=1,
            available=True
        )        
        return [capability]
