# -*- coding: utf-8 -*-
"""
Health Check API Routes
健康检查API路由
"""

import time
import os
from typing import Dict, Any
from fastapi import APIRouter
from ...utils.logger import get_logger

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

router = APIRouter(prefix="/health", tags=["健康检查"])
logger = get_logger("health_api")

@router.get("/")
async def health_check():
    """
    基础健康检查
    
    Returns:
        Dict[str, Any]: 健康状态
    """
    try:
        return {
            "status": "healthy",
            "service": "smartreader",
            "version": "2.0.0",
            "timestamp": time.time(),
            "uptime": time.time() - (0 if not PSUTIL_AVAILABLE else psutil.boot_time())
        }
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": time.time()
        }

@router.get("/detailed")
async def detailed_health_check():
    """
    详细健康检查
    
    Returns:
        Dict[str, Any]: 详细的健康状态信息
    """
    try:
        # 系统资源使用情况
        if PSUTIL_AVAILABLE:
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            cpu_percent = psutil.cpu_percent(interval=1)
        else:
            # 使用基本系统信息
            import platform
            memory = type('Memory', (), {'total': 0, 'available': 0, 'percent': 0})()
            disk = type('Disk', (), {'total': 0, 'free': 0, 'percent': 0})()
            cpu_percent = 0
        
        # 检查各模块状态
        modules_status = {}
        
        # 检查TTS引擎
        try:
            import sys
            current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            sys.path.insert(0, current_dir)
            sys.path.append(os.path.join(current_dir, "GPT_SoVITS_infer"))
            
            from GPT_SoVITS_infer.TTS_infer_pack.TTS import TTS, TTS_Config
            modules_status["tts_engine"] = "healthy"
        except ImportError:
            modules_status["tts_engine"] = "missing"
        except Exception as e:
            modules_status["tts_engine"] = f"error: {str(e)}"
        
        # 检查分析服务
        try:
            from ...services.analysis_service import AnalysisService
            analysis_service = AnalysisService()
            modules_status["analysis_service"] = "healthy"
        except Exception as e:
            modules_status["analysis_service"] = f"error: {str(e)}"
        
        # 检查配置文件
        try:
            import os
            import json
            import yaml
            
            config_files = {
                "tts_infer.yaml": os.path.join(current_dir, "config", "tts_infer.yaml"),
                "models.json": os.path.join(current_dir, "config", "models.json")
            }
            
            config_status = {}
            for name, path in config_files.items():
                if os.path.exists(path):
                    config_status[name] = "exists"
                else:
                    config_status[name] = "missing"
            
            modules_status["config_files"] = config_status
        except Exception as e:
            modules_status["config_files"] = f"error: {str(e)}"
        
        return {
            "status": "healthy",
            "service": "smartreader",
            "version": "2.0.0",
            "timestamp": time.time(),
            "system_resources": {
                "memory": {
                    "total": memory.total,
                    "available": memory.available,
                    "percent": memory.percent
                },
                "disk": {
                    "total": disk.total,
                    "free": disk.free,
                    "percent": disk.percent
                },
                "cpu_percent": cpu_percent
            },
            "modules_status": modules_status,
            "uptime": time.time() - (0 if not PSUTIL_AVAILABLE else psutil.boot_time())
        }
        
    except Exception as e:
        logger.error(f"详细健康检查失败: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": time.time()
        }

@router.get("/ready")
async def readiness_check():
    """
    就绪状态检查
    
    检查服务是否准备好接收请求
    
    Returns:
        Dict[str, Any]: 就绪状态
    """
    try:
        # 检查必要的模块和服务
        checks = {
            "analysis_service": False,
            "tts_engine": False,
            "config_files": False
        }
        
        # 检查分析服务
        try:
            from ...services.analysis_service import AnalysisService
            analysis_service = AnalysisService()
            checks["analysis_service"] = True
        except Exception:
            pass
        
        # 检查TTS引擎
        try:
            import sys
            current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            sys.path.insert(0, current_dir)
            sys.path.append(os.path.join(current_dir, "GPT_SoVITS_infer"))
            
            from GPT_SoVITS_infer.TTS_infer_pack.TTS import TTS, TTS_Config
            checks["tts_engine"] = True
        except Exception:
            pass
        
        # 检查配置文件
        try:
            import os
            current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            config_files = [
                os.path.join(current_dir, "config", "tts_infer.yaml"),
                os.path.join(current_dir, "config", "models.json")
            ]
            
            if any(os.path.exists(f) for f in config_files):
                checks["config_files"] = True
        except Exception:
            pass
        
        # 判断是否就绪
        is_ready = all(checks.values())
        
        return {
            "ready": is_ready,
            "checks": checks,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"就绪状态检查失败: {str(e)}")
        return {
            "ready": False,
            "error": str(e),
            "timestamp": time.time()
        }

@router.get("/live")
async def liveness_check():
    """
    存活状态检查
    
    简单的存活检查，用于负载均衡器
    
    Returns:
        Dict[str, Any]: 存活状态
    """
    return {
        "alive": True,
        "timestamp": time.time()
    }