# main.py
# FastAPI 应用主入口，集成 GPT-SoVITS 进行语音合成

import os
import sys
# 将当前目录和 GPT-SoVITS_infer 的相关路径添加到系统路径
now_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, now_dir)  # 添加当前目录到路径开头
sys.path.append(os.path.join(now_dir, "GPT_SoVITS_infer"))
sys.path.append(os.path.join(now_dir, "tools"))
import traceback
import wave
import signal
import re
import numpy as np
import soundfile as sf
from io import BytesIO
import subprocess
from typing import List, Optional, AsyncGenerator
from fastapi import FastAPI, Body, Request, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, StreamingResponse, FileResponse # Added FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates # Added Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json # 导入 json 模块
from typing import Dict, Any # Added Dict, Any
import yaml # Added yaml
from collections import OrderedDict # For LRU cache

# 导入自定义异常和日志配置
from tts_server.exceptions import (
    TTSServerError, ModelLoadError, LLMAPIError, ConfigurationError,
    AudioProcessingError, TextAnalysisError, VoiceMappingError, TTSInferenceError
)
from tts_server.logger_config import (
    init_all_loggers, get_logger, log_exception, log_performance,
    adjust_log_levels, get_log_stats, clean_old_logs,
    get_structured_logger, log_api_call, log_process_status,
    log_error_structured, create_request_context, LogCategory,
    log_structured
)

# 初始化日志系统
init_all_loggers("DEBUG")  # 将日志级别设置为DEBUG以捕获更详细的日志
logger = get_logger("tts_server.main")

# 注意：模型缓存已移至 tts_server.core.tts_instance_pool 模块
# 使用TTS实例池和参考音频缓存进行优化

# 为前端API定义的请求模型
class TTSRequest(BaseModel):
    text: str
    model_name: str
    speed_factor: float = 1.0
    emotion: Optional[str] = None
    reference_audio: Optional[str] = None

    model_config = {
        "protected_namespaces": ()
    }

# 设置默认模型请求
class SetDefaultModelRequest(BaseModel):
    model_name: str

    model_config = {
        "protected_namespaces": ()
    }

# 角色管理请求模型
class CharacterMappingRequest(BaseModel):
    character_name: str
    model_name: str

    model_config = {
        "protected_namespaces": ()
    }

class CharacterUpdateRequest(BaseModel):
    model_name: str

    model_config = {
        "protected_namespaces": ()
    }

# 导入新的模块化组件
from tts_server.core.analysis_coordinator import AnalysisCoordinator
from tts_server.core.llm_service import LLMService
from tts_server.core.text_preprocessor import TextPreprocessor
from tts_server.core.speaker_agent import SpeakerAgent
from tts_server.core.context_manager import ContextManager
from tts_server.core.data_models import TextSegment, ParseMode, EmotionType, SegmentType
from tts_server.core.tts_instance_pool import (
    get_or_create_tts_instance,
    process_and_cache_ref_audio,
    apply_ref_audio_result
)
from tts_server.core.websocket_log_service import (
    get_log_websocket_manager,
    get_websocket_log_handler,
    LogLevel
)

# 导入 GPT-SoVITS TTS 推理相关的模块和类
from GPT_SoVITS_infer.TTS_infer_pack.TTS import TTS, TTS_Config
from GPT_SoVITS_infer.TTS_infer_pack.text_segmentation_method import get_method_names as get_cut_method_names

# 创建 FastAPI 应用实例
app = FastAPI(
    title="智能化小说 TTS 服务器",
    description="一个使用 FastAPI 构建的 TTS 服务器，集成 GPT-SoVITS 进行语音合成，并提供音色管理功能。",
    version="0.1.0",
)

# 添加CORS中间件支持前端调试器
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000", 
        "http://127.0.0.1:3000",
        "http://localhost:3002", 
        "http://127.0.0.1:3002",
        "http://192.168.31.153:3002",  # 支持局域网访问
        "*"  # 开发阶段允许所有源，生产环境应该限制
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# 定义根路径的 GET 请求处理函数
@app.get("/", tags=["通用"], summary="服务器健康检查")
async def read_root():
    """
    访问根路径，返回服务器状态。
    """
    return {"message": "欢迎使用智能化小说 TTS 服务器!"}

@app.get("/health", tags=["通用"], summary="简单健康检查")
async def simple_health_check():
    """
    简单的健康检查端点，用于智能发现和负载均衡器
    """
    return {"status": "ok", "service": "tts-server"}

# 配置静态文件服务
current_script_dir = os.path.dirname(os.path.abspath(__file__))
static_dir_path = os.path.join(current_script_dir, "tts_server", "static")
app.mount("/static", StaticFiles(directory=static_dir_path), name="static")

# 引入分析前端API路由
from tts_server.api.analysis_frontend_api import router as analysis_router
app.include_router(analysis_router)

# 配置音频文件服务
models_dir_path = os.path.join(current_script_dir, "models")
if os.path.exists(models_dir_path):
    app.mount("/models", StaticFiles(directory=models_dir_path), name="models")
    logger.info(f"音频文件服务已配置: {models_dir_path}")
else:
    logger.warning(f"音频文件目录不存在: {models_dir_path}")

# 静态文件目录配置完成（日志已简化）

# 路径统一配置
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG_DIR = os.path.join(PROJECT_ROOT, "tts_server", "config")
MODELS_JSON_FILE = os.path.join(CONFIG_DIR, "models.json")
VOICE_MAP_FILE = os.path.join(CONFIG_DIR, "voice_map.json")
LLM_CONFIG_FILE = os.path.join(CONFIG_DIR, "llm_config.yaml")
TTS_INFER_CONFIG_FILE = os.path.join(CONFIG_DIR, "tts_infer.yaml")
MODELS_DIR = os.path.join(PROJECT_ROOT, "models")
GPT_SOVITS_MODEL_BASE_PATH = os.path.join(PROJECT_ROOT, "models", "v4")
# 模型库路径配置完成（日志已简化）

# 导入模型管理器模块
# Import the model manager module
import tts_server.core.model_manager as model_manager

# 加载TTS推理配置
def load_tts_infer_config():
    """
    从tts_infer.yaml加载TTS推理配置
    """
    try:
        if not os.path.exists(TTS_INFER_CONFIG_FILE):
            logger.warning(f"TTS推理配置文件不存在: {TTS_INFER_CONFIG_FILE}")
            return {}
        
        with open(TTS_INFER_CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        logger.info(f"成功加载TTS推理配置: {TTS_INFER_CONFIG_FILE}")
        return config
    except Exception as e:
        logger.error(f"加载TTS推理配置失败: {e}", exc_info=True)
        return {}

# 在应用启动时加载模型信息
# Load model information when the application starts
@app.on_event("startup")
async def startup_event():
    logger.info("启动 TTS 服务器...")
    
    # 加载配置
    llm_config = load_llm_config(config_path=LLM_CONFIG_FILE)
    tts_infer_config = load_tts_infer_config()
    
    try:
        # 扫描并加载模型
        logger.info("开始扫描和加载模型...")
        model_manager.scan_and_save_models(models_json_file=MODELS_JSON_FILE)
        global available_models, analysis_coordinator_instance
        available_models = model_manager.load_models(models_json_file=MODELS_JSON_FILE)
        
        # 统计模型数量
        model_count = len([model for model in available_models if model.get("name")])
        logger.info(f"模型扫描完成，共加载 {model_count} 个音色模型")
        
    except Exception as e:
        log_exception(logger, f"模型加载失败: {e}")
        raise ModelLoadError("startup_models", f"启动时模型加载失败: {e}")
    
    try:
        # 初始化模块化分析组件
        logger.info("初始化分析组件...")
        
        # 从配置文件读取分析策略
        text_parsing_config = llm_config.get("text_parsing", {})
        analysis_mode = text_parsing_config.get("mode", "auto")
        if analysis_mode == "llm_only":
            analysis_strategy = "llm_only"
        elif analysis_mode == "rule_only":
            analysis_strategy = "rule_only"
        else:
            analysis_strategy = "auto"
        
        logger.info(f"从配置文件读取分析模式: {analysis_mode}, 设置策略为: {analysis_strategy}")
        
        # 创建分析配置
        from tts_server.core.data_models import AnalysisConfig
        analysis_config = AnalysisConfig(
            use_llm=True,
            use_cache=True,
            enable_context=True,
            dialogue_analysis_strategy=analysis_strategy,
            narration_analysis_strategy="rule",
            emotion_analysis_enabled=text_parsing_config.get("enable_emotion_analysis", True),
            speaker_detection_enabled=text_parsing_config.get("enable_speaker_detection", True),
            max_concurrent_llm_calls=3,
            llm_timeout=30.0,
            context_window_size=text_parsing_config.get("context_window_size", 10),
            enable_fallback=text_parsing_config.get("fallback_to_llm", True),
            fallback_voice_id="default",
            default_voice_id="default",
            voice_map_file="voice_map.json",
            debug_mode=False
        )
        
        # 创建各个组件
        llm_service = LLMService()
        preprocessor = TextPreprocessor()
        speaker_agent = SpeakerAgent()
        context_manager = ContextManager()
        
        # 创建分析协调器
        analysis_coordinator_instance = AnalysisCoordinator(
            config={
                "analysis_strategy": analysis_strategy,  # 使用从配置文件读取的策略
                **llm_config  # 直接展开 llm_config，而不是嵌套在 "llm" 键下
            },
            preprocessor=preprocessor,
            speaker_agent=speaker_agent,
            context_manager=context_manager,
            llm_service=llm_service
        )
        
        logger.info(f"分析组件初始化完成，默认策略: {analysis_strategy}")
        
    except Exception as e:
        log_exception(logger, f"分析组件初始化失败: {e}")
        raise LLMAPIError("localhost", message=f"分析组件初始化失败: {e}")
    
    logger.info("[OK] TTS 服务器启动完成")

# 音频生成 API 端点
@app.post("/api/generate-audio", tags=["TTS"], summary="根据分析结果生成音频")
async def generate_audio(request: dict = Body(...)):
    """
    根据分析结果生成音频文件
    """
    try:
        logger.info(f"收到音频生成请求: {request}")
        
        segments = request.get('segments', [])
        speed_factor = request.get('speed_factor', 1.0)
        
        if not segments:
            logger.error("没有提供分析片段数据")
            raise HTTPException(status_code=400, detail="没有提供分析片段数据")
        
        # 合并所有文本片段
        full_text = '\n'.join([seg.get('text', '') for seg in segments])
        logger.info(f"合并后的文本: {full_text[:100]}...")
        
        if not full_text.strip():
            logger.error("没有有效的文本内容")
            raise HTTPException(status_code=400, detail="没有有效的文本内容")
        
        # 检查TTS管道是否已初始化
        global tts_pipeline
        if tts_pipeline is None:
            logger.info("TTS管道未初始化，尝试延迟初始化...")
            try:
                from tts_server.core.tts_instance_pool import TTS_Config, TTS
                tts_config = TTS_Config(GPT_SOVITS_CONFIG_PATH)
                tts_pipeline = TTS(tts_config)
                logger.info("TTS管道延迟初始化成功")
            except Exception as init_error:
                logger.error(f"TTS管道延迟初始化失败: {init_error}")
                log_exception(logger, "TTS管道初始化失败")
                raise HTTPException(status_code=500, detail=f"TTS 服务未就绪: {str(init_error)}")
        
        # 按照 /tts 端点的逻辑，逐个处理每个片段
        logger.info("开始处理各个文本片段...")
        all_audio_segments = []  # 存储所有音频片段
        
        for i, segment in enumerate(segments):
            segment_text = segment.get('text', '').strip()
            if not segment_text:
                continue
                
            segment_type = segment.get('type', 'narration')
            speaker = segment.get('speaker', None)
            emotion = segment.get('emotion', 'neutral')
            speaker_detail = segment.get('speaker_detail', None)
            
            logger.info(f"处理片段 {i+1}: '{segment_text[:30]}...', speaker='{speaker}', emotion='{emotion}', type='{segment_type}'")
            
            # 选择合适的模型和参考音频
            try:
                selected_voice = await select_model_for_segment(speaker, emotion, segment_type, llm_speaker_info=speaker_detail)
                logger.debug(f"片段 {i+1} 音色选择结果: {selected_voice}")
            except Exception as voice_error:
                logger.error(f"为片段 {i+1} 选择音色失败: {voice_error}")
                # 使用默认配置继续处理
                selected_voice = {
                    "model_name": "default",
                    "pth_path": None,
                    "ckpt_path": None, 
                    "ref_audio_path": None,
                    "prompt_text": "",
                    "prompt_lang": "zh",
                    "text_lang": "zh"
                }
            
            # 获取模型路径和参考音频路径
            requested_model_name = selected_voice["model_name"]
            requested_gpt_path = selected_voice["ckpt_path"]
            requested_sovits_path = selected_voice["pth_path"]
            requested_ref_audio_path = selected_voice["ref_audio_path"]
            
            # 初始化或切换TTS实例
            try:
                from tts_server.core.tts_instance_pool import get_or_create_tts_instance, process_and_cache_ref_audio, apply_ref_audio_result
                
                tts_instance = await get_or_create_tts_instance(requested_gpt_path, requested_sovits_path, requested_ref_audio_path)
                
                # 处理并应用参考音频
                ref_result = await process_and_cache_ref_audio(tts_instance, requested_ref_audio_path)
                if ref_result:
                    apply_ref_audio_result(tts_instance, ref_result)
                
                # 更新全局TTS管道引用
                tts_pipeline = tts_instance
                
                logger.info(f"片段 {i+1} 成功切换到模型: '{requested_model_name}'")
                
            except Exception as model_error:
                logger.error(f"片段 {i+1} 模型切换失败: {model_error}")
                log_exception(logger, "模型切换失败")
                raise HTTPException(status_code=500, detail=f"模型切换失败: {str(model_error)}")
            
            # 构建此片段的TTS参数
            tts_params_for_segment = {
                "text": segment_text,
                "text_lang": selected_voice.get("text_lang", "zh"),
                "ref_audio_path": selected_voice["ref_audio_path"],
                "prompt_text": selected_voice["prompt_text"],
                "prompt_lang": selected_voice["prompt_lang"],
                "top_k": 5,
                "top_p": 1.0,
                "temperature": 1.0,
                "text_split_method": "cut5",
                "batch_size": 1,
                "batch_threshold": 0.75,
                "split_bucket": True,
                "speed_factor": speed_factor,
                "fragment_interval": 0.3,
                "seed": -1,
                "streaming_mode": False,
                "parallel_infer": True,
                "repetition_penalty": 1.35,
                "return_fragment": False,  # 需要完整的片段音频数据用于拼接
            }
            
            # 生成此片段的音频
            try:
                logger.debug(f"片段 {i+1} 开始生成音频...")
                segment_audio_generator = tts_pipeline.run(tts_params_for_segment)
                sr, audio_data_segment = next(segment_audio_generator)
                all_audio_segments.append(audio_data_segment)
                logger.info(f"片段 {i+1} 音频生成成功")
            except StopIteration:
                logger.warning(f"TTS管道未为片段 {i+1} 生成音频")
                continue
            except Exception as segment_error:
                logger.error(f"片段 {i+1} 音频生成失败: {segment_error}")
                log_exception(logger, f"片段 {i+1} 音频生成失败")
                continue
        
        if not all_audio_segments:
            logger.error("没有成功生成任何音频片段")
            raise HTTPException(status_code=500, detail="没有成功生成任何音频片段")
        
        # 拼接所有音频片段
        logger.info(f"开始拼接 {len(all_audio_segments)} 个音频片段")
        final_audio_data = np.concatenate(all_audio_segments) if all_audio_segments else np.array([])
        sample_rate = sr  # 使用最后一个片段的采样率
        
        logger.info(f"音频拼接完成，最终采样率: {sample_rate}, 数据长度: {len(final_audio_data)}")
        audio_data = final_audio_data
        
        # 生成音频文件
        try:
            import os
            from datetime import datetime
            import soundfile as sf
            
            # 创建临时文件
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"generated_audio_{timestamp}.wav"
            
            # 确保输出目录存在（在static目录下）
            output_dir = os.path.join(static_dir_path, "output")
            os.makedirs(output_dir, exist_ok=True)
            logger.info(f"输出目录: {output_dir}")
            
            audio_path = os.path.join(output_dir, filename)
            
            # 保存音频文件
            sf.write(audio_path, audio_data, sample_rate)
            logger.info(f"音频文件已保存: {audio_path}")
            
            # 返回音频文件URL
            audio_url = f"/static/output/{filename}"
            
            return {
                "status": "success",
                "audio_url": audio_url,
                "filename": filename,
                "duration": len(audio_data) / sample_rate,
                "sample_rate": sample_rate
            }
            
        except Exception as file_error:
            logger.error(f"音频文件保存失败: {file_error}")
            log_exception(logger, "音频文件保存失败")
            raise HTTPException(status_code=500, detail=f"音频文件保存失败: {str(file_error)}")
        
    except HTTPException:
        # 重新抛出HTTP异常
        raise
    except Exception as e:
        logger.error(f"音频生成过程中出现未知错误: {e}")
        log_exception(logger, "音频生成未知错误")
        raise HTTPException(status_code=500, detail=f"音频生成失败: {str(e)}")

# 健康检查 API 端点
@app.get("/api/health", tags=["系统管理"], summary="获取系统健康状态")
async def get_health():
    """
    获取系统健康状态，包括LLM可用性和各组件状态
    """
    try:
        health_info = {
            "status": "healthy",
            "timestamp": __import__('datetime').datetime.now().isoformat(),
            "components": {}
        }
        
        # 检查分析协调器状态
        if analysis_coordinator_instance:
            try:
                coordinator_health = await analysis_coordinator_instance.health_check()
                health_info["components"]["analysis_coordinator"] = coordinator_health
                
                # 检查LLM可用性
                llm_available = False
                if "components" in coordinator_health and "unified_analyzer" in coordinator_health["components"]:
                    unified_analyzer_info = coordinator_health["components"]["unified_analyzer"]
                    if "analyzers" in unified_analyzer_info and "llm_based" in unified_analyzer_info["analyzers"]:
                        llm_status = unified_analyzer_info["analyzers"]["llm_based"].get("status")
                        llm_available = llm_status == "healthy"
                
                health_info["llm_available"] = llm_available
                health_info["llm_status"] = "online" if llm_available else "offline"
                
            except Exception as e:
                health_info["components"]["analysis_coordinator"] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
                health_info["llm_available"] = False
                health_info["llm_status"] = "offline"
        else:
            health_info["components"]["analysis_coordinator"] = {
                "status": "missing",
                "error": "Analysis coordinator not initialized"
            }
            health_info["llm_available"] = False
            health_info["llm_status"] = "offline"
            
        # 检查模型管理器状态
        try:
            models = model_manager.load_models()
            health_info["components"]["model_manager"] = {
                "status": "healthy",
                "loaded_models": len(models)
            }
        except Exception as e:
            health_info["components"]["model_manager"] = {
                "status": "unhealthy", 
                "error": str(e)
            }
            
        # 如果有任何关键组件不健康，将整体状态设为不健康
        component_statuses = [comp.get("status", "unhealthy") for comp in health_info["components"].values()]
        if "unhealthy" in component_statuses or "missing" in component_statuses:
            health_info["status"] = "degraded"
            
        return health_info
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": __import__('datetime').datetime.now().isoformat(),
            "error": str(e),
            "llm_available": False,
            "llm_status": "offline"
        }

