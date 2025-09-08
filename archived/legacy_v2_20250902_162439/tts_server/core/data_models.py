# -*- coding: utf-8 -*-
"""
统一数据模型定义
用于文本解析模块间的数据传递
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class SegmentType(Enum):
    """文本片段类型枚举"""
    NARRATION = "narration"  # 旁白
    DIALOGUE = "dialogue"    # 对话
    UNKNOWN = "unknown"      # 未知类型


class EmotionType(Enum):
    """情感类型枚举"""
    NEUTRAL = "neutral"      # 中性
    HAPPY = "happy"          # 高兴
    SAD = "sad"              # 悲伤
    ANGRY = "angry"          # 愤怒
    EXCITED = "excited"      # 兴奋
    CALM = "calm"            # 平静
    SURPRISED = "surprised"  # 惊讶
    FEARFUL = "fearful"      # 恐惧
    UNKNOWN = "unknown"      # 未知情感

class VoiceCharacteristicType(str, Enum):
    """音色特点类型枚举"""
    GENTLE = "温柔"
    LIVELY = "活泼"
    STEADY = "沉稳"
    CLEAR = "清脆"
    DEEP = "低沉"
    SWEET = "甜美"
    STRONG = "强势"
    MATURE = "成熟"
    YOUNG = "青涩"
    UNKNOWN = "未知"

class ParseMode(Enum):
    """解析模式枚举"""
    RULE_BASED = "rule_based"
    RULE_ONLY = "rule_only"
    LLM_BASED = "llm_based"
    # MULTI_AGENT = "multi_agent"  # 已废弃
    # HYBRID = "hybrid"  # 已废弃


class SpeakerDetail(BaseModel):
    """说话人详细信息"""
    name: str = Field(..., description="说话人姓名")
    gender: Optional[str] = Field(None, description="性别")
    age_group: Optional[str] = Field(None, description="年龄段")
    voice_characteristic: Optional[VoiceCharacteristicType] = Field(None, description="音色特点")
    personality: Optional[List[str]] = Field(None, description="性格特点")
    confidence: float = Field(1.0, description="识别置信度")


class TextSegment(BaseModel):
    """统一的文本片段模型"""
    text: str = Field(..., description="文本内容")
    type: SegmentType = Field(..., description="片段类型")
    speaker: Optional[str] = Field(None, description="说话人名称，仅对话类型需要")
    emotion: Optional[EmotionType] = Field(None, description="情感类型")
    voice_id: Optional[str] = Field(None, description="分配的音色ID")
    confidence: float = Field(1.0, description="识别置信度 (0.0-1.0)")
    index: int = Field(0, description="在原文中的索引位置")
    speaker_detail: Optional[SpeakerDetail] = Field(None, description="说话人详细信息")
    
    # 分析过程中的中间数据
    raw_analysis: Optional[Dict[str, Any]] = Field(None, description="原始分析结果")
    agent_analysis: Optional[Dict[str, Any]] = Field(None, description="智能体分析结果")
    fallback_reason: Optional[str] = Field(None, description="使用回退策略的原因")
    processing_time: Optional[float] = Field(None, description="处理耗时（秒）")

    
    @field_validator('speaker')
    @classmethod
    def validate_speaker_for_dialogue(cls, v: Optional[str], info) -> Optional[str]:
        """
        验证说话人字段，对于对话类型确保有说话人
        
        Args:
            v: 说话人名称
            info: 验证信息上下文
            
        Returns:
            Optional[str]: 处理后的说话人名称
        """
        # 如果有说话人，去除首尾空白
        if v is not None:
            cleaned_speaker = v.strip()
            return cleaned_speaker if cleaned_speaker else None
        
        return v
    
    def to_context_string(self) -> str:
        """
        将 TextSegment 对象转换为上下文字符串格式
        用于传递给 LLM 的历史片段信息
        
        Returns:
            str: 格式化的上下文字符串
        """
        try:
            import logging
            logger = logging.getLogger('llm_based_analyzer')
            
            # 处理对话类型
            if self.type == SegmentType.DIALOGUE:
                speaker_name = self.speaker if self.speaker and self.speaker.strip() else "未知"
                result = f"{self.text} (说话人: {speaker_name})"
                logger.debug(f"🔧 对话片段格式化: {self.text[:20]}... -> {result[:40]}...")
                return result
            
            # 处理旁白类型
            elif self.type == SegmentType.NARRATION:
                result = f"{self.text}"  # 旁白不需要额外标注类型
                logger.debug(f"🔧 旁白片段格式化: {self.text[:20]}... -> {result[:40]}...")
                return result
            
            # 处理未知类型
            elif self.type == SegmentType.UNKNOWN:
                result = f"{self.text} (类型: 未知)"
                logger.debug(f"🔧 未知片段格式化: {self.text[:20]}... -> {result[:40]}...")
                return result
            
            # 处理其他类型的降级策略
            else:
                type_name = self.type.value if hasattr(self.type, 'value') else str(self.type)
                result = f"{self.text} (类型: {type_name})"
                logger.debug(f"🔧 其他片段格式化: {self.text[:20]}... -> {result[:40]}...")
                return result
                
        except Exception as e:
            # 异常处理：返回基本格式
            logger.error(f"❌ TextSegment格式化失败: {str(e)}")
            return f"{self.text} (格式化失败: {str(e)})"


class PreprocessResult(BaseModel):
    """文本预处理结果"""
    segments: List[TextSegment] = Field(..., description="预处理后的文本片段列表")
    original_text: str = Field(..., description="原始文本")
    cleaned_text: str = Field(..., description="清理后的文本")
    success: bool = Field(True, description="预处理是否成功")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="预处理元数据")
    processing_time: float = Field(0.0, description="预处理耗时（秒）")


class AnalysisResult(BaseModel):
    """完整的文本分析结果"""
    segments: List[TextSegment] = Field(..., description="分析后的文本片段列表")
    original_text: str = Field(..., description="原始文本")
    total_segments: int = Field(..., description="总片段数")
    dialogue_count: int = Field(0, description="对话片段数")
    narration_count: int = Field(0, description="旁白片段数")
    
    # 分析统计信息
    speakers_detected: List[str] = Field(default_factory=list, description="检测到的说话人列表")
    emotions_detected: List[EmotionType] = Field(default_factory=list, description="检测到的情感列表")
    voice_ids_assigned: List[str] = Field(default_factory=list, description="分配的音色ID列表")
    
    # 性能和质量指标
    total_processing_time: float = Field(0.0, description="总处理耗时（秒）")
    average_confidence: float = Field(0.0, description="平均置信度")
    fallback_count: int = Field(0, description="使用回退策略的片段数")
    
    # 元数据
    analysis_metadata: Dict[str, Any] = Field(default_factory=dict, description="分析元数据")
    context_used: bool = Field(False, description="是否使用了上下文信息")
    llm_calls_made: int = Field(0, description="LLM API调用次数")


class BookInfo(BaseModel):
    """书籍信息"""
    title: Optional[str] = Field(None, description="书籍标题")
    author: Optional[str] = Field(None, description="作者")
    chapter_title: Optional[str] = Field(None, description="章节标题")
    chapter_number: Optional[int] = Field(None, description="章节号")
    genre: Optional[str] = Field(None, description="类型")
    additional_info: Dict[str, Any] = Field(default_factory=dict, description="额外书籍信息")


class ContextInfo(BaseModel):
    """上下文信息"""
    previous_segments: List[TextSegment] = Field(default_factory=list, description="前面的文本片段")
    book_info: Optional[BookInfo] = Field(None, description="书籍信息")
    character_list: List[str] = Field(default_factory=list, description="已知角色列表")
    scene_context: Optional[str] = Field(None, description="场景上下文")
    additional_context: Dict[str, Any] = Field(default_factory=dict, description="额外上下文信息")
    
    @field_validator('previous_segments')
    @classmethod
    def validate_previous_segments(cls, v: List[Any]) -> List[TextSegment]:
        """
        验证 previous_segments 字段，确保所有元素都是 TextSegment 对象
        如果发现字典格式，会记录警告但不阻止创建（向后兼容）
        """
        import logging
        logger = logging.getLogger('data_models')
        
        if not isinstance(v, list):
            raise ValueError(f"previous_segments 必须是列表类型，得到: {type(v)}")
        
        validated_segments = []
        conversion_count = 0
        
        for i, item in enumerate(v):
            if isinstance(item, TextSegment):
                validated_segments.append(item)
            elif isinstance(item, dict):
                # 发现字典格式，记录警告
                logger.warning(f"⚠️ ContextInfo.previous_segments[{i}] 发现字典格式数据: {item.keys() if item else 'None'}")
                conversion_count += 1
                try:
                    # 尝试转换为 TextSegment
                    converted = TextSegment.model_validate(item)
                    validated_segments.append(converted)
                    logger.debug(f"✅ 成功转换字典为 TextSegment: {item.get('text', '')[:30]}...")
                except Exception as e:
                    logger.error(f"❌ 转换字典为 TextSegment 失败: {e}")
                    raise ValueError(f"previous_segments[{i}] 无效的字典格式: {e}")
            else:
                logger.error(f"❌ previous_segments[{i}] 类型无效: {type(item)}")
                raise ValueError(f"previous_segments[{i}] 必须是 TextSegment 对象或有效字典，得到: {type(item)}")
        
        if conversion_count > 0:
            logger.warning(f"🔄 ContextInfo 数据类型转换统计: {conversion_count}/{len(v)} 个字典已转换为 TextSegment")
        
        return validated_segments
    
    @classmethod
    def from_mixed_data(cls, data: Dict[str, Any]) -> 'ContextInfo':
        """
        从混合数据类型创建 ContextInfo 对象
        自动处理 previous_segments 中的字典格式数据
        
        Args:
            data: 包含混合类型数据的字典
            
        Returns:
            ContextInfo: 验证后的 ContextInfo 对象
            
        Example:
            data = {
                'previous_segments': [
                    {'text': '对话', 'type': 'dialogue', 'speaker': '张三'},
                    TextSegment(text='旁白', type=SegmentType.NARRATION)
                ]
            }
            context = ContextInfo.from_mixed_data(data)
        """
        import logging
        logger = logging.getLogger('data_models')
        
        logger.debug(f"🔄 ContextInfo.from_mixed_data 处理数据: {list(data.keys()) if data else 'None'}")
        
        # 预处理 previous_segments
        if 'previous_segments' in data and data['previous_segments']:
            processed_segments = []
            for i, item in enumerate(data['previous_segments']):
                if isinstance(item, dict):
                    try:
                        processed_segments.append(TextSegment.model_validate(item))
                        logger.debug(f"✅ from_mixed_data 转换字典[{i}]: {item.get('text', '')[:20]}...")
                    except Exception as e:
                        logger.error(f"❌ from_mixed_data 转换失败[{i}]: {e}")
                        raise ValueError(f"无法转换 previous_segments[{i}]: {e}")
                elif isinstance(item, TextSegment):
                    processed_segments.append(item)
                else:
                    logger.error(f"❌ from_mixed_data 不支持的类型[{i}]: {type(item)}")
                    raise ValueError(f"previous_segments[{i}] 不支持的类型: {type(item)}")
            
            data = data.copy()  # 避免修改原始数据
            data['previous_segments'] = processed_segments
        
        # 使用 Pydantic v2 的 model_validate 方法
        return cls.model_validate(data)
    
    # 向后兼容属性
    @property
    def book_title(self) -> Optional[str]:
        """向后兼容的书籍标题属性"""
        return self.book_info.title if self.book_info else None
    
    @property
    def chapter_title(self) -> Optional[str]:
        """向后兼容的章节标题属性"""
        return self.book_info.chapter_title if self.book_info else None


class AnalysisConfig(BaseModel):
    """分析配置"""
    # 基础配置
    use_llm: bool = Field(True, description="是否使用LLM进行分析")
    use_cache: bool = Field(True, description="是否使用缓存")
    enable_context: bool = Field(True, description="是否启用上下文分析")
    
    # 分析策略配置
    dialogue_analysis_strategy: str = Field("auto", description="对话分析策略: rule_only/llm_only/auto")
    narration_analysis_strategy: str = Field("rule_only", description="旁白分析策略: rule_only/llm_only/auto")
    emotion_analysis_enabled: bool = Field(True, description="是否启用情感分析")
    speaker_detection_enabled: bool = Field(True, description="是否启用说话人检测")
    
    # 性能配置
    max_concurrent_llm_calls: int = Field(3, description="最大并发LLM调用数")
    llm_timeout: float = Field(30.0, description="LLM调用超时时间（秒）")
    max_segment_length: int = Field(500, description="单个片段最大长度")
    max_text_length: int = Field(2000, description="单次处理文本最大长度")
    
    # 上下文配置
    context_window_size: int = Field(50, description="上下文窗口大小（保留的历史片段数量）")
    
    # 回退策略配置
    enable_fallback: bool = Field(True, description="是否启用回退策略")
    fallback_voice_id: str = Field("default", description="回退音色ID")
    min_confidence_threshold: float = Field(0.3, description="最小置信度阈值")
    
    # 音色配置
    default_voice_id: str = Field("default", description="默认音色ID")
    narrator_voice_id: Optional[str] = Field(None, description="旁白专用音色ID")
    voice_map_file: str = Field("voice_map.json", description="音色映射文件路径")
    
    # 调试配置
    debug_mode: bool = Field(False, description="是否启用调试模式")
    log_analysis_details: bool = Field(False, description="是否记录详细分析日志")


class ProcessingError(BaseModel):
    """处理错误信息"""
    error_type: str = Field(..., description="错误类型")
    error_message: str = Field(..., description="错误消息")
    segment_index: Optional[int] = Field(None, description="出错的片段索引")
    timestamp: float = Field(..., description="错误发生时间戳")
    recoverable: bool = Field(True, description="是否可恢复")