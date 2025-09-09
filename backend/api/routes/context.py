# -*- coding: utf-8 -*-
"""
Context API Routes
上下文管理API路由
"""

import time
import uuid
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from ...core.analysis.context_manager import ContextManager
from ...core.analysis.models import TextSegment, Speaker, EmotionType
from ...utils.logger import get_logger

router = APIRouter(prefix="/context", tags=["上下文管理"])
logger = get_logger("context_api")

# 全局上下文管理器
context_manager = ContextManager()

# 请求模型
class ContextCreateRequest(BaseModel):
    """创建上下文请求"""
    name: str = Field(..., description="上下文名称")
    description: Optional[str] = Field(None, description="上下文描述")
    initial_text: Optional[str] = Field(None, description="初始文本")
    language: str = Field("zh", description="语言")

class ContextUpdateRequest(BaseModel):
    """更新上下文请求"""
    name: Optional[str] = Field(None, description="上下文名称")
    description: Optional[str] = Field(None, description="上下文描述")
    add_text: Optional[str] = Field(None, description="要添加的文本")

class SpeakerAddRequest(BaseModel):
    """添加说话人请求"""
    name: str = Field(..., description="说话人名称")
    description: Optional[str] = Field(None, description="说话人描述")
    voice_characteristics: Optional[Dict[str, Any]] = Field(None, description="声音特征")
    gender: Optional[str] = Field(None, description="性别")
    age_group: Optional[str] = Field(None, description="年龄组")

class ContextAnalysisRequest(BaseModel):
    """上下文分析请求"""
    text: str = Field(..., description="要分析的文本", min_length=1, max_length=10000)
    analysis_type: str = Field("basic", description="分析类型")
    enable_context: bool = Field(True, description="是否启用上下文分析")

# 响应模型
class ContextInfo(BaseModel):
    """上下文信息"""
    context_id: str
    name: str
    description: Optional[str]
    created_at: float
    updated_at: float
    speakers_count: int
    segments_count: int
    language: str

class SpeakerInfo(BaseModel):
    """说话人信息"""
    name: str
    description: Optional[str]
    voice_characteristics: Optional[Dict[str, Any]]
    gender: Optional[str]
    age_group: Optional[str]
    first_seen: float
    last_seen: float
    segments_count: int

@router.post("/create", response_model=Dict[str, Any])
async def create_context(request: ContextCreateRequest):
    """
    创建新的上下文
    
    Args:
        request: 创建上下文请求
        
    Returns:
        Dict[str, Any]: 创建结果
    """
    try:
        logger.info(f"🆕 创建上下文: {request.name}")
        
        # 创建上下文
        context_id = context_manager.create_context(
            name=request.name,
            description=request.description,
            language=request.language
        )
        
        # 如果有初始文本，添加到上下文
        if request.initial_text:
            context_manager.add_text_to_context(
                context_id=context_id,
                text=request.initial_text
            )
        
        context_info = context_manager.get_context_info(context_id)
        
        logger.info(f"✅ 上下文创建成功: {context_id}")
        
        return {
            "success": True,
            "context_id": context_id,
            "context_info": context_info
        }
        
    except Exception as e:
        error_msg = f"创建上下文失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/list", response_model=List[ContextInfo])
async def list_contexts():
    """
    获取所有上下文列表
    
    Returns:
        List[ContextInfo]: 上下文列表
    """
    try:
        logger.info("📋 获取上下文列表")
        
        contexts = context_manager.list_contexts()
        
        logger.info(f"✅ 找到 {len(contexts)} 个上下文")
        
        return contexts
        
    except Exception as e:
        error_msg = f"获取上下文列表失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/{context_id}", response_model=Dict[str, Any])