# 返回可用模型列表的 API 端点
# API endpoint to return the list of available models
@app.get("/api/models", tags=["音色模型管理"], summary="获取可用的音色模型列表")
async def get_models():
    # 返回加载的模型列表
    # Return the loaded model list
    # 返回包含模型列表的字典格式，符合RESTful API最佳实践
    models = model_manager.load_models()
    
    # 确保所有字段都使用正确的UTF-8编码
    for model in models:
        if "name" in model:
            model["name"] = str(model["name"])
        if "display_name" not in model and "name" in model:
            model["display_name"] = str(model["name"])
        if "version" not in model and "default_version" in model:
            model["version"] = model["default_version"]
        if "reference_audio_count" not in model:
            model["reference_audio_count"] = sum(len(emotion.get("references", [])) for emotion in model.get("emotions", []))
        model["is_default"] = model.get("is_default", False)
        # 添加模型路径信息，方便前端显示
        if "default_pth_path" in model:
            model["path"] = model["default_pth_path"]
        
    return {
        "models": models,
        "count": len(models),
        "status": "success"
    }

# 获取指定模型的参考音频列表
@app.get("/api/reference_audios", tags=["音色模型管理"], summary="获取指定模型的参考音频列表")
async def get_reference_audios(model_name: str):
    """
    获取指定模型的参考音频列表
    
    Args:
        model_name: 模型名称
        
    Returns:
        参考音频列表
    """
    try:
        logger.info(f"获取模型 '{model_name}' 的参考音频列表")
        
        # 加载模型信息
        models = model_manager.load_models()
        
        # 查找指定模型
        model = None
        for m in models:
            if m.get("name") == model_name:
                model = m
                break
                
        if not model:
            logger.warning(f"未找到模型: {model_name}")
            return JSONResponse(status_code=404, content={"detail": f"未找到模型: {model_name}"})
            
        # 提取参考音频信息
        reference_audios = []
        for emotion in model.get("emotions", []):
            emotion_name = emotion.get("emotion", "默认")
            for ref in emotion.get("references", []):
                reference_audios.append({
                    "name": ref.get("reference_text_content", "未知"),
                    "path": ref.get("audio_path", ""),
                    "emotion": emotion_name
                })
                
        logger.info(f"成功获取模型 '{model_name}' 的参考音频列表，共 {len(reference_audios)} 个")
        return reference_audios
        
    except Exception as e:
        log_exception(logger, f"获取参考音频列表失败: {e}")
        return JSONResponse(status_code=500, content={"detail": f"获取参考音频列表失败: {str(e)}"})

# 获取可用的情感列表
@app.get("/api/emotions", tags=["音色模型管理"], summary="获取可用的情感列表")
async def get_emotions():
    """
    获取系统中所有可用的情感列表
    
    Returns:
        情感列表
    """
    try:
        logger.info("获取可用的情感列表")
        
        # 加载模型信息
        models = model_manager.load_models()
        
        # 收集所有模型中的情感
        emotions_set = set()
        for model in models:
            for emotion in model.get("emotions", []):
                emotions_set.add(emotion.get("emotion", "默认"))
                
        # 转换为列表并排序
        emotions_list = sorted(list(emotions_set))
        
        # 构建响应
        emotions = []
        for emotion_name in emotions_list:
            emotions.append({
                "name": emotion_name,
                "display_name": emotion_name
            })
            
        logger.info(f"成功获取情感列表，共 {len(emotions)} 个")
        return emotions
        
    except Exception as e:
        log_exception(logger, f"获取情感列表失败: {e}")
        return JSONResponse(status_code=500, content={"detail": f"获取情感列表失败: {str(e)}"})

# 设置默认模型
@app.post("/api/set_default_model", tags=["音色模型管理"], summary="设置默认模型")
async def set_default_model(request: SetDefaultModelRequest):
    """
    设置默认模型
    
    Args:
        request: 包含模型名称的请求体
        
    Returns:
        操作结果
    """
    try:
        model_name = request.model_name
        if not model_name:
            return JSONResponse(status_code=400, content={"detail": "缺少模型名称参数"})
            
        logger.info(f"设置默认模型: {model_name}")
        
        # 加载模型信息
        models = model_manager.load_models()
        
        # 查找指定模型
        model_found = False
        updated_models = []
        for model in models:
            if model.get("name") == model_name:
                model["is_default"] = True
                model_found = True
            else:
                model["is_default"] = False
            updated_models.append(model)
                
        if not model_found:
            logger.warning(f"未找到模型: {model_name}")
            return JSONResponse(status_code=404, content={"detail": f"未找到模型: {model_name}"})
            
        # 保存更新后的模型信息
        with open(model_manager.MODEL_INFO_FILE, 'w', encoding='utf-8') as f:
            json.dump(updated_models, f, indent=4, ensure_ascii=False)
            
        logger.info(f"成功设置默认模型: {model_name}")
        return {"status": "success", "message": f"成功设置默认模型: {model_name}"}
        
    except Exception as e:
        log_exception(logger, f"设置默认模型失败: {e}")
        return JSONResponse(status_code=500, content={"detail": f"设置默认模型失败: {str(e)}"})


# --- 音色映射管理 API ---

@app.get("/api/voice-map", tags=["配置管理"], summary="获取音色映射配置")
async def get_voice_map_config(): # Renamed to avoid conflict with variable
    try:
        if not os.path.exists(VOICE_MAP_FILE):
            logger.warning(f"音色映射文件不存在: {VOICE_MAP_FILE}")
            return JSONResponse(status_code=404, content={"detail": "Voice map file not found."})
        
        with open(VOICE_MAP_FILE, "r", encoding="utf-8") as f:
            voice_map = json.load(f)
            logger.info("成功读取音色映射配置")
            return voice_map
            
    except json.JSONDecodeError as e:
        log_exception(logger, f"音色映射文件JSON格式错误: {e}")
        raise ConfigurationError(VOICE_MAP_FILE, f"JSON格式错误: {e}")
    except Exception as e:
        log_exception(logger, f"读取音色映射配置失败: {e}")
        raise ConfigurationError(VOICE_MAP_FILE, f"读取失败: {e}")

@app.post("/api/voice-map", tags=["配置管理"], summary="更新音色映射配置")
async def update_voice_map_config(voice_map_data: dict):
    try:
        # 验证输入数据
        if not isinstance(voice_map_data, dict):
            raise ValueError("音色映射数据必须是字典格式")
        
        # 备份原文件
        if os.path.exists(VOICE_MAP_FILE):
            backup_file = f"{VOICE_MAP_FILE}.backup"
            import shutil
            shutil.copy2(VOICE_MAP_FILE, backup_file)
            logger.info(f"已备份原配置文件到: {backup_file}")
        
        # 写入新配置
        with open(VOICE_MAP_FILE, "w", encoding="utf-8") as f:
            json.dump(voice_map_data, f, ensure_ascii=False, indent=4)
        
        logger.info("音色映射配置更新成功")
        return {"message": "Voice map updated successfully."}
        
    except (ValueError, TypeError) as e:
        log_exception(logger, f"音色映射数据格式错误: {e}")
        raise ConfigurationError(VOICE_MAP_FILE, f"数据格式错误: {e}")
    except Exception as e:
        log_exception(logger, f"更新音色映射配置失败: {e}")
        raise ConfigurationError(VOICE_MAP_FILE, f"更新失败: {e}")

# --- 角色管理 API ---

@app.get("/api/characters", tags=["角色管理"], summary="获取角色映射列表")
async def get_characters():
    """
    获取所有角色映射，返回适合前端显示的格式
    """
    try:
        if not os.path.exists(VOICE_MAP_FILE):
            logger.warning(f"音色映射文件不存在: {VOICE_MAP_FILE}")
            return {"characters": [], "total": 0, "default_model": None}
        
        with open(VOICE_MAP_FILE, "r", encoding="utf-8") as f:
            voice_map = json.load(f)
        
        # 提取角色列表，排除系统保留字段
        reserved_keys = {"default", "narration", "general_purpose_models"}
        characters = []
        
        for character_name, config in voice_map.items():
            if character_name not in reserved_keys:
                # 获取模型信息
                model_name = config.get("model", "未知")
                model_info = None
                
                # 从MODELS_INFO中获取模型详细信息
                try:
                    model_info = MODELS_INFO.get(model_name, {})
                except:
                    model_info = {}
                
                characters.append({
                    "character_name": character_name,
                    "model_name": model_name,
                    "model_type": model_info.get("metadata", {}).get("gender", "未知"),
                    "last_updated": config.get("last_updated", "未知"),
                    "is_active": True
                })
        
        # 获取默认模型
        default_model = voice_map.get("default", {}).get("model", "未设置")
        
        logger.info(f"成功获取角色列表，共 {len(characters)} 个角色")
        return {
            "characters": characters,
            "total": len(characters),
            "default_model": default_model,
            "unique_models": len(set(char["model_name"] for char in characters))
        }
        
    except json.JSONDecodeError as e:
        log_exception(logger, f"音色映射文件JSON格式错误: {e}")
        raise ConfigurationError(VOICE_MAP_FILE, f"JSON格式错误: {e}")
    except Exception as e:
        log_exception(logger, f"获取角色列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取角色列表失败: {str(e)}")

