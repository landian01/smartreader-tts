# -*- coding: utf-8 -*-
"""
Speakers API Routes
说话人管理API路由
"""

import time
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from ...core.analysis.models import Speaker, VoiceCharacteristicType, GenderType, AgeGroup
from ...core.analysis.context_manager import ContextManager
from ...utils.logger import get_logger

router = APIRouter(prefix="/speakers", tags=["说话人管理"])
logger = get_logger("speakers_api")

# 全局上下文管理器
context_manager = ContextManager()

# 请求模型
class SpeakerCreateRequest(BaseModel):
    """创建说话人请求"""
    name: str = Field(..., description="说话人名称", min_length=1, max_length=50)
    description: Optional[str] = Field(None, description="说话人描述")
    voice_characteristics: Optional[Dict[str, Any]] = Field(None, description="声音特征")
    gender: Optional[GenderType] = Field(None, description="性别")
    age_group: Optional[AgeGroup] = Field(None, description="年龄组")
    voice_id: Optional[str] = Field(None, description="语音ID")

class SpeakerUpdateRequest(BaseModel):
    """更新说话人请求"""
    name: Optional[str] = Field(None, description="说话人名称", min_length=1, max_length=50)
    description: Optional[str] = Field(None, description="说话人描述")
    voice_characteristics: Optional[Dict[str, Any]] = Field(None, description="声音特征")
    gender: Optional[GenderType] = Field(None, description="性别")
    age_group: Optional[AgeGroup] = Field(None, description="年龄组")
    voice_id: Optional[str] = Field(None, description="语音ID")

class VoiceCharacteristicUpdate(BaseModel):
    """声音特征更新"""
    characteristic_type: VoiceCharacteristicType = Field(..., description="特征类型")
    value: Any = Field(..., description="特征值")
    confidence: float = Field(1.0, description="置信度", ge=0.0, le=1.0)

# 响应模型
class SpeakerResponse(BaseModel):
    """说话人响应"""
    name: str
    description: Optional[str]
    voice_characteristics: Optional[Dict[str, Any]]
    gender: Optional[GenderType]
    age_group: Optional[AgeGroup]
    voice_id: Optional[str]
    created_at: float
    updated_at: float
    segments_count: int
    contexts_count: int

class SpeakerStatistics(BaseModel):
    """说话人统计"""
    total_segments: int
    dialogue_segments: int
    narration_segments: int
    emotions_used: List[str]
    average_confidence: float
    first_seen: float
    last_seen: float
    contexts_involved: List[str]

@router.post("/", response_model=Dict[str, Any])
async def create_speaker(request: SpeakerCreateRequest):
    """
    创建新的说话人
    
    Args:
        request: 创建说话人请求
        
    Returns:
        Dict[str, Any]: 创建结果
    """
    try:
        logger.info(f"👤 创建说话人: {request.name}")
        
        # 创建说话人对象
        speaker = Speaker(
            name=request.name,
            description=request.description,
            voice_characteristics=request.voice_characteristics or {},
            gender=request.gender,
            age_group=request.age_group,
            voice_id=request.voice_id
        )
        
        # 添加到全局说话人库
        success = context_manager.add_global_speaker(speaker)
        
        if not success:
            raise HTTPException(status_code=400, detail="说话人已存在")
        
        logger.info(f"✅ 说话人创建成功: {request.name}")
        
        return {
            "success": True,
            "speaker": speaker.model_dump(),
            "message": f"说话人 {request.name} 创建成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"创建说话人失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/", response_model=List[SpeakerResponse])
async def list_speakers(
    limit: int = Query(100, description="返回数量限制", ge=1, le=1000),
    offset: int = Query(0, description="偏移量", ge=0),
    gender: Optional[GenderType] = Query(None, description="性别筛选"),
    age_group: Optional[AgeGroup] = Query(None, description="年龄组筛选"),
    search: Optional[str] = Query(None, description="搜索关键词")
):
    """
    获取说话人列表
    
    Args:
        limit: 返回数量限制
        offset: 偏移量
        gender: 性别筛选
        age_group: 年龄组筛选
        search: 搜索关键词
        
    Returns:
        List[SpeakerResponse]: 说话人列表
    """
    try:
        logger.info("📋 获取说话人列表")
        
        speakers = context_manager.get_global_speakers(
            limit=limit,
            offset=offset,
            gender=gender,
            age_group=age_group,
            search=search
        )
        
        # 转换为响应格式
        speaker_responses = []
        for speaker in speakers:
            # 获取说话人统计信息
            stats = context_manager.get_speaker_statistics(speaker.name)
            
            response = SpeakerResponse(
                name=speaker.name,
                description=speaker.description,
                voice_characteristics=speaker.voice_characteristics,
                gender=speaker.gender,
                age_group=speaker.age_group,
                voice_id=speaker.voice_id,
                created_at=speaker.created_at,
                updated_at=speaker.updated_at,
                segments_count=stats.get("total_segments", 0) if stats else 0,
                contexts_count=len(stats.get("contexts_involved", [])) if stats else 0
            )
            speaker_responses.append(response)
        
        logger.info(f"✅ 返回 {len(speaker_responses)} 个说话人")
        
        return speaker_responses
        
    except Exception as e:
        error_msg = f"获取说话人列表失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/{speaker_name}", response_model=Dict[str, Any])