async def get_context(context_id: str):
    """
    获取指定上下文信息
    
    Args:
        context_id: 上下文ID
        
    Returns:
        Dict[str, Any]: 上下文信息
    """
    try:
        logger.info(f"🔍 获取上下文: {context_id}")
        
        context_info = context_manager.get_context_info(context_id)
        
        if not context_info:
            raise HTTPException(status_code=404, detail="上下文不存在")
        
        # 获取说话人信息
        speakers = context_manager.get_context_speakers(context_id)
        
        # 获取最近的片段
        recent_segments = context_manager.get_recent_segments(context_id, limit=10)
        
        logger.info(f"✅ 获取上下文成功: {context_id}")
        
        return {
            "context_info": context_info,
            "speakers": speakers,
            "recent_segments": recent_segments,
            "statistics": context_manager.get_context_statistics(context_id)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"获取上下文失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.put("/{context_id}", response_model=Dict[str, Any])
async def update_context(context_id: str, request: ContextUpdateRequest):
    """
    更新上下文
    
    Args:
        context_id: 上下文ID
        request: 更新请求
        
    Returns:
        Dict[str, Any]: 更新结果
    """
    try:
        logger.info(f"🔄 更新上下文: {context_id}")
        
        # 更新上下文信息
        if request.name:
            context_manager.update_context_name(context_id, request.name)
        
        if request.description:
            context_manager.update_context_description(context_id, request.description)
        
        # 添加文本
        if request.add_text:
            context_manager.add_text_to_context(context_id, request.add_text)
        
        context_info = context_manager.get_context_info(context_id)
        
        logger.info(f"✅ 上下文更新成功: {context_id}")
        
        return {
            "success": True,
            "context_id": context_id,
            "context_info": context_info
        }
        
    except Exception as e:
        error_msg = f"更新上下文失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.delete("/{context_id}", response_model=Dict[str, Any])
async def delete_context(context_id: str):
    """
    删除上下文
    
    Args:
        context_id: 上下文ID
        
    Returns:
        Dict[str, Any]: 删除结果
    """
    try:
        logger.info(f"🗑️ 删除上下文: {context_id}")
        
        success = context_manager.delete_context(context_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="上下文不存在")
        
        logger.info(f"✅ 上下文删除成功: {context_id}")
        
        return {
            "success": True,
            "message": f"上下文 {context_id} 已删除"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"删除上下文失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.post("/{context_id}/speakers", response_model=Dict[str, Any])
async def add_speaker_to_context(context_id: str, request: SpeakerAddRequest):
    """
    向上下文添加说话人
    
    Args:
        context_id: 上下文ID
        request: 添加说话人请求
        
    Returns:
        Dict[str, Any]: 添加结果
    """
    try:
        logger.info(f"👥 向上下文添加说话人: {context_id} - {request.name}")
        
        # 创建说话人对象
        speaker = Speaker(
            name=request.name,
            description=request.description,
            voice_characteristics=request.voice_characteristics or {}
        )
        
        # 添加说话人
        success = context_manager.add_speaker_to_context(context_id, speaker)
        
        if not success:
            raise HTTPException(status_code=404, detail="上下文不存在")
        
        # 获取更新后的说话人列表
        speakers = context_manager.get_context_speakers(context_id)
        
        logger.info(f"✅ 说话人添加成功: {request.name}")
        
        return {
            "success": True,
            "speaker": request.name,
            "speakers_count": len(speakers)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"添加说话人失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/{context_id}/speakers", response_model=List[SpeakerInfo])
async def get_context_speakers(context_id: str):
    """
    获取上下文中的说话人列表
    
    Args:
        context_id: 上下文ID
        
    Returns:
        List[SpeakerInfo]: 说话人列表
    """
    try:
        logger.info(f"👥 获取上下文说话人: {context_id}")
        
        speakers = context_manager.get_context_speakers(context_id)
        
        if speakers is None:
            raise HTTPException(status_code=404, detail="上下文不存在")
        
        logger.info(f"✅ 找到 {len(speakers)} 个说话人")
        
        return speakers
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"获取说话人列表失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.post("/{context_id}/analyze", response_model=Dict[str, Any])
async def analyze_with_context(context_id: str, request: ContextAnalysisRequest):
    """
    使用上下文分析文本
    
    Args:
        context_id: 上下文ID
        request: 分析请求
        
    Returns:
        Dict[str, Any]: 分析结果
    """
    try:
        logger.info(f"🧠 使用上下文分析文本: {context_id}")
        
        start_time = time.time()
        
        # 分析文本
        result = context_manager.analyze_with_context(
            context_id=context_id,
            text=request.text,
            analysis_type=request.analysis_type,
            enable_context=request.enable_context
        )
        
        processing_time = time.time() - start_time
        
        # 获取上下文统计信息
        context_stats = context_manager.get_context_statistics(context_id)
        
        logger.info(f"✅ 上下文分析完成，耗时: {processing_time:.2f}秒")
        
        return {
            "success": True,
            "analysis_result": result,
            "context_statistics": context_stats,
            "processing_time": processing_time
        }
        
    except Exception as e:
        error_msg = f"上下文分析失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/{context_id}/segments", response_model=Dict[str, Any])
async def get_context_segments(
    context_id: str,
    limit: int = Query(50, description="返回片段数量限制", ge=1, le=1000),
    offset: int = Query(0, description="偏移量", ge=0),
    speaker: Optional[str] = Query(None, description="说话人筛选"),
    segment_type: Optional[str] = Query(None, description="片段类型筛选")
):
    """
    获取上下文中的文本片段
    
    Args:
        context_id: 上下文ID
        limit: 返回片段数量限制
        offset: 偏移量
        speaker: 说话人筛选
        segment_type: 片段类型筛选
        
    Returns:
        Dict[str, Any]: 片段列表
    """
    try:
        logger.info(f"📄 获取上下文片段: {context_id}")
        
        segments = context_manager.get_context_segments(
            context_id=context_id,
            limit=limit,
            offset=offset,
            speaker=speaker,
            segment_type=segment_type
        )
        
        if segments is None:
            raise HTTPException(status_code=404, detail="上下文不存在")
        
        # 获取总数
        total_count = context_manager.get_context_segments_count(context_id)
        
        logger.info(f"✅ 返回 {len(segments)} 个片段")
        
        return {
            "segments": segments,
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "has_more": offset + len(segments) < total_count
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"获取上下文片段失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/{context_id}/statistics", response_model=Dict[str, Any])
async def get_context_statistics(context_id: str):
    """
    获取上下文统计信息
    
    Args:
        context_id: 上下文ID
        
    Returns:
        Dict[str, Any]: 统计信息
    """
    try:
        logger.info(f"📊 获取上下文统计: {context_id}")
        
        stats = context_manager.get_context_statistics(context_id)
        
        if stats is None:
            raise HTTPException(status_code=404, detail="上下文不存在")
        
        logger.info(f"✅ 统计信息获取成功: {context_id}")
        
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"获取上下文统计失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.delete("/{context_id}/clear", response_model=Dict[str, Any])
async def clear_context(context_id: str):
    """
    清空上下文内容（保留上下文本身）
    
    Args:
        context_id: 上下文ID
        
    Returns:
        Dict[str, Any]: 清空结果
    """
    try:
        logger.info(f"🧹 清空上下文: {context_id}")
        
        success = context_manager.clear_context(context_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="上下文不存在")
        
        logger.info(f"✅ 上下文清空成功: {context_id}")
        
        return {
            "success": True,
            "message": f"上下文 {context_id} 已清空"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"清空上下文失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)