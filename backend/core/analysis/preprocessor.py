# -*- coding: utf-8 -*-
"""
Text Preprocessor
文本预处理器，负责文本清洗、格式化、分段和基础特征提取
"""

import re
import time
import logging
from typing import List, Dict, Any, Tuple, Optional, Union
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import asyncio

from .models.text_segment import TextSegment, SegmentType, EmotionType

# 配置日志记录器
logger = logging.getLogger(__name__)


class TextFormat(Enum):
    """文本格式枚举"""
    PLAIN = "plain"      # 纯文本
    MARKDOWN = "markdown"  # Markdown格式
    HTML = "html"        # HTML格式
    UNKNOWN = "unknown"  # 未知格式


class TextType(Enum):
    """文本类型枚举"""
    NOVEL = "novel"           # 小说
    DIALOGUE = "dialogue"     # 对话
    ARTICLE = "article"       # 文章
    UNKNOWN = "unknown"       # 未知类型


@dataclass
class PreprocessingConfig:
    """预处理配置"""
    # 文本清洗配置
    remove_extra_whitespace: bool = True
    remove_zero_width_chars: bool = True
    normalize_quotes: bool = True
    remove_control_chars: bool = True
    max_segment_length: int = 5000
    
    # 分段配置
    enable_dialogue_detection: bool = True
    enable_paragraph_detection: bool = True
    min_segment_length: int = 10
    max_segment_length_hard: int = 10000
    
    # 特征提取配置
    extract_basic_stats: bool = True
    detect_text_type: bool = True
    calculate_readability: bool = True
    
    # 性能配置
    enable_parallel_processing: bool = True
    max_workers: int = 4
    chunk_size: int = 50000


@dataclass
class TextFeatures:
    """文本特征"""
    # 基础统计
    char_count: int = 0
    word_count: int = 0
    sentence_count: int = 0
    paragraph_count: int = 0
    dialogue_count: int = 0
    
    # 文本类型
    text_type: TextType = TextType.UNKNOWN
    format_type: TextFormat = TextFormat.UNKNOWN
    
    # 质量指标
    readability_score: float = 0.0
    dialogue_ratio: float = 0.0
    avg_segment_length: float = 0.0
    
    # 编码信息
    encoding: str = "utf-8"
    confidence: float = 1.0


