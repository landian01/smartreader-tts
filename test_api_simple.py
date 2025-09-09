#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单API测试脚本
测试基本的API功能和集成
"""

import sys
import os

def test_imports():
    """测试导入"""
    print("🧪 测试模块导入...")
    
    try:
        # 测试基础模块
        from backend.utils.logger import get_logger
        print("✅ 日志模块导入成功")
        
        from backend.utils.config import get_config
        print("✅ 配置模块导入成功")
        
        from backend.utils.exceptions import SmartReaderException
        print("✅ 异常模块导入成功")
        
        # 测试核心模块
        from backend.core.analysis.models import TextSegment, AnalysisResult, SegmentType
        print("✅ 数据模型导入成功")
        
        # 测试服务模块
        from backend.services.analysis_service import AnalysisService
        print("✅ 分析服务导入成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_analysis_service():
    """测试分析服务"""
    print("\n🧠 测试分析服务...")
    
    try:
        from backend.services.analysis_service import AnalysisService
        
        # 创建分析服务
        service = AnalysisService()
        print("✅ 分析服务创建成功")
        
        # 测试基础分析
        test_text = "小明说：你好世界。这是一个测试。"
        result = service.analyze_text(test_text, analysis_type="basic")
        
        print(f"✅ 文本分析成功，识别了 {len(result.segments)} 个片段")
        print(f"   - 对话片段: {result.dialogue_count}")
        print(f"   - 旁白片段: {result.narration_count}")
        
        # 测试服务状态
        status = service.get_service_status()
        print(f"✅ 服务状态获取成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 分析服务测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_configuration():
    """测试配置"""
    print("\n⚙️ 测试配置...")
    
    try:
        from backend.utils.config import get_config, get_server_config, get_analysis_config
        
        # 测试基础配置
        config = get_config()
        print(f"✅ 基础配置获取成功")
        
        # 测试服务器配置
        server_config = get_server_config()
        print(f"✅ 服务器配置获取成功: {server_config['host']}:{server_config['port']}")
        
        # 测试分析配置
        analysis_config = get_analysis_config()
        print(f"✅ 分析配置获取成功: {analysis_config['default_analysis_type']}")
        
        return True
        
    except Exception as e:
        print(f"❌ 配置测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_models():
    """测试数据模型"""
    print("\n📊 测试数据模型...")
    
    try:
        from backend.core.analysis.models import TextSegment, SegmentType, Speaker, EmotionType
        
        # 创建文本片段
        segment = TextSegment(
            text="测试文本",
            type=SegmentType.DIALOGUE,
            speaker="测试说话人",
            index=0
        )
        print("✅ 文本片段创建成功")
        
        # 创建说话人
        speaker = Speaker(
            name="测试角色",
            description="这是一个测试角色"
        )
        print("✅ 说话人创建成功")
        
        # 测试序列化
        segment_dict = segment.model_dump()
        print("✅ 数据序列化成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 数据模型测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_file_structure():
    """测试文件结构"""
    print("\n📁 测试文件结构...")
    
    required_files = [
        "main.py",
        "backend/__init__.py",
        "backend/api/__init__.py",
        "backend/api/routes/__init__.py",
        "backend/core/__init__.py",
        "backend/core/analysis/__init__.py",
        "backend/services/__init__.py",
        "backend/utils/__init__.py",
        "config/config.yaml"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ 缺少文件: {', '.join(missing_files)}")
        return False
    
    print("✅ 所有必要文件存在")
    return True

def main():
    """主函数"""
    print("🚀 SmartReader API 集成测试")
    print("=" * 50)
    
    tests = [
        test_file_structure,
        test_imports,
        test_configuration,
        test_models,
        test_analysis_service
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"❌ 测试异常: {e}")
            failed += 1
    
    print("=" * 50)
    print(f"📊 测试结果: {passed} 通过, {failed} 失败")
    
    if failed == 0:
        print("🎉 所有测试通过！API集成成功！")
        return True
    else:
        print(f"⚠️ 有 {failed} 个测试失败")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)