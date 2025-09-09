# -*- coding: utf-8 -*-
"""
TTS API Routes
文本转语音API路由
"""

import os
import sys
import json
import yaml
import time
from io import BytesIO
from typing import Optional, Dict, Any
from fastapi import APIRouter, Query, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import soundfile as sf

# 添加GPT_SoVITS_infer路径
current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, current_dir)
sys.path.append(os.path.join(current_dir, "GPT_SoVITS_infer"))

from ...core.analysis.models import AnalysisResult, SegmentType, EmotionType
from ...services.analysis_service import AnalysisService
from ...utils.logger import get_logger

router = APIRouter(prefix="/tts", tags=["文本转语音"])
logger = get_logger("tts_api")

# 全局变量
tts_engine = None
tts_config = None
models_config = None

# 初始化TTS引擎
def init_tts_engine():
    """初始化TTS引擎"""
    global tts_engine, tts_config, models_config
    
    try:
        # 尝试导入GPT-SoVITS模块
        from GPT_SoVITS_infer.TTS_infer_pack.TTS import TTS, TTS_Config
        
        # 加载配置
        config_path = os.path.join(current_dir, "config", "tts_infer.yaml")
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                tts_config = yaml.safe_load(f)
        
        # 加载模型配置
        models_path = os.path.join(current_dir, "config", "models.json")
        if os.path.exists(models_path):
            with open(models_path, 'r', encoding='utf-8') as f:
                models_config = json.load(f)
        
        # 初始化TTS引擎
        if tts_config:
            tts_engine = TTS(TTS_Config(**tts_config))
            logger.info("✅ TTS引擎初始化成功")
        else:
            logger.warning("⚠️ 未找到TTS配置文件")
            
    except ImportError as e:
        logger.warning(f"⚠️ GPT-SoVITS模块导入失败: {e}")
        logger.info("📝 将使用模拟模式运行")
    except Exception as e:
        logger.error(f"❌ TTS引擎初始化失败: {e}")

# 初始化
init_tts_engine()

# 请求模型
class TTSRequest(BaseModel):
    """TTS请求模型"""
    text: str = Field(..., description="要转换的文本", min_length=1, max_length=5000)
    speaker: str = Field(..., description="说话人名称")
    speed: float = Field(1.0, description="语速", ge=0.5, le=2.0)
    emotion: str = Field("normal", description="情感")
    language: str = Field("zh", description="语言")

class SmartTTSRequest(BaseModel):
    """智能TTS请求模型"""
    text: str = Field(..., description="要转换的文本", min_length=1, max_length=10000)
    speed: float = Field(1.0, description="默认语速", ge=0.5, le=2.0)
    default_speaker: str = Field("旁白", description="默认说话人")
    enable_analysis: bool = Field(True, description="是否启用智能分析")
    language: str = Field("zh", description="语言")

class TTSResponse(BaseModel):
    """TTS响应模型"""
    success: bool = Field(..., description="是否成功")
    audio_data: Optional[str] = Field(None, description="音频数据（Base64）")
    audio_url: Optional[str] = Field(None, description="音频URL")
    processing_time: Optional[float] = Field(None, description="处理时间")
    error_message: Optional[str] = Field(None, description="错误信息")
    speaker_used: Optional[str] = Field(None, description="使用的说话人")
    emotion_used: Optional[str] = Field(None, description="使用的情感")

@router.get("/config")
async def get_config():
    """获取TTS配置"""
    try:
        if not models_config:
            # 返回默认配置
            return {
                "speakers": {
                    "旁白": {"emotions": ["normal"], "description": "默认旁白声音"},
                    "钟离": {"emotions": ["normal", "calm"], "description": "钟离角色声音"}
                },
                "emotions": ["normal", "happy", "sad", "angry", "calm"],
                "languages": ["zh", "en"],
                "default_speed": 1.0
            }
        
        return {
            "speakers": models_config.get("speakers", {}),
            "emotions": models_config.get("emotions", ["normal"]),
            "languages": models_config.get("languages", ["zh"]),
            "default_speed": models_config.get("default_speed", 1.0)
        }
        
    except Exception as e:
        logger.error(f"获取配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")

@router.post("/synthesize", response_model=TTSResponse)
async def synthesize_speech(request: TTSRequest):
    """
    语音合成
    
    将文本转换为语音
    
    Args:
        request: TTS请求
        
    Returns:
        TTSResponse: 合成结果
    """
    start_time = time.time()
    
    try:
        logger.info(f"🎤 收到TTS请求，说话人: {request.speaker}, 文本长度: {len(request.text)}")
        
        # 验证说话人
        if models_config and request.speaker not in models_config.get("speakers", {}):
            logger.warning(f"未知的说话人: {request.speaker}")
            # 使用默认说话人
            request.speaker = list(models_config.get("speakers", {}).keys())[0]
        
        # 生成音频
        audio_data = await _generate_audio(
            text=request.text,
            speaker=request.speaker,
            speed=request.speed,
            emotion=request.emotion
        )
        
        processing_time = time.time() - start_time
        
        logger.info(f"✅ TTS合成完成，耗时: {processing_time:.2f}秒")
        
        return TTSResponse(
            success=True,
            audio_data=audio_data,
            processing_time=processing_time,
            speaker_used=request.speaker,
            emotion_used=request.emotion
        )
        
    except Exception as e:
        processing_time = time.time() - start_time
        error_msg = f"TTS合成失败: {str(e)}"
        logger.error(error_msg)
        
        return TTSResponse(
            success=False,
            error_message=error_msg,
            processing_time=processing_time
        )

