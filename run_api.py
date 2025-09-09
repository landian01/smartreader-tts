#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SmartReader API 启动脚本
用于启动新的API服务
"""

import os
import sys
import argparse
import uvicorn
from pathlib import Path

def check_dependencies():
    """检查依赖项"""
    missing_deps = []
    
    # 检查必需的依赖
    required_packages = [
        'fastapi',
        'uvicorn',
        'pydantic',
        'soundfile',
        'numpy',
        'yaml',
        'psutil'
    ]
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_deps.append(package)
    
    if missing_deps:
        print(f"❌ 缺少以下依赖: {', '.join(missing_deps)}")
        print("请运行: pip install -r requirements.txt")
        return False
    
    print("✅ 所有依赖检查通过")
    return True

def check_config_files():
    """检查配置文件"""
    current_dir = Path(__file__).parent
    config_dir = current_dir / "config"
    
    required_files = [
        "tts_infer.yaml",
        "models.json"
    ]
    
    missing_files = []
    for file_name in required_files:
        file_path = config_dir / file_name
        if not file_path.exists():
            missing_files.append(file_name)
    
    if missing_files:
        print(f"⚠️ 缺少以下配置文件: {', '.join(missing_files)}")
        print("将使用默认配置运行")
    
    print("✅ 配置文件检查完成")

def check_models():
    """检查模型文件"""
    current_dir = Path(__file__).parent
    models_dir = current_dir / "models"
    
    if not models_dir.exists():
        print("⚠️ 模型目录不存在")
        return
    
    # 检查模型文件
    model_count = len(list(models_dir.glob("**/*.pth"))) + len(list(models_dir.glob("**/*.pt")))
    print(f"📊 找到 {model_count} 个模型文件")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="SmartReader API 服务器")
    parser.add_argument("--host", default="0.0.0.0", help="服务器地址")
    parser.add_argument("--port", type=int, default=8080, help="服务器端口")
    parser.add_argument("--reload", action="store_true", help="启用自动重载")
    parser.add_argument("--debug", action="store_true", help="启用调试模式")
    parser.add_argument("--check-only", action="store_true", help="仅检查依赖，不启动服务器")
    
    args = parser.parse_args()
    
    print("🚀 SmartReader API 启动中...")
    print("=" * 50)
    
    # 检查依赖
    if not check_dependencies():
        sys.exit(1)
    
    # 检查配置文件
    check_config_files()
    
    # 检查模型文件
    check_models()
    
    if args.check_only:
        print("✅ 所有检查完成")
        return
    
    # 设置环境变量
    if args.debug:
        os.environ["SMARTREADER_DEBUG"] = "true"
    
    print("=" * 50)
    print(f"🌐 服务器地址: http://{args.host}:{args.port}")
    print(f"📖 API文档: http://{args.host}:{args.port}/docs")
    print(f"🔍 健康检查: http://{args.host}:{args.port}/health")
    print("=" * 50)
    
    try:
        # 启动服务器
        uvicorn.run(
            "main:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
            log_level="debug" if args.debug else "info"
        )
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()