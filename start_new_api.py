#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SmartReader 新版API启动脚本
简化版启动脚本，避免复杂的依赖检查
"""

import os
import sys
import uvicorn
from pathlib import Path

def main():
    """主函数"""
    print("🚀 SmartReader 新版API启动中...")
    print("=" * 50)
    
    # 检查主应用文件
    if not Path("main.py").exists():
        print("❌ 找不到主应用文件 main.py")
        return
    
    print("✅ 找到主应用文件")
    
    # 检查必要的模块
    try:
        import fastapi
        print("✅ FastAPI 已安装")
    except ImportError:
        print("❌ 缺少 FastAPI，请运行: pip install fastapi")
        return
    
    try:
        import uvicorn
        print("✅ Uvicorn 已安装")
    except ImportError:
        print("❌ 缺少 Uvicorn，请运行: pip install uvicorn")
        return
    
    try:
        import pydantic
        print("✅ Pydantic 已安装")
    except ImportError:
        print("❌ 缺少 Pydantic，请运行: pip install pydantic")
        return
    
    print("=" * 50)
    print("🌐 启动服务器...")
    print("📖 API文档: http://localhost:8080/docs")
    print("🔍 健康检查: http://localhost:8080/health")
    print("📊 分析接口: http://localhost:8080/api/v1/analysis/analyze")
    print("🎤 TTS接口: http://localhost:8080/api/v1/tts/synthesize")
    print("📚 上下文接口: http://localhost:8080/api/v1/context/create")
    print("👥 说话人接口: http://localhost:8080/api/v1/speakers/")
    print("=" * 50)
    
    try:
        # 启动服务器
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8080,
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()