@router.post("/smart-synthesize", response_model=TTSResponse)
async def smart_synthesize_speech(request: SmartTTSRequest):
    """
    智能语音合成
    
    自动分析文本，识别角色和情感，然后合成语音
    
    Args:
        request: 智能TTS请求
        
    Returns:
        TTSResponse: 合成结果
    """
    start_time = time.time()
    
    try:
        logger.info(f"🧠 收到智能TTS请求，文本长度: {len(request.text)}")
        
        if not request.enable_analysis:
            # 直接使用默认说话人合成
            audio_data = await _generate_audio(
                text=request.text,
                speaker=request.default_speaker,
                speed=request.speed,
                emotion="normal"
            )
            
            processing_time = time.time() - start_time
            
            return TTSResponse(
                success=True,
                audio_data=audio_data,
                processing_time=processing_time,
                speaker_used=request.default_speaker,
                emotion_used="normal"
            )
        
        # 分析文本
        analysis_service = AnalysisService()
        analysis_result = analysis_service.analyze_text(request.text)
        
        # 合成所有片段
        audio_segments = []
        for segment in analysis_result.segments:
            # 确定说话人
            speaker = segment.speaker if segment.speaker else request.default_speaker
            
            # 确定情感
            emotion = segment.emotion.value if segment.emotion else "normal"
            
            # 生成音频
            segment_audio = await _generate_audio(
                text=segment.text,
                speaker=speaker,
                speed=request.speed,
                emotion=emotion
            )
            
            if segment_audio:
                audio_segments.append(segment_audio)
        
        # 合并音频片段
        if audio_segments:
            combined_audio = _combine_audio_segments(audio_segments)
        else:
            # 如果没有成功生成的片段，使用默认设置
            combined_audio = await _generate_audio(
                text=request.text,
                speaker=request.default_speaker,
                speed=request.speed,
                emotion="normal"
            )
        
        processing_time = time.time() - start_time
        
        logger.info(f"✅ 智能TTS合成完成，处理了 {len(analysis_result.segments)} 个片段，耗时: {processing_time:.2f}秒")
        
        return TTSResponse(
            success=True,
            audio_data=combined_audio,
            processing_time=processing_time,
            speaker_used="multiple" if len(analysis_result.segments) > 1 else request.default_speaker,
            emotion_used="auto"
        )
        
    except Exception as e:
        processing_time = time.time() - start_time
        error_msg = f"智能TTS合成失败: {str(e)}"
        logger.error(error_msg)
        
        return TTSResponse(
            success=False,
            error_message=error_msg,
            processing_time=processing_time
        )

@router.get("/synthesize")
async def synthesize_speech_get(
    text: str = Query(..., description="要转换的文本", min_length=1, max_length=5000),
    spk: str = Query(..., description="说话人名称"),
    speed: float = Query(1.0, description="语速", ge=0.5, le=2.0),
    emotion: str = Query("normal", description="情感")
):
    """
    兼容性TTS接口（GET方式）
    
    兼容原有的WebTTS格式接口
    
    Args:
        text: 要转换的文本
        spk: 说话人名称
        speed: 语速
        emotion: 情感
        
    Returns:
        StreamingResponse: 音频流
    """
    try:
        logger.info(f"🎤 收到兼容性TTS请求，说话人: {spk}, 文本长度: {len(text)}")
        
        # 生成音频
        audio_data = await _generate_audio(
            text=text,
            speaker=spk,
            speed=speed,
            emotion=emotion
        )
        
        if not audio_data:
            raise HTTPException(status_code=500, detail="音频生成失败")
        
        # 返回音频流
        return StreamingResponse(
            BytesIO(audio_data),
            media_type="audio/wav",
            headers={"Content-Disposition": "attachment; filename=speech.wav"}
        )
        
    except Exception as e:
        logger.error(f"兼容性TTS请求失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"TTS合成失败: {str(e)}")

async def _generate_audio(text: str, speaker: str, speed: float, emotion: str) -> Optional[bytes]:
    """
    生成音频数据
    
    Args:
        text: 文本内容
        speaker: 说话人
        speed: 语速
        emotion: 情感
        
    Returns:
        Optional[bytes]: 音频数据（WAV格式）
    """
    if not tts_engine:
        # 模拟模式 - 返回空音频
        logger.warning("使用模拟模式生成音频")
        return None
    
    try:
        # 调用TTS引擎
        audio_data = tts_engine.infer(
            text=text,
            speaker=speaker,
            speed=speed,
            emotion=emotion
        )
        
        # 转换为WAV格式
        with BytesIO() as buffer:
            sf.write(buffer, audio_data, 22050, format='WAV')
            return buffer.getvalue()
            
    except Exception as e:
        logger.error(f"音频生成失败: {str(e)}")
        return None

def _combine_audio_segments(audio_segments: list) -> bytes:
    """
    合并音频片段
    
    Args:
        audio_segments: 音频片段列表
        
    Returns:
        bytes: 合并后的音频数据
    """
    try:
        import numpy as np
        
        # 读取所有音频片段
        audio_data_list = []
        for segment in audio_segments:
            if segment:
                data, sr = sf.read(BytesIO(segment))
                audio_data_list.append(data)
        
        if not audio_data_list:
            return b""
        
        # 合并音频
        combined_audio = np.concatenate(audio_data_list)
        
        # 转换为WAV格式
        with BytesIO() as buffer:
            sf.write(buffer, combined_audio, 22050, format='WAV')
            return buffer.getvalue()
            
    except Exception as e:
        logger.error(f"音频合并失败: {str(e)}")
        return audio_segments[0] if audio_segments else b""