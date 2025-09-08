# -*- coding: utf-8 -*-
"""
分析前端API路由占位符
由于原API模块缺失，提供临时占位符以避免导入错误
"""

from fastapi import APIRouter
import logging
from tts_server.logger_config import get_structured_logger, log_process_status, create_request_context

# 使用一个模块级标志来避免重复警告
_warning_logged = False

def _log_placeholder_warning():
    """记录占位符警告（只记录一次）"""
    global _warning_logged
    if not _warning_logged:
        logger = logging.getLogger("tts_server.api.analysis_frontend_api")
        structured_logger = get_structured_logger("structured")
        request_context = create_request_context()
        
        # 传统日志
        logger.warning("分析前端API模块未实现，使用占位符替代")
        
        # 结构化日志
        log_process_status(
            structured_logger, "analysis_api_placeholder_init", "completed",
            "分析前端API占位符模块初始化", {
                "module": "tts_server.api.analysis_frontend_api",
                "request_id": request_context["request_id"],
                "placeholder": True
            }
        )
        
        _warning_logged = True

# 初始化时记录警告
_log_placeholder_warning()

router = APIRouter(prefix="/api/analysis", tags=["analysis"])

# 空路由定义，避免FastAPI报错
@router.get("/status")
async def get_analysis_status():
    return {"status": "placeholder", "message": "API模块未实现"}

@router.post("/analyze")
async def analyze_text():
    return {"status": "placeholder", "message": "API模块未实现"}