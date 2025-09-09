#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文本预处理器演示脚本
展示文本预处理器的核心功能
"""

import sys
import os

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from backend.core.analysis import TextPreprocessor, PreprocessingConfig


def demo_basic_preprocessing():
    """演示基础预处理功能"""
    print("=== 基础预处理功能演示 ===")
    
    # 创建预处理器
    preprocessor = TextPreprocessor()
    
    # 测试文本
    test_text = '''
    第一章：开始
    
    这是一个小说的开头。"你好，欢迎来到这个世界。"陌生人说道。
    
    主角感到很困惑。"这是哪里？我为什么会在这里？"他问道。
    
    "这是一个神秘的地方。"陌生人回答道，"你需要自己找到答案。"
    
    主角环顾四周，发现自己身处一个陌生的环境。
    '''
    
    print("原始文本:")
    print(test_text)
    print("\n" + "="*50 + "\n")
    
    # 预处理文本
    segments = preprocessor.preprocess_text(test_text)
    
    print(f"预处理结果 ({len(segments)} 个片段):")
    for i, segment in enumerate(segments):
        print(f"片段 {i+1}:")
        print(f"  类型: {segment.type.value}")
        print(f"  内容: {segment.text}")
        print(f"  置信度: {segment.confidence:.2f}")
        print()
    
    print("="*50 + "\n")


def demo_configuration():
    """演示配置功能"""
    print("=== 配置功能演示 ===")
    
    # 创建自定义配置
    config = PreprocessingConfig(
        remove_extra_whitespace=False,
        max_segment_length=1000,
        enable_dialogue_detection=True,
        max_workers=2
    )
    
    print("自定义配置:")
    print(f"  去除多余空白: {config.remove_extra_whitespace}")
    print(f"  最大分段长度: {config.max_segment_length}")
    print(f"  启用对话检测: {config.enable_dialogue_detection}")
    print(f"  最大工作线程: {config.max_workers}")
    print()
    
    # 使用自定义配置创建预处理器
    preprocessor = TextPreprocessor(config)
    
    # 测试文本
    test_text = '"这是一段对话。"这是旁白。"这是另一段对话。"'
    
    segments = preprocessor.preprocess_text(test_text)
    
    print(f"使用自定义配置的预处理结果 ({len(segments)} 个片段):")
    for i, segment in enumerate(segments):
        print(f"片段 {i+1}: [{segment.type.value}] {segment.text}")
    
    print()
    print("="*50 + "\n")


def demo_file_processing():
    """演示文件处理功能"""
    print("=== 文件处理功能演示 ===")
    
    # 创建预处理器
    preprocessor = TextPreprocessor()
    
    # 创建临时测试文件
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write('这是一个测试文件。\n\n"这是一段对话内容。"\n\n这是文件中的旁白部分。')
        temp_path = f.name
    
    try:
        print(f"测试文件: {temp_path}")
        
        # 预处理文件
        segments, features = preprocessor.preprocess_file(temp_path)
        
        print("文件特征:")
        print(f"  字符数: {features.char_count}")
        print(f"  词数: {features.word_count}")
        print(f"  句数: {features.sentence_count}")
        print(f"  段落数: {features.paragraph_count}")
        print(f"  对话数: {features.dialogue_count}")
        print(f"  文本类型: {features.text_type.value}")
        print(f"  格式类型: {features.format_type.value}")
        print()
        
        print(f"文件预处理结果 ({len(segments)} 个片段):")
        for i, segment in enumerate(segments):
            print(f"片段 {i+1}: [{segment.type.value}] {segment.text}")
        
        print()
        
    finally:
        import os
        os.unlink(temp_path)
    
    print("="*50 + "\n")


def demo_performance():
    """演示性能功能"""
    print("=== 性能演示 ===")
    
    import time
    
    # 创建预处理器
    preprocessor = TextPreprocessor()
    
    # 创建长文本
    long_text = "这是一个测试句子。" * 1000
    
    print(f"测试文本长度: {len(long_text)} 字符")
    
    # 测试预处理性能
    start_time = time.time()
    segments = preprocessor.preprocess_text(long_text)
    end_time = time.time()
    
    processing_time = end_time - start_time
    
    print(f"处理时间: {processing_time:.3f} 秒")
    print(f"生成片段数: {len(segments)}")
    print(f"平均处理速度: {len(long_text)/processing_time:.0f} 字符/秒")
    
    # 获取统计信息
    stats = preprocessor.get_stats()
    print(f"统计信息: {stats}")
    
    print()
    print("="*50 + "\n")


def main():
    """主函数"""
    print("SmartReader 文本预处理器演示")
    print("="*50)
    
    try:
        demo_basic_preprocessing()
        demo_configuration()
        demo_file_processing()
        demo_performance()
        
        print("[SUCCESS] 所有演示完成!")
        print("\n文本预处理器已成功实现，包含以下功能：")
        print("- 文本清洗和格式化")
        print("- 智能分段（对话检测、段落检测、句子检测）")
        print("- 基础特征提取")
        print("- 文件处理和编码检测")
        print("- 配置化处理选项")
        print("- 性能优化和并行处理")
        
    except Exception as e:
        print(f"[ERROR] 演示失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()