class TextPreprocessor:
    """文本预处理器"""
    
    def __init__(self, config: Optional[PreprocessingConfig] = None):
        """
        初始化预处理器
        
        Args:
            config: 预处理配置
        """
        self.config = config or PreprocessingConfig()
        
        # 编译正则表达式模式
        self._compile_patterns()
        
        # 性能统计
        self.processing_stats = {
            'total_processed': 0,
            'total_time': 0.0,
            'avg_time_per_char': 0.0
        }
    
    def _compile_patterns(self):
        """编译正则表达式模式"""
        # 文本清洗模式
        self.cleanup_patterns = [
            (r'\s+', ' '),  # 多个空白字符替换为单个空格
            (r'^\s+|\s+$', ''),  # 去除首尾空白
            (r'[\u200b-\u200f\u2060\ufeff]', ''),  # 去除零宽字符
            (r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', ''),  # 去除控制字符
        ]
        
        # 引号标准化模式
        if self.config.normalize_quotes:
            self.quote_patterns = [
                (r'[""''„«»「」『』]', '"'),  # 各种引号统一为标准引号
            ]
        
        # 段落检测模式
        self.paragraph_pattern = re.compile(r'\n\s*\n')
        
        # 句子检测模式（中文和英文）
        self.sentence_pattern = re.compile(r'[。！？.!?]+[\s\n]*')
        
        # 对话检测模式
        self.dialogue_patterns = [
            # 中文引号对话
            re.compile(r'["](.+?)["]'),
            # 英文引号对话
            re.compile(r'["](.+?)["]'),
            # 对话标记模式
            re.compile(r'说：|道：|问：|答：|喊道：|想到：'),
        ]
    
    def preprocess_text(self, text: str, context: str = "") -> List[TextSegment]:
        """
        预处理文本主入口
        
        Args:
            text: 输入文本
            context: 上下文信息
            
        Returns:
            List[TextSegment]: 预处理后的文本片段列表
        """
        start_time = time.time()
        
        try:
            logger.info(f"开始预处理文本，长度: {len(text)} 字符")
            
            # 1. 文本清洗
            cleaned_text = self._clean_text(text)
            
            # 2. 文本分段
            segments = self._segment_text(cleaned_text)
            
            # 3. 特征提取
            features = self._extract_features(cleaned_text, segments)
            
            # 4. 创建TextSegment对象
            text_segments = []
            for i, (segment_text, segment_type) in enumerate(segments):
                text_segment = TextSegment(
                    text=segment_text,
                    type=segment_type,
                    index=i,
                    confidence=self._calculate_confidence(segment_text, segment_type),
                    raw_analysis={
                        'features': features.__dict__,
                        'context': context
                    }
                )
                text_segments.append(text_segment)
            
            # 更新性能统计
            processing_time = time.time() - start_time
            self._update_stats(len(text), processing_time)
            
            logger.info(f"预处理完成，生成 {len(text_segments)} 个片段，耗时 {processing_time:.3f}s")
            
            return text_segments
            
        except Exception as e:
            logger.error(f"预处理失败: {e}")
            # 返回原始文本作为未知类型片段
            return [TextSegment(
                text=text,
                type=SegmentType.UNKNOWN,
                index=0,
                confidence=0.1,
                raw_analysis={'error': str(e)}
            )]
    
    def preprocess_file(self, file_path: Union[str, Path]) -> Tuple[List[TextSegment], TextFeatures]:
        """
        预处理文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            Tuple[List[TextSegment], TextFeatures]: 文本片段和特征
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        # 简单的编码检测
        encoding = self._detect_file_encoding(file_path)
        
        # 读取文件内容
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                text = f.read()
        except UnicodeDecodeError:
            # 如果编码检测失败，尝试常见编码
            for enc in ['utf-8', 'gbk', 'gb2312', 'latin1']:
                try:
                    with open(file_path, 'r', encoding=enc) as f:
                        text = f.read()
                    encoding = enc
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise ValueError(f"无法解码文件: {file_path}")
        
        # 检测文本格式
        format_type = self._detect_format(file_path.suffix.lower())
        
        # 1. 文本清洗
        cleaned_text = self._clean_text(text)
        
        # 2. 文本分段
        segments = self._segment_text(cleaned_text)
        
        # 3. 特征提取
        features = self._extract_features(cleaned_text, segments)
        features.encoding = encoding
        features.format_type = format_type
        
        # 4. 创建TextSegment对象
        text_segments = []
        for i, (segment_text, segment_type) in enumerate(segments):
            text_segment = TextSegment(
                text=segment_text,
                type=segment_type,
                index=i,
                confidence=self._calculate_confidence(segment_text, segment_type),
                raw_analysis={
                    'features': features.__dict__,
                    'context': 'file'
                }
            )
            text_segments.append(text_segment)
        
        return text_segments, features
    
    def _detect_file_encoding(self, file_path: Path) -> str:
        """
        检测文件编码（简化版）
        
        Args:
            file_path: 文件路径
            
        Returns:
            str: 检测到的编码
        """
        # 简化的编码检测逻辑
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                f.read(100)  # 尝试读取前100个字符
            return 'utf-8'
        except UnicodeDecodeError:
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    f.read(100)
                return 'gbk'
            except UnicodeDecodeError:
                return 'latin1'
    
    def _clean_text(self, text: str) -> str:
        """
        清洗文本
        
        Args:
            text: 原始文本
            
        Returns:
            str: 清洗后的文本
        """
        cleaned = text
        
        # 应用清理模式
        for pattern, replacement in self.cleanup_patterns:
            cleaned = re.sub(pattern, replacement, cleaned)
        
        # 引号标准化
        if self.config.normalize_quotes:
            for pattern, replacement in self.quote_patterns:
                cleaned = re.sub(pattern, replacement, cleaned)
        
        return cleaned.strip()
    
    def _segment_text(self, text: str) -> List[Tuple[str, SegmentType]]:
        """
        智能文本分段
        
        Args:
            text: 清洗后的文本
            
        Returns:
            List[Tuple[str, SegmentType]]: (片段文本, 类型) 的列表
        """
        segments = []
        
        if self.config.enable_dialogue_detection:
            # 对话检测分段
            segments = self._segment_by_dialogue(text)
        
        if not segments and self.config.enable_paragraph_detection:
            # 段落检测分段
            segments = self._segment_by_paragraph(text)
        
        if not segments:
            # 按句子分段
            segments = self._segment_by_sentence(text)
        
        # 确保每个片段长度在限制范围内
        segments = self._split_long_segments(segments)
        
        return segments
    
    def _segment_by_dialogue(self, text: str) -> List[Tuple[str, SegmentType]]:
        """
        基于对话检测的分段
        
        Args:
            text: 输入文本
            
        Returns:
            List[Tuple[str, SegmentType]]: 分段结果
        """
        segments = []
        current_text = ''
        quote_stack = []
        
        # 支持多种引号类型
        quote_pairs = [('"', '"'), ('"', '"'), (''', ''')]
        
        i = 0
        while i < len(text):
            char = text[i]
            
            # 检查引号
            is_open_quote = False
            is_close_quote = False
            
            for open_q, close_q in quote_pairs:
                if char == open_q and (not quote_stack or quote_stack[-1] != close_q):
                    is_open_quote = True
                    quote_stack.append(close_q)
                    break
                elif char == close_q and quote_stack and quote_stack[-1] == close_q:
                    is_close_quote = True
                    quote_stack.pop()
                    break
            
            if is_open_quote and current_text.strip():
                # 遇到开引号，保存之前的旁白
                segments.append((current_text.strip(), SegmentType.NARRATION))
                current_text = char
            elif is_close_quote:
                # 遇到闭引号，结束对话
                current_text += char
                if current_text.strip():
                    segments.append((current_text.strip(), SegmentType.DIALOGUE))
                current_text = ''
            else:
                current_text += char
            
            i += 1
        
        # 处理剩余文本
        if current_text.strip():
            segment_type = SegmentType.DIALOGUE if quote_stack else SegmentType.NARRATION
            segments.append((current_text.strip(), segment_type))
        
        return segments
    
    def _segment_by_paragraph(self, text: str) -> List[Tuple[str, SegmentType]]:
        """
        基于段落的分段
        
        Args:
            text: 输入文本
            
        Returns:
            List[Tuple[str, SegmentType]]: 分段结果
        """
        paragraphs = self.paragraph_pattern.split(text)
        segments = []
        
        for para in paragraphs:
            if para.strip():
                # 简单判断段落类型：如果包含引号则可能是对话
                if '"' in para or '"' in para:
                    segment_type = SegmentType.DIALOGUE
                else:
                    segment_type = SegmentType.NARRATION
                
                segments.append((para.strip(), segment_type))
        
        return segments
    
    def _segment_by_sentence(self, text: str) -> List[Tuple[str, SegmentType]]:
        """
        基于句子的分段
        
        Args:
            text: 输入文本
            
        Returns:
            List[Tuple[str, SegmentType]]: 分段结果
        """
        sentences = self.sentence_pattern.split(text)
        segments = []
        
        for sentence in sentences:
            if sentence.strip():
                segments.append((sentence.strip(), SegmentType.NARRATION))
        
        return segments
    
    def _split_long_segments(self, segments: List[Tuple[str, SegmentType]]) -> List[Tuple[str, SegmentType]]:
        """
        分割过长的片段
        
        Args:
            segments: 原始分段结果
            
        Returns:
            List[Tuple[str, SegmentType]]: 分割后的分段结果
        """
        result = []
        
        for text, segment_type in segments:
            if len(text) > self.config.max_segment_length_hard:
                # 按句子分割
                sentences = self.sentence_pattern.split(text)
                current_chunk = ''
                
                for sentence in sentences:
                    if len(current_chunk) + len(sentence) > self.config.max_segment_length:
                        if current_chunk.strip():
                            result.append((current_chunk.strip(), segment_type))
                        current_chunk = sentence
                    else:
                        current_chunk += sentence
                
                if current_chunk.strip():
                    result.append((current_chunk.strip(), segment_type))
            else:
                result.append((text, segment_type))
        
        return result
    
    def _extract_features(self, text: str, segments: List[Tuple[str, SegmentType]]) -> TextFeatures:
        """
        提取文本特征
        
        Args:
            text: 完整文本
            segments: 分段结果
            
        Returns:
            TextFeatures: 文本特征
        """
        features = TextFeatures()
        
        if not self.config.extract_basic_stats:
            return features
        
        # 基础统计
        features.char_count = len(text)
        features.word_count = len(text.split())
        features.sentence_count = len(self.sentence_pattern.findall(text))
        features.paragraph_count = len(self.paragraph_pattern.split(text))
        features.dialogue_count = len([s for s, t in segments if t == SegmentType.DIALOGUE])
        
        # 计算比率
        if features.paragraph_count > 0:
            features.dialogue_ratio = features.dialogue_count / features.paragraph_count
        
        if len(segments) > 0:
            features.avg_segment_length = features.char_count / len(segments)
        
        # 文本类型检测
        if self.config.detect_text_type:
            features.text_type = self._detect_text_type(text, segments)
        
        # 可读性评分
        if self.config.calculate_readability:
            features.readability_score = self._calculate_readability(text)
        
        return features
    
    def _detect_text_type(self, text: str, segments: List[Tuple[str, SegmentType]]) -> TextType:
        """
        检测文本类型
        
        Args:
            text: 文本内容
            segments: 分段结果
            
        Returns:
            TextType: 文本类型
        """
        dialogue_ratio = len([s for s, t in segments if t == SegmentType.DIALOGUE]) / len(segments) if segments else 0
        
        # 简单的启发式规则
        if dialogue_ratio > 0.3:
            return TextType.DIALOGUE
        elif len(text) > 1000 and dialogue_ratio < 0.1:
            return TextType.NOVEL
        elif any(keyword in text.lower() for keyword in ['第', '章', '节', '篇']):
            return TextType.NOVEL
        else:
            return TextType.ARTICLE
    
    def _calculate_readability(self, text: str) -> float:
        """
        计算可读性评分（简化版）
        
        Args:
            text: 文本内容
            
        Returns:
            float: 可读性评分 (0-100)
        """
        # 简化的可读性计算
        words = text.split()
        sentences = self.sentence_pattern.findall(text)
        
        if not sentences or not words:
            return 0.0
        
        avg_words_per_sentence = len(words) / len(sentences)
        avg_chars_per_word = len(text) / len(words)
        
        # 简化的可读性公式
        readability = 100 - (1.015 * avg_words_per_sentence) - (84.6 * (avg_chars_per_word / 100))
        
        return max(0, min(100, readability))
    
    def _detect_format(self, file_extension: str) -> TextFormat:
        """
        根据文件扩展名检测文本格式
        
        Args:
            file_extension: 文件扩展名
            
        Returns:
            TextFormat: 文本格式
        """
        format_map = {
            '.txt': TextFormat.PLAIN,
            '.md': TextFormat.MARKDOWN,
            '.markdown': TextFormat.MARKDOWN,
            '.html': TextFormat.HTML,
            '.htm': TextFormat.HTML,
        }
        
        return format_map.get(file_extension.lower(), TextFormat.UNKNOWN)
    
    def _calculate_confidence(self, text: str, segment_type: SegmentType) -> float:
        """
        计算分段置信度
        
        Args:
            text: 片段文本
            segment_type: 分段类型
            
        Returns:
            float: 置信度 (0.0-1.0)
        """
        confidence = 0.8  # 基础置信度
        
        # 根据文本特征调整置信度
        if segment_type == SegmentType.DIALOGUE:
            if ('"' in text or '"' in text) and len(text) < 200:
                confidence += 0.1
            elif len(text) > 500:
                confidence -= 0.2
        elif segment_type == SegmentType.NARRATION:
            if '"' not in text and '"' not in text and len(text) > 20:
                confidence += 0.1
            elif len(text) < 5:
                confidence -= 0.3
        
        return max(0.1, min(1.0, confidence))
    
    def _update_stats(self, text_length: int, processing_time: float):
        """
        更新处理统计信息
        
        Args:
            text_length: 文本长度
            processing_time: 处理时间
        """
        self.processing_stats['total_processed'] += text_length
        self.processing_stats['total_time'] += processing_time
        
        if self.processing_stats['total_processed'] > 0:
            self.processing_stats['avg_time_per_char'] = (
                self.processing_stats['total_time'] / self.processing_stats['total_processed']
            )
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取处理统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        return self.processing_stats.copy()
    
    async def preprocess_batch(self, texts: List[str]) -> List[List[TextSegment]]:
        """
        批量预处理文本
        
        Args:
            texts: 文本列表
            
        Returns:
            List[List[TextSegment]]: 预处理结果列表
        """
        if not self.config.enable_parallel_processing or len(texts) <= 1:
            return [self.preprocess_text(text) for text in texts]
        
        # 并行处理
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            loop = asyncio.get_event_loop()
            tasks = [
                loop.run_in_executor(executor, self.preprocess_text, text)
                for text in texts
            ]
            
            results = await asyncio.gather(*tasks)
        
        return results