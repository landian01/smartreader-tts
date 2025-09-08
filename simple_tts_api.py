#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的TTS API服务器
提供兼容WebTTS格式的API接口
"""

import os
import sys
import json
import yaml
import numpy as np
from io import BytesIO
from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import soundfile as sf

# 添加GPT_SoVITS_infer路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)
sys.path.append(os.path.join(current_dir, "GPT_SoVITS_infer"))

# 导入GPT-SoVITS推理模块
print("[INFO] 开始导入模块...")
print(f"[INFO] 当前工作目录: {current_dir}")
print(f"[INFO] Python路径: {sys.path[:3]}...")

try:
    from GPT_SoVITS_infer.TTS_infer_pack.TTS import TTS, TTS_Config
    print("[SUCCESS] 成功导入GPT-SoVITS推理模块")
except ImportError as e:
    print(f"[ERROR] 导入GPT-SoVITS推理模块失败: {e}")
    print("[INFO] 尝试查找GPT_SoVITS_infer目录...")
    infer_dir = os.path.join(current_dir, "GPT_SoVITS_infer")
    if os.path.exists(infer_dir):
        print(f"[SUCCESS] 找到目录: {infer_dir}")
        tts_pack_dir = os.path.join(infer_dir, "TTS_infer_pack")
        if os.path.exists(tts_pack_dir):
            print(f"[SUCCESS] 找到TTS_infer_pack目录: {tts_pack_dir}")
        else:
            print(f"[ERROR] 未找到TTS_infer_pack目录: {tts_pack_dir}")
    else:
        print(f"[ERROR] 未找到GPT_SoVITS_infer目录: {infer_dir}")
    
    print("[WARNING] 将使用模拟模式运行（仅用于测试API结构）")
    TTS = None
    TTS_Config = None

# 创建FastAPI应用
app = FastAPI(
    title="简单TTS API服务器",
    description="提供兼容WebTTS格式的TTS接口",
    version="1.0.0"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局变量
tts_pipeline = None
speaker_config = {}

# 配置文件路径
CONFIG_DIR = os.path.join(current_dir,  "config")
TTS_INFER_CONFIG = os.path.join(CONFIG_DIR, "tts_infer.yaml")
MODELS_JSON = os.path.join(CONFIG_DIR, "models.json")

def load_tts_config():
    """加载TTS推理配置"""
    try:
        if os.path.exists(TTS_INFER_CONFIG):
            with open(TTS_INFER_CONFIG, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                return config
        else:
            print(f"⚠️ 配置文件不存在: {TTS_INFER_CONFIG}")
            return {}
    except Exception as e:
        print(f"❌ 加载TTS配置失败: {e}")
        return {}

def load_models_info():
    """加载模型信息"""
    try:
        if os.path.exists(MODELS_JSON):
            with open(MODELS_JSON, 'r', encoding='utf-8') as f:
                models = json.load(f)
                return models if isinstance(models, list) else []
        else:
            print(f"⚠️ 模型文件不存在: {MODELS_JSON}")
            return []
    except Exception as e:
        print(f"❌ 加载模型信息失败: {e}")
        return []

def build_speaker_config():
    """构建说话人配置"""
    models = load_models_info()
    config = {"speaker": {}}
    
    for model in models:
        if not isinstance(model, dict):
            continue
            
        model_name = model.get("name", "未知模型")
        emotions = model.get("emotions", [])
        
        if emotions:
            emotion_map = {}
            for emotion in emotions:
                emotion_name = emotion.get("emotion", "正常")
                # 将中文情感映射为英文键值
                emotion_key = emotion_name.lower()
                if emotion_name == "中立" or emotion_name == "正常":
                    emotion_key = "normal"
                elif emotion_name == "开心":
                    emotion_key = "happy"
                elif emotion_name == "愤怒" or emotion_name == "生气":
                    emotion_key = "angry"
                elif emotion_name == "悲伤":
                    emotion_key = "sad"
                elif emotion_name == "温柔":
                    emotion_key = "gentle"
                elif emotion_name == "兴奋":
                    emotion_key = "excited"
                
                emotion_map[emotion_name] = emotion_key
            
            config["speaker"][model_name] = {"emotion": emotion_map}
    
    # 如果没有找到模型，添加默认配置
    if not config["speaker"]:
        config["speaker"]["默认角色"] = {
            "emotion": {
                "正常": "normal",
                "高兴": "happy",
                "生气": "angry",
                "悲伤": "sad"
            }
        }
    
    return config

def init_tts_pipeline():
    """初始化TTS推理管道"""
    global tts_pipeline
    
    try:
        print("[INFO] 正在初始化TTS推理管道...")
        
        # 检查是否为模拟模式
        if TTS is None or TTS_Config is None:
            print("[WARNING] 模拟模式：TTS模块未加载，使用虚拟管道")
            tts_pipeline = "mock_pipeline"  # 模拟管道
            return True
        
        # 加载配置
        tts_config_data = load_tts_config()
        if not tts_config_data:
            print("[ERROR] 无法加载TTS配置")
            return False
        
        # 使用v2ProPlus配置，如果不存在则使用custom
        config_key = "v2ProPlus" if "v2ProPlus" in tts_config_data else "custom"
        if config_key not in tts_config_data:
            print("[ERROR] 找不到有效的TTS配置")
            return False
        
        # 创建TTS配置
        tts_config = TTS_Config(TTS_INFER_CONFIG)
        
        # 创建TTS实例
        tts_pipeline = TTS(tts_config)
        
        print("[SUCCESS] TTS推理管道初始化成功")
        return True
        
    except Exception as e:
        print(f"[ERROR] TTS推理管道初始化失败: {e}")
        return False

def find_model_and_emotion(speaker_name: str, emotion: str):
    """根据说话人和情感找到对应的模型配置"""
    models = load_models_info()
    
    # 查找匹配的模型
    target_model = None
    for model in models:
        if model.get("name") == speaker_name:
            target_model = model
            break
    
    # 如果没找到指定说话人，使用第一个可用模型
    if not target_model and models:
        target_model = models[0]
        print(f"⚠️ 未找到说话人 '{speaker_name}'，使用默认模型: {target_model.get('name')}")
    
    if not target_model:
        raise HTTPException(status_code=404, detail="没有可用的模型")
    
    # 查找匹配的情感
    emotions = target_model.get("emotions", [])
    target_emotion = None
    
    for emo in emotions:
        if emo.get("emotion") == emotion:
            target_emotion = emo
            break
    
    # 如果没找到指定情感，使用第一个可用情感
    if not target_emotion and emotions:
        target_emotion = emotions[0]
        print(f"⚠️ 未找到情感 '{emotion}'，使用默认情感: {target_emotion.get('emotion')}")
    
    if not target_emotion or not target_emotion.get("references"):
        raise HTTPException(status_code=404, detail="没有可用的情感参考")
    
    # 获取参考音频
    reference = target_emotion["references"][0]
    ref_audio_path = reference.get("audio_path")
    prompt_text = reference.get("reference_text_content", "")
    
    # 确保参考音频路径存在
    if ref_audio_path and not os.path.isabs(ref_audio_path):
        # 尝试相对于模型目录的路径
        model_base_path = os.path.join(current_dir, "models", "v4")
        potential_paths = [
            os.path.join(model_base_path, target_model.get("name", ""), ref_audio_path),
            os.path.join(model_base_path, ref_audio_path),
            os.path.join(current_dir, ref_audio_path)
        ]
        
        for path in potential_paths:
            if os.path.exists(path):
                ref_audio_path = path
                break
        else:
            print(f"⚠️ 参考音频文件不存在: {ref_audio_path}")
            ref_audio_path = None
    
    return {
        "model_name": target_model.get("name"),
        "ref_audio_path": ref_audio_path,
        "prompt_text": prompt_text,
        "text_lang": target_model.get("language", "zh"),
        "prompt_lang": target_model.get("language", "zh")
    }

@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    global speaker_config
    
    print("[START] 启动简单TTS API服务器...")
    
    # 构建说话人配置
    speaker_config = build_speaker_config()
    print(f"[CONFIG] 加载了 {len(speaker_config['speaker'])} 个说话人配置")
    
    # 初始化TTS管道
    if not init_tts_pipeline():
        print("[WARNING] TTS管道初始化失败，将在首次调用时重试")

@app.get("/config")
async def get_config():
    """获取说话人和情感配置"""
    return speaker_config

@app.get("/")
async def tts_inference(
    spk: str = Query(..., description="说话人名称"),
    text: str = Query(..., description="要合成的文本"),
    speed: float = Query(1.0, description="语速倍数"),
    emotion: str = Query("normal", description="情感")
):
    """TTS推理接口"""
    global tts_pipeline
    
    if not text.strip():
        raise HTTPException(status_code=400, detail="文本不能为空")
    
    # 如果TTS管道未初始化，尝试重新初始化
    if tts_pipeline is None:
        if not init_tts_pipeline():
            raise HTTPException(status_code=500, detail="TTS服务不可用")
    
    try:
        # 查找对应的中文情感名称
        chinese_emotion = emotion
        for speaker_name, speaker_info in speaker_config["speaker"].items():
            if speaker_name == spk:
                emotion_map = speaker_info.get("emotion", {})
                # 反向查找：从英文键找中文名
                for cn_name, en_key in emotion_map.items():
                    if en_key == emotion:
                        chinese_emotion = cn_name
                        break
                break
        
        print(f"🎵 TTS请求: 说话人={spk}, 文本='{text[:20]}...', 语速={speed}, 情感={chinese_emotion}")
        
        # 查找模型和情感配置
        model_info = find_model_and_emotion(spk, chinese_emotion)
        
        # 构建TTS参数
        tts_params = {
            "text": text,
            "text_lang": model_info["text_lang"],
            "ref_audio_path": model_info["ref_audio_path"],
            "prompt_text": model_info["prompt_text"],
            "prompt_lang": model_info["prompt_lang"],
            "top_k": 5,
            "top_p": 1.0,
            "temperature": 1.0,
            "text_split_method": "cut5",
            "batch_size": 1,
            "batch_threshold": 0.75,
            "split_bucket": True,
            "speed_factor": speed,
            "fragment_interval": 0.3,
            "seed": -1,
            "streaming_mode": False,
            "parallel_infer": True,
            "repetition_penalty": 1.35,
            "return_fragment": False
        }
        
        print(f"📡 开始TTS推理...")
        
        # 检查是否为模拟模式
        if tts_pipeline == "mock_pipeline":
            print("⚠️ 模拟模式：生成虚拟音频数据")
            # 生成500ms的静音作为模拟音频
            sample_rate = 22050
            duration = 0.5  # 500ms
            audio_data = np.zeros(int(sample_rate * duration))
        else:
            # 执行真实TTS推理
            audio_generator = tts_pipeline.run(tts_params)
            sample_rate, audio_data = next(audio_generator)
        
        print(f"✅ TTS推理完成: 采样率={sample_rate}, 音频长度={len(audio_data)}")
        
        # 将音频数据打包为WAV格式
        io_buffer = BytesIO()
        sf.write(io_buffer, audio_data, sample_rate, format="wav")
        io_buffer.seek(0)
        
        return StreamingResponse(
            io_buffer,
            media_type="audio/wav",
            headers={
                "Content-Disposition": "attachment; filename=tts_output.wav"
            }
        )
        
    except StopIteration:
        raise HTTPException(status_code=500, detail="TTS推理未生成音频")
    except Exception as e:
        print(f"❌ TTS推理失败: {e}")
        raise HTTPException(status_code=500, detail=f"TTS推理失败: {str(e)}")

@app.get("/health")
async def health_check():
    """健康检查"""
    pipeline_status = "not_ready"
    if tts_pipeline:
        if tts_pipeline == "mock_pipeline":
            pipeline_status = "mock_mode"
        else:
            pipeline_status = "ready"
    
    return {
        "status": "healthy",
        "tts_pipeline": pipeline_status,
        "speakers": len(speaker_config.get("speaker", {})),
        "mock_mode": tts_pipeline == "mock_pipeline"
    }

if __name__ == "__main__":
    import uvicorn
    
    print("[START] 启动简单TTS API服务器")
    print("[INFO] API端点:")
    print("   GET /config - 获取说话人配置")
    print("   GET /?spk=角色名&text=文本&speed=1.0&emotion=normal - TTS推理")
    print("   GET /health - 健康检查")
    print("")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8080,  # 使用不同的端口避免冲突
        reload=False
    ) 