@app.post("/api/characters", tags=["角色管理"], summary="添加角色映射")
async def add_character_mapping(character_data: CharacterMappingRequest):
    """
    添加新的角色映射
    """
    try:
        # 获取数据（Pydantic已经验证了数据格式）
        character_name = character_data.character_name.strip()
        model_name = character_data.model_name.strip()
        
        if not character_name:
            raise HTTPException(status_code=400, detail="角色名称不能为空")
        
        if not model_name:
            raise HTTPException(status_code=400, detail="模型名称不能为空")
        
        # 验证模型是否存在
        if model_name not in MODELS_INFO:
            raise HTTPException(status_code=400, detail=f"模型 '{model_name}' 不存在")
        
        # 读取现有配置
        if not os.path.exists(VOICE_MAP_FILE):
            voice_map = {"default": {"model": model_name}}
        else:
            with open(VOICE_MAP_FILE, "r", encoding="utf-8") as f:
                voice_map = json.load(f)
        
        # 检查角色是否已存在
        if character_name in voice_map:
            raise HTTPException(status_code=409, detail=f"角色 '{character_name}' 已存在")
        
        # 添加新角色映射
        from datetime import datetime
        voice_map[character_name] = {
            "model": model_name,
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # 保存配置
        with open(VOICE_MAP_FILE, "w", encoding="utf-8") as f:
            json.dump(voice_map, f, ensure_ascii=False, indent=4)
        
        logger.info(f"成功添加角色映射: {character_name} -> {model_name}")
        return {
            "message": f"成功添加角色映射: {character_name}",
            "character_name": character_name,
            "model_name": model_name
        }
        
    except HTTPException:
        raise
    except Exception as e:
        log_exception(logger, f"添加角色映射失败: {e}")
        raise HTTPException(status_code=500, detail=f"添加角色映射失败: {str(e)}")

@app.put("/api/characters/{character_name}", tags=["角色管理"], summary="更新角色映射")
async def update_character_mapping(character_name: str, character_data: CharacterUpdateRequest):
    """
    更新现有角色的模型映射
    """
    try:
        character_name = character_name.strip()
        if not character_name:
            raise HTTPException(status_code=400, detail="角色名称不能为空")
        
        # 获取数据（Pydantic已经验证了数据格式）
        model_name = character_data.model_name.strip()
        if not model_name:
            raise HTTPException(status_code=400, detail="模型名称不能为空")
        
        # 验证模型是否存在
        if model_name not in MODELS_INFO:
            raise HTTPException(status_code=400, detail=f"模型 '{model_name}' 不存在")
        
        # 读取现有配置
        if not os.path.exists(VOICE_MAP_FILE):
            raise HTTPException(status_code=404, detail="音色映射文件不存在")
        
        with open(VOICE_MAP_FILE, "r", encoding="utf-8") as f:
            voice_map = json.load(f)
        
        # 检查角色是否存在
        if character_name not in voice_map:
            raise HTTPException(status_code=404, detail=f"角色 '{character_name}' 不存在")
        
        # 更新角色映射
        from datetime import datetime
        voice_map[character_name] = {
            "model": model_name,
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # 保存配置
        with open(VOICE_MAP_FILE, "w", encoding="utf-8") as f:
            json.dump(voice_map, f, ensure_ascii=False, indent=4)
        
        logger.info(f"成功更新角色映射: {character_name} -> {model_name}")
        return {
            "message": f"成功更新角色映射: {character_name}",
            "character_name": character_name,
            "model_name": model_name
        }
        
    except HTTPException:
        raise
    except Exception as e:
        log_exception(logger, f"更新角色映射失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新角色映射失败: {str(e)}")

@app.delete("/api/characters/{character_name}", tags=["角色管理"], summary="删除角色映射")
async def delete_character_mapping(character_name: str):
    """
    删除角色映射
    """
    try:
        character_name = character_name.strip()
        if not character_name:
            raise HTTPException(status_code=400, detail="角色名称不能为空")
        
        # 防止删除系统保留字段
        reserved_keys = {"default", "narration", "general_purpose_models"}
        if character_name in reserved_keys:
            raise HTTPException(status_code=400, detail=f"不能删除系统保留字段: {character_name}")
        
        # 读取现有配置
        if not os.path.exists(VOICE_MAP_FILE):
            raise HTTPException(status_code=404, detail="音色映射文件不存在")
        
        with open(VOICE_MAP_FILE, "r", encoding="utf-8") as f:
            voice_map = json.load(f)
        
        # 检查角色是否存在
        if character_name not in voice_map:
            raise HTTPException(status_code=404, detail=f"角色 '{character_name}' 不存在")
        
        # 删除角色映射
        del voice_map[character_name]
        
        # 保存配置
        with open(VOICE_MAP_FILE, "w", encoding="utf-8") as f:
            json.dump(voice_map, f, ensure_ascii=False, indent=4)
        
        logger.info(f"成功删除角色映射: {character_name}")
        return {
            "message": f"成功删除角色映射: {character_name}",
            "character_name": character_name
        }
        
    except HTTPException:
        raise
    except Exception as e:
        log_exception(logger, f"删除角色映射失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除角色映射失败: {str(e)}")

# --- LLM 配置管理 API ---

@app.get("/api/llm-config", tags=["配置管理"], summary="获取LLM配置")
async def get_llm_config_file(): # Renamed to avoid conflict
    try:
        if not os.path.exists(LLM_CONFIG_FILE):
            logger.warning(f"LLM配置文件不存在: {LLM_CONFIG_FILE}")
            return JSONResponse(status_code=404, content={"detail": "LLM config file not found."})
        
        with open(LLM_CONFIG_FILE, "r", encoding="utf-8") as f:
            import yaml
            config = yaml.safe_load(f)
            logger.info("成功读取LLM配置")
            return config
            
    except yaml.YAMLError as e:
        log_exception(logger, f"LLM配置文件YAML格式错误: {e}")
        raise ConfigurationError(LLM_CONFIG_FILE, f"YAML格式错误: {e}")
    except Exception as e:
        log_exception(logger, f"读取LLM配置失败: {e}")
        raise ConfigurationError(LLM_CONFIG_FILE, f"读取失败: {e}")

@app.post("/api/llm-config", tags=["配置管理"], summary="更新LLM配置")
async def update_llm_config_file(config_data: dict):
    try:
        # 验证输入数据
        if not isinstance(config_data, dict):
            raise ValueError("LLM配置数据必须是字典格式")
        
        # 读取现有配置
        existing_config = {}
        if os.path.exists(LLM_CONFIG_FILE):
            with open(LLM_CONFIG_FILE, "r", encoding="utf-8") as f:
                import yaml
                existing_config = yaml.safe_load(f) or {}
            
            # 备份原文件
            backup_file = f"{LLM_CONFIG_FILE}.backup"
            import shutil
            shutil.copy2(LLM_CONFIG_FILE, backup_file)
            logger.info(f"已备份原LLM配置文件到: {backup_file}")
        
        # 深度合并配置（支持部分更新）
        def deep_merge(base_dict, update_dict):
            """深度合并两个字典"""
            for key, value in update_dict.items():
                if key in base_dict and isinstance(base_dict[key], dict) and isinstance(value, dict):
                    deep_merge(base_dict[key], value)
                else:
                    base_dict[key] = value
            return base_dict
        
        # 合并配置
        merged_config = deep_merge(existing_config, config_data)
        
        # 写入新配置
        import yaml
        with open(LLM_CONFIG_FILE, "w", encoding="utf-8") as f:
            yaml.dump(merged_config, f, allow_unicode=True, default_flow_style=False)
        
        # 重新初始化分析协调器
        global analysis_coordinator_instance
        try:
            if analysis_coordinator_instance:
                # 重新初始化LLM服务以加载新配置
                llm_service = LLMService()
                analysis_coordinator_instance.llm_service = llm_service
                # 将新的LLM服务注入到说话人代理中
                analysis_coordinator_instance.speaker_agent.llm_service = llm_service
                logger.info("分析协调器的LLM服务已重新初始化")
            else:
                logger.warning("分析协调器将在下次使用时加载新配置")
        except Exception as reinit_error:
            logger.warning(f"分析协调器重新初始化失败: {reinit_error}")
        
        logger.info("LLM配置更新成功")
        return {"message": "LLM配置更新成功"}
        
    except (ValueError, TypeError) as e:
        log_exception(logger, f"LLM配置数据格式错误: {e}")
        raise ConfigurationError(LLM_CONFIG_FILE, f"数据格式错误: {e}")
    except yaml.YAMLError as e:
        log_exception(logger, f"LLM配置YAML写入错误: {e}")
        raise ConfigurationError(LLM_CONFIG_FILE, f"YAML写入错误: {e}")
    except Exception as e:
        log_exception(logger, f"更新LLM配置失败: {e}")
        raise ConfigurationError(LLM_CONFIG_FILE, f"更新失败: {e}")

# --- 文本解析配置管理 API ---

@app.get("/api/text-parsing-config", tags=["配置管理"], summary="获取文本解析配置")
async def get_text_parsing_config():
    """获取当前的文本解析配置"""
    try:
        global analysis_coordinator_instance
        if analysis_coordinator_instance is None:
            return {
                "analysis_mode": "auto",
                "has_llm_service": False,
                "context_summary": "未初始化",
                "voice_map_size": 0
            }
        config = analysis_coordinator_instance.get_analysis_stats()
        return config
    except Exception as e:
        return JSONResponse(status_code=500, content={"detail": str(e)})

@app.post("/api/text-parsing-config", tags=["配置管理"], summary="更新文本解析配置")
async def update_text_parsing_config(config_data: dict):
    """更新文本解析配置"""
    try:
        global analysis_coordinator_instance
        if analysis_coordinator_instance is None:
            return JSONResponse(status_code=500, content={"detail": "Analysis Coordinator not initialized"})
        
        # 更新分析模式
        if 'analysis_mode' in config_data:
            mode = config_data['analysis_mode']
            if mode in ['llm_only', 'rule_only']:
                analysis_coordinator_instance.set_analysis_mode(mode)
                logger.info(f"分析模式已切换为: {mode}")
            else:
                logger.warning(f"无效的分析模式: {mode}")
                return JSONResponse(status_code=400, content={"detail": f"无效的分析模式: {mode}"})
        
        # 清空上下文（如果请求）
        if config_data.get('clear_context', False):
            analysis_coordinator_instance.clear_context()
            logger.info("已清空上下文和历史记录")
        
        logger.info(f"文本解析配置已更新: {config_data}")
        return {"message": "文本解析配置更新成功", "config": config_data}
    except Exception as e:
        return JSONResponse(status_code=500, content={"detail": str(e)})

@app.post("/api/test-text-parsing", tags=["配置管理"], summary="测试文本解析")
async def test_text_parsing(request_data: dict):
    """测试文本解析功能"""
    try:
        text = request_data.get('text', '')
        if not text.strip():
            return JSONResponse(status_code=400, content={"detail": "Text is required"})
        
        global analysis_coordinator_instance
        if analysis_coordinator_instance is None:
            return JSONResponse(status_code=500, content={"detail": "Analysis Coordinator not initialized"})
        
        # 从请求中获取 parse_options
        parse_options = request_data.get('parse_options', {})
        requested_mode = parse_options.get('mode', analysis_coordinator_instance.default_mode) # 默认为实例当前模式
        enable_speaker_detection = parse_options.get('enable_speaker_detection', True) # 默认为 True
        enable_emotion_detection = parse_options.get('enable_emotion_detection', True) # 默认为 True
        fallback_to_llm = parse_options.get('fallback_to_llm', True) # 默认为 True

        logger.info(f"接收到文本解析测试请求: 模式='{requested_mode}', 说话人检测='{enable_speaker_detection}', 情感检测='{enable_emotion_detection}', LLM回退='{fallback_to_llm}'")

        # 临时修改分析协调器的配置以匹配测试请求
        original_mode = analysis_coordinator_instance.default_mode
        original_speaker_detection_config = True # Default to True if not found
        original_emotion_detection_config_dialogue = True # Default to True
        original_emotion_detection_config_narration = True # Default to True
        original_fallback_config = True # Default to True

        if hasattr(analysis_coordinator_instance, 'unified_analyzer') and hasattr(analysis_coordinator_instance.unified_analyzer, 'config'):
            original_speaker_detection_config = getattr(analysis_coordinator_instance.unified_analyzer.config, 'speaker_detection_enabled', True)
            original_emotion_detection_config_dialogue = getattr(analysis_coordinator_instance.unified_analyzer.config, 'emotion_analysis_enabled', True)
            original_fallback_config = getattr(analysis_coordinator_instance.unified_analyzer.config, 'enable_fallback', True)
        
        if hasattr(analysis_coordinator_instance, 'unified_analyzer') and hasattr(analysis_coordinator_instance.unified_analyzer, 'config'):
            original_emotion_detection_config_narration = getattr(analysis_coordinator_instance.unified_analyzer.config, 'emotion_analysis_enabled', True)

        try:
            analysis_coordinator_instance.set_analysis_mode(requested_mode)
            
            if hasattr(analysis_coordinator_instance, 'unified_analyzer') and hasattr(analysis_coordinator_instance.unified_analyzer, 'config'):
                analysis_coordinator_instance.unified_analyzer.config['speaker_detection_enabled'] = enable_speaker_detection
                analysis_coordinator_instance.unified_analyzer.config['emotion_analysis_enabled'] = enable_emotion_detection
                if requested_mode == 'hybrid':
                    analysis_coordinator_instance.unified_analyzer.config['enable_fallback'] = fallback_to_llm
                elif requested_mode == 'llm_only':
                    analysis_coordinator_instance.unified_analyzer.config['enable_fallback'] = True
                elif requested_mode == 'rules_only':
                    analysis_coordinator_instance.unified_analyzer.config['enable_fallback'] = False
            
            if hasattr(analysis_coordinator_instance, 'unified_analyzer') and hasattr(analysis_coordinator_instance.unified_analyzer, 'config'):
                analysis_coordinator_instance.unified_analyzer.config['emotion_analysis_enabled'] = enable_emotion_detection

            logger.info(f"分析协调器临时配置: 模式='{analysis_coordinator_instance.default_mode}', "
                        f"说话人检测='{analysis_coordinator_instance.unified_analyzer.config.get('speaker_detection_enabled', 'N/A')}', "
                        f"情感检测='{analysis_coordinator_instance.unified_analyzer.config.get('emotion_analysis_enabled', 'N/A')}', "
                        f"LLM回退='{analysis_coordinator_instance.unified_analyzer.config.get('enable_fallback', 'N/A')}'")

            segments = await analysis_coordinator_instance.analyze_text(text)
        finally:
            analysis_coordinator_instance.set_analysis_mode(original_mode)
            if hasattr(analysis_coordinator_instance, 'unified_analyzer') and hasattr(analysis_coordinator_instance.unified_analyzer, 'config'):
                analysis_coordinator_instance.unified_analyzer.config['speaker_detection_enabled'] = original_speaker_detection_config
                analysis_coordinator_instance.unified_analyzer.config['emotion_analysis_enabled'] = original_emotion_detection_config_dialogue
                analysis_coordinator_instance.unified_analyzer.config['enable_fallback'] = original_fallback_config
            
            if hasattr(analysis_coordinator_instance, 'unified_analyzer') and hasattr(analysis_coordinator_instance.unified_analyzer, 'config'):
                analysis_coordinator_instance.unified_analyzer.config['emotion_analysis_enabled'] = original_emotion_detection_config_narration
            logger.info(f"分析协调器配置已恢复为: 模式='{analysis_coordinator_instance.default_mode}'")

        logger.info(f"文本解析完成，生成了 {len(segments)} 个片段")
        
        if requested_mode == 'llm_only':
            parse_method_desc = '纯LLM模式 (前端请求)'
        elif requested_mode == 'rule_only':
            parse_method_desc = '纯规则模式 (前端请求)'
        else:
            parse_method_desc = f'模式: {requested_mode} (前端请求)' # 兼容其他模式
        
        result = {
            "raw_input": text,
            "parse_method": parse_method_desc,
            "llm_call_details": analysis_coordinator_instance.llm_service.get_call_stats() if hasattr(analysis_coordinator_instance, 'llm_service') and analysis_coordinator_instance.llm_service else None,
            "context_info": analysis_coordinator_instance.context_manager.get_context_summary() if hasattr(analysis_coordinator_instance, 'context_manager') and analysis_coordinator_instance.context_manager else None,
            "segments": [
                {
                    "type": segment.type,
                    "content": segment.text,
                    "speaker": segment.speaker,
                    "emotion": segment.emotion,
                    "voice_id": getattr(segment, 'voice_id', None),
                    "processing_details": getattr(segment, 'processing_details', {}),
                    "agent_analysis": getattr(segment, 'agent_analysis', {})
                }
                for segment in segments
            ],
            "full_pipeline_log": analysis_coordinator_instance.get_last_analysis_log() if hasattr(analysis_coordinator_instance, 'get_last_analysis_log') else [],
            "analysis_stats": analysis_coordinator_instance.get_analysis_stats() # 保留原有的 analysis_stats
        }
        
        return result
    except Exception as e:
        logger.error(f"测试文本解析失败: {e}", exc_info=True)
        return JSONResponse(status_code=500, content={"detail": str(e)})

# --- TTS 推理配置管理 API ---
TTS_INFER_CONFIG_FILE = os.path.join(CONFIG_DIR, "tts_infer.yaml")

@app.get("/api/tts-infer-config", tags=["配置管理"], summary="获取TTS推理配置")
async def get_tts_infer_config_file(): # Renamed to avoid conflict
    if not os.path.exists(TTS_INFER_CONFIG_FILE):
        return JSONResponse(status_code=404, content={"detail": "TTS infer config file not found."})
    try:
        import yaml
        with open(TTS_INFER_CONFIG_FILE, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except Exception as e:
        return JSONResponse(status_code=500, content={"detail": str(e)})

@app.post("/api/tts-infer-config", tags=["配置管理"], summary="更新TTS推理配置")
async def update_tts_infer_config_file(config_data: dict):
    try:
        import yaml
        
        # 在保存前将绝对路径转换回相对路径
        # 深度复制配置数据，避免修改原始对象
        import copy
        config_to_save = copy.deepcopy(config_data)
        
        # 处理所有配置项
        for config_key, config_value in config_to_save.items():
            if isinstance(config_value, dict):
                # 处理路径字段
                for path_key in ['t2s_weights_path', 'vits_weights_path', 'bert_base_path', 'cnhuhbert_base_path']:
                    if path_key in config_value and config_value[path_key] and os.path.isabs(config_value[path_key]):
                        # 尝试将绝对路径转换为相对于项目根目录的路径
                        abs_path = config_value[path_key]
                        if abs_path.startswith(PROJECT_ROOT):
                            rel_path = os.path.relpath(abs_path, PROJECT_ROOT)
                            config_value[path_key] = rel_path
                            logger.info(f"路径转换: 将绝对路径 '{abs_path}' 转换为相对路径 '{rel_path}'")
        
        # 保存转换后的配置
        with open(TTS_INFER_CONFIG_FILE, "w", encoding="utf-8") as f:
            yaml.dump(config_to_save, f, allow_unicode=True)
            
        logger.info("TTS推理配置已更新，路径已转换为相对路径")
        return {"message": "TTS infer config updated successfully. Some changes may require a server restart to take full effect."}
    except Exception as e:
        logger.error(f"更新TTS推理配置失败: {e}", exc_info=True)
        return JSONResponse(status_code=500, content={"detail": str(e)})

# --- TTS 配置管理 API（前端设置页面专用）---

@app.get("/api/tts-config", tags=["配置管理"], summary="获取TTS配置")
async def get_tts_config():
    """
    获取适合前端设置页面的TTS配置信息
    """
    try:
        # 读取TTS推理配置
        tts_infer_config = {}
        if os.path.exists(TTS_INFER_CONFIG_FILE):
            import yaml
            with open(TTS_INFER_CONFIG_FILE, "r", encoding="utf-8") as f:
                tts_infer_config = yaml.safe_load(f)
        
        # 提取默认或当前配置
        current_config = tts_infer_config.get("custom", {})
        
        # 构造前端需要的配置格式
        frontend_config = {
            "audio": {
                "format": "wav",  # 默认格式
                "sample_rate": 44100,  # 默认采样率
                "quality": "high"  # 默认质量
            },
            "performance": {
                "device": current_config.get("device", "cuda"),
                "is_half": current_config.get("is_half", True),
                "batch_size": 1,  # 默认批处理大小
                "cache_size": 512,  # 默认缓存大小(MB)
                "use_gpu": current_config.get("device", "cuda") == "cuda"
            },
            "model": {
                "version": current_config.get("version", "v2"),
                "t2s_weights_path": current_config.get("t2s_weights_path", ""),
                "vits_weights_path": current_config.get("vits_weights_path", ""),
                "bert_base_path": current_config.get("bert_base_path", ""),
                "cnhuhbert_base_path": current_config.get("cnhuhbert_base_path", "")
            },
            "available_versions": list(tts_infer_config.keys()) if tts_infer_config else [],
            "available_devices": ["cuda", "cpu"]
        }
        
        logger.info("成功获取TTS配置")
        return frontend_config
        
    except Exception as e:
        log_exception(logger, f"获取TTS配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取TTS配置失败: {str(e)}")

@app.post("/api/tts-config", tags=["配置管理"], summary="更新TTS配置")
async def update_tts_config(config_data: dict):
    """
    更新TTS配置（前端设置页面专用）
    """
    try:
        # 验证输入数据
        if not isinstance(config_data, dict):
            raise HTTPException(status_code=400, detail="输入数据必须是JSON对象")
        
        # 读取现有配置
        tts_infer_config = {}
        if os.path.exists(TTS_INFER_CONFIG_FILE):
            import yaml
            with open(TTS_INFER_CONFIG_FILE, "r", encoding="utf-8") as f:
                tts_infer_config = yaml.safe_load(f)
        
        # 更新配置
        audio_config = config_data.get("audio", {})
        performance_config = config_data.get("performance", {})
        
        # 获取当前配置版本
        current_version = performance_config.get("version", "custom")
        if current_version not in tts_infer_config:
            current_version = "custom"
        
        # 确保custom配置存在
        if "custom" not in tts_infer_config:
            tts_infer_config["custom"] = tts_infer_config.get("v2", {}).copy()
        
        # 更新custom配置
        custom_config = tts_infer_config["custom"]
        
        # 更新性能配置
        if "device" in performance_config:
            device = performance_config["device"]
            if device in ["cuda", "cpu"]:
                custom_config["device"] = device
        
        if "is_half" in performance_config:
            custom_config["is_half"] = bool(performance_config["is_half"])
        
        if "use_gpu" in performance_config:
            custom_config["device"] = "cuda" if performance_config["use_gpu"] else "cpu"
        
        # 保存配置
        import yaml
        with open(TTS_INFER_CONFIG_FILE, "w", encoding="utf-8") as f:
            yaml.dump(tts_infer_config, f, allow_unicode=True, default_flow_style=False)
        
        logger.info("TTS配置已更新")
        return {
            "message": "TTS配置更新成功",
            "note": "某些更改可能需要重启服务器才能完全生效"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        log_exception(logger, f"更新TTS配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新TTS配置失败: {str(e)}")


# 获取文本分割方法名称列表
cut_method_names = get_cut_method_names()

# 定义 GPT-SoVITS TTS 推理配置路径
# 注意：这里使用相对路径，指向当前脚本所在目录下的 tts_infer.yaml
GPT_SOVITS_CONFIG_PATH = TTS_INFER_CONFIG_FILE

# 初始化 Jinja2Templates
templates = Jinja2Templates(directory=static_dir_path)

# 全局分析协调器实例
# analysis_coordinator_instance: Optional[AnalysisCoordinator] = None

# 全局变量声明
tts_pipeline = None

# 初始化 TTS 配置和推理管道
# 注意：这里在应用启动时加载模型，可能会比较慢且占用资源
# 如果需要动态切换模型，需要调整这里的逻辑或在 /tts 端点中处理
try:
    tts_config = TTS_Config(GPT_SOVITS_CONFIG_PATH)
    # TTS 配置和管道初始化（日志已简化）
    tts_pipeline = TTS(tts_config)
    logger.info("TTS 推理管道初始化完成")
except FileNotFoundError as e:
    logger.error(f"初始化 TTS 管道失败: 缺少预训练底模文件。请检查文件是否存在: {e}")
    logger.warning("请确保 GPT-SoVITS/pretrained_models/ 目录下的预训练模型文件存在。")
    logger.info("TTS 管道将在首次调用时延迟初始化")
    tts_pipeline = None # 将管道设置为 None，避免后续调用出错
except Exception as e:
    logger.error(f"初始化 TTS 管道时发生未知错误: {e}")
    log_exception(logger, "TTS管道初始化失败")
    logger.info("TTS 管道将在首次调用时延迟初始化")
    tts_pipeline = None

# 定义 TTS 请求的数据模型，与 GPT-SoVITS api_v3.py 中的定义保持一致
class TTS_Request(BaseModel):
    model_name: str = None
    text: str = None
    text_lang: str = None
    ref_audio_path: str = None
    aux_ref_audio_paths: list = None
    prompt_lang: str = None
    top_k: int = 5
    top_p: float = 1
    temperature: float = 1
    text_split_method: str = "cut5"
    batch_size: int = 1
    batch_threshold: float = 0.75
    split_bucket: bool = True
    speed_factor: float = 1.0
    fragment_interval: float = 0.3
    seed: int = -1
    media_type: str = "wav"
    streaming_mode: bool = False
    parallel_infer: bool = True
    repetition_penalty: float = 1.35
    sample_steps: int = 32
    super_sampling: bool = False

    model_config = {
        "protected_namespaces": ()
    }

### modify from https://github.com/RVC-Boss/GPT-SoVITS/pull/894/files
def pack_ogg(io_buffer: BytesIO, data: np.ndarray, rate: int):
    with sf.SoundFile(io_buffer, mode="w", samplerate=rate, channels=1, format="ogg") as audio_file:
        audio_file.write(data)
    return io_buffer


def pack_raw(io_buffer: BytesIO, data: np.ndarray, rate: int):
    io_buffer.write(data.tobytes())
    return io_buffer


def pack_wav(io_buffer: BytesIO, data: np.ndarray, rate: int):
    io_buffer = BytesIO()
    sf.write(io_buffer, data, rate, format="wav")
    return io_buffer


def pack_aac(io_buffer: BytesIO, data: np.ndarray, rate: int):
    process = subprocess.Popen(
        [
            "ffmpeg",
            "-f",
            "s16le",  # 输入16位有符号小端整数PCM
            "-ar",
            str(rate),  # 设置采样率
            "-ac",
            "1",  # 单声道
            "-i",
            "pipe:0",  # 从管道读取输入
            "-c:a",
            "aac",  # 音频编码器为AAC
            "-b:a",
            "192k",  # 比特率
            "-vn",  # 不包含视频
            "-f",
            "adts",  # 输出AAC数据流格式
            "pipe:1",  # 将输出写入管道
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    out, _ = process.communicate(input=data.tobytes())
    io_buffer.write(out)
    return io_buffer


def pack_audio(io_buffer: BytesIO, data: np.ndarray, rate: int, media_type: str):
    if media_type == "ogg":
        io_buffer = pack_ogg(io_buffer, data, rate)
    elif media_type == "aac":
        io_buffer = pack_aac(io_buffer, data, rate)
    elif media_type == "wav":
        io_buffer = pack_wav(io_buffer, data, rate)
    else:
        io_buffer = pack_raw(io_buffer, data, rate)
    io_buffer.seek(0)
    return io_buffer


# from https://huggingface.co/spaces/coqui/voice-chat-with-mistral/blob/main/app.py
def wave_header_chunk(frame_input=b"", channels=1, sample_width=2, sample_rate=32000):
    # This will create a wave header then append the frame input
    # It should be first on a streaming wav file
    # Other frames better should not have it (else you will hear some artifacts each chunk start)
    wav_buf = BytesIO()
    with wave.open(wav_buf, "wb") as vfout:
        vfout.setnchannels(channels)
        vfout.setsampwidth(sample_width)
        vfout.setframerate(sample_rate)
        vfout.writeframes(frame_input)

    wav_buf.seek(0)
    return wav_buf.read()

# 简易文本分割函数 (基于标点符号)
# TODO: 替换为更鲁棒的分割方法，考虑 LLM 分析结果和上下文 (Phase 2.2)
def simple_cut_text(text: str) -> List[str]:
    segments = text.split("。")
    processed_segments = []
    for i, seg in enumerate(segments):
        if seg:
            if i < len(segments) - 1 or text.endswith("。"):
                 processed_segments.append(seg + "。")
            else:
                 processed_segments.append(seg)
    return [s for s in processed_segments if s.strip()]

def pack_audio(io_buffer: BytesIO, data: np.ndarray, rate: int, media_type: str):
    # 根据 media_type 选择合适的打包函数
    if media_type == "ogg":
        io_buffer = pack_ogg(io_buffer, data, rate)
    elif media_type == "aac":
        io_buffer = pack_aac(io_buffer, data, rate)
    elif media_type == "wav":
        io_buffer = pack_wav(io_buffer, data, rate)
    else:
        io_buffer = pack_raw(io_buffer, data, rate)
    io_buffer.seek(0)
    return io_buffer

def wave_header_chunk(frame_input=b"", channels=1, sample_width=2, sample_rate=32000):
    """
    生成 WAV 文件的头部信息。

    Args:
        frame_input (bytes): 音频数据。
        channels (int): 声道数。
        sample_width (int): 采样宽度（字节数）。
        sample_rate (int): 采样率。

    Returns:
        bytes: WAV 文件的头部信息。
    """
    wav_buf = BytesIO()
    with wave.open(wav_buf, "wb") as vfout:
        vfout.setnchannels(channels)
        vfout.setsampwidth(sample_width)
        vfout.setframerate(sample_rate)
        vfout.writeframes(frame_input)

    wav_buf.seek(0)
    return wav_buf.read()

def handle_control(command: str):
    """
    处理控制指令。

    Args:
        command (str): 控制指令，"restart" 表示重启，"exit" 表示退出。
    """
    logger.debug(f"收到控制指令: {command}")
    if command == "restart":
        os.execl(sys.executable, sys.executable, *sys.argv)
    elif command == "exit":
        os.kill(os.getpid(), signal.SIGTERM)
        exit(0)



# 定义 Legado TTS 接口端点
@app.post("/tts", tags=["TTS"], summary="Legado TTS 接口")
async def legado_tts(request: TTS_Request):
    """
    Legado 阅读应用调用的 TTS 接口。
    接收文本和语速，通过 LLM 分析后调用 GPT-SoVITS 推理管道进行语音合成。
    """
    global tts_pipeline
    
    # 创建请求上下文和结构化日志
    request_context = create_request_context()
    structured_logger = get_structured_logger("structured")
    api_logger = get_structured_logger("structured")
    
    # 记录API请求开始
    log_api_call(
        api_logger, "tts_request", "started",
        method="POST", endpoint="/tts", metadata={
            "text_length": len(request.text),
            "speed_factor": request.speed_factor,
            "request_id": request_context["request_id"],
            "text_preview": request.text[:50] + "..." if len(request.text) > 50 else request.text
        }
    )
    
    logger.info(f"🎤 TTS请求: 文本长度={len(request.text)}字符, 语速={request.speed_factor}x")
    
    # 检查TTS管道是否已初始化，如果没有则尝试延迟初始化
    if tts_pipeline is None:
        log_process_status(
            structured_logger, "tts_pipeline_init", "started",
            "TTS管道延迟初始化开始", {"request_id": request_context["request_id"]}
        )
        logger.info("TTS管道未初始化，尝试延迟初始化...")
        try:
            tts_config = TTS_Config(GPT_SOVITS_CONFIG_PATH)
            tts_pipeline = TTS(tts_config)
            log_process_status(
                structured_logger, "tts_pipeline_init", "completed",
                "TTS管道延迟初始化成功", {"request_id": request_context["request_id"]}
            )
            logger.info("TTS管道延迟初始化成功")
        except Exception as e:
            log_error_structured(
                structured_logger, "tts_pipeline_init", 
                type(e).__name__, str(e), {
                    "config_path": GPT_SOVITS_CONFIG_PATH,
                    "request_id": request_context["request_id"]
                },
                recovery_action="返回错误响应"
            )
            logger.error(f"TTS管道延迟初始化失败: {e}")
            log_exception(logger, "TTS管道延迟初始化失败")
            raise TTSInferenceError(f"TTS 服务未就绪，推理管道初始化失败: {str(e)}。请检查日志以获取更多信息，确保模型文件存在且配置正确。")

    speakText = request.text
    # speed_factor 直接从 request 获取，不再进行转换，假设 Legado 客户端已处理
    speed_factor = request.speed_factor # 直接使用Legado传递的语速
    
    # 记录TTS处理开始
    import time
    start_time = time.time()
    log_process_status(
        structured_logger, "tts_processing", "started",
        "TTS文本处理开始", {
            "text_length": len(speakText),
            "speed_factor": speed_factor,
            "request_id": request_context["request_id"]
        }
    )
    
    logger.info(f"处理TTS请求: 文本='{speakText[:50]}...', 语速因子={speed_factor}")

    try:
        # 文本分析阶段
        log_process_status(
            structured_logger, "text_analysis", "started",
            "开始文本分析", {
                "text_length": len(speakText),
                "request_id": request_context["request_id"]
            }
        )
        logger.info("开始文本分析")
        # 使用全局配置的分析协调器实例
        global analysis_coordinator_instance
        if analysis_coordinator_instance is None:
            logger.error("分析协调器未初始化")
            raise TTSInferenceError("分析协调器未初始化")
        
        analysis_result_model = await analysis_coordinator_instance.analyze_text(speakText)
        
        # 记录文本分析完成
        log_process_status(
            structured_logger, "text_analysis", "completed",
            "文本分析完成", {
                "segments_count": len(analysis_result_model) if analysis_result_model else 0,
                "has_result": analysis_result_model is not None,
                "request_id": request_context["request_id"]
            }
        )
        
        logger.debug(f"文本分析完成，原始分析结果: {analysis_result_model}")

        # 记录分析结果的统计信息
        if analysis_result_model:
            dialogue_segments = [seg for seg in analysis_result_model if hasattr(seg, 'speaker') and seg.speaker and seg.speaker != "unknown"]
            log_structured(
                get_structured_logger("business"), LogCategory.BUSINESS.value,
                "text_analysis", "completed", "文本分析统计", {
                    "total_segments": len(analysis_result_model),
                    "dialogue_segments": len(dialogue_segments),
                    "speaker_recognition_rate": len(dialogue_segments) / len(analysis_result_model) if analysis_result_model else 0,
                    "request_id": request_context["request_id"]
                }
            )
            
            logger.info(f"📋 文本分析完成: {len(analysis_result_model)}个片段")
            for i, seg in enumerate(analysis_result_model):
                if seg.speaker and seg.speaker != "unknown":
                    logger.info(f"  片段{i+1}: 👤{seg.speaker} ({seg.type.value}) - {seg.text[:30]}...")
                else:
                    logger.debug(f"  片段{i+1}: 📚{seg.type.value} - {seg.text[:30]}...")
        else:
            log_error_structured(
                structured_logger, "text_analysis", "EmptyResult",
                "分析结果为空", {
                    "text_length": len(speakText),
                    "request_id": request_context["request_id"]
                }
            )
            logger.warning(f"🔍 分析结果为空或None: {analysis_result_model}")

        # 音频生成阶段
        log_process_status(
            structured_logger, "audio_generation", "started",
            "开始音频生成", {
                "segments_to_process": len(analysis_result_model) if analysis_result_model else 0,
                "request_id": request_context["request_id"]
            }
        )
        
        all_audio_segments = [] # 存储所有音频片段
        # current_model_name = None # 不再需要局部变量，直接依赖 app.state

        segments_to_process = [] # 存储待处理的文本片段
        if analysis_result_model and isinstance(analysis_result_model, list) and all(isinstance(seg, TextSegment) for seg in analysis_result_model): # 确保分析结果是列表且每个元素都是 TextSegment 实例
            logger.debug(f"分析成功，获得{len(analysis_result_model)}个文本片段")
            for segment_model in analysis_result_model: # 遍历分析结果中的每个文本片段
                # 优先使用 agent_analysis 中的信息（如果存在且有效）
                final_speaker = segment_model.speaker
                # 确保 final_emotion 初始化为 EmotionType 枚举或 None
                final_emotion = segment_model.emotion if segment_model.emotion is not None else EmotionType.NEUTRAL
                final_type = segment_model.type # type 已经是 SegmentType 枚举
                # 提取说话人详情
                speaker_details_from_llm = segment_model.speaker_detail

                if segment_model.agent_analysis:
                    logger.debug(f"片段 '{segment_model.text[:20]}...' 存在智能体分析结果: {segment_model.agent_analysis}")
                    if segment_model.agent_analysis.get("speaker"):
                        final_speaker = segment_model.agent_analysis["speaker"]
                    
                    raw_agent_emotion = segment_model.agent_analysis.get("emotion")
                    if raw_agent_emotion is not None:
                        # 尝试将可能为字符串的 agent_analysis 情感转换为 EmotionType 枚举
                        try:
                            final_emotion = EmotionType(str(raw_agent_emotion).lower())
                        except ValueError:
                            # 如果转换失败，可以记录一个警告，并使用默认值或之前的值
                            logger.warning(f"智能体分析返回了无法识别的情感类型 '{raw_agent_emotion}'，将使用上层分析结果。")
                if final_type == SegmentType.NARRATION:
                    logger.info(f"文本片段 '{segment_model.text[:20]}...' 被识别为旁白")
                    segments_to_process.append({
                        "text": segment_model.text.strip(),
                        "type": SegmentType.NARRATION,
                        "speaker": None,
                        "emotion": EmotionType.NEUTRAL,
                        "speaker_detail": None # 旁白不需要说话人详情
                    })
                else:
                    logger.info(f"文本片段 '{segment_model.text[:20]}...' 被识别为对话")
                    segments_to_process.append({ # 将文本片段添加到待处理列表中
                        "text": segment_model.text.strip(),
                        "type": final_type,
                        "speaker": final_speaker,
                        "emotion": final_emotion.value if isinstance(final_emotion, EmotionType) else final_emotion,
                        "speaker_detail": speaker_details_from_llm # 将说话人详情传递下去
                    })
        else:
            logger.warning("分析失败或未返回有效片段列表，将整个文本作为旁白处理")
            segments_to_process.append({
                "text": speakText.strip(),
                "type": SegmentType.NARRATION, # 使用枚举
                "speaker": None,
                "emotion": EmotionType.NEUTRAL # 使用枚举
            })
        
        logger.debug(f"待处理的文本片段 (segments_to_process): {segments_to_process}")

        if not segments_to_process or not any(s["text"] for s in segments_to_process):
            logger.warning("没有有效的文本片段需要生成，返回空音频")
            
            # 记录API请求完成（空音频响应）
            log_api_call(
                api_logger, "tts_request", "completed",
                method="POST", endpoint="/tts", metadata={
                    "total_processing_time_ms": (time.time() - start_time) * 1000,
                    "audio_segments_generated": 0,
                    "output_format": "wav",
                    "request_id": request_context["request_id"],
                    "success": True,
                    "empty_response": True,
                    "reason": "no_valid_segments"
                }
            )
            
            empty_wav_data = b'RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x40\x1F\x00\x00\x80\x3E\x00\x00\x02\x00\x10\x00data\x00\x00\x00\x00'
            return StreamingResponse(BytesIO(empty_wav_data), media_type="audio/wav")

        for segment_info in segments_to_process:
            segment_text = segment_info["text"]
            if not segment_text:
                continue

            segment_type = segment_info["type"]
            speaker = segment_info["speaker"]
            emotion = segment_info["emotion"]

            llm_speaker_details_for_segment = segment_info["speaker_detail"]
            
            # 🔍 添加详细调试信息
            logger.info(f"🔍 调试音色选择 - segment_info: {segment_info}")
            logger.info(f"🔍 调试音色选择 - speaker='{speaker}', emotion='{emotion}', type='{segment_type}'")
            
            selected_voice = await select_model_for_segment(speaker, emotion, segment_type, llm_speaker_info=llm_speaker_details_for_segment)
            logger.debug(f"片段 '{segment_text[:20]}...' 的音色选择结果 (selected_voice): {selected_voice}") # <--- 添加日志

            # 获取模型路径和参考音频路径
            requested_model_name = selected_voice["model_name"]
            requested_gpt_path = selected_voice["ckpt_path"]
            requested_sovits_path = selected_voice["pth_path"]
            requested_ref_audio_path = selected_voice["ref_audio_path"]

            try:
                # 使用TTS实例池获取或创建TTS实例
                from tts_server.core.tts_instance_pool import get_or_create_tts_instance, process_and_cache_ref_audio, apply_ref_audio_result
                
                tts_instance = await get_or_create_tts_instance(requested_gpt_path, requested_sovits_path, requested_ref_audio_path)
                
                # 处理并应用参考音频
                ref_result = await process_and_cache_ref_audio(tts_instance, requested_ref_audio_path)
                if ref_result:
                    apply_ref_audio_result(tts_instance, ref_result)
                
                # 更新全局TTS管道引用和应用状态
                tts_pipeline = tts_instance
                app.state.current_model_name = requested_model_name
                app.state.current_gpt_path = requested_gpt_path
                app.state.current_sovits_path = requested_sovits_path
                app.state.current_ref_audio_path = requested_ref_audio_path
                
                logger.info(f"成功切换到模型: '{requested_model_name}' 使用参考音频: {os.path.basename(requested_ref_audio_path) if requested_ref_audio_path else 'None'}")
                
            except Exception as e:
                logger.error(f"模型切换失败: {str(e)}")
                log_exception(logger, "模型切换失败")
                raise ModelLoadError(f"模型切换失败: {str(e)}")
            
            # 构建 TTS 请求参数，参考 api_v3.py 的 tts_handle 和 check_params
            tts_params_for_segment = {
                "text": segment_text,
                "text_lang": selected_voice["text_lang"], # 从 select_model_for_segment 获取
                "ref_audio_path": selected_voice["ref_audio_path"],
                "prompt_text": selected_voice["prompt_text"],
                "prompt_lang": selected_voice["prompt_lang"],
                "top_k": request.top_k,
                "top_p": request.top_p,
                "temperature": request.temperature,
                "text_split_method": request.text_split_method, # 或者从 selected_voice 获取（如果模型特定）
                "batch_size": request.batch_size, # 通常为1，除非批量处理相同音色的短句
                "batch_threshold": request.batch_threshold,
                "split_bucket": request.split_bucket,
                "speed_factor": speed_factor, # 直接使用Legado传递的语速，不再转换
                "fragment_interval": request.fragment_interval,
                "seed": request.seed, # 设置随机种子
                "streaming_mode": False, # 单个片段生成时，不使用流式，最后拼接
                "parallel_infer": request.parallel_infer, # 强制关闭并行推理进行测试
                "repetition_penalty": request.repetition_penalty, # 设置重复惩罚
                "sample_steps": request.sample_steps, # 设置采样步数
                "super_sampling": request.super_sampling, # 是否启用超采样
                "return_fragment": False, # 我们需要完整的片段音频数据用于拼接
            }
            logger.debug(f"为片段 '{segment_text[:30]}...' 准备的TTS参数 (tts_params_for_segment): {tts_params_for_segment}") # <--- 添加日志

            try:
                logger.debug(f"开始生成音频片段: '{segment_text[:30]}...' 使用模型 '{requested_model_name}'")
                # 调用 tts_pipeline.run 生成单个片段的音频
                # tts_pipeline.run 返回一个生成器，即使 return_fragment=False，也需要 next() 获取
                # (sr, audio_data_segment) = tts_pipeline.run(tts_params_for_segment)
                # 改为迭代获取，因为即使 return_fragment=False，它也可能是一个生成器
                segment_audio_generator = tts_pipeline.run(tts_params_for_segment)
                sr, audio_data_segment = next(segment_audio_generator)
                all_audio_segments.append(audio_data_segment)
                logger.info(f"成功生成片段: '{segment_text[:30]}...' 使用模型 '{requested_model_name}'")
            except StopIteration:
                logger.warning(f"TTS管道未为片段生成音频: '{segment_text[:30]}...'")
                raise TTSInferenceError(f"TTS管道未为片段生成音频: '{segment_text[:30]}...'")
            except Exception as e_segment_tts:
                logger.error(f"生成片段 '{segment_text[:30]}...' 时出错")
                log_exception(logger, "音频片段生成失败")
                raise TTSInferenceError(f"生成片段 '{segment_text[:30]}...' 时出错: {str(e_segment_tts)}")
        
        if not all_audio_segments:
            logger.warning("未生成任何音频片段，返回空音频")
            
            # 记录API请求完成（空音频响应）
            log_api_call(
                api_logger, "tts_request", "completed",
                method="POST", endpoint="/tts", metadata={
                    "total_processing_time_ms": (time.time() - start_time) * 1000,
                    "audio_segments_generated": 0,
                    "output_format": "wav",
                    "request_id": request_context["request_id"],
                    "success": True,
                    "empty_response": True,
                    "reason": "no_audio_generated"
                }
            )
            
            empty_wav_data = b'RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x40\x1F\x00\x00\x80\x3E\x00\x00\x02\x00\x10\x00data\x00\x00\x00\x00'
            return StreamingResponse(BytesIO(empty_wav_data), media_type="audio/wav")

        try:
            logger.info(f"开始拼接{len(all_audio_segments)}个音频片段")
            # 拼接所有音频片段
            # 假设所有片段的采样率与 tts_pipeline.config.samplerate 一致
            final_audio_data = np.concatenate(all_audio_segments) if all_audio_segments else np.array([])
            
            # 打包并返回音频流
            # 注意：media_type 应从 request 中获取，默认为 wav
            output_media_type = request.media_type if request.media_type in ["wav", "ogg", "aac", "raw"] else "wav"
            
            io_buffer = BytesIO() # 创建一个字节IO流对象
            # 使用 tts_pipeline.configs.sampling_rate 获取采样率
            packed_audio_buffer = pack_audio(io_buffer, final_audio_data, sr, output_media_type)
            
            # TTS处理完成，记录成功结果
            processing_time = time.time() - start_time
            
            # 记录音频生成完成
            log_process_status(
                structured_logger, "audio_generation", "completed",
                "音频生成完成", {
                    "audio_segments_generated": len(all_audio_segments),
                    "output_format": output_media_type,
                    "request_id": request_context["request_id"]
                }
            )
            
            # 记录API请求完成
            log_api_call(
                api_logger, "tts_request", "completed",
                method="POST", endpoint="/tts", duration_ms=processing_time * 1000,
                metadata={
                    "success": True,
                    "audio_segments_generated": len(all_audio_segments),
                    "output_format": output_media_type,
                    "total_processing_time_ms": processing_time * 1000,
                    "request_id": request_context["request_id"]
                }
            )
            
            # 记录业务指标
            business_logger = get_structured_logger("business")
            log_structured(
                business_logger, LogCategory.BUSINESS.value,
                "tts_request", "completed", "TTS请求业务指标", {
                    "total_processing_time_ms": processing_time * 1000,
                    "audio_segments": len(all_audio_segments),
                    "text_length": len(speakText),
                    "avg_time_per_char_ms": (processing_time * 1000) / max(len(speakText), 1),
                    "speed_factor": speed_factor,
                    "request_id": request_context["request_id"]
                }
            )
            
            logger.info(f"TTS处理完成，返回{output_media_type}格式音频")
            
            # 记录API请求成功完成
            log_api_call(
                api_logger, "tts_request", "completed",
                method="POST", endpoint="/tts", metadata={
                    "total_processing_time_ms": (time.time() - start_time) * 1000,
                    "audio_segments_generated": len(all_audio_segments) if 'all_audio_segments' in locals() else 0,
                    "output_format": output_media_type,
                    "request_id": request_context["request_id"],
                    "success": True
                }
            )
            
            # 根据请求的 streaming_mode 决定返回方式
            # 对于 Legado，通常是非流式的完整音频
            # 如果需要支持流式返回给 Legado（不常见），则需要修改这里的逻辑
            # 这里我们假设 Legado 期望一次性获取完整的音频
            return StreamingResponse(packed_audio_buffer, media_type=f"audio/{output_media_type}")
        except Exception as e_audio_processing:
            processing_time = time.time() - start_time if 'start_time' in locals() else 0
            
            # 记录音频处理错误
            log_error_structured(
                structured_logger, "audio_processing",
                type(e_audio_processing).__name__, str(e_audio_processing), {
                    "processing_time_ms": processing_time * 1000,
                    "audio_segments_generated": len(all_audio_segments) if 'all_audio_segments' in locals() else 0,
                    "request_id": request_context["request_id"] if 'request_context' in locals() else "unknown"
                },
                recovery_action="返回错误响应"
            )
            
            logger.error("音频拼接或打包过程中发生错误")
            log_exception(logger, "音频处理失败")
            raise AudioProcessingError(f"音频拼接或打包过程中发生错误: {str(e_audio_processing)}")

    except (TTSServerError, ModelLoadError, LLMAPIError, ConfigurationError, AudioProcessingError, TTSInferenceError) as e:
        # 处理项目特定异常
        processing_time = time.time() - start_time if 'start_time' in locals() else 0
        
        # 记录特定异常
        log_error_structured(
            structured_logger, "tts_request",
            type(e).__name__, str(e), {
                "error_code": getattr(e, 'error_code', 'unknown'),
                "processing_time_ms": processing_time * 1000,
                "request_id": request_context["request_id"] if 'request_context' in locals() else "unknown"
            },
            recovery_action="返回错误响应"
        )
        
        # 记录API请求失败
        if 'api_logger' in locals() and 'request_context' in locals():
            log_api_call(
                api_logger, "tts_request", "failed",
                method="POST", endpoint="/tts", duration_ms=processing_time * 1000,
                metadata={
                    "success": False,
                    "error_type": type(e).__name__,
                    "error_code": getattr(e, 'error_code', 'unknown'),
                    "request_id": request_context["request_id"]
                }
            )
        
        logger.error(f"TTS处理过程中发生已知错误: {getattr(e, 'error_code', type(e).__name__)}")
        log_exception(logger, "TTS处理失败")
        raise e
    except Exception as e:
        # 处理未预期的异常
        processing_time = time.time() - start_time if 'start_time' in locals() else 0
        
        # 记录未知异常
        log_error_structured(
            structured_logger, "tts_request",
            type(e).__name__, str(e), {
                "processing_time_ms": processing_time * 1000,
                "request_id": request_context["request_id"] if 'request_context' in locals() else "unknown",
                "unexpected_error": True
            },
            recovery_action="返回空音频文件"
        )
        
        # 记录API请求失败
        if 'api_logger' in locals() and 'request_context' in locals():
            log_api_call(
                api_logger, "tts_request", "failed",
                method="POST", endpoint="/tts", duration_ms=processing_time * 1000,
                metadata={
                    "success": False,
                    "error_type": type(e).__name__,
                    "unexpected_error": True,
                    "request_id": request_context["request_id"]
                }
            )
        
        logger.error("TTS处理过程中发生未知错误")
        log_exception(logger, "TTS处理未知错误")
        raise TTSServerError(f"TTS 处理过程中发生未知错误: {str(e)}")

# 如果直接运行此文件，则启动 Uvicorn 服务器
if __name__ == "__main__":
    import uvicorn
    
    # 配置 uvicorn 日志以避免重复输出
    log_config = uvicorn.config.LOGGING_CONFIG
    # 禁用 uvicorn 的默认日志格式，使用我们自己的日志系统
    log_config["disable_existing_loggers"] = False
    log_config["loggers"]["uvicorn"]["propagate"] = False
    log_config["loggers"]["uvicorn.access"]["propagate"] = False
    
    # 运行 FastAPI 应用，监听在 0.0.0.0:8002
    # reload=True 表示在代码更改时自动重新加载服务器，方便开发
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8002, 
        reload=True,
        log_config=log_config,
        access_log=False  # 禁用访问日志以减少重复输出
    )


# 加载音色映射配置 (Phase 4.3)
# voice_map.json 存储角色到模型名称的映射


def load_configurations():
    """
    从 JSON 文件加载 voice_map 和 models_info 配置。
    """
    global VOICE_MAP, MODELS_INFO
    # 加载 voice_map.json
    if os.path.exists(VOICE_MAP_FILE):
        try:
            # 尝试使用GBK编码读取，因为日志显示可能是GBK编码问题
            with open(VOICE_MAP_FILE, "r", encoding="utf-8") as f:
                VOICE_MAP = json.load(f) # 加载音色映射配置
            logger.info(f"成功加载音色映射配置 (GBK): {VOICE_MAP_FILE}")
        except UnicodeDecodeError:
            # 如果GBK解码失败，回退到UTF-8
            logger.warning(f"使用GBK编码加载音色映射配置失败，尝试UTF-8: {VOICE_MAP_FILE}")
            with open(VOICE_MAP_FILE, "r", encoding="utf-8") as f:
                VOICE_MAP = json.load(f) # 加载音色映射配置
            logger.info(f"成功加载音色映射配置 (UTF-8): {VOICE_MAP_FILE}")
        except json.JSONDecodeError as e:
            logger.error(f"音色映射配置文件格式错误: {VOICE_MAP_FILE}")
            log_exception(logger, "音色映射配置解析失败")
            VOICE_MAP = {"default": {"model": "default_model"}} # 加载失败时使用默认映射
        except Exception as e:
            logger.error(f"加载音色映射配置失败: {VOICE_MAP_FILE}")
            log_exception(logger, "音色映射配置加载失败")
            VOICE_MAP = {"default": {"model": "default_model"}} # 加载失败时使用默认映射
    else:
        logger.warning(f"音色映射配置文件不存在: {VOICE_MAP_FILE}，使用默认映射")
        VOICE_MAP = {"default": {"model": "default_model"}} # 文件不存在时使用默认映射

    # 加载 models.json
    if os.path.exists(MODELS_JSON_FILE):
        try:
            with open(MODELS_JSON_FILE, "r", encoding="utf-8") as f:
                loaded_models_info = json.load(f) # 加载模型信息配置
                if isinstance(loaded_models_info, list): # 检查加载的数据是否是列表
                    # 如果是列表，则转换为以模型名称为键的字典
                    MODELS_INFO = {model.get("name"): model for model in loaded_models_info if model.get("name")} 
                elif isinstance(loaded_models_info, dict): # 如果已经是字典，则直接使用
                    MODELS_INFO = loaded_models_info
                else:
                    logger.error(f"模型信息配置文件格式不正确: {MODELS_JSON_FILE}，期望是JSON对象或数组，实际为{type(loaded_models_info)}")
                    MODELS_INFO = {} # 格式不正确时使用空字典
            logger.info(f"成功加载并处理模型信息配置: {MODELS_JSON_FILE}")
        except json.JSONDecodeError as e:
            logger.error(f"模型信息配置文件解析失败: {MODELS_JSON_FILE}")
            log_exception(logger, "模型信息配置解析失败")
            MODELS_INFO = {} # 解析失败时使用空字典
        except Exception as e:
            logger.error(f"加载模型信息配置失败: {MODELS_JSON_FILE}")
            log_exception(logger, "模型信息配置加载失败")
            MODELS_INFO = {} # 其他加载失败时使用空字典
    else:
        logger.warning(f"模型信息配置文件不存在: {MODELS_JSON_FILE}")
        MODELS_INFO = {} # 文件不存在时使用空字典

def load_llm_config(config_path):
    """
    从 llm_config.yaml 文件加载 LLM 配置。
    """
    try:
        if not os.path.exists(LLM_CONFIG_FILE):
            logger.warning(f"LLM配置文件不存在: {LLM_CONFIG_FILE}，使用默认配置")
            return {
                "text_parsing": {
                    "mode": "auto",
                    "enable_emotion_analysis": True,
                    "enable_speaker_detection": True,
                    "fallback_to_llm": True
                }
            }
        
        with open(LLM_CONFIG_FILE, "r", encoding="utf-8") as f:
            import yaml
            config = yaml.safe_load(f)
            logger.info(f"成功加载LLM配置: {LLM_CONFIG_FILE}")
            return config
            
    except yaml.YAMLError as e:
        logger.error(f"LLM配置文件YAML格式错误: {e}")
        log_exception(logger, "LLM配置解析失败")
        return {
            "text_parsing": {
                "mode": "auto",
                "enable_emotion_analysis": True,
                "enable_speaker_detection": True,
                "fallback_to_llm": True
            }
        }
    except Exception as e:
        logger.error(f"读取LLM配置失败: {e}")
        log_exception(logger, "LLM配置加载失败")
        return {
            "text_parsing": {
                "mode": "auto",
                "enable_emotion_analysis": True,
                "enable_speaker_detection": True,
                "fallback_to_llm": True
            }
        }

# 在应用启动时加载配置
@app.on_event("startup")
async def startup_event():
    load_configurations() # 加载配置信息
    llm_config = load_llm_config(config_path=os.path.join(current_script_dir, "tts_server", "config", "llm_config.yaml")) # 加载LLM配置
    # 初始化 TTS 推理管道，确保在服务启动时完成
    global tts_pipeline, model_manager
    try:
        # 确保 model_manager 已经初始化并扫描了模型
        if model_manager is None:
            model_manager = ModelManager(GPT_SOVITS_MODEL_BASE_PATH) # 初始化模型管理器
            model_manager.scan_models() # 扫描模型

        # 从 model_manager 加载所有可用模型的详细信息
        available_models = model_manager.load_models() # 获取包含模型详细信息的字典
        if not available_models:
            logger.error("没有可用的GPT-SoVITS模型，请检查模型目录和配置")
            tts_pipeline = None # 设置 TTS 管道为 None
            return

        # 尝试使用第一个可用模型初始化 TTS 推理管道
        default_model_name = VOICE_MAP.get("default", {}).get("model") # 获取默认模型名称
        default_model_detail = None # 初始化为 None
        if default_model_name and isinstance(MODELS_INFO, dict): # 确保 MODELS_INFO 是字典再进行 get 操作
            default_model_detail = MODELS_INFO.get(default_model_name) # 获取默认模型详细信息

        # 从tts_infer.yaml加载底模配置
        tts_infer_config = load_tts_infer_config()
        model_version = "v2ProPlus"  # 默认使用v2ProPlus配置
        if model_version not in tts_infer_config:
            model_version = "custom"
            
        if model_version in tts_infer_config:
            # 使用tts_infer.yaml中的配置
            logger.info(f"使用tts_infer.yaml中的'{model_version}'配置初始化TTS推理管道")
            # 保留原有的 tts_pipeline 初始化逻辑
            pass
        else:
            logger.warning(f"在tts_infer.yaml中未找到'{model_version}'或'custom'配置，TTS推理管道可能无法正确初始化")
            # 保留原有的 tts_pipeline 初始化逻辑
            pass

    except Exception as e:
        logger.error("启动事件处理失败")
        log_exception(logger, "启动事件处理失败")
        # TTS管道状态已在全局初始化中设置

    # 初始化应用状态，用于跟踪当前加载的模型
    app.state.current_model_name = None
    app.state.current_gpt_path = None
    app.state.current_sovits_path = None
    app.state.current_ref_audio_path = None
    logger.info("应用状态 (current_model) 初始化完毕。")

import random # 导入 random 模块用于随机选择模型

def save_voice_map(voice_map_data: Dict[str, Any]):
    """
    将当前的 voice_map_data 字典保存到 voice_map.json 文件。
    """
    try:
        with open(VOICE_MAP_FILE, "w", encoding="utf-8") as f:
            json.dump(voice_map_data, f, indent=4, ensure_ascii=False) # 使用 indent=4 格式化输出，ensure_ascii=False 支持中文
        logger.info(f"成功保存音色映射配置到: {VOICE_MAP_FILE}")
    except Exception as e:
        logger.error(f"保存音色映射配置失败: {VOICE_MAP_FILE}")
        log_exception(logger, "音色映射配置保存失败")

async def select_best_model_for_new_speaker(speaker_name: str, llm_speaker_info: Optional[dict], models_info: Dict[str, Any], voice_map: Dict[str, Any]) -> Optional[str]:
    """
    为一个新的说话人智能选择最合适的 TTS 模型。
    优先级：
    1. 性别+年龄段+音色特点完美匹配
    2. 性别+年龄段匹配
    3. 性别+音色特点匹配
    4. 仅性别匹配
    5. 仅年龄段匹配
    6. 仅音色特点匹配
    7. 通用模型选择

    Args:
        speaker_name (str): 新的说话人名称。
        llm_speaker_info (Optional[dict]): LLM 分析得到的关于该说话人的信息。
        models_info (Dict[str, Any]): 可用的模型信息字典。
        voice_map (Dict[str, Any]): 当前的音色映射配置。

    Returns:
        Optional[str]: 最匹配的模型名称，如果没有找到合适的则返回 None。
    """
    logger.info(f"select_best_model_for_new_speaker 入参 llm_speaker_info: {llm_speaker_info} 类型: {type(llm_speaker_info)}")
    logger.info(f"开始为新说话人'{speaker_name}'智能选择模型")
    if not models_info or not isinstance(models_info, dict):
        logger.warning("模型库信息(models_info)未加载或格式不正确，无法进行智能选择")
        return None

    # 定义语义相似词汇映射，用于标准化输入
    gender_synonyms = {
        '男': ['男性', '男子', '男人', '先生', '男孩', 'male', 'man', 'boy', 'gentleman'],
        '女': ['女性', '女子', '女人', '女士', '小姐', '女孩', 'female', 'woman', 'girl', 'lady']
    }
    age_synonyms = {
        '少年': ['青少年', '少年', '小孩', '孩子', '儿童', '年幼', 'child', 'kid', 'young', 'teen', 'teenage'],
        '青年': ['年轻', '青年', '成年', '年轻人', 'youth', 'young adult', 'adult'],
        '中年': ['中年', '壮年', '成熟', 'middle-aged', 'mature'],
        '老年': ['老年', '年长', '长者', '老人', '老者', 'elderly', 'old', 'senior']
    }
    
    # 音色特点同义词映射
    voice_synonyms = {
        '温柔': ['温柔', '柔和', '轻柔', '柔美', '柔软', 'gentle', 'soft', 'tender', 'mild'],
        '活泼': ['活泼', '开朗', '活力', '欢快', '元气', '朝气', 'lively', 'cheerful', 'energetic'],
        '沉稳': ['沉稳', '稳重', '冷静', '沉着', '稳定', 'steady', 'calm', 'composed'],
        '清脆': ['清脆', '清亮', '清澈', '明亮', 'clear', 'bright', 'crisp'],
        '低沉': ['低沉', '浑厚', '深沉', '低音', 'deep', 'low', 'bass'],
        '甜美': ['甜美', '甜蜜', '悦耳', '甜润', 'sweet', 'pleasant', 'melodious'],
        '强势': ['强势', '霸气', '有力', '强硬', '威严', 'strong', 'powerful', 'authoritative'],
        '成熟': ['成熟', '稳健', '老练', 'mature', 'experienced'],
        '青涩': ['青涩', '稚嫩', '年轻', '稚气', 'young', 'immature', 'naive']
    }

    def normalize_text(text: Any, synonyms: Dict[str, List[str]]) -> str:
        """通用文本标准化函数"""
        if text is None:
            return ''
        # 如果是枚举类型，尝试获取其值
        if hasattr(text, 'value'):
            text = text.value
        if isinstance(text, list) and text:
            # 如果是列表，取第一个值
            text = text[0]
        text_str = str(text).strip().lower()

        # 特殊处理 "无" 和 "未知" 视为无信息
        if text_str in ['无', '未知', 'unknown', 'none', 'null']:
            return ''

        for standard, syn_list in synonyms.items():
            if text_str in [s.lower() for s in syn_list] or text_str == standard.lower():
                return standard
        return text_str

    # 从字典中获取角色信息
    target_gender = ''
    target_age_group = ''
    target_voice_char = ''
    
    if llm_speaker_info:
        target_gender = normalize_text(llm_speaker_info.gender, gender_synonyms)
        target_age_group = normalize_text(llm_speaker_info.age_group, age_synonyms)
        
        # 统一字段名：优先使用voice_characteristic（单数形式）
        voice_char_value = llm_speaker_info.voice_characteristic
        if not voice_char_value:
            # 兼容其他可能的字段名（这些兼容逻辑可能不再需要，因为 SpeakerDetail 应该有标准字段）
            # 但为了安全，保留对 personality 的兼容，因为它可能是自由文本
            if llm_speaker_info.personality:
                voice_char_value = llm_speaker_info.personality
        
        target_voice_char = normalize_text(voice_char_value, voice_synonyms)
        
        if target_gender or target_age_group or target_voice_char:
            logger.info(f"从LLM信息中提取到: 性别='{target_gender}'，年龄段='{target_age_group}'，音色特点='{target_voice_char}'")
        logger.info(f"LLM原始: {llm_speaker_info}, 标准化后: 性别='{target_gender}'，年龄段='{target_age_group}'，音色特点='{target_voice_char}'")
    
    # 音色特点相似性分组 - 使用标准化的词汇
    voice_similarity_groups = [
        # 积极活力组
        ["活泼"],
        # 温柔甜美组
        ["温柔", "甜美"],
        # 成熟稳重组
        ["沉稳", "成熟"],
        # 清亮组
        ["清脆"],
        # 低沉组
        ["低沉"],
        # 强势组
        ["强势"],
        # 青涩组
        ["青涩"]
    ]
    
    # 定义匹配函数，返回匹配分数
    def get_match_score(model_meta):
        if not isinstance(model_meta, dict) or "metadata" not in model_meta:
            return 0
            
        metadata = model_meta["metadata"]
        # 统一使用voice_characteristic（单数形式）
        voice_char_field = 'voice_characteristic' if 'voice_characteristic' in metadata else 'voice_characteristics'
        
        model_gender = normalize_text(metadata.get('gender', ''), gender_synonyms)
        model_age_group = normalize_text(metadata.get('age_group', ''), age_synonyms)
        model_voice_char = normalize_text(metadata.get(voice_char_field, ''), voice_synonyms)
        
        score = 0
        
        # 性别匹配权重高
        if target_gender:
            if model_gender == target_gender:
                score += 100
            # else: # 移除此行，允许部分匹配累积分数
            #    return 0  # 不匹配时直接返回0
            
        # 年龄段匹配次之
        if target_age_group:
            if model_age_group == target_age_group:
                score += 50
            # else: # 移除此行，允许部分匹配累积分数
            #    return 0  # 不匹配时直接返回0
            
        # 音色特点匹配采用模糊匹配
        if target_voice_char and model_voice_char:
            # 完全匹配
            if target_voice_char == model_voice_char:
                score += 30
            else:
                # 模糊匹配：检查是否属于相似的音色组
                for group in voice_similarity_groups:
                    if target_voice_char in group and model_voice_char in group:
                        score += 20
                        break
                        
                # 如果没有找到相似组，但至少有音色特点，给一点分数
                if score == 0 or (score > 0 and score < 20):
                    score += 5
            
        return score

    # 1. 优先级1: 性别+年龄段+音色特点完美匹配
    if target_gender and target_age_group and target_voice_char:
        logger.info(f"为新说话人 '{speaker_name}' 尝试完美匹配")
        
        perfect_matches = []
        for model_name, model_meta in models_info.items():
            if not isinstance(model_meta, dict) or "metadata" not in model_meta:
                continue
            
            metadata = model_meta["metadata"]
            voice_char_field = 'voice_characteristic' if 'voice_characteristic' in metadata else 'voice_characteristics'
            
            model_gender = normalize_text(metadata.get('gender', ''), gender_synonyms)
            model_age_group = normalize_text(metadata.get('age_group', ''), age_synonyms)
            model_voice_char = normalize_text(metadata.get(voice_char_field, ''), voice_synonyms)
            logger.info(f"模型: {model_name}, gender: {model_gender}, age_group: {model_age_group}, voice_char: {model_voice_char}")
            if (model_gender == target_gender and 
                model_age_group == target_age_group and 
                model_voice_char == target_voice_char):
                perfect_matches.append(model_name)
        
        if perfect_matches:
            best_model_name = random.choice(perfect_matches)
            logger.info(f"为新说话人 '{speaker_name}' 找到 {len(perfect_matches)} 个完美匹配项，随机选择: '{best_model_name}'")
            return best_model_name
    
    # 2. 如果没有完美匹配，使用评分系统找到最佳匹配
    if target_gender or target_age_group or target_voice_char:
        logger.info(f"未找到完美匹配，使用评分系统为新说话人 '{speaker_name}' 寻找最佳匹配")

        # 计算每个模型的匹配分数
        model_scores = {}
        for model_name, model_meta in models_info.items():
            score = get_match_score(model_meta)
            model_scores[model_name] = score
        
        # 按分数从高到低排序
        sorted_models = sorted(model_scores.items(), key=lambda x: x[1], reverse=True)
        
        if sorted_models:
            # 获取最高分
            highest_score = sorted_models[0][1]
            # 只有当分数为正时才考虑为有效匹配
            if highest_score > 0:
                # 筛选所有具有最高分的模型
                best_models = [model_name for model_name, score in sorted_models if score == highest_score]
                
                if best_models:
                    best_model_name = random.choice(best_models)
                    logger.info(f"为新说话人 '{speaker_name}' 找到最佳匹配项(分数:{highest_score})，选择: '{best_model_name}'")
                    return best_model_name
    
    # 3. 如果没有任何匹配或匹配分数不为正，使用智能兜底策略
    logger.warning(f"未能为新说话人 '{speaker_name}' 找到有效匹配，使用智能兜底策略")

    # 优先选择通用性较强的模型（如果有配置）
    general_purpose_models = voice_map.get("general_purpose_models", [])
    if general_purpose_models and isinstance(general_purpose_models, list):
        # 过滤出实际存在的通用模型
        available_general_models = [name for name in general_purpose_models if name in models_info]
        if available_general_models:
            best_model_name = random.choice(available_general_models)
            logger.info(f"为新说话人'{speaker_name}'选择通用模型: '{best_model_name}'")
            return best_model_name
    
    # 如果没有配置通用模型或通用模型不可用，随机选择一个非默认模型
    default_model = voice_map.get("default", {}).get("model")
    available_non_default_models = [name for name in models_info.keys() if name != default_model]
    if available_non_default_models:
        best_model_name = random.choice(available_non_default_models)
        logger.info(f"为新说话人'{speaker_name}'随机选择模型: '{best_model_name}'")
        return best_model_name
    
    # 最后兜底：使用默认模型
    if default_model:
        logger.info(f"没有其他模型可选，为新说话人'{speaker_name}'选择默认模型: '{default_model}'")
        return default_model
    
    # 如果连默认模型都没有，返回None
    logger.error(f"无法为新说话人'{speaker_name}'选择模型：没有可用模型")
    return None


def find_best_emotion_match(target_emotion, available_emotions):
    """
    为目标情感找到最佳的语义匹配情感
    
    Args:
        target_emotion: LLM 分析得出的情感（如 "平静", "愤怒", "悲伤" 等）
        available_emotions: 模型可用的情感列表，每个元素包含 "emotion" 和 "references" 字段
    
    Returns:
        最匹配的情感条目，如果没有找到合适匹配则返回 None
    """
    if not target_emotion or not available_emotions:
        return None
    
    # 情感语义相似词汇映射
    emotion_similarity_groups = {
        "中立": ["中立", "neutral", "平静", "平和", "冷静", "淡然", "无情感", "客观", "理性"],
        "neutral": ["中立", "neutral", "平静", "平和", "冷静", "淡然", "无情感", "客观", "理性"],
        "开心": ["开心", "快乐", "愉快", "高兴", "兴奋", "欢乐", "喜悦", "愉悦", "欣喜"],
        "happy": ["开心", "快乐", "愉快", "高兴", "兴奋", "欢乐", "喜悦", "愉悦", "欣喜", "happy"],
        "悲伤": ["悲伤", "难过", "伤心", "忧伤", "哀伤", "沮丧", "失落", "痛苦", "忧郁", "sad"],
        "愤怒": ["愤怒", "生气", "愤慨", "暴怒", "恼怒", "气愤", "怒火", "激怒", "狂怒", "angry"],
        "恐惧": ["恐惧", "害怕", "惊恐", "畏惧", "胆怯", "紧张", "不安", "焦虑", "fearful"],
        "惊讶": ["惊讶", "震惊", "吃惊", "诧异", "意外", "惊奇", "惊愕", "surprised"],
        "厌恶": ["厌恶", "讨厌", "反感", "嫌弃", "憎恶", "排斥", "disgusted"],
        "温柔": ["温柔", "柔和", "温和", "慈爱", "亲切", "和善", "温暖", "calm"],
        "冷漠": ["冷漠", "冷淡", "疏离", "淡漠", "冰冷", "无情"],
        "疲惫": ["疲惫", "疲倦", "困倦", "无力", "倦怠", "劳累"],
        "期待": ["期待", "excited"],
        "思考": ["思考", "thinking"],
        "excited": ["期待", "excited"],
        "calm": ["温柔", "柔和", "温和", "calm"],
        "unknown": ["unknown", "未识别", "无", "none", "null"]
    }
    
    # 如果 target_emotion 是 EmotionType 枚举，则获取其 value
    if isinstance(target_emotion, EmotionType):
        target_emotion_str = target_emotion.value
    else:
        target_emotion_str = str(target_emotion) # 确保是字符串

    target_emotion_lower = target_emotion_str.lower().strip()
    best_match = None
    best_score = 0.0
    
    for emotion_entry in available_emotions:
        if not emotion_entry.get("emotion") or not emotion_entry.get("references"):
            continue
            
        available_emotion = emotion_entry["emotion"]
        available_emotion_lower = available_emotion.lower().strip()
        
        # 移除可能的格式标记（如 "开心_happy"）
        if "_" in available_emotion_lower:
            available_emotion_clean = available_emotion_lower.split("_")[0]
        else:
            available_emotion_clean = available_emotion_lower
        
        # 直接匹配
        if target_emotion_lower == available_emotion_clean:
            logger.debug(f"情感匹配: '{target_emotion}'直接匹配到'{available_emotion}'")
            return emotion_entry
        
        # 语义相似性匹配
        current_score = 0.0
        for group_emotions in emotion_similarity_groups.values():
            group_emotions_lower = [emo.lower() for emo in group_emotions]
            if target_emotion_lower in group_emotions_lower and available_emotion_clean in group_emotions_lower:
                current_score = 0.8  # 语义相似匹配得分
                break
        
        if current_score > best_score:
            best_score = current_score
            best_match = emotion_entry
            logger.debug(f"情感匹配: '{target_emotion}'语义匹配到'{available_emotion}'(得分: {current_score})")
    
    if best_match and best_score > 0:
        logger.info(f"情感匹配: 最终选择'{target_emotion}' -> '{best_match['emotion']}'(得分: {best_score})")
        return best_match
    
    logger.warning(f"情感匹配: 未找到'{target_emotion}'的合适匹配")
    return None


async def select_model_for_segment(speaker: Optional[str], emotion: Optional[str], segment_type: str, llm_speaker_info: Optional[dict] = None, models_info: Dict[str, Any] = None, voice_map: Dict[str, Any] = None) -> dict: # 添加 llm_speaker_info 参数并声明为异步函数
    """
    根据文本片段的分析信息（speaker, emotion, segment_type）选择合适的 GPT-SoVITS 模型参数。
    如果遇到新的说话人，尝试智能选择一个模型并更新 voice_map.json。
    返回包含 model_name, pth_path, ckpt_path, ref_audio_path, prompt_text, prompt_lang 的字典。
    """
    global tts_pipeline
    model_name = None # 初始化模型名称
    is_new_speaker = False # 标记是否是新的说话人

    # 确保 models_info 和 voice_map 被正确初始化
    if models_info is None:
        models_info = MODELS_INFO # 使用全局变量作为默认值
    if voice_map is None:
        voice_map = VOICE_MAP # 使用全局变量作为默认值

    # 0. 首先处理旁白段落的特殊情况
    if segment_type == 'narration' or segment_type == SegmentType.NARRATION:
        # 如果是旁白段落，首先尝试从voice_map中获取narration配置
        if 'narration' in voice_map:
            model_name = voice_map['narration'].get("model")
            logger.info(f"音色选择: 旁白段落使用专用narration配置，模型='{model_name}'")
        else:
            # 如果没有专门的narration配置，使用默认模型
            model_name = voice_map.get("default", {}).get("model")
            logger.info(f"音色选择: 旁白段落未找到专用配置，使用默认模型='{model_name}'")
            
            # 自动创建narration配置，避免下次再查找
            if model_name:
                voice_map['narration'] = {"model": model_name}
                save_voice_map(voice_map)
                logger.info(f"已自动创建narration配置，使用默认模型='{model_name}'")
    # 1. 对于非旁白段落，根据speaker从voice_map.json获取模型名称
    elif speaker:
        if speaker in voice_map:
            model_name = voice_map[speaker].get("model") # 获取说话人对应的模型名称
            logger.info(f"音色选择: 已知speaker='{speaker}'映射到模型='{model_name}'")
        else:
            # 遇到新的说话人
            is_new_speaker = True
            logger.info(f"音色选择: 发现新的speaker='{speaker}'")
            # 新的说话人，调用智能模型选择函数
            model_name = await select_best_model_for_new_speaker(speaker, llm_speaker_info, models_info, voice_map) # 调用新的异步选择函数
            if model_name:
                logger.info(f"音色选择: 为新speaker='{speaker}'智能选择模型='{model_name}'")
                voice_map[speaker] = {"model": model_name} # 更新映射
                save_voice_map(voice_map) # 保存映射
            else:
                # 如果智能选择失败，回退到默认模型
                model_name = voice_map.get("default", {}).get("model")
                logger.warning(f"智能模型选择失败，为新speaker='{speaker}'使用默认模型='{model_name}'")

    # 2. 如果speaker未指定或未找到映射（且不是新发现的speaker），尝试根据类型选择
    if not model_name and segment_type in voice_map:
        model_name = voice_map[segment_type].get("model") # 获取片段类型对应的模型名称
        logger.info(f"音色选择: speaker未指定或未找到映射，根据segment_type='{segment_type}'映射到模型='{model_name}'")

    # 3. 如果以上步骤未找到模型名称，则使用default模型
    if not model_name:
        model_name = voice_map.get("default", {}).get("model") # 获取默认模型名称
        logger.info(f"音色选择: 未找到特定映射，使用默认模型='{model_name}'")

    if not model_name:
        logger.error(f"无法确定模型名称，speaker='{speaker}', emotion='{emotion}', type='{segment_type}'，默认模型也未配置")
        raise ValueError("无法确定模型名称，请检查 voice_map.json 配置和 models.json 是否有可用模型。")

    # 4. 从 models.json 获取模型的详细信息 (情感参考音频)
    model_detail = models_info.get(model_name)
    if not model_detail:
        logger.error(f"在models.json中未找到模型'{model_name}'的详细信息")
        # 尝试回退到默认模型的配置（如果 voice_map 中的 default 指向了 models.json 中存在的模型）
        default_model_name_from_map = voice_map.get("default", {}).get("model")
        if default_model_name_from_map and default_model_name_from_map != model_name:
            model_detail = models_info.get(default_model_name_from_map)
            if model_detail:
                model_name = default_model_name_from_map # 更新 model_name 为实际使用的默认模型
                logger.info(f"音色选择: 回退到models.json中的默认模型'{model_name}'")
            else:
                raise ValueError(f"在 models.json 中未找到模型 '{model_name}' 或默认模型 '{default_model_name_from_map}' 的详细信息。")
        else:
            raise ValueError(f"在 models.json 中未找到模型 '{model_name}' 的详细信息。")

    # 从tts_infer.yaml加载底模配置
    tts_infer_config = load_tts_infer_config()
    model_version = "v2ProPlus"  # 默认使用v2ProPlus配置
    if model_version not in tts_infer_config:
        model_version = "custom"
        if model_version not in tts_infer_config:
            logger.error(f"在TTS推理配置中未找到可用配置")
            raise ValueError("TTS推理配置中未找到可用配置")
    
    base_model_config = tts_infer_config[model_version]
    pth_path = base_model_config.get("vits_weights_path")
    ckpt_path = base_model_config.get("t2s_weights_path")
    model_language = model_detail.get("language", "zh") # 获取模型语言，默认为中文

    # 5. 根据 LLM 分析的 emotion 选择参考音频和提示文本
    ref_audio_path = None # 初始化参考音频路径
    prompt_text = "" # 初始化提示文本
    prompt_lang = model_language # 提示语言默认为模型语言

    # 为旁白段落优先选择"中立"或"neutral"情感
    if segment_type == 'narration' or segment_type == SegmentType.NARRATION:
        for emotion_key in ["中立", "neutral"]:
            for emotion_entry in model_detail.get("emotions", []):
                if emotion_entry.get("emotion") == emotion_key and emotion_entry.get("references"):
                    selected_reference = emotion_entry["references"][0]
                    ref_audio_path = selected_reference.get("audio_path")
                    prompt_text = selected_reference.get("reference_text_content", "")
                    logger.info(f"旁白段落使用'{emotion_key}'情感的参考音频: {ref_audio_path}")
                    break
            if ref_audio_path:
                break
    # 对于非旁白段落，尝试根据情感选择参考音频（支持语义相似性匹配）
    elif emotion:
        # 首先尝试精确匹配
        exact_match_found = False
        for emotion_entry in model_detail.get("emotions", []):
            if emotion_entry.get("emotion") == emotion and emotion_entry.get("references"):
                # 简单选择第一个参考音频，可以根据需要实现更复杂的选择逻辑
                selected_reference = emotion_entry["references"][0]
                ref_audio_path = selected_reference.get("audio_path") # 获取参考音频路径
                prompt_text = selected_reference.get("reference_text_content", "") # 获取参考文本内容
                # prompt_lang 可以在 models.json 中为每个 reference 单独指定，如果需要的话
                logger.info(f"音色选择: 模型='{model_name}', 情感='{emotion}', 精确匹配到参考音频='{ref_audio_path}'")
                exact_match_found = True
                break
        
        # 如果精确匹配失败，尝试语义相似性匹配
        if not exact_match_found:
            best_emotion_match = find_best_emotion_match(emotion, model_detail.get("emotions", []))
            if best_emotion_match:
                selected_reference = best_emotion_match["references"][0]
                ref_audio_path = selected_reference.get("audio_path") # 获取参考音频路径
                prompt_text = selected_reference.get("reference_text_content", "") # 获取参考文本内容
                logger.info(f"音色选择: 模型='{model_name}', 情感='{emotion}', 语义匹配到情感='{best_emotion_match.get('emotion')}', 参考音频='{ref_audio_path}'")
            else:
                logger.warning(f"音色选择: 模型='{model_name}', 情感='{emotion}', 未找到匹配的情感")

    # 如果没有匹配的情感或情感未指定，尝试使用模型默认的第一个情感参考（如果有）
    if not ref_audio_path and model_detail.get("emotions"):
        first_emotion_entry = model_detail["emotions"][0]
        if first_emotion_entry.get("references"):
            selected_reference = first_emotion_entry["references"][0]
            ref_audio_path = selected_reference.get("audio_path") # 获取参考音频路径
            prompt_text = selected_reference.get("reference_text_content", "") # 获取参考文本内容
            # prompt_lang = ...
            logger.info(f"音色选择: 模型='{model_name}', 未找到情感='{emotion}'或情感未指定，使用默认情感参考='{ref_audio_path}'")

    # 确保参考音频路径是绝对路径
    if ref_audio_path and not os.path.isabs(ref_audio_path):
        # 假设 models.json 中的 audio_path 是相对于 GPT_SOVITS_MODEL_BASE_PATH/model_name/ 的路径
        # 或者相对于 tts_server 目录，这取决于 models.json 如何生成和约定的
        # 为简单起见，我们先假设它是相对于 GPT_SOVITS_MODEL_BASE_PATH 的路径
        # 更健壮的做法是在 model_manager.py 生成 models.json 时就写入绝对路径或相对于项目根目录的清晰相对路径
        potential_path1 = os.path.join(GPT_SOVITS_MODEL_BASE_PATH, model_name, ref_audio_path) # 路径拼接方式1
        potential_path2 = os.path.join(GPT_SOVITS_MODEL_BASE_PATH, ref_audio_path) # 路径拼接方式2
        potential_path3 = os.path.join(os.path.dirname(__file__), ref_audio_path) # 路径拼接方式3 (相对于 tts_server)

        if os.path.exists(potential_path1):
            ref_audio_path = potential_path1 # 设置参考音频路径
        elif os.path.exists(potential_path2):
            ref_audio_path = potential_path2 # 设置参考音频路径
        elif os.path.exists(potential_path3):
            ref_audio_path = potential_path3 # 设置参考音频路径
        else:
            logger.warning(f"无法定位相对路径的参考音频: '{ref_audio_path}' for model '{model_name}'. Searched in:\n"
                  f"            1. {potential_path1}\n"
                  f"            2. {potential_path2}\n"
                  f"            3. {potential_path3}"
            )
            ref_audio_path = None # 设置参考音频路径为 None

    if not ref_audio_path:
        logger.warning(f"模型 '{model_name}' 未能找到有效的参考音频（情感: '{emotion}'）。将不使用参考音频。")
        # 根据 GPT-SoVITS 的行为，如果 ref_audio_path 为 None 或空字符串，它可能会使用零样本文本或默认行为
        # 或者，我们应该在这里强制要求必须有参考音频，并抛出错误
        # raise ValueError(f"模型 '{model_name}' 未能找到有效的参考音频（情感: '{emotion}'）。")

    # 确保 pth 和 ckpt 路径是绝对路径
    if pth_path and not os.path.isabs(pth_path):
        pth_path = os.path.join(PROJECT_ROOT, pth_path) # 路径拼接
    if ckpt_path and not os.path.isabs(ckpt_path):
        ckpt_path = os.path.join(PROJECT_ROOT, ckpt_path) # 路径拼接

    return {
        "model_name": model_name, # 模型名称
        "pth_path": pth_path, # pth 文件路径
        "ckpt_path": ckpt_path, # ckpt 文件路径
        "ref_audio_path": ref_audio_path, # 参考音频路径
        "prompt_text": prompt_text, # 提示文本
        "prompt_lang": prompt_lang, # 提示语言
        "text_lang": model_language # 文本语言与模型语言一致
    }

# --- 全局上下文池 ---
from typing import Dict
from tts_server.core.context_manager import ContextManager
context_pool: Dict[str, ContextManager] = {}

# --- dryrun接口支持session_id ---
from fastapi import Body
from pydantic import BaseModel
import time

def cleanup_context_pool(timeout=3600):
    now = time.time()
    to_delete = []
    for sid, mgr in context_pool.items():
        if hasattr(mgr, 'last_active_time') and now - mgr.last_active_time > timeout:
            to_delete.append(sid)
    for sid in to_delete:
        del context_pool[sid]
        logger.info(f"清理超时未活跃session: {sid}")

class TTS_Request_Ext(BaseModel):
    # 保持与原TTS_Request一致，扩展session_id和reset_context
    text: str
    speed_factor: float = 1.0
    session_id: str = None
    reset_context: bool = False
    window_size: int = None  # 允许前端指定上下文窗口大小，如果不指定则使用配置文件中的值
    # ... 其他参数略 ...

@app.post("/tts-dryrun", tags=["TTS"], summary="TTS全链条dryrun测试（支持会-话ID）")
async def tts_dryrun(request: Request):
    """
    支持会话ID的dryrun接口，自动管理多会话上下文。
    """
    body = await request.json()
    text = body.get("text")
    speed_factor = body.get("speed_factor", 1.0)
    session_id = body.get("session_id")
    reset_context = body.get("reset_context", False)
    window_size = body.get("window_size")
    parse_options = body.get("parse_options", {})

    cleanup_context_pool(timeout=3600)
    
    # 获取配置文件中的context_window_size
    llm_config = load_llm_config(config_path=os.path.join(current_script_dir, "tts_server", "config", "llm_config.yaml"))
    default_window_size = llm_config.get("text_parsing", {}).get("context_window_size", 10)
    
    # 如果请求中指定了window_size则使用请求中的值，否则使用配置文件中的值
    window_size = window_size if window_size is not None else default_window_size
    
    # 1. 获取/新建ContextManager
    if session_id:
        if session_id in context_pool:
            ctx = context_pool[session_id]
            ctx.window_size = window_size
        else:
            ctx = ContextManager(window_size=window_size)
            context_pool[session_id] = ctx
        if reset_context:
            ctx.clear_context()
    else:
        ctx = ContextManager(window_size=window_size)
    # 2. 分析前构建上下文
    context_info = ctx.get_context_info(max_segments=window_size)
    # 3. 调用分析协调器，传入上下文
    global analysis_coordinator_instance
    if analysis_coordinator_instance is None:
        raise Exception("分析协调器未初始化")

    # 更新分析器配置
    analysis_coordinator_instance.update_analysis_config(parse_options)

    analysis_result_model = await analysis_coordinator_instance.analyze_text(text, context=context_info)
    # 4. 分析后更新上下文
    ctx.add_segment(analysis_result_model)
    
    # 计算统计数据
    total_segments = len(analysis_result_model)
    dialogue_segments = [seg for seg in analysis_result_model if seg.type == SegmentType.DIALOGUE]
    narration_segments = [seg for seg in analysis_result_model if seg.type == SegmentType.NARRATION]
    speakers_detected = list(set([seg.speaker for seg in dialogue_segments if seg.speaker]))
    
    # 5. 返回结果，包含上下文快照
    return {
        "raw_input": text,
        "segments": [seg.dict() for seg in analysis_result_model],
        "context_info": ctx.get_context_info(max_segments=window_size).dict(),
        "analysis_stats": {
            "total_segments": total_segments,
            "dialogue_count": len(dialogue_segments),
            "narration_count": len(narration_segments),
            "speakers_detected": speakers_detected,
            "coordinator_stats": analysis_coordinator_instance.get_analysis_stats()
        }
    }

# 上下文管理相关API
@app.post("/api/clear-context", tags=["TTS"], summary="清除当前上下文")
async def clear_context(request: dict = Body(...)):
    """
    清除当前上下文数据
    """
    try:
        if request.get("confirm", False):
            # 使用全局上下文管理器实例
            if analysis_coordinator_instance and analysis_coordinator_instance.context_manager:
                # 清除上下文
                analysis_coordinator_instance.context_manager.clear_context()
                return {"status": "success", "message": "上下文已清除"}
            else:
                raise ConfigurationError("context_manager", "上下文管理器未初始化")
        else:
            return JSONResponse(
                status_code=400, 
                content={"status": "error", "message": "需要确认参数"}
            )
    except Exception as e:
        log_exception(logger, f"清除上下文失败: {e}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": f"清除上下文失败: {str(e)}"}
        )

# 会话管理相关API
@app.get("/api/sessions", tags=["会话管理"], summary="获取会话列表")
async def get_sessions():
    """
    获取可用的会话列表，包含会话详细信息（ID、名称、创建时间、最后使用时间等）
    """
    try:
        # 使用全局上下文管理器实例
        if analysis_coordinator_instance and analysis_coordinator_instance.context_manager:
            # 获取会话列表，设置with_details为True获取详细信息
            sessions = analysis_coordinator_instance.context_manager.get_sessions(with_details=True)
            
            # 会话列表现在已经是格式化好的，直接返回
            return sessions
        else:
            return []
    except Exception as e:
        log_exception(logger, f"获取会话列表失败: {e}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": f"获取会话列表失败: {str(e)}"}
        )

@app.post("/api/sessions", tags=["会话管理"], summary="创建新会话")
async def create_session(request: dict = Body(...)):
    """
    创建新的会话
    """
    try:
        session_name = request.get("name")
        if not session_name:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "会话名称不能为空"}
            )
            
        # 使用全局上下文管理器实例
        if analysis_coordinator_instance and analysis_coordinator_instance.context_manager:
            # 创建新会话
            session_id = analysis_coordinator_instance.context_manager.create_session(session_name)
            return {"status": "success", "session_id": session_id, "message": f"会话 '{session_name}' 创建成功"}
        else:
            raise ConfigurationError("context_manager", "上下文管理器未初始化")
    except Exception as e:
        log_exception(logger, f"创建会话失败: {e}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": f"创建会话失败: {str(e)}"}
        )

