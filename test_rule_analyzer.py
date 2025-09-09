#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
规则分析器简单测试脚本
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_basic_functionality():
    """测试基本功能"""
    print("=== 规则分析器基本功能测试 ===")
    
    try:
        # 导入模块
        from backend.core.analysis.rule_analyzer import RuleAnalyzer, RuleAnalyzerConfig
        from backend.core.analysis.models.text_segment import SegmentType, EmotionType
        print("✓ 模块导入成功")
        
        # 创建分析器
        config = RuleAnalyzerConfig(
            enable_debug_logging=True,
            dialogue_confidence_threshold=0.6,
            emotion_confidence_threshold=0.4
        )
        analyzer = RuleAnalyzer(config)
        print("✓ 分析器创建成功")
        
        # 测试对话检测
        print("\n--- 测试对话检测 ---")
        test_text = '张三说道："你好吗？"'
        result = analyzer.analyze_text(test_text)
        
        print(f"输入文本: {test_text}")
        print(f"检测结果: {len(result.segments)} 个片段")
        
        if result.segments:
            segment = result.segments[0]
            print(f"  类型: {segment.type.value}")
            print(f"  说话人: {segment.speaker}")
            print(f"  情感: {segment.emotion.value if segment.emotion else 'None'}")
            print(f"  置信度: {segment.confidence:.3f}")
            
            # 验证结果
            assert segment.type == SegmentType.DIALOGUE, "应该检测为对话"
            assert segment.speaker == "张三", "说话人应该是张三"
            print("✓ 对话检测测试通过")
        
        # 测试情感检测
        print("\n--- 测试情感检测 ---")
        emotion_text = "今天真高兴！"
        emotion_result = analyzer.analyze_text(emotion_text)
        
        print(f"输入文本: {emotion_text}")
        if emotion_result.segments:
            segment = emotion_result.segments[0]
            print(f"  情感: {segment.emotion.value if segment.emotion else 'None'}")
            print(f"  置信度: {segment.confidence:.3f}")
            
            # 验证情感检测结果
            if segment.emotion:
                print("✓ 情感检测测试通过")
            else:
                print("⚠ 情感检测可能需要改进")
        
        # 测试角色检测
        print("\n--- 测试角色检测 ---")
        character_text = "王五是一个温柔的女孩，她性格内向。"
        characters = analyzer.analyze_characters_only(character_text)
        
        print(f"输入文本: {character_text}")
        print(f"检测到 {len(characters)} 个角色")
        
        for character in characters:
            print(f"  - {character.name}: {character.gender.value if character.gender else 'None'}")
        
        if characters:
            print("✓ 角色检测测试通过")
        
        # 测试性能
        print("\n--- 测试性能 ---")
        import time
        
        performance_text = """
        张三说道："你好！"
        李四回答："很好！"
        王五说："再见！"
        """ * 20
        
        start_time = time.time()
        performance_result = analyzer.analyze_text(performance_text)
        end_time = time.time()
        
        processing_time = end_time - start_time
        print(f"处理 {len(performance_text)} 字符耗时: {processing_time:.3f}秒")
        print(f"平均每个片段: {processing_time/len(performance_result.segments):.4f}秒")
        
        # 性能要求
        assert processing_time < 5.0, "处理时间应小于5秒"
        assert processing_time/len(performance_result.segments) < 0.1, "每个片段处理时间应小于0.1秒"
        print("✓ 性能测试通过")
        
        # 测试统计信息
        print("\n--- 测试统计信息 ---")
        stats = analyzer.get_statistics()
        print(f"分析器统计:")
        print(f"  总分析次数: {stats['analyzer_stats']['total_analyses']}")
        print(f"  平均处理时间: {stats['analyzer_stats']['average_processing_time']:.3f}秒")
        print("✓ 统计信息测试通过")
        
        print("\n=== 所有基本功能测试通过 ===")
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_edge_cases():
    """测试边界情况"""
    print("\n=== 边界情况测试 ===")
    
    try:
        from backend.core.analysis.rule_analyzer import RuleAnalyzer
        
        analyzer = RuleAnalyzer()
        
        # 测试空文本
        empty_result = analyzer.analyze_text("")
        print(f"空文本处理: {len(empty_result.segments)} 个片段")
        
        # 测试纯标点符号
        punct_result = analyzer.analyze_text("，。！？")
        print(f"标点符号处理: {len(punct_result.segments)} 个片段")
        
        # 测试超长文本
        long_text = "这是一个测试。" * 1000
        long_result = analyzer.analyze_text(long_text)
        print(f"长文本处理: {len(long_result.segments)} 个片段")
        
        print("✓ 边界情况测试通过")
        return True
        
    except Exception as e:
        print(f"❌ 边界测试失败: {e}")
        return False

def test_configuration():
    """测试配置功能"""
    print("\n=== 配置功能测试 ===")
    
    try:
        from backend.core.analysis.rule_analyzer import RuleAnalyzer
        import tempfile
        import os
        
        analyzer = RuleAnalyzer()
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            config_file = f.name
        
        try:
            # 导出配置
            analyzer.export_configuration(config_file)
            print(f"配置导出到: {config_file}")
            
            # 创建新分析器并导入配置
            new_analyzer = RuleAnalyzer()
            new_analyzer.import_configuration(config_file)
            print("配置导入成功")
            
            # 验证配置
            original_rule_count = len(analyzer.dialogue_rules.rules)
            new_rule_count = len(new_analyzer.dialogue_rules.rules)
            
            assert original_rule_count == new_rule_count, "规则数量应该一致"
            print(f"✓ 配置验证通过 (规则数量: {original_rule_count})")
            
        finally:
            # 清理临时文件
            if os.path.exists(config_file):
                os.unlink(config_file)
        
        return True
        
    except Exception as e:
        print(f"❌ 配置测试失败: {e}")
        return False

def main():
    """主函数"""
    print("开始规则分析器测试...")
    
    tests = [
        ("基本功能测试", test_basic_functionality),
        ("边界情况测试", test_edge_cases),
        ("配置功能测试", test_configuration)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{'='*50}")
        print(f"开始 {test_name}")
        print(f"{'='*50}")
        
        if test_func():
            passed += 1
            print(f"✅ {test_name} 通过")
        else:
            print(f"❌ {test_name} 失败")
    
    print(f"\n{'='*50}")
    print(f"测试结果: {passed}/{total} 通过")
    print(f"{'='*50}")
    
    if passed == total:
        print("🎉 所有测试通过！规则分析器实现成功！")
        return True
    else:
        print("⚠️  部分测试失败，需要进一步调试")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)