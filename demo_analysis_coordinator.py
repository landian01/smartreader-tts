#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
分析协调器演示脚本
展示分析协调器和统一文本分析器的核心功能
"""

import sys
import os
import time
import json
from typing import List, Dict, Any

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def demo_basic_functionality():
    """演示基本功能"""
    print("=" * 60)
    print("分析协调器功能演示")
    print("=" * 60)
    
    try:
        # 导入模块
        from backend.core.analysis import (
            AnalysisCoordinator, 
            CoordinatorConfig,
            AnalysisStrategy,
            UnifiedTextAnalyzer,
            TextAnalyzerConfig,
            AnalysisPriority
        )
        print("✓ 模块导入成功")
        
        # 创建分析协调器
        config = CoordinatorConfig(
            enable_debug_logging=True,
            enable_quality_validation=True,
            enable_auto_correction=True,
            min_confidence_threshold=0.5
        )
        coordinator = AnalysisCoordinator(config)
        print("✓ 分析协调器创建成功")
        
        # 创建统一文本分析器
        analyzer_config = TextAnalyzerConfig(
            include_performance_metrics=True,
            include_speaker_profiles=True,
            enable_context_tracking=True
        )
        analyzer = UnifiedTextAnalyzer(analyzer_config)
        print("✓ 统一文本分析器创建成功")
        
        # 测试文本
        test_text = """
        在一个阳光明媚的早晨，张三高兴地走在路上。
        突然，他遇到了老朋友李四。
        
        张三兴奋地说道："李四，好久不见！你最近怎么样？"
        李四笑着回答："我很好，谢谢！你看起来心情不错啊。"
        张三点头说："是啊，今天天气真好，而且我有个好消息要告诉你。"
        李四好奇地问："什么好消息啊？"
        
        张三神秘地笑了笑："我升职了！"
        李四惊喜地说："太棒了！恭喜你！"
        张三谦虚地说："谢谢，这都是运气好。"
        
        两人一起向公司走去，聊得很开心。
        """
        
        print(f"\n📄 测试文本:")
        print("-" * 40)
        print(test_text)
        print("-" * 40)
        
        # 使用分析协调器进行分析
        print("\n🔍 使用分析协调器分析...")
        start_time = time.time()
        coordinator_result = coordinator.analyze_text(test_text)
        coordinator_time = time.time() - start_time
        
        print(f"✓ 分析协调器分析完成")
        print(f"  - 处理时间: {coordinator_time:.3f}s")
        print(f"  - 总片段数: {coordinator_result.total_segments}")
        print(f"  - 对话片段: {coordinator_result.dialogue_count}")
        print(f"  - 旁白片段: {coordinator_result.narration_count}")
        print(f"  - 识别说话人: {coordinator_result.speakers_detected}")
        print(f"  - 平均置信度: {coordinator_result.average_confidence:.3f}")
        print(f"  - 质量分数: {coordinator_result.get_quality_score():.3f}")
        
        # 使用统一文本分析器进行分析
        print("\n🤖 使用统一文本分析器分析...")
        start_time = time.time()
        analyzer_result = analyzer.analyze_text(test_text)
        analyzer_time = time.time() - start_time
        
        print(f"✓ 统一文本分析器分析完成")
        print(f"  - 处理时间: {analyzer_time:.3f}s")
        print(f"  - 总片段数: {analyzer_result.total_segments}")
        print(f"  - 对话片段: {analyzer_result.dialogue_count}")
        print(f"  - 旁白片段: {analyzer_result.narration_count}")
        print(f"  - 识别说话人: {analyzer_result.speakers_detected}")
        print(f"  - 平均置信度: {analyzer_result.average_confidence:.3f}")
        print(f"  - 质量分数: {analyzer_result.get_quality_score():.3f}")
        
        return True
        
    except Exception as e:
        print(f"❌ 基本功能演示失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def demo_analysis_strategies():
    """演示不同分析策略"""
    print("\n" + "=" * 60)
    print("分析策略演示")
    print("=" * 60)
    
    try:
        from backend.core.analysis import AnalysisCoordinator, AnalysisStrategy
        
        coordinator = AnalysisCoordinator()
        
        test_text = """
        张三问道："今天天气怎么样？"
        李四回答："天气很好，适合外出。"
        张三高兴地说："那我们去公园吧！"
        """
        
        strategies = [
            AnalysisStrategy.RULE_BASED,
            AnalysisStrategy.HYBRID,
            AnalysisStrategy.CONTEXT_AWARE
        ]
        
        strategy_results = {}
        
        for strategy in strategies:
            print(f"\n🎯 测试策略: {strategy.value}")
            
            start_time = time.time()
            result = coordinator.analyze_text(test_text, strategy=strategy)
            processing_time = time.time() - start_time
            
            strategy_results[strategy.value] = {
                'processing_time': processing_time,
                'total_segments': result.total_segments,
                'dialogue_count': result.dialogue_count,
                'average_confidence': result.average_confidence,
                'quality_score': result.get_quality_score()
            }
            
            print(f"  ✓ 处理时间: {processing_time:.3f}s")
            print(f"  ✓ 片段总数: {result.total_segments}")
            print(f"  ✓ 对话片段: {result.dialogue_count}")
            print(f"  ✓ 平均置信度: {result.average_confidence:.3f}")
            print(f"  ✓ 质量分数: {result.get_quality_score():.3f}")
        
        # 策略比较
        print(f"\n📊 策略比较:")
        print("-" * 40)
        print(f"{'策略':<15} {'时间':<8} {'置信度':<8} {'质量':<8}")
        print("-" * 40)
        
        for strategy_name, metrics in strategy_results.items():
            print(f"{strategy_name:<15} {metrics['processing_time']:<8.3f} "
                  f"{metrics['average_confidence']:<8.3f} {metrics['quality_score']:<8.3f}")
        
        return True
        
    except Exception as e:
        print(f"❌ 分析策略演示失败: {e}")
        return False

def demo_batch_analysis():
    """演示批量分析"""
    print("\n" + "=" * 60)
    print("批量分析演示")
    print("=" * 60)
    
    try:
        from backend.core.analysis import UnifiedTextAnalyzer
        
        analyzer = UnifiedTextAnalyzer()
        
        # 创建测试文本列表
        test_texts = [
            '张三说道："批量测试1。" 这是旁白内容。',
            '李四回答："批量测试2。" 另一个旁白。',
            '王五说："批量测试3。" 三个旁白。',
            '赵六问道："批量测试4？" 四个旁白。',
            '钱七喊道："批量测试5！" 最后一个旁白。'
        ]
        
        print(f"📝 批量分析 {len(test_texts)} 个文本")
        
        start_time = time.time()
        results = analyzer.batch_analyze(test_texts)
        total_time = time.time() - start_time
        
        successful_results = [r for r in results if r.is_successful()]
        
        print(f"✓ 批量分析完成")
        print(f"  - 总处理时间: {total_time:.3f}s")
        print(f"  - 成功率: {len(successful_results)}/{len(test_texts)} ({len(successful_results)/len(test_texts):.1%})")
        print(f"  - 平均每个文本: {total_time/len(test_texts):.3f}s")
        
        # 显示详细结果
        print(f"\n📋 详细结果:")
        for i, result in enumerate(results):
            status = "✅ 成功" if result.is_successful() else "❌ 失败"
            print(f"  文本 {i+1}: {status}")
            if result.is_successful():
                print(f"    - 片段数: {result.total_segments}")
                print(f"    - 对话数: {result.dialogue_count}")
                print(f"    - 置信度: {result.average_confidence:.3f}")
        
        return True
        
    except Exception as e:
        print(f"❌ 批量分析演示失败: {e}")
        return False

def demo_character_analysis():
    """演示角色分析"""
    print("\n" + "=" * 60)
    print("角色分析演示")
    print("=" * 60)
    
    try:
        from backend.core.analysis import UnifiedTextAnalyzer
        
        analyzer = UnifiedTextAnalyzer()
        
        character_text = """
        张三是一位年轻的程序员，性格开朗活泼，喜欢新技术。
        李四是一个经验丰富的设计师，性格稳重细心，注重细节。
        王五是个刚毕业的学生，性格内向但很有想法，学习能力很强。
        
        项目会议上，张三兴奋地说："我想到一个新的技术方案！"
        李四认真地点头："听起来不错，但我们需要考虑用户体验。"
        王五小声建议："我觉得可以先做个原型验证一下。"
        
        张三赞同道："好主意！我来负责技术实现。"
        李四承诺："我来设计界面和交互。"
        王五高兴地说："我来写测试用例！"
        """
        
        print(f"📄 角色分析文本:")
        print("-" * 40)
        print(character_text[:200] + "...")
        print("-" * 40)
        
        # 分析角色
        characters = analyzer.analyze_characters(character_text)
        
        print(f"✓ 识别到 {len(characters)} 个角色")
        
        # 显示每个角色的详细信息
        for character in characters:
            print(f"\n👤 角色: {character.name}")
            print(f"  - 总片段数: {character.total_segments}")
            print(f"  - 对话片段: {character.dialogue_count}")
            print(f"  - 性别: {character.gender.value if character.gender else '未知'}")
            print(f"  - 年龄段: {character.age_group.value if character.age_group else '未知'}")
            print(f"  - 情感分布: {character.emotions}")
        
        # 获取角色画像
        for character in characters:
            profile = analyzer.get_character_profile(character.name, character_text)
            if profile:
                print(f"\n📊 {character.name} 的详细画像:")
                print(f"  - 平均置信度: {profile['avg_confidence']:.3f}")
                print(f"  - 对话示例数: {len(profile['dialogue_examples'])}")
                if profile['dialogue_examples']:
                    print(f"  - 对话示例: {profile['dialogue_examples'][0]}")
        
        return True
        
    except Exception as e:
        print(f"❌ 角色分析演示失败: {e}")
        return False

def demo_performance_monitoring():
    """演示性能监控"""
    print("\n" + "=" * 60)
    print("性能监控演示")
    print("=" * 60)
    
    try:
        from backend.core.analysis import UnifiedTextAnalyzer, AnalysisPriority
        
        analyzer = UnifiedTextAnalyzer()
        
        # 执行多次分析来收集性能数据
        test_texts = [
            '张三说道："性能监控测试1。"' * 20,
            '李四回答："性能监控测试2。"' * 20,
            '王五说："性能监控测试3。"' * 20,
            '赵六问道："性能监控测试4？"' * 20,
            '钱七喊道："性能监控测试5！"' * 20
        ]
        
        print("🔄 执行多次分析收集性能数据...")
        
        # 使用不同优先级进行分析
        priorities = [AnalysisPriority.SPEED, AnalysisPriority.ACCURACY, AnalysisPriority.BALANCED]
        
        for i, text in enumerate(test_texts):
            priority = priorities[i % len(priorities)]
            analyzer.analyze_text(text, priority=priority)
        
        # 获取性能报告
        report = analyzer.get_performance_report()
        
        print("✓ 性能报告:")
        print("-" * 40)
        
        analyzer_stats = report['analyzer_stats']
        print(f"📈 分析器统计:")
        print(f"  - 总分析文本数: {analyzer_stats['total_texts_analyzed']}")
        print(f"  - 总处理字符数: {analyzer_stats['total_characters_processed']}")
        print(f"  - 成功率: {analyzer_stats['success_rate']:.2%}")
        print(f"  - 平均处理时间: {analyzer_stats['average_analysis_time']:.3f}s")
        print(f"  - 优先级使用: {analyzer_stats['priority_usage']}")
        
        metrics = report['performance_metrics']
        print(f"\n🎯 性能指标:")
        print(f"  - 效率分数: {metrics['efficiency_score']:.3f}")
        print(f"  - 可靠性分数: {metrics['reliability_score']:.3f}")
        print(f"  - 吞吐量: {metrics['throughput']:.1f} 字符/秒")
        print(f"  - 平均延迟: {metrics['average_latency']:.3f}s")
        
        return True
        
    except Exception as e:
        print(f"❌ 性能监控演示失败: {e}")
        return False

def demo_use_case_optimization():
    """演示使用场景优化"""
    print("\n" + "=" * 60)
    print("使用场景优化演示")
    print("=" * 60)
    
    try:
        from backend.core.analysis import UnifiedTextAnalyzer
        
        analyzer = UnifiedTextAnalyzer()
        
        test_text = '张三说道："场景优化测试。"' * 50
        
        use_cases = [
            ('real_time', '实时分析'),
            ('batch_processing', '批量处理'),
            ('high_accuracy', '高准确性'),
            ('conversational', '对话场景')
        ]
        
        optimization_results = {}
        
        for use_case, description in use_cases:
            print(f"\n🎯 优化场景: {description} ({use_case})")
            
            # 优化分析器
            analyzer.optimize_for_use_case(use_case)
            
            # 测试优化后的性能
            start_time = time.time()
            result = analyzer.analyze_text(test_text)
            processing_time = time.time() - start_time
            
            optimization_results[use_case] = {
                'processing_time': processing_time,
                'quality_score': result.get_quality_score(),
                'confidence': result.average_confidence
            }
            
            print(f"  ✓ 处理时间: {processing_time:.3f}s")
            print(f"  ✓ 质量分数: {result.get_quality_score():.3f}")
            print(f"  ✓ 置信度: {result.average_confidence:.3f}")
        
        # 优化效果比较
        print(f"\n📊 优化效果比较:")
        print("-" * 50)
        print(f"{'场景':<15} {'时间':<8} {'质量':<8} {'置信度':<8}")
        print("-" * 50)
        
        for use_case, metrics in optimization_results.items():
            print(f"{use_case:<15} {metrics['processing_time']:<8.3f} "
                  f"{metrics['quality_score']:<8.3f} {metrics['confidence']:<8.3f}")
        
        return True
        
    except Exception as e:
        print(f"❌ 使用场景优化演示失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 SmartReader 分析协调器演示")
    print("📅 实现日期: 2025-01-09")
    print("🎯 任务: Issue #7 - 分析协调器实现")
    
    demos = [
        ("基本功能演示", demo_basic_functionality),
        ("分析策略演示", demo_analysis_strategies),
        ("批量分析演示", demo_batch_analysis),
        ("角色分析演示", demo_character_analysis),
        ("性能监控演示", demo_performance_monitoring),
        ("使用场景优化演示", demo_use_case_optimization)
    ]
    
    passed = 0
    total = len(demos)
    
    for demo_name, demo_func in demos:
        print(f"\n{'='*60}")
        print(f"开始 {demo_name}")
        print(f"{'='*60}")
        
        if demo_func():
            passed += 1
            print(f"✅ {demo_name} 通过")
        else:
            print(f"❌ {demo_name} 失败")
    
    print(f"\n{'='*60}")
    print("📊 演示结果总结")
    print(f"{'='*60}")
    
    print(f"总演示数: {total}")
    print(f"成功: {passed}")
    print(f"失败: {total - passed}")
    print(f"成功率: {passed/total:.1%}")
    
    if passed == total:
        print("\n🎉 所有演示成功！分析协调器实现完成！")
        
        print("\n✨ 实现的核心功能:")
        print("  ✓ AnalysisCoordinator - 分析协调器")
        print("  ✓ UnifiedTextAnalyzer - 统一文本分析器")
        print("  ✓ 多种分析策略支持")
        print("  ✓ 批量和异步分析")
        print("  ✓ 上下文感知分析")
        print("  ✓ 性能监控和优化")
        print("  ✓ 质量验证和自动纠正")
        print("  ✓ 完整的测试覆盖")
        
        print("\n🔗 关键文件:")
        print("  📁 backend/core/analysis/coordinator.py")
        print("  📁 backend/core/analysis/text_analyzer.py")
        print("  📁 backend/core/analysis/coordinator_test.py")
        print("  📁 backend/core/analysis/text_analyzer_test.py")
        print("  📁 demo_analysis_coordinator.py")
        
        print("\n🚀 下一步:")
        print("  📋 集成到主应用中")
        print("  📋 添加LLM分析器支持")
        print("  📋 实现流式分析")
        print("  📋 优化性能和准确性")
        print("  📋 完善用户界面")
        
    else:
        print(f"\n⚠️  {total - passed} 个演示失败，需要进一步调试")

if __name__ == "__main__":
    main()