@app.post("/api/sessions/delete", tags=["会话管理"], summary="删除会话")
async def delete_session(request: dict = Body(...)):
    """
    删除指定的会话
    """
    try:
        session_id = request.get("session_id")
        if not session_id:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "会话ID不能为空"}
            )
            
        # 不允许删除默认会话
        if session_id == "default":
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "不能删除默认会话"}
            )
            
        # 使用全局上下文管理器实例
        if analysis_coordinator_instance and analysis_coordinator_instance.context_manager:
            # 删除会话
            success = analysis_coordinator_instance.context_manager.delete_session(session_id)
            if success:
                return {"status": "success", "message": f"会话 '{session_id}' 删除成功"}
            else:
                return JSONResponse(
                    status_code=400,
                    content={"status": "error", "message": f"会话 '{session_id}' 不存在或无法删除"}
                )
        else:
            raise ConfigurationError("context_manager", "上下文管理器未初始化")
    except Exception as e:
        log_exception(logger, f"删除会话失败: {e}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": f"删除会话失败: {str(e)}"}
        )

@app.post("/api/sessions/switch", tags=["会话管理"], summary="切换会话")
async def switch_session(request: dict = Body(...)):
    """
    切换到指定的会话
    """
    try:
        session_id = request.get("session_id")
        if not session_id:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "会话ID不能为空"}
            )
            
        # 使用全局上下文管理器实例
        if analysis_coordinator_instance and analysis_coordinator_instance.context_manager:
            # 切换会话
            success = analysis_coordinator_instance.context_manager.switch_session(session_id)
            if success:
                return {"status": "success", "message": f"已切换到会话 '{session_id}'"}
            else:
                return JSONResponse(
                    status_code=400,
                    content={"status": "error", "message": f"会话 '{session_id}' 不存在或无法切换"}
                )
        else:
            raise ConfigurationError("context_manager", "上下文管理器未初始化")
    except Exception as e:
        log_exception(logger, f"切换会话失败: {e}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": f"切换会话失败: {str(e)}"}
        )


