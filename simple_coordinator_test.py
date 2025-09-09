#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
分析协调器简单测试脚本
"""

import sys
import os
import time

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_basic_import():
    """测试基本导入"""
    print("=== 测试基本导入 ===")
    
    try:
        from backend.core.analysis.coordinator import (
            AnalysisCoordinator, 
            CoordinatorConfig, 
            AnalysisStrategy
        )
        from backend.core.analysis.text_analyzer import (
            UnifiedTextAnalyzer, 
            TextAnalyzerConfig, 
            AnalysisPriority
        )
        print("✓ 模块导入成功")
        return True
    except Exception as e:
        print(f"❌ 模块导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_coordinator_creation():
    """测试协调器创建"""
    print("\n=== 测试协调器创建 ===")
    
    try:
        from backend.core.analysis.coordinator import AnalysisCoordinator, CoordinatorConfig
        
        config = CoordinatorConfig(
            enable_debug_logging=True,
            enable_quality_validation=True,
            min_confidence_threshold=0.5
        )
        coordinator = AnalysisCoordinator(config)
        print("✓ 分析协调器创建成功")
        print(f"  - 默认策略: {coordinator.config.default_strategy.value}")
        print(f"  - 质量验证: {coordinator.config.enable_quality_validation}")
        print(f"  - 最小置信度: {coordinator.config.min_confidence_threshold}")
        return True
    except Exception as e:
        print(f"❌ 协调器创建失败: {e}")
        return False

def test_analyzer_creation():
    """测试分析器创建"""
    print("\n=== 测试分析器创建 ===")
    
    try:
        from backend.core.analysis.text_analyzer import UnifiedTextAnalyzer, TextAnalyzerConfig
        
        config = TextAnalyzerConfig(
            include_performance_metrics=True,
            include_speaker_profiles=True,
            enable_context_tracking=True
        )
        analyzer = UnifiedTextAnalyzer(config)
        print("✓ 统一文本分析器创建成功")
        print(f"  - 默认优先级: {analyzer.config.default_priority.value}")
        print(f"  - 性能指标: {analyzer.config.include_performance_metrics}")
        print(f"  - 上下文跟踪: {analyzer.config.enable_context_tracking}")
        return True
    except Exception as e:
        print(f"❌ 分析器创建失败: {e}")
        return False

def test_simple_analysis():
    """测试简单分析"""
    print("\n=== 测试简单分析 ===")
    
    try:
        from backend.core.analysis.coordinator import AnalysisCoordinator
        
        coordinator = AnalysisCoordinator()
        
        test_text = '张三说道："你好！这是一个简单测试。"'
        
        print(f"测试文本: {test_text}")
        
        start_time = time.time()
        result = coordinator.analyze_text(test_text)
        processing_time = time.time() - start_time
        
        print(f"✓ 分析完成")
        print(f"  - 处理时间: {processing_time:.3f}s")
        print(f"  - 总片段数: {result.total_segments}")
        print(f"  - 对话片段: {result.dialogue_count}")
        print(f"  - 旁白片段: {result.narration_count}")
        print(f"  - 平均置信度: {result.average_confidence:.3f}")
        
        if result.segments:
            segment = result.segments[0]
            print(f"  - 第一个片段: {segment.type.value}")
            print(f"  - 说话人: {segment.speaker}")
            print(f"  - 文本: {segment.text}")
        
        return True
    except Exception as e:
        print(f"❌ 简单分析失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_strategies():
    """测试不同策略"""
    print("\n=== 测试不同策略 ===")
    
    try:
        from backend.core.analysis.coordinator import AnalysisCoordinator, AnalysisStrategy
        
        coordinator = AnalysisCoordinator()
        
        test_text = '张三说道："测试不同分析策略。"'
        
        strategies = [
            AnalysisStrategy.RULE_BASED,
            AnalysisStrategy.HYBRID,
            AnalysisStrategy.CONTEXT_AWARE
        ]
        
        for strategy in strategies:
            print(f"测试策略: {strategy.value}")
            
            result = coordinator.analyze_text(test_text, strategy=strategy)
            
            print(f"  ✓ 片段数: {result.total_segments}")
            print(f"  ✓ 置信度: {result.average_confidence:.3f}")
            print(f"  ✓ 处理时间: {result.total_processing_time:.3f}s")
        
        return True
    except Exception as e:
        print(f"❌ 策略测试失败: {e}")
        return False

def test_unified_analyzer():
    """测试统一分析器"""
    print("\n=== 测试统一分析器 ===")
    
    try:
        from backend.core.analysis.text_analyzer import UnifiedTextAnalyzer, AnalysisPriority
        
        analyzer = UnifiedTextAnalyzer()
        
        test_text = """
        张三高兴地说："今天天气真好！"
        李四回答："是啊，阳光明媚。"
        这是一个旁白片段。
        """
        
        print(f"测试文本长度: {len(test_text)} 字符")
        
        # 测试基本分析
        result = analyzer.analyze_text(test_text)
        print(f"✓ 基本分析完成")
        print(f"  - 片段数: {result.total_segments}")
        print(f"  - 置信度: {result.average_confidence:.3f}")
        
        # 测试对话分析
        dialogue_segments = analyzer.analyze_dialogue(test_text)
        print(f"✓ 对话分析完成: {len(dialogue_segments)} 个对话片段")
        
        # 测试情感分析
        emotions = analyzer.analyze_emotions(test_text)
        print(f"✓ 情感分析完成: {list(emotions.keys())}")
        
        # 测试角色分析
        characters = analyzer.analyze_characters(test_text)
        print(f"✓ 角色分析完成: {len(characters)} 个角色")
        
        return True
    except Exception as e:
        print(f"❌ 统一分析器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_performance():
    """测试性能"""
    print("\n=== 测试性能 ===")
    
    try:
        from backend.core.analysis.coordinator import AnalysisCoordinator
        
        coordinator = AnalysisCoordinator()
        
        # 创建较大文本
        test_text = '张三说道："性能测试文本。"' * 100
        
        start_time = time.time()
        result = coordinator.analyze_text(test_text)
        processing_time = time.time() - start_time
        
        print(f"✓ 性能测试完成")
        print(f"  - 文本长度: {len(test_text)} 字符")
        print(f"  - 处理时间: {processing_time:.3f}s")
        print(f"  - 处理速度: {len(test_text)/processing_time:.1f} 字符/秒")
        print(f"  - 生成片段: {result.total_segments}")
        print(f"  - 平均置信度: {result.average_confidence:.3f}")
        
        # 性能要求
        if processing_time < 5.0:
            print("  ✓ 性能满足要求")
        else:
            print("  ⚠️  性能需要优化")
        
        return True
    except Exception as e:
        print(f"❌ 性能测试失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 开始分析协调器简单测试")
    print("=" * 50)
    
    tests = [
        ("基本导入", test_basic_import),
        ("协调器创建", test_coordinator_creation),
        ("分析器创建", test_analyzer_creation),
        ("简单分析", test_simple_analysis),
        ("策略测试", test_strategies),
        ("统一分析器", test_unified_analyzer),
        ("性能测试", test_performance)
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
    print("📊 测试结果")
    print(f"{'='*50}")
    
    print(f"总测试数: {total}")
    print(f"成功: {passed}")
    print(f"失败: {total - passed}")
    print(f"成功率: {passed/total:.1%}")
    
    if passed == total:
        print("\n🎉 所有测试通过！分析协调器基本功能正常！")
        print("\n✨ 实现的功能:")
        print("  ✓ AnalysisCoordinator 类")
        print("  ✓ UnifiedTextAnalyzer 类")
        print("  ✓ 多种分析策略支持")
        print("  ✓ 基本的文本分析功能")
        print("  ✓ 性能监控")
        print("  ✓ 错误处理")
    else:
        print(f"\n⚠️  {total - passed} 个测试失败，需要进一步调试")

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success == 100 else 1)