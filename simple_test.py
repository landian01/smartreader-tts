#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
简单验证脚本
"""

import sys
import os

def test_imports():
    """测试导入"""
    print("=== 测试导入 ===")
    
    try:
        # 添加项目路径
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        
        # 测试基础模块导入
        from backend.core.analysis.models.text_segment import TextSegment, SegmentType, EmotionType
        print("✓ 数据模型导入成功")
        
        from backend.core.analysis.models.speaker import Speaker, GenderType, AgeGroup
        print("✓ 说话人模型导入成功")
        
        from backend.core.analysis.models.analysis_result import AnalysisResult
        print("✓ 分析结果模型导入成功")
        
        from backend.core.analysis.preprocessor import TextPreprocessor, PreprocessingConfig
        print("✓ 预处理器导入成功")
        
        print("✓ 所有基础模块导入成功")
        return True
        
    except Exception as e:
        print(f"❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_basic_objects():
    """测试基础对象"""
    print("\n=== 测试基础对象 ===")
    
    try:
        from backend.core.analysis.models.text_segment import TextSegment, SegmentType, EmotionType
        from backend.core.analysis.models.speaker import Speaker, GenderType, AgeGroup
        
        # 测试TextSegment
        segment = TextSegment(
            text="测试文本",
            type=SegmentType.DIALOGUE,
            speaker="张三",
            emotion=EmotionType.HAPPY
        )
        print(f"✓ TextSegment创建成功: {segment}")
        
        # 测试Speaker
        speaker = Speaker(
            name="李四",
            gender=GenderType.MALE,
            age_group=AgeGroup.YOUNG_ADULT
        )
        print(f"✓ Speaker创建成功: {speaker}")
        
        return True
        
    except Exception as e:
        print(f"❌ 基础对象测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_preprocessor():
    """测试预处理器"""
    print("\n=== 测试预处理器 ===")
    
    try:
        from backend.core.analysis.preprocessor import TextPreprocessor, PreprocessingConfig
        
        # 创建预处理器
        config = PreprocessingConfig()
        preprocessor = TextPreprocessor(config)
        print("✓ 预处理器创建成功")
        
        # 测试文本预处理
        test_text = '张三说道："你好吗？"'
        segments = preprocessor.preprocess_text(test_text)
        
        print(f"✓ 文本预处理成功，生成 {len(segments)} 个片段")
        for i, segment in enumerate(segments):
            print(f"  片段 {i+1}: {segment.text[:30]}... (类型: {segment.type.value})")
        
        return True
        
    except Exception as e:
        print(f"❌ 预处理器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主函数"""
    print("开始简单验证...")
    
    tests = [
        ("导入测试", test_imports),
        ("基础对象测试", test_basic_objects),
        ("预处理器测试", test_preprocessor)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{'='*30}")
        print(f"开始 {test_name}")
        print(f"{'='*30}")
        
        if test_func():
            passed += 1
            print(f"✅ {test_name} 通过")
        else:
            print(f"❌ {test_name} 失败")
    
    print(f"\n{'='*30}")
    print(f"验证结果: {passed}/{total} 通过")
    print(f"{'='*30}")
    
    if passed == total:
        print("🎉 基础验证通过！")
        return True
    else:
        print("⚠️  部分验证失败")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)