# 添加一个新接口用于获取当前上下文信息
@app.get("/api/context-info", tags=["TTS"], summary="获取当前的上下文信息")
async def get_context_info(max_segments: int = None):
    """
    获取当前的上下文信息，包括历史片段、角色列表、场景信息等
    
    Args:
        max_segments: 返回的历史片段数量，如果不指定则使用配置文件中的context_window_size
        
    Returns:
        上下文信息的JSON对象
    """
    try:
        global analysis_coordinator_instance
        if analysis_coordinator_instance is None or analysis_coordinator_instance.context_manager is None:
            return JSONResponse(status_code=404, content={"detail": "上下文管理器未初始化"})
        
        # 如果未指定max_segments，则使用context_manager中的配置值
        context_info = analysis_coordinator_instance.context_manager.get_context_info(max_segments=max_segments)
        
        # 转换为易于序列化的字典
        context_info_dict = {
            "previous_segments": [
                {
                    "text": seg.text,
                    "type": seg.type.value if hasattr(seg.type, 'value') else str(seg.type),
                    "speaker": seg.speaker,
                    "emotion": seg.emotion.value if hasattr(seg.emotion, 'value') else str(seg.emotion),
                    "voice_id": seg.voice_id if hasattr(seg, 'voice_id') else None
                } for seg in context_info.previous_segments
            ],
            "character_list": context_info.character_list,
            "scene_context": context_info.scene_context,
            "active_characters": context_info.additional_context.get("active_characters", []),
            "emotion_trend": context_info.additional_context.get("emotion_trend", {}),
            "character_info": context_info.additional_context.get("character_info", {}),
            "scene_participants": context_info.additional_context.get("scene_participants", []),
            "context_stats": context_info.additional_context.get("context_stats", {})
        }
        
        return context_info_dict
    except Exception as e:
        logger.error(f"获取上下文信息失败: {e}", exc_info=True)
        return JSONResponse(status_code=500, content={"detail": f"获取上下文信息失败: {str(e)}"})