async def get_speaker(speaker_name: str):
    """
    获取指定说话人信息
    
    Args:
        speaker_name: 说话人名称
        
    Returns:
        Dict[str, Any]: 说话人信息
    """
    try:
        logger.info(f"🔍 获取说话人: {speaker_name}")
        
        speaker = context_manager.get_global_speaker(speaker_name)
        
        if not speaker:
            raise HTTPException(status_code=404, detail="说话人不存在")
        
        # 获取统计信息
        stats = context_manager.get_speaker_statistics(speaker_name)
        
        # 获取相关上下文
        contexts = context_manager.get_speaker_contexts(speaker_name)
        
        logger.info(f"✅ 获取说话人成功: {speaker_name}")
        
        return {
            "speaker": speaker.model_dump(),
            "statistics": stats,
            "contexts": contexts
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"获取说话人失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.put("/{speaker_name}", response_model=Dict[str, Any])
async def update_speaker(speaker_name: str, request: SpeakerUpdateRequest):
    """
    更新说话人信息
    
    Args:
        speaker_name: 说话人名称
        request: 更新请求
        
    Returns:
        Dict[str, Any]: 更新结果
    """
    try:
        logger.info(f"🔄 更新说话人: {speaker_name}")
        
        # 获取现有说话人
        speaker = context_manager.get_global_speaker(speaker_name)
        
        if not speaker:
            raise HTTPException(status_code=404, detail="说话人不存在")
        
        # 更新字段
        if request.name is not None and request.name != speaker_name:
            # 如果要修改名称，先删除旧的，再创建新的
            context_manager.remove_global_speaker(speaker_name)
            speaker.name = request.name
            context_manager.add_global_speaker(speaker)
            speaker_name = request.name
        
        if request.description is not None:
            speaker.description = request.description
        
        if request.voice_characteristics is not None:
            speaker.voice_characteristics.update(request.voice_characteristics)
        
        if request.gender is not None:
            speaker.gender = request.gender
        
        if request.age_group is not None:
            speaker.age_group = request.age_group
        
        if request.voice_id is not None:
            speaker.voice_id = request.voice_id
        
        speaker.updated_at = time.time()
        
        logger.info(f"✅ 说话人更新成功: {speaker_name}")
        
        return {
            "success": True,
            "speaker": speaker.model_dump(),
            "message": f"说话人 {speaker_name} 更新成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"更新说话人失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.delete("/{speaker_name}", response_model=Dict[str, Any])
async def delete_speaker(speaker_name: str):
    """
    删除说话人
    
    Args:
        speaker_name: 说话人名称
        
    Returns:
        Dict[str, Any]: 删除结果
    """
    try:
        logger.info(f"🗑️ 删除说话人: {speaker_name}")
        
        success = context_manager.remove_global_speaker(speaker_name)
        
        if not success:
            raise HTTPException(status_code=404, detail="说话人不存在")
        
        logger.info(f"✅ 说话人删除成功: {speaker_name}")
        
        return {
            "success": True,
            "message": f"说话人 {speaker_name} 已删除"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"删除说话人失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.post("/{speaker_name}/voice-characteristics", response_model=Dict[str, Any])
async def add_voice_characteristic(speaker_name: str, request: VoiceCharacteristicUpdate):
    """
    添加声音特征
    
    Args:
        speaker_name: 说话人名称
        request: 声音特征更新
        
    Returns:
        Dict[str, Any]: 更新结果
    """
    try:
        logger.info(f"🎵 添加声音特征: {speaker_name} - {request.characteristic_type}")
        
        # 获取说话人
        speaker = context_manager.get_global_speaker(speaker_name)
        
        if not speaker:
            raise HTTPException(status_code=404, detail="说话人不存在")
        
        # 添加声音特征
        speaker.add_voice_characteristic(
            characteristic_type=request.characteristic_type,
            value=request.value,
            confidence=request.confidence
        )
        
        speaker.updated_at = time.time()
        
        logger.info(f"✅ 声音特征添加成功: {speaker_name}")
        
        return {
            "success": True,
            "speaker": speaker.model_dump(),
            "message": f"声音特征 {request.characteristic_type} 添加成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"添加声音特征失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/{speaker_name}/statistics", response_model=SpeakerStatistics)
async def get_speaker_statistics(speaker_name: str):
    """
    获取说话人统计信息
    
    Args:
        speaker_name: 说话人名称
        
    Returns:
        SpeakerStatistics: 统计信息
    """
    try:
        logger.info(f"📊 获取说话人统计: {speaker_name}")
        
        # 验证说话人存在
        speaker = context_manager.get_global_speaker(speaker_name)
        
        if not speaker:
            raise HTTPException(status_code=404, detail="说话人不存在")
        
        # 获取统计信息
        stats = context_manager.get_speaker_statistics(speaker_name)
        
        if not stats:
            raise HTTPException(status_code=404, detail="统计信息不存在")
        
        logger.info(f"✅ 统计信息获取成功: {speaker_name}")
        
        return SpeakerStatistics(**stats)
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"获取说话人统计失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/{speaker_name}/contexts", response_model=List[str])
async def get_speaker_contexts(speaker_name: str):
    """
    获取说话人相关的上下文
    
    Args:
        speaker_name: 说话人名称
        
    Returns:
        List[str]: 上下文ID列表
    """
    try:
        logger.info(f"🔗 获取说话人相关上下文: {speaker_name}")
        
        # 验证说话人存在
        speaker = context_manager.get_global_speaker(speaker_name)
        
        if not speaker:
            raise HTTPException(status_code=404, detail="说话人不存在")
        
        # 获取相关上下文
        contexts = context_manager.get_speaker_contexts(speaker_name)
        
        logger.info(f"✅ 找到 {len(contexts)} 个相关上下文")
        
        return contexts
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"获取说话人相关上下文失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/{speaker_name}/segments", response_model=Dict[str, Any])
async def get_speaker_segments(
    speaker_name: str,
    limit: int = Query(50, description="返回数量限制", ge=1, le=1000),
    offset: int = Query(0, description="偏移量", ge=0),
    context_id: Optional[str] = Query(None, description="上下文筛选")
):
    """
    获取说话人的文本片段
    
    Args:
        speaker_name: 说话人名称
        limit: 返回数量限制
        offset: 偏移量
        context_id: 上下文筛选
        
    Returns:
        Dict[str, Any]: 片段列表
    """
    try:
        logger.info(f"📄 获取说话人片段: {speaker_name}")
        
        # 验证说话人存在
        speaker = context_manager.get_global_speaker(speaker_name)
        
        if not speaker:
            raise HTTPException(status_code=404, detail="说话人不存在")
        
        # 获取片段
        segments = context_manager.get_speaker_segments(
            speaker_name=speaker_name,
            limit=limit,
            offset=offset,
            context_id=context_id
        )
        
        # 获取总数
        total_count = context_manager.get_speaker_segments_count(speaker_name, context_id)
        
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
        error_msg = f"获取说话人片段失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/search/suggest", response_model=List[str])
async def suggest_speakers(
    query: str = Query(..., description="搜索查询", min_length=1, max_length=50),
    limit: int = Query(10, description="建议数量限制", ge=1, le=50)
):
    """
    说话人搜索建议
    
    Args:
        query: 搜索查询
        limit: 建议数量限制
        
    Returns:
        List[str]: 建议的说话人名称列表
    """
    try:
        logger.info(f"🔍 说话人搜索建议: {query}")
        
        suggestions = context_manager.suggest_speakers(query, limit)
        
        logger.info(f"✅ 返回 {len(suggestions)} 个建议")
        
        return suggestions
        
    except Exception as e:
        error_msg = f"说话人搜索建议失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/statistics/summary", response_model=Dict[str, Any])
async def get_speakers_summary():
    """
    获取说话人总体统计摘要
    
    Returns:
        Dict[str, Any]: 统计摘要
    """
    try:
        logger.info("📊 获取说话人总体统计")
        
        summary = context_manager.get_speakers_summary()
        
        logger.info("✅ 统计摘要获取成功")
        
        return summary
        
    except Exception as e:
        error_msg = f"获取说话人总体统计失败: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)