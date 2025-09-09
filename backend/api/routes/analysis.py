# -*- coding: utf-8 -*-
"""
Analysis API Routes
文本分析API路由
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
import time
from ...core.analysis.models import AnalysisResult, SegmentType, EmotionType
from ...services.analysis_service import AnalysisService
from ...utils.logger import get_logger

router = APIRouter(prefix="/api/v1/analysis", tags=["文本分析"])
logger = get_logger("analysis_api")
analysis_service = AnalysisService()


class TextAnalysisRequest(BaseModel):
    """文本分析请求模型"""
    text: str = Field(..., description="要分析的文本", min_length=1, max_length=10000)
    analysis_type: Optional[str] = Field("basic", description="分析类型")
    enable_context: Optional[bool] = Field(False, description="是否启用上下文分析")
    language: Optional[str] = Field("zh", description="文本语言")


class TextAnalysisResponse(BaseModel):
    """文本分析响应模型"""
    success: bool = Field(..., description="分析是否成功")
    analysis_result: Optional[AnalysisResult] = Field(None, description="分析结果")
    error_message: Optional[str] = Field(None, description="错误信息")
    processing_time: Optional[float] = Field(None, description="处理时间（秒）")


@router.post("/analyze", response_model=TextAnalysisResponse)
async def analyze_text(request: TextAnalysisRequest):
    """
    分析文本
    
    分析输入的文本，识别旁白和对话，提取说话人信息
    
    Args:
        request: 文本分析请求
        
    Returns:
        TextAnalysisResponse: 分析结果
    """
    start_time = time.time()
    
    try:
        logger.info(f"🚀 收到文本分析请求，文本长度: {len(request.text)} 字符")
        
        # 调用分析服务
        result = analysis_service.analyze_text(
            text=request.text,
            analysis_type=request.analysis_type,
            enable_context=request.enable_context,
            language=request.language
        )
        
        # 验证分析结果
        is_valid = analysis_service.validate_analysis_result(result)
        
        if not is_valid:
            logger.warning("分析结果验证未通过")
        
        processing_time = time.time() - start_time
        
        logger.info(f"✅ 文本分析完成，耗时: {processing_time:.2f}秒")
        
        return TextAnalysisResponse(
            success=True,
            analysis_result=result,
            processing_time=processing_time
        )
        
    except Exception as e:
        processing_time = time.time() - start_time
        error_msg = f"文本分析失败: {str(e)}"
        logger.error(error_msg)
        
        return TextAnalysisResponse(
            success=False,
            error_message=error_msg,
            processing_time=processing_time
        )


@router.get("/segments", response_model=Dict[str, Any])
async def get_segments(
    text: str = Query(..., description="要分析的文本", min_length=1, max_length=10000),
    segment_type: Optional[SegmentType] = Query(None, description="片段类型筛选"),
    speaker: Optional[str] = Query(None, description="说话人筛选"),
    emotion: Optional[EmotionType] = Query(None, description="情感筛选")
):
    """
    获取文本片段
    
    根据筛选条件获取文本片段
    
    Args:
        text: 要分析的文本
        segment_type: 片段类型筛选
        speaker: 说话人筛选
        emotion: 情感筛选
        
    Returns:
        Dict[str, Any]: 片段列表和统计信息
    """
    try:
        logger.info(f"🔍 获取文本片段，文本长度: {len(text)} 字符")
        
        # 分析文本
        result = analysis_service.analyze_text(text)
        
        # 应用筛选条件
        segments = result.segments
        
        if segment_type:
            segments = [s for s in segments if s.type == segment_type]
        
        if speaker:
            segments = [s for s in segments if s.speaker == speaker]
        
        if emotion:
            segments = [s for s in segments if s.emotion == emotion]
        
        # 构建响应
        response = {
            "segments": [segment.model_dump() for segment in segments],
            "total_count": len(segments),
            "filter_criteria": {
                "segment_type": segment_type.value if segment_type else None,
                "speaker": speaker,
                "emotion": emotion.value if emotion else None
            },
            "original_analysis": {
                "total_segments": result.total_segments,
                "dialogue_count": result.dialogue_count,
                "narration_count": result.narration_count,
                "speakers_detected": result.speakers_detected,
                "emotions_detected": [e.value for e in result.emotions_detected]
            }
        }
        
        logger.info(f"✅ 返回 {len(segments)} 个片段")
        return response
        
    except Exception as e:
        error_msg = f"获取文本片段失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)


@router.get("/speakers", response_model=Dict[str, Any])
async def get_speakers(
    text: str = Query(..., description="要分析的文本", min_length=1, max_length=10000)
):
    """
    获取说话人信息
    
    分析文本中的说话人信息
    
    Args:
        text: 要分析的文本
        
    Returns:
        Dict[str, Any]: 说话人信息
    """
    try:
        logger.info(f"👥 获取说话人信息，文本长度: {len(text)} 字符")
        
        # 分析文本
        result = analysis_service.analyze_text(text)
        
        # 获取说话人统计
        speaker_stats = result.get_speaker_statistics()
        
        # 构建说话人信息
        speakers_info = {}
        for speaker_name, stats in speaker_stats.items():
            speakers_info[speaker_name] = {
                "name": speaker_name,
                "total_segments": stats["total_segments"],
                "dialogue_count": stats["dialogue_count"],
                "narration_count": stats["narration_count"],
                "emotions": [e.value for e in stats["emotions"]],
                "average_confidence": stats["average_confidence"],
                "voice_ids": stats["voice_ids"]
            }
        
        response = {
            "speakers": speakers_info,
            "total_speakers": len(speakers_info),
            "summary": {
                "most_active_speaker": max(speaker_stats.keys(), key=lambda k: speaker_stats[k]["total_segments"]) if speaker_stats else None,
                "total_dialogue_segments": result.dialogue_count,
                "total_narration_segments": result.narration_count
            }
        }
        
        logger.info(f"✅ 发现 {len(speakers_info)} 个说话人")
        return response
        
    except Exception as e:
        error_msg = f"获取说话人信息失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)


@router.get("/statistics", response_model=Dict[str, Any])
async def get_analysis_statistics(
    text: str = Query(..., description="要分析的文本", min_length=1, max_length=10000)
):
    """
    获取分析统计信息
    
    获取文本分析的详细统计信息
    
    Args:
        text: 要分析的文本
        
    Returns:
        Dict[str, Any]: 统计信息
    """
    try:
        logger.info(f"📊 获取分析统计信息，文本长度: {len(text)} 字符")
        
        # 分析文本
        result = analysis_service.analyze_text(text)
        
        # 获取统计信息
        stats = analysis_service.get_analysis_statistics(result)
        
        response = {
            "analysis_summary": stats["basic_stats"],
            "speaker_statistics": stats["speaker_stats"],
            "quality_metrics": {
                "quality_score": stats["quality_score"],
                "is_successful": stats["is_successful"],
                "average_confidence": result.average_confidence,
                "fallback_count": result.fallback_count
            },
            "performance_metrics": {
                "total_processing_time": result.total_processing_time,
                "segments_per_second": result.total_segments / result.total_processing_time if result.total_processing_time > 0 else 0,
                "llm_calls_made": result.llm_calls_made,
                "context_used": result.context_used
            }
        }
        
        logger.info("✅ 统计信息生成完成")
        return response
        
    except Exception as e:
        error_msg = f"获取分析统计信息失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)


@router.get("/health")
async def health_check():
    """
    健康检查
    
    Returns:
        Dict[str, Any]: 健康状态
    """
    return {
        "status": "healthy",
        "service": "text-analysis",
        "version": "1.0.0",
        "timestamp": time.time()
    }