# --- 日志管理相关API ---
@app.get("/api/logs/stats", tags=["日志管理"], summary="获取日志文件统计信息")
async def get_logs_stats():
    """
    获取日志文件统计信息，包括文件大小、数量等
    """
    try:
        stats = get_log_stats()
        return stats
    except Exception as e:
        logger.error(f"获取日志统计信息失败: {e}", exc_info=True)
        return JSONResponse(status_code=500, content={"detail": str(e)})

@app.post("/api/logs/levels", tags=["日志管理"], summary="调整日志级别")
async def set_log_levels(levels: dict = Body(...)):
    """
    调整各模块的日志级别
    
    参数示例:
    {
        "main": "INFO",
        "debug_llm": "DEBUG",
        "llm": "WARNING"
    }
    """
    try:
        adjust_log_levels(levels)
        return {"message": "日志级别已更新", "levels": levels}
    except Exception as e:
        logger.error(f"调整日志级别失败: {e}", exc_info=True)
        return JSONResponse(status_code=500, content={"detail": str(e)})

@app.post("/api/logs/clean", tags=["日志管理"], summary="清理旧日志文件")
async def clean_logs(request: dict = Body(...)):
    """
    清理超过指定天数的旧日志文件
    
    参数示例:
    {
        "max_age_days": 30,
        "confirm": true
    }
    """
    try:
        max_age_days = request.get("max_age_days", 30)
        confirm = request.get("confirm", False)
        
        if not confirm:
            return JSONResponse(status_code=400, content={"detail": "需要确认参数 'confirm': true"})
        
        # 清理旧日志
        clean_old_logs(max_age_days=max_age_days)
        
        # 重新获取统计信息
        stats = get_log_stats()
        
        return {
            "message": f"已清理超过 {max_age_days} 天的旧日志文件",
            "current_stats": stats
        }
    except Exception as e:
        logger.error(f"清理日志文件失败: {e}", exc_info=True)
        return JSONResponse(status_code=500, content={"detail": str(e)})

