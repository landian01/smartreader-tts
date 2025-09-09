#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SmartReader 主应用入口
整合TTS API和智能文本分析功能
"""

import os
import sys
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import time

# 添加项目根目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

# 导入API路由
from backend.api.routes.analysis import router as analysis_router
from backend.api.routes.tts import router as tts_router
from backend.api.routes.health import router as health_router
from backend.api.routes.context import router as context_router
from backend.api.routes.speakers import router as speakers_router

# 导入工具模块
from backend.utils.logger import get_logger
from backend.utils.config import get_config

# 获取配置和日志器
config = get_config()
logger = get_logger("main")

# 创建FastAPI应用
app = FastAPI(
    title="SmartReader TTS API",
    description="基于GPT-SoVITS的智能文本转语音系统，支持多角色对话和情感分析",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 配置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该配置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 请求日志中间件
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录所有请求的日志"""
    start_time = time.time()
    
    # 记录请求信息
    logger.info(f"📥 {request.method} {request.url}")
    
    response = await call_next(request)
    
    # 记录响应信息
    process_time = time.time() - start_time
    logger.info(f"📤 {request.method} {request.url} - {response.status_code} - {process_time:.3f}s")
    
    return response

# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    logger.error(f"未处理的异常: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "内部服务器错误",
            "message": str(exc),
            "timestamp": time.time()
        }
    )

# 注册路由
app.include_router(analysis_router, prefix="/api/v1")
app.include_router(tts_router, prefix="/api/v1")
app.include_router(health_router, prefix="/api/v1")
app.include_router(context_router, prefix="/api/v1")
app.include_router(speakers_router, prefix="/api/v1")

# 兼容性路由 - 保持与原有API的兼容性
@app.get("/config")
async def get_config_legacy():
    """兼容性配置接口"""
    try:
        from backend.api.routes.tts import get_config as tts_get_config
        return await tts_get_config()
    except Exception as e:
        logger.error(f"获取配置失败: {str(e)}")
        return {"error": str(e)}

@app.get("/health")
async def health_check_legacy():
    """兼容性健康检查接口"""
    return {
        "status": "healthy",
        "service": "smartreader",
        "version": "2.0.0",
        "timestamp": time.time()
    }

# 根路径
@app.get("/")
async def root():
    """根路径，返回API信息"""
    return {
        "name": "SmartReader TTS API",
        "version": "2.0.0",
        "description": "智能文本转语音系统",
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "health": "/health",
            "config": "/config",
            "tts": "/api/v1/tts/synthesize",
            "analysis": "/api/v1/analysis/analyze",
            "smart_tts": "/api/v1/tts/smart-synthesize",
            "context": "/api/v1/context/*",
            "speakers": "/api/v1/speakers/*"
        }
    }

# 启动事件
@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    logger.info("🚀 SmartReader TTS API 启动中...")
    
    # 初始化服务
    try:
        # 检查GPT-SoVITS模块
        try:
            from GPT_SoVITS_infer.TTS_infer_pack.TTS import TTS, TTS_Config
            logger.info("✅ GPT-SoVITS模块加载成功")
        except ImportError as e:
            logger.warning(f"⚠️ GPT-SoVITS模块加载失败: {e}")
            logger.info("📝 将使用模拟模式运行")
        
        # 初始化分析服务
        from backend.services.analysis_service import AnalysisService
        global analysis_service
        analysis_service = AnalysisService()
        logger.info("✅ 分析服务初始化成功")
        
        logger.info("🎉 SmartReader TTS API 启动完成")
        
    except Exception as e:
        logger.error(f"❌ 启动失败: {str(e)}")
        raise

# 关闭事件
@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    logger.info("🛑 SmartReader TTS API 关闭中...")

if __name__ == "__main__":
    import uvicorn
    
    # 从配置获取端口，或使用默认值
    port = config.get("server", {}).get("port", 8080)
    host = config.get("server", {}).get("host", "0.0.0.0")
    
    logger.info(f"🌐 启动服务器: http://{host}:{port}")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )