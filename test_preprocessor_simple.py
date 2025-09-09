#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化的预处理器测试脚本
"""

import sys
import os

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from backend.core.analysis.preprocessor import TextPreprocessor, PreprocessingConfig

def test_basic_functionality():
    """测试基础功能"""
    print("=== 基础功能测试 ===")
    
    # 创建预处理器
    preprocessor = TextPreprocessor()
    
    # 测试文本
    test_text = '这是一个小说的开头。"你好，欢迎来到这个世界。"陌生人说道。'
    
    # 预处理文本
    segments = preprocessor.preprocess_text(test_text)
    
    print(f"输入文本: {test_text}")
    print(f"预处理结果 ({len(segments)} 个片段):")
    for i, segment in enumerate(segments):
        print(f"片段 {i+1}: [{segment.type.value}] {segment.text}")
    
    # 验证结果
    assert len(segments) == 3, f"期望3个片段，实际{len(segments)}个"
    assert segments[0].type.value == "narration", f"期望第一个片段是narration，实际{segments[0].type.value}"
    assert segments[1].type.value == "dialogue", f"期望第二个片段是dialogue，实际{segments[1].type.value}"
    assert segments[2].type.value == "narration", f"期望第三个片段是narration，实际{segments[2].type.value}"
    
    print("[SUCCESS] 基础功能测试通过")
    return True

def test_performance():
    """测试性能"""
    print("\n=== 性能测试 ===")
    
    preprocessor = TextPreprocessor()
    
    # 创建长文本
    long_text = "这是一个测试句子。" * 1000
    
    print(f"测试文本长度: {len(long_text)} 字符")
    
    # 测试预处理性能
    import time
    start_time = time.time()
    segments = preprocessor.preprocess_text(long_text)
    end_time = time.time()
    
    processing_time = end_time - start_time
    
    print(f"处理时间: {processing_time:.3f} 秒")
    print(f"生成片段数: {len(segments)}")
    print(f"平均处理速度: {len(long_text)/processing_time:.0f} 字符/秒")
    
    # 验证性能要求
    assert processing_time < 0.1, f"处理时间应小于100ms，实际{processing_time:.3f}秒"
    assert len(long_text)/processing_time > 1000000, f"处理速度应大于1M字符/秒，实际{len(long_text)/processing_time:.0f}字符/秒"
    
    print("[SUCCESS] 性能测试通过")
    return True

def test_configuration():
    """测试配置功能"""
    print("\n=== 配置测试 ===")
    
    # 创建自定义配置
    config = PreprocessingConfig(
        remove_extra_whitespace=False,
        max_segment_length=1000,
        enable_dialogue_detection=True,
        max_workers=2
    )
    
    print(f"自定义配置:")
    print(f"  去除多余空白: {config.remove_extra_whitespace}")
    print(f"  最大分段长度: {config.max_segment_length}")
    print(f"  启用对话检测: {config.enable_dialogue_detection}")
    print(f"  最大工作线程: {config.max_workers}")
    
    # 使用自定义配置创建预处理器
    preprocessor = TextPreprocessor(config)
    
    # 测试文本
    test_text = '"这是一段对话。"这是旁白。"这是另一段对话。"'
    
    segments = preprocessor.preprocess_text(test_text)
    
    print(f"使用自定义配置的预处理结果 ({len(segments)} 个片段):")
    for i, segment in enumerate(segments):
        print(f"片段 {i+1}: [{segment.type.value}] {segment.text}")
    
    print("[SUCCESS] 配置测试通过")
    return True

def main():
    """主函数"""
    print("SmartReader 文本预处理器测试")
    print("=" * 50)
    
    try:
        test_basic_functionality()
        test_performance()
        test_configuration()
        
        print("\n" + "=" * 50)
        print("[SUCCESS] 所有测试通过!")
        
    except Exception as e:
        print(f"\n[ERROR] 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    main()