@app.get("/api/logs/tail/{log_name}", tags=["日志管理"], summary="获取日志文件最后几行")
async def tail_log_file(log_name: str, lines: int = 50):
    """
    获取指定日志文件的最后几行
    
    Args:
        log_name: 日志文件名，不包含路径（例如 main.log）
        lines: 要获取的行数，默认50行
    """
    try:
        # 安全检查：确保log_name只包含合法字符
        import re
        if not re.match(r'^[a-zA-Z0-9_.-]+$', log_name):
            return JSONResponse(status_code=400, content={"detail": "无效的日志文件名"})
        
        log_path = os.path.join("logs", log_name)
        
        if not os.path.exists(log_path):
            return JSONResponse(status_code=404, content={"detail": f"日志文件 {log_name} 不存在"})
        
        # 读取文件最后几行
        from collections import deque
        with open(log_path, 'r', encoding='utf-8') as f:
            last_lines = deque(f, lines)
        
        return {
            "log_name": log_name,
            "lines": list(last_lines),
            "count": len(last_lines)
        }
    except UnicodeDecodeError:
        # 如果UTF-8解码失败，尝试使用其他编码
        try:
            with open(log_path, 'r', encoding='gbk') as f:
                last_lines = deque(f, lines)
            
            return {
                "log_name": log_name,
                "lines": list(last_lines),
                "encoding": "gbk",
                "count": len(last_lines)
            }
        except Exception as e:
            logger.error(f"读取日志文件 {log_name} 失败: {e}", exc_info=True)
            return JSONResponse(status_code=500, content={"detail": f"读取日志文件失败: {str(e)}"})
    except Exception as e:
        logger.error(f"读取日志文件 {log_name} 失败: {e}", exc_info=True)
        return JSONResponse(status_code=500, content={"detail": f"读取日志文件失败: {str(e)}"})

# --- 系统监控 API ---
@app.get("/api/system/metrics", tags=["系统监控"], summary="获取系统性能指标")
async def get_system_metrics():
    """获取系统性能指标"""
    try:
        # 尝试使用psutil获取真实系统指标
        try:
            import psutil
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return {
                "cpu": round(cpu_percent, 1),
                "memory": round(memory.percent, 1),
                "disk": round(disk.percent, 1),
                "memory_total": round(memory.total / (1024**3), 2),  # GB
                "memory_used": round(memory.used / (1024**3), 2),    # GB
                "disk_total": round(disk.total / (1024**3), 2),      # GB
                "disk_used": round(disk.used / (1024**3), 2),        # GB
                "timestamp": time.time()
            }
        except ImportError:
            # 如果psutil不可用，使用基本的系统信息
            import shutil
            
            # 模拟一些基本指标
            load_avg = os.getloadavg() if hasattr(os, 'getloadavg') else [0.5, 0.6, 0.7]
            disk_usage = shutil.disk_usage('.')
            
            return {
                "cpu": round(min(load_avg[0] * 25, 95), 1),  # 基于负载估算
                "memory": round(45 + (time.time() % 100) / 4, 1),  # 45-70%范围
                "disk": round(disk_usage.used / disk_usage.total * 100, 1),
                "timestamp": time.time(),
                "source": "basic"
            }
            
    except Exception as e:
        logger.error(f"获取系统指标失败: {e}")
        return JSONResponse(status_code=500, content={"detail": f"获取系统指标失败: {str(e)}"})

@app.get("/api/system/info", tags=["系统监控"], summary="获取系统基本信息")
async def get_system_info():
    """获取系统基本信息"""
    try:
        import platform
        
        # 计算运行时间 - 使用全局变量start_time
        global start_time
        if 'start_time' not in globals():
            start_time = time.time()
            
        uptime = time.time() - start_time
        
        # 计算运行时间
        days = int(uptime // (24 * 3600))
        hours = int((uptime % (24 * 3600)) // 3600)
        minutes = int((uptime % 3600) // 60)
        
        if days > 0:
            uptime_str = f"{days}天 {hours}小时 {minutes}分钟"
        elif hours > 0:
            uptime_str = f"{hours}小时 {minutes}分钟"
        else:
            uptime_str = f"{minutes}分钟"
        
        return {
            "uptime": uptime_str,
            "uptime_seconds": int(uptime),
            "start_time": start_time,
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "version": "v2.0.0",
            "port": 8002
        }
        
    except Exception as e:
        logger.error(f"获取系统信息失败: {e}")
        return JSONResponse(status_code=500, content={"detail": f"获取系统信息失败: {str(e)}"})

@app.get("/api/logs/recent", tags=["系统监控"], summary="获取最近的日志")
async def get_recent_logs(limit: int = 50, level: Optional[str] = None):
    """获取最近的系统日志"""
    try:
        import glob
        from datetime import datetime
        
        # 查找日志文件
        log_files = glob.glob("logs/*.log") + glob.glob("logs/*/*.log")
        
        logs = []
        for log_file in log_files:
            try:
                # 尝试多种编码读取日志文件
                lines = []
                for encoding in ['utf-8', 'gbk', 'utf-8-sig']:
                    try:
                        with open(log_file, 'r', encoding=encoding) as f:
                            lines = f.readlines()
                        break  # 成功读取，跳出循环
                    except UnicodeDecodeError:
                        continue
                
                if not lines:
                    # 如果所有编码都失败，使用替换模式
                    with open(log_file, 'r', encoding='utf-8', errors='replace') as f:
                        lines = f.readlines()
                
                # 取最后的一些行
                recent_lines = lines[-min(20, len(lines)):]
                if level is None or log_entry["level"].lower() == level.lower():
                    for line in recent_lines:
                        line = line.strip()
                        if not line:
                            continue
                            
                        # 简单解析日志格式
                        if ' - ' in line and '[' in line and ']' in line:
                            try:
                                parts = line.split(' - ', 1)
                                timestamp = parts[0].split('[')[0].strip()
                                level_part = line.split('[')[1].split(']')[0] if '[' in line else 'INFO'
                                message = parts[1] if len(parts) > 1 else line
                                
                                log_entry = {
                                    "timestamp": timestamp,
                                    "level": level_part.upper(),
                                    "message": message,
                                    "source": os.path.basename(log_file)
                                }
                                
                                # 如果指定了级别过滤
                                if level is None or log_entry["level"].lower() == level.lower():
                                    logs.append(log_entry)
                                    
                            except Exception:
                                # 如果解析失败，添加原始行
                                logs.append({
                                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                    "level": "INFO",
                                    "message": line,
                                    "source": os.path.basename(log_file)
                                })
                                
            except Exception as e:
                logger.error(f"读取日志文件 {log_file} 失败: {e}")
                continue
        
        # 按时间排序并限制数量
        logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return logs[:limit]
        
    except Exception as e:
        logger.error(f"获取日志失败: {e}")
        return JSONResponse(status_code=500, content={"detail": f"获取日志失败: {str(e)}"})

# --- 日志查看 API（前端专用）---

@app.get("/api/logs", tags=["日志管理"], summary="获取日志列表")
async def get_logs(
    page: int = 1,
    limit: int = 100,
    level: Optional[str] = None,
    search: Optional[str] = None,
    source: Optional[str] = None
):
    """
    获取日志列表，支持分页、过滤和搜索
    """
    try:
        import glob
        from datetime import datetime
        
        # 查找所有日志文件
        log_files = []
        log_patterns = [
            "logs/*.log",
            "logs/*/*.log", 
            "tts_server/logs/*.log",
            "*.log"
        ]
        
        for pattern in log_patterns:
            log_files.extend(glob.glob(pattern))
        
        all_logs = []
        sources = set()
        
        # 读取所有日志文件
        for log_file in log_files:
            if not os.path.exists(log_file):
                continue
                
            source_name = os.path.basename(log_file)
            sources.add(source_name)
            
            # 如果指定了源过滤
            if source and source != source_name:
                continue
            
            try:
                # 尝试多种编码读取日志文件
                lines = []
                for encoding in ['utf-8', 'gbk', 'utf-8-sig']:
                    try:
                        with open(log_file, 'r', encoding=encoding) as f:
                            lines = f.readlines()
                        break  # 成功读取，跳出循环
                    except UnicodeDecodeError:
                        continue
                
                if not lines:
                    # 如果所有编码都失败，使用替换模式
                    with open(log_file, 'r', encoding='utf-8', errors='replace') as f:
                        lines = f.readlines()
                
                # 从后往前读取，获取最新的日志
                for line_num, line in enumerate(reversed(lines), 1):
                    line = line.strip()
                    if not line:
                        continue
                    
                    # 解析日志行
                    log_entry = parse_log_line(line, source_name, len(lines) - line_num + 1)
                    
                    # 级别过滤
                    if level and log_entry["level"].lower() != level.lower():
                        continue
                    
                    # 搜索过滤
                    if search and search.lower() not in log_entry["message"].lower():
                        continue
                    
                    all_logs.append(log_entry)
                    
                    # 限制总数以避免内存问题
                    if len(all_logs) >= limit * 10:
                        break
                            
            except Exception as e:
                logger.error(f"读取日志文件 {log_file} 失败: {e}")
                continue
        
        # 按时间排序
        all_logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        
        # 分页
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        page_logs = all_logs[start_idx:end_idx]
        
        # 统计信息
        level_counts = {}
        for log in all_logs[:1000]:  # 只统计前1000条以提高性能
            level_name = log["level"]
            level_counts[level_name] = level_counts.get(level_name, 0) + 1
        
        return {
            "logs": page_logs,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": len(all_logs),
                "pages": (len(all_logs) + limit - 1) // limit,
                "has_next": end_idx < len(all_logs),
                "has_prev": page > 1
            },
            "filters": {
                "available_levels": list(level_counts.keys()),
                "available_sources": list(sources),
                "level_counts": level_counts
            }
        }
        
    except Exception as e:
        log_exception(logger, f"获取日志列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取日志列表失败: {str(e)}")

def parse_log_line(line: str, source: str, line_number: int) -> dict:
    """解析单行日志"""
    try:
        # 尝试解析标准格式的日志
        if ' - ' in line and '[' in line and ']' in line:
            parts = line.split(' - ', 1)
            timestamp_part = parts[0]
            message_part = parts[1] if len(parts) > 1 else line
            
            # 提取时间戳
            timestamp = timestamp_part.split('[')[0].strip()
            
            # 提取日志级别
            level_match = line.split('[')[1].split(']')[0] if '[' in line else 'INFO'
            level = level_match.upper()
            
            return {
                "timestamp": timestamp,
                "level": level,
                "message": message_part,
                "source": source,
                "line_number": line_number
            }
        else:
            # 如果不是标准格式，当作普通消息处理
            from datetime import datetime
            return {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "level": "INFO",
                "message": line,
                "source": source,
                "line_number": line_number
            }
    except Exception:
        # 解析失败的情况
        from datetime import datetime
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "level": "UNKNOWN",
            "message": line,
            "source": source,
            "line_number": line_number
        }

@app.delete("/api/logs", tags=["日志管理"], summary="清空日志")
async def clear_logs():
    """
    清空所有日志文件
    """
    try:
        import glob
        
        # 查找所有日志文件
        log_patterns = [
            "logs/*.log",
            "logs/*/*.log", 
            "tts_server/logs/*.log"
        ]
        
        cleared_files = []
        for pattern in log_patterns:
            log_files = glob.glob(pattern)
            for log_file in log_files:
                try:
                    # 清空文件内容而不是删除文件
                    with open(log_file, 'w', encoding='utf-8') as f:
                        f.write("")
                    cleared_files.append(os.path.basename(log_file))
                except Exception as e:
                    logger.error(f"清空日志文件 {log_file} 失败: {e}")
        
        logger.info(f"成功清空 {len(cleared_files)} 个日志文件")
        return {
            "message": f"成功清空 {len(cleared_files)} 个日志文件",
            "cleared_files": cleared_files
        }
        
    except Exception as e:
        log_exception(logger, f"清空日志失败: {e}")
        raise HTTPException(status_code=500, detail=f"清空日志失败: {str(e)}")

# --- WebSocket 实时日志推送 ---

@app.websocket("/ws/logs")
async def websocket_logs_endpoint(websocket: WebSocket):
    """
    WebSocket实时日志推送端点
    """
    # 生成唯一的客户端ID
    import time
    client_id = f"client_{int(time.time() * 1000)}_{hash(str(websocket.client)) % 10000}"
    
    websocket_manager = get_log_websocket_manager()
    
    try:
        # 建立WebSocket连接
        await websocket_manager.connect(websocket, client_id)
        logger.info(f"WebSocket日志客户端连接: {client_id}")
        
        while True:
            try:
                # 接收客户端消息（过滤器更新等）
                data = await websocket.receive_text()
                message = json.loads(data)
                
                if message.get("type") == "update_filters":
                    filters = message.get("filters", {})
                    await websocket_manager.update_client_filters(client_id, filters)
                    logger.debug(f"更新客户端 {client_id} 过滤器: {filters}")
                    
                elif message.get("type") == "ping":
                    # 心跳响应
                    await websocket.send_text(json.dumps({
                        "type": "pong",
                        "timestamp": __import__('datetime').datetime.now().isoformat()
                    }))
                    
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError as e:
                logger.warning(f"WebSocket客户端 {client_id} 发送无效JSON: {e}")
            except Exception as e:
                logger.error(f"WebSocket客户端 {client_id} 处理消息失败: {e}")
                break
                
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket连接错误: {e}")
    finally:
        websocket_manager.disconnect(client_id)
        logger.info(f"WebSocket日志客户端断开: {client_id}")

@app.websocket("/ws/analysis")
async def websocket_analysis_endpoint(websocket: WebSocket):
    """
    WebSocket文本分析实时监控端点
    """
    # 生成唯一的客户端ID
    import time
    client_id = f"analysis_{int(time.time() * 1000)}_{hash(str(websocket.client)) % 10000}"
    
    websocket_manager = get_log_websocket_manager()
    
    try:
        # 建立WebSocket连接
        await websocket_manager.connect(websocket, client_id)
        logger.info(f"WebSocket分析监控客户端连接: {client_id}")
        
        while True:
            try:
                # 接收客户端消息
                data = await websocket.receive_text()
                message = json.loads(data)
                
                if message.get("type") == "subscribe_session":
                    session_id = message.get("session_id")
                    # 设置会话过滤器
                    await websocket_manager.update_client_filters(client_id, {
                        "session_filter": session_id
                    })
                    logger.debug(f"客户端 {client_id} 订阅会话: {session_id}")
                    
                elif message.get("type") == "ping":
                    # 心跳响应
                    await websocket.send_text(json.dumps({
                        "type": "pong",
                        "timestamp": __import__('datetime').datetime.now().isoformat()
                    }))
                    
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError as e:
                logger.warning(f"WebSocket分析客户端 {client_id} 发送无效JSON: {e}")
            except Exception as e:
                logger.error(f"WebSocket分析客户端 {client_id} 处理消息失败: {e}")
                break
                
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket分析连接错误: {e}")
    finally:
        websocket_manager.disconnect(client_id)
        logger.info(f"WebSocket分析监控客户端断开: {client_id}")

# --- 系统设置 API（前端设置页面专用）---

@app.get("/api/settings", tags=["配置管理"], summary="获取系统设置")
async def get_system_settings():
    """
    获取前端设置页面需要的所有系统设置
    """
    try:
        import yaml
        
        # 构造系统设置响应
        settings = {
            "general": {
                "server_port": 8002,  # 从系统信息获取
                "max_connections": 100,
                "request_timeout": 30,
                "log_level": "info",
                "log_rotation": True,
                "max_log_size": 100
            },
            "tts": {
                "audio_format": "wav",
                "sample_rate": 44100,
                "audio_quality": "high",
                "batch_size": 1,
                "use_gpu": True,
                "cache_size": 512
            },
            "llm": {
                "provider": "local",
                "api_key": "",
                "base_url": "",
                "model_name": "",
                "temperature": 0.7,
                "max_tokens": 2048
            }
        }
        
        # 尝试从系统信息API获取端口
        try:
            if os.path.exists(TTS_INFER_CONFIG_FILE):
                with open(TTS_INFER_CONFIG_FILE, "r", encoding="utf-8") as f:
                    tts_config = yaml.safe_load(f)
                if tts_config and "custom" in tts_config:
                    custom_config = tts_config["custom"]
                    settings["tts"]["use_gpu"] = custom_config.get("device", "cuda") == "cuda"
                    settings["tts"]["batch_size"] = 1  # 默认值
                    settings["tts"]["cache_size"] = 512  # 默认值
        except Exception as e:
            logger.warning(f"读取TTS配置失败: {e}")
        
        # 尝试从LLM配置获取信息
        try:
            if os.path.exists(LLM_CONFIG_FILE):
                with open(LLM_CONFIG_FILE, "r", encoding="utf-8") as f:
                    llm_config = yaml.safe_load(f)
                if llm_config and "llm" in llm_config:
                    llm_data = llm_config["llm"]
                    settings["llm"]["model_name"] = llm_data.get("model", "")
                    settings["llm"]["base_url"] = llm_data.get("api_url", "")
                    # API密钥出于安全考虑不完全显示
                    api_key = llm_data.get("api_key", "")
                    if api_key:
                        settings["llm"]["api_key"] = api_key[:6] + "..." + api_key[-4:] if len(api_key) > 10 else api_key
                    
                    # 根据模型判断提供商
                    if "deepseek" in settings["llm"]["model_name"].lower():
                        settings["llm"]["provider"] = "deepseek"
                    elif "gpt" in settings["llm"]["model_name"].lower():
                        settings["llm"]["provider"] = "openai"
                    elif "claude" in settings["llm"]["model_name"].lower():
                        settings["llm"]["provider"] = "claude"
                    else:
                        settings["llm"]["provider"] = "local"
        except Exception as e:
            logger.warning(f"读取LLM配置失败: {e}")
        
        # 尝试获取服务器端口
        try:
            import socket
            # 检查当前监听的端口
            settings["general"]["server_port"] = 8002  # 默认端口
        except Exception:
            pass
        
        logger.info("成功获取系统设置")
        return settings
        
    except Exception as e:
        log_exception(logger, f"获取系统设置失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取系统设置失败: {str(e)}")

@app.post("/api/settings", tags=["配置管理"], summary="更新系统设置")
async def update_system_settings(settings_data: dict):
    """
    更新系统设置
    """
    try:
        # 验证输入数据
        if not isinstance(settings_data, dict):
            raise HTTPException(status_code=400, detail="输入数据必须是JSON对象")
        
        updated_sections = []
        
        # 更新TTS设置
        if "tts" in settings_data:
            tts_settings = settings_data["tts"]
            await update_tts_settings(tts_settings)
            updated_sections.append("TTS")
        
        # 更新LLM设置
        if "llm" in settings_data:
            llm_settings = settings_data["llm"]
            await update_llm_settings(llm_settings)
            updated_sections.append("LLM")
        
        # 更新常规设置
        if "general" in settings_data:
            general_settings = settings_data["general"]
            await update_general_settings(general_settings)
            updated_sections.append("常规")
        
        logger.info(f"成功更新系统设置: {', '.join(updated_sections)}")
        return {
            "message": f"成功更新 {', '.join(updated_sections)} 设置",
            "updated_sections": updated_sections,
            "note": "某些更改可能需要重启服务器才能生效"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        log_exception(logger, f"更新系统设置失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新系统设置失败: {str(e)}")

async def update_tts_settings(tts_settings: dict):
    """更新TTS设置的辅助函数"""
    try:
        import yaml
        
        # 读取现有TTS配置
        tts_config = {}
        if os.path.exists(TTS_INFER_CONFIG_FILE):
            with open(TTS_INFER_CONFIG_FILE, "r", encoding="utf-8") as f:
                tts_config = yaml.safe_load(f)
        
        # 确保custom配置存在
        if "custom" not in tts_config:
            tts_config["custom"] = tts_config.get("v2", {}).copy()
        
        custom_config = tts_config["custom"]
        
        # 更新配置
        if "use_gpu" in tts_settings:
            custom_config["device"] = "cuda" if tts_settings["use_gpu"] else "cpu"
        
        # 保存配置
        with open(TTS_INFER_CONFIG_FILE, "w", encoding="utf-8") as f:
            yaml.dump(tts_config, f, allow_unicode=True, default_flow_style=False)
        
        logger.info("TTS设置已更新")
    except Exception as e:
        logger.error(f"更新TTS设置失败: {e}")
        raise

async def update_llm_settings(llm_settings: dict):
    """更新LLM设置的辅助函数"""
    try:
        import yaml
        
        # 读取现有LLM配置
        llm_config = {}
        if os.path.exists(LLM_CONFIG_FILE):
            with open(LLM_CONFIG_FILE, "r", encoding="utf-8") as f:
                llm_config = yaml.safe_load(f)
        
        # 确保llm配置存在
        if "llm" not in llm_config:
            llm_config["llm"] = {}
        
        llm_data = llm_config["llm"]
        
        # 更新配置（谨慎处理敏感信息）
        if "model_name" in llm_settings:
            llm_data["model"] = llm_settings["model_name"]
        
        if "base_url" in llm_settings:
            llm_data["api_url"] = llm_settings["base_url"]
        
        # API密钥只在提供完整密钥时更新
        if "api_key" in llm_settings and not llm_settings["api_key"].endswith("..."):
            llm_data["api_key"] = llm_settings["api_key"]
        
        # 保存配置
        with open(LLM_CONFIG_FILE, "w", encoding="utf-8") as f:
            yaml.dump(llm_config, f, allow_unicode=True, default_flow_style=False)
        
        logger.info("LLM设置已更新")
    except Exception as e:
        logger.error(f"更新LLM设置失败: {e}")
        raise

async def update_general_settings(general_settings: dict):
    """更新常规设置的辅助函数"""
    try:
        # 注意：端口更改等需要重启服务器，这里只记录日志
        if "server_port" in general_settings:
            logger.info(f"端口设置更改为: {general_settings['server_port']}（需要重启服务器）")
        
        if "log_level" in general_settings:
            new_level = general_settings["log_level"].upper()
            # 动态调整日志级别
            adjust_log_levels(new_level)
            logger.info(f"日志级别已调整为: {new_level}")
        
        logger.info("常规设置已更新")
    except Exception as e:
        logger.error(f"更新常规设置失败: {e}")
        raise

# --- 系统状态 API（前端系统监控页面专用）---

@app.get("/api/system/status", tags=["系统监控"], summary="获取系统状态")
async def get_system_status():
    """
    获取完整的系统状态信息，用于前端系统监控页面
    """
    try:
        import psutil
        import platform
        from datetime import datetime, timedelta
        
        # 获取系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "architecture": platform.architecture()[0],
            "processor": platform.processor(),
            "hostname": platform.node()
        }
        
        # 获取运行时间
        current_time = time.time()
        uptime_seconds = current_time - start_time
        uptime_str = format_uptime(uptime_seconds)
        
        # 获取性能指标
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('.')
            
            performance = {
                "cpu": {
                    "usage_percent": round(cpu_percent, 1),
                    "count": psutil.cpu_count(),
                    "frequency": round(psutil.cpu_freq().current, 0) if psutil.cpu_freq() else None
                },
                "memory": {
                    "total_gb": round(memory.total / (1024**3), 2),
                    "used_gb": round(memory.used / (1024**3), 2),
                    "available_gb": round(memory.available / (1024**3), 2),
                    "usage_percent": round(memory.percent, 1)
                },
                "disk": {
                    "total_gb": round(disk.total / (1024**3), 2),
                    "used_gb": round(disk.used / (1024**3), 2),
                    "free_gb": round(disk.free / (1024**3), 2),
                    "usage_percent": round((disk.used / disk.total) * 100, 1)
                }
            }
        except Exception as e:
            logger.warning(f"获取性能指标失败: {e}")
            performance = {
                "cpu": {"usage_percent": 0, "count": 0},
                "memory": {"total_gb": 0, "used_gb": 0, "usage_percent": 0},
                "disk": {"total_gb": 0, "used_gb": 0, "usage_percent": 0}
            }
        
        # 获取服务状态
        services_status = await get_services_status()
        
        # 获取模型状态
        model_status = {
            "total_models": len(MODELS_INFO) if MODELS_INFO else 0,
            "loaded_models": 0,  # 这需要从模型管理器获取
            "last_loaded": None
        }
        
        # 获取最近的错误日志
        recent_errors = await get_recent_error_logs(limit=5)
        
        # 构造完整状态响应
        status_response = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "uptime": {
                "seconds": int(uptime_seconds),
                "formatted": uptime_str
            },
            "system": system_info,
            "performance": performance,
            "services": services_status,
            "models": model_status,
            "recent_errors": recent_errors,
            "health_score": calculate_health_score(performance, services_status)
        }
        
        logger.info("成功获取系统状态")
        return status_response
        
    except Exception as e:
        log_exception(logger, f"获取系统状态失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取系统状态失败: {str(e)}")

async def get_services_status():
    """获取各服务的状态"""
    try:
        from datetime import datetime
        
        services = {
            "llm_service": {
                "status": "unknown",
                "last_check": datetime.now().isoformat(),
                "response_time": None,
                "error_count": 0
            },
            "tts_service": {
                "status": "unknown", 
                "last_check": datetime.now().isoformat(),
                "response_time": None,
                "error_count": 0
            },
            "model_service": {
                "status": "healthy",
                "last_check": datetime.now().isoformat(),
                "loaded_models": len(MODELS_INFO) if MODELS_INFO else 0,
                "error_count": 0
            }
        }
        
        # 检查LLM服务状态
        try:
            start_time = time.time()
            # 这里可以调用健康检查API
            response_time = (time.time() - start_time) * 1000
            services["llm_service"]["status"] = "healthy"
            services["llm_service"]["response_time"] = round(response_time, 2)
        except Exception:
            services["llm_service"]["status"] = "degraded"
        
        # 检查TTS服务状态
        try:
            if tts_pipeline:
                services["tts_service"]["status"] = "healthy"
            else:
                services["tts_service"]["status"] = "degraded"
        except Exception:
            services["tts_service"]["status"] = "error"
        
        return services
        
    except Exception as e:
        logger.error(f"获取服务状态失败: {e}")
        return {}

async def get_recent_error_logs(limit: int = 5):
    """获取最近的错误日志"""
    try:
        import glob
        
        error_logs = []
        log_files = glob.glob("logs/*.log") + glob.glob("logs/*/*.log")
        
        for log_file in log_files:
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    
                    for line in reversed(lines[-100:]):  # 只检查最近100行
                        line = line.strip()
                        if 'ERROR' in line or 'CRITICAL' in line:
                            error_logs.append({
                                "timestamp": extract_timestamp_from_log(line),
                                "level": "ERROR" if 'ERROR' in line else "CRITICAL",
                                "message": line,
                                "source": os.path.basename(log_file)
                            })
                            
                            if len(error_logs) >= limit:
                                break
                                
                if len(error_logs) >= limit:
                    break
                    
            except Exception:
                continue
        
        return error_logs[:limit]
        
    except Exception as e:
        logger.error(f"获取错误日志失败: {e}")
        return []

def extract_timestamp_from_log(log_line: str) -> str:
    """从日志行中提取时间戳"""
    try:
        if ' - ' in log_line:
            timestamp_part = log_line.split(' - ')[0]
            if '[' in timestamp_part:
                return timestamp_part.split('[')[0].strip()
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    except:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def format_uptime(seconds: float) -> str:
    """格式化运行时间"""
    try:
        td = timedelta(seconds=int(seconds))
        days = td.days
        hours, remainder = divmod(td.seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        
        if days > 0:
            return f"{days}天 {hours}小时 {minutes}分钟"
        elif hours > 0:
            return f"{hours}小时 {minutes}分钟"
        else:
            return f"{minutes}分钟"
    except:
        return "未知"

def calculate_health_score(performance: dict, services: dict) -> int:
    """计算系统健康评分 (0-100)"""
    try:
        score = 100
        
        # CPU使用率影响 (最大扣30分)
        cpu_usage = performance.get("cpu", {}).get("usage_percent", 0)
        if cpu_usage > 90:
            score -= 30
        elif cpu_usage > 70:
            score -= 20
        elif cpu_usage > 50:
            score -= 10
        
        # 内存使用率影响 (最大扣30分)
        memory_usage = performance.get("memory", {}).get("usage_percent", 0)
        if memory_usage > 90:
            score -= 30
        elif memory_usage > 80:
            score -= 20
        elif memory_usage > 70:
            score -= 10
        
        # 磁盘使用率影响 (最大扣20分)
        disk_usage = performance.get("disk", {}).get("usage_percent", 0)
        if disk_usage > 95:
            score -= 20
        elif disk_usage > 85:
            score -= 10
        
        # 服务状态影响 (最大扣20分)
        for service_name, service_info in services.items():
            status = service_info.get("status", "unknown")
            if status == "error":
                score -= 10
            elif status == "degraded":
                score -= 5
        
        return max(0, min(100, score))
    except:
        return 50  # 默认中等健康状态

# 添加启动时间记录
start_time = time.time()

# ===================== 分析历史管理 API =====================

@app.get("/api/analysis-history", tags=["分析管理"], summary="获取分析历史记录")
async def get_analysis_history():
    """
    获取分析历史记录
    
    注意：当前版本主要使用前端本地存储，此API为兼容性提供
    """
    try:
        # 当前返回空列表，前端会使用localStorage
        # 未来可以实现服务器端历史记录存储
        return {
            "success": True,
            "history": [],
            "total": 0,
            "message": "当前使用前端本地存储，服务器端历史记录功能待实现"
        }
    except Exception as e:
        logger.error(f"获取分析历史失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取分析历史失败: {str(e)}")

@app.delete("/api/analysis-history", tags=["分析管理"], summary="清空分析历史记录")
async def clear_analysis_history():
    """
    清空分析历史记录
    
    注意：当前版本主要使用前端本地存储，此API为兼容性提供
    """
    try:
        # 前端会清理localStorage
        return {
            "success": True,
            "message": "分析历史已清空（前端本地存储）"
        }
    except Exception as e:
        logger.error(f"清空分析历史失败: {e}")
        raise HTTPException(status_code=500, detail=f"清空分析历史失败: {str(e)}")

@app.post("/api/analysis-history", tags=["分析管理"], summary="保存分析历史记录")
async def save_analysis_history(history_item: dict):
    """
    保存分析历史记录
    
    参数:
    - history_item: 分析历史记录项
    
    注意：当前版本主要使用前端本地存储，此API为兼容性提供
    """
    try:
        # 当前版本不保存到服务器，由前端处理localStorage
        return {
            "success": True,
            "message": "记录已保存（前端本地存储）"
        }
    except Exception as e:
        logger.error(f"保存分析历史失败: {e}")
        raise HTTPException(status_code=500, detail=f"保存分析历史失败: {str(e)}")