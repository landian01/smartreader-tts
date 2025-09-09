#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
上下文管理器集成测试
测试上下文管理器与文本预处理器、规则分析器的集成
"""

import sys
import os
import tempfile
import shutil
import time

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_integration_with_preprocessor():
    """测试与文本预处理器的集成"""
    print("=== 与文本预处理器集成测试 ===")
    
    try:
        from backend.core.analysis import (
            ContextManager, ContextManagerConfig, ContextScope,
            TextPreprocessor, PreprocessingConfig
        )
        
        # 创建配置
        context_config = ContextManagerConfig(
            max_contexts=10,
            enable_debug_logging=True
        )
        
        preprocessor_config = PreprocessingConfig(
            enable_dialogue_detection=True,
            max_segment_length=1000
        )
        
        # 创建管理器
        context_manager = ContextManager(context_config)
        preprocessor = TextPreprocessor(preprocessor_config)
        
        # 测试文本
        test_text = '''
        张三说道："你好，李四！今天天气真好。"
        李四回答："是啊，阳光明媚，适合出去走走。"
        王五走过来说："你们在聊什么呢？"
        这时，一阵微风吹过，树叶沙沙作响。
        '''
        
        # 预处理文本
        segments = preprocessor.preprocess_text(test_text)
        print(f"✓ 预处理完成，生成 {len(segments)} 个片段")
        
        # 创建上下文
        context_id = context_manager.create_context(
            scope=ContextScope.SESSION,
            title="预处理器集成测试",
            description="测试与文本预处理器的集成"
        )
        
        # 添加片段到上下文
        success_count = context_manager.add_segments_to_context(context_id, segments)
        print(f"✓ 成功添加 {success_count} 个片段到上下文")
        
        # 验证结果
        context = context_manager.get_context(context_id)
        assert context is not None, "上下文应该存在"
        assert len(context.segments) == len(segments), "片段数量应该匹配"
        
        # 验证说话人信息
        print(f"✓ 检测到 {context.unique_speakers} 个说话人")
        for speaker_name in context.speaker_contexts.keys():
            speaker_context = context.get_speaker_context(speaker_name)
            print(f"  - {speaker_name}: {speaker_context.total_dialogues} 次对话")
        
        # 验证统计信息
        stats = context_manager.get_statistics()
        assert stats['contexts']['total_segments'] == len(segments), "统计信息应该正确"
        
        print("✓ 与文本预处理器集成测试通过")
        return True
        
    except Exception as e:
        print(f"❌ 与文本预处理器集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_integration_with_rule_analyzer():
    """测试与规则分析器的集成"""
    print("\n=== 与规则分析器集成测试 ===")
    
    try:
        from backend.core.analysis import (
            ContextManager, ContextManagerConfig, ContextScope,
            RuleAnalyzer, RuleAnalyzerConfig
        )
        
        # 创建配置
        context_config = ContextManagerConfig(
            max_contexts=10,
            enable_debug_logging=True
        )
        
        analyzer_config = RuleAnalyzerConfig(
            enable_dialogue_detection=True,
            enable_emotion_detection=True,
            enable_character_detection=True,
            enable_debug_logging=True
        )
        
        # 创建管理器
        context_manager = ContextManager(context_config)
        analyzer = RuleAnalyzer(analyzer_config)
        
        # 测试文本（包含情感和角色信息）
        test_text = '''
        林黛玉红着脸说道："宝玉哥哥，你今天可好？"
        贾宝玉笑着说："妹妹放心，我一切都好。只是惦记着你。"
        林黛玉低下头，轻声说："我也是..."
        薛宝钗走过来，看到两人害羞的样子，忍不住笑了。
        '''
        
        # 分析文本
        result = analyzer.analyze_text(test_text)
        print(f"✓ 规则分析完成，生成 {len(result.segments)} 个片段")
        
        # 创建上下文
        context_id = context_manager.create_context(
            scope=ContextScope.CHAPTER,
            title="规则分析器集成测试",
            description="测试与规则分析器的集成"
        )
        
        # 添加分析结果到上下文
        success_count = context_manager.add_segments_to_context(context_id, result.segments)
        print(f"✓ 成功添加 {success_count} 个片段到上下文")
        
        # 验证结果
        context = context_manager.get_context(context_id)
        assert context is not None, "上下文应该存在"
        
        # 验证情感分析结果
        emotions_detected = set()
        for segment in context.segments:
            if segment.emotion:
                emotions_detected.add(segment.emotion.value)
        
        print(f"✓ 检测到情感: {', '.join(emotions_detected)}")
        
        # 验证说话人上下文
        print(f"✓ 检测到 {context.unique_speakers} 个说话人")
        for speaker_name in context.speaker_contexts.keys():
            speaker_context = context.get_speaker_context(speaker_name)
            dominant_emotion = speaker_context.get_dominant_emotion()
            emotion_name = dominant_emotion.value if dominant_emotion else "未知"
            print(f"  - {speaker_name}: {speaker_context.total_dialogues} 次对话, 主导情感: {emotion_name}")
        
        # 验证上下文特征
        if context.dominant_emotion:
            print(f"✓ 对话主导情感: {context.dominant_emotion.value}")
        
        print("✓ 与规则分析器集成测试通过")
        return True
        
    except Exception as e:
        print(f"❌ 与规则分析器集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_multi_context_workflow():
    """测试多上下文工作流"""
    print("\n=== 多上下文工作流测试 ===")
    
    try:
        from backend.core.analysis import (
            ContextManager, ContextManagerConfig, ContextScope,
            RuleAnalyzer, RuleAnalyzerConfig
        )
        
        # 创建配置
        context_config = ContextManagerConfig(
            max_contexts=20,
            enable_debug_logging=True
        )
        
        analyzer_config = RuleAnalyzerConfig(
            enable_dialogue_detection=True,
            enable_emotion_detection=True,
            enable_debug_logging=True
        )
        
        # 创建管理器
        context_manager = ContextManager(context_config)
        analyzer = RuleAnalyzer(analyzer_config)
        
        # 模拟多章节的小说文本
        chapters = [
            {
                "title": "第一章 相遇",
                "text": '''
                张三第一次见到李四时，就被她的笑容所吸引。
                "你好，我是张三。"他紧张地说道。
                李四微笑着回答："你好张三，很高兴认识你。"
                阳光透过窗户洒在两人身上，气氛温馨而美好。
                '''
            },
            {
                "title": "第二章 约会",
                "text": '''
                "周末有空吗？"张三鼓起勇气问道。
                李四想了想，说："有空啊，怎么了？"
                "我想邀请你去看电影。"张三期待地看着她。
                "好啊，我很乐意！"李四开心地回答。
                '''
            },
            {
                "title": "第三章 告白",
                "text": '''
                在美丽的日落时分，张三终于说出了心里话。
                "李四，我喜欢你很久了。"他深情地说。
                李四的脸红了，轻声回答："其实，我也喜欢你。"
                两人相视而笑，幸福的时光从此开始。
                '''
            }
        ]
        
        # 为每个章节创建上下文
        chapter_contexts = []
        for i, chapter in enumerate(chapters):
            # 分析章节文本
            result = analyzer.analyze_text(chapter["text"])
            
            # 创建章节上下文
            context_id = context_manager.create_context(
                scope=ContextScope.CHAPTER,
                title=chapter["title"],
                description=f"第{i+1}章内容"
            )
            
            # 添加分析结果
            context_manager.add_segments_to_context(context_id, result.segments)
            chapter_contexts.append(context_id)
            
            print(f"✓ 创建章节上下文: {chapter['title']}")
        
        # 创建会话级别的上下文
        session_context_id = context_manager.create_context(
            scope=ContextScope.SESSION,
            title="完整小说会话",
            description="包含所有章节的完整会话"
        )
        
        # 合并所有章节到会话上下文
        context_manager.merge_contexts(session_context_id, chapter_contexts)
        
        # 验证合并结果
        session_context = context_manager.get_context(session_context_id)
        assert session_context is not None, "会话上下文应该存在"
        
        print(f"✓ 合并后的会话上下文包含:")
        print(f"  - 总片段数: {session_context.total_segments}")
        print(f"  - 对话片段数: {session_context.dialogue_count}")
        print(f"  - 旁白片段数: {session_context.narration_count}")
        print(f"  - 唯一说话人: {session_context.unique_speakers}")
        
        # 分析说话人在整个故事中的表现
        print("✓ 说话人分析:")
        for speaker_name in session_context.speaker_contexts.keys():
            speaker_context = session_context.get_speaker_context(speaker_name)
            dialogue_style = speaker_context.get_dialogue_style_summary()
            
            print(f"  - {speaker_name}:")
            print(f"    总对话数: {dialogue_style['total_dialogues']}")
            print(f"    主导情感: {dialogue_style['dominant_emotion']}")
            print(f"    对话频率: {dialogue_style['dialogue_frequency']:.2f} 对话/分钟")
        
        # 验证上下文搜索功能
        print("✓ 搜索功能测试:")
        search_results = context_manager.search_contexts("喜欢", scope=ContextScope.SESSION)
        print(f"  搜索'喜欢'找到 {len(search_results)} 个上下文")
        
        # 验证按说话人搜索
        zhang_contexts = context_manager.get_contexts_by_speaker("张三")
        print(f"  张三出现在 {len(zhang_contexts)} 个上下文中")
        
        print("✓ 多上下文工作流测试通过")
        return True
        
    except Exception as e:
        print(f"❌ 多上下文工作流测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_performance_integration():
    """测试性能集成"""
    print("\n=== 性能集成测试 ===")
    
    try:
        from backend.core.analysis import (
            ContextManager, ContextManagerConfig, ContextScope,
            RuleAnalyzer, RuleAnalyzerConfig
        )
        
        # 创建配置
        context_config = ContextManagerConfig(
            max_contexts=50,
            enable_debug_logging=True,
            enable_caching=True
        )
        
        analyzer_config = RuleAnalyzerConfig(
            enable_dialogue_detection=True,
            enable_emotion_detection=True,
            enable_debug_logging=True
        )
        
        # 创建管理器
        context_manager = ContextManager(context_config)
        analyzer = RuleAnalyzer(analyzer_config)
        
        # 生成大量测试数据
        test_chapters = []
        for i in range(10):
            chapter_text = f'''
            第{i+1}章内容开始。
            人物A说道："这是第{i+1}章的对话。"
            人物B回答："是的，我们在进行性能测试。"
            旁白描述：这是一个用于测试性能的长章节。
            人物A又说："我们需要更多的对话来测试性能。"
            人物B点头同意："没错，性能测试很重要。"
            ''' * 5  # 每章重复5次
            
            test_chapters.append(chapter_text)
        
        # 性能测试
        start_time = time.time()
        
        # 处理所有章节
        for i, chapter_text in enumerate(test_chapters):
            # 分析文本
            result = analyzer.analyze_text(chapter_text)
            
            # 创建上下文
            context_id = context_manager.create_context(
                scope=ContextScope.CHAPTER,
                title=f"性能测试章节{i+1}"
            )
            
            # 添加片段
            context_manager.add_segments_to_context(context_id, result.segments)
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # 获取统计信息
        stats = context_manager.get_statistics()
        
        print(f"✓ 性能集成测试完成:")
        print(f"  处理章节数: {len(test_chapters)}")
        print(f"  总处理时间: {processing_time:.3f} 秒")
        print(f"  平均每章节: {processing_time / len(test_chapters):.3f} 秒")
        print(f"  总上下文数: {stats['contexts']['total_contexts']}")
        print(f"  总片段数: {stats['contexts']['total_segments']}")
        print(f"  缓存命中率: {stats['performance']['cache_hit_rate']}")
        
        # 性能要求验证
        avg_time_per_chapter = processing_time / len(test_chapters)
        assert avg_time_per_chapter < 1.0, "每章节处理时间应小于1秒"
        
        print("✓ 性能集成测试通过")
        return True
        
    except Exception as e:
        print(f"❌ 性能集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_persistence_integration():
    """测试持久化集成"""
    print("\n=== 持久化集成测试 ===")
    
    try:
        from backend.core.analysis import (
            ContextManager, ContextManagerConfig, ContextScope,
            RuleAnalyzer, RuleAnalyzerConfig
        )
        
        # 创建临时目录
        temp_dir = tempfile.mkdtemp()
        
        # 创建配置
        context_config = ContextManagerConfig(
            max_contexts=10,
            enable_persistence=True,
            persistence_path=temp_dir,
            enable_debug_logging=True
        )
        
        analyzer_config = RuleAnalyzerConfig(
            enable_dialogue_detection=True,
            enable_emotion_detection=True,
            enable_debug_logging=True
        )
        
        # 创建第一个管理器
        manager1 = ContextManager(context_config)
        analyzer = RuleAnalyzer(analyzer_config)
        
        # 创建和填充上下文
        test_text = '''
        这是一个持久化测试的文本。
        张三说："测试持久化功能。"
        李四回答："确保数据能够正确保存和恢复。"
        '''
        
        result = analyzer.analyze_text(test_text)
        context_id = manager1.create_context(
            scope=ContextScope.SESSION,
            title="持久化测试",
            description="测试持久化功能"
        )
        
        manager1.add_segments_to_context(context_id, result.segments)
        
        # 验证数据存在
        context1 = manager1.get_context(context_id)
        assert context1 is not None, "上下文应该存在"
        original_segments = len(context1.segments)
        
        # 保存数据
        save_success = manager1.save_all_contexts()
        assert save_success, "保存应该成功"
        
        # 创建第二个管理器（应该自动加载持久化数据）
        manager2 = ContextManager(context_config)
        
        # 验证数据恢复
        stats = manager2.get_statistics()
        print(f"✓ 持久化恢复统计:")
        print(f"  恢复的上下文数: {stats['contexts']['total_contexts']}")
        print(f"  恢复的片段数: {stats['contexts']['total_segments']}")
        
        # 验证具体的上下文数据
        restored_context = None
        for ctx_id in manager2.contexts.keys():
            ctx = manager2.get_context(ctx_id)
            if ctx and ctx.title == "持久化测试":
                restored_context = ctx
                break
        
        assert restored_context is not None, "应该能找到恢复的上下文"
        assert len(restored_context.segments) == original_segments, "片段数量应该匹配"
        
        # 测试导出导入功能
        export_path = f"{temp_dir}/export_test.json"
        export_success = manager2.export_context(restored_context.context_id, export_path)
        assert export_success, "导出应该成功"
        
        imported_id = manager2.import_context(export_path)
        assert imported_id is not None, "导入应该成功"
        
        imported_context = manager2.get_context(imported_id)
        assert imported_context is not None, "导入的上下文应该存在"
        assert imported_context.title == "持久化测试", "导入的上下文标题应该匹配"
        
        # 清理临时目录
        shutil.rmtree(temp_dir, ignore_errors=True)
        
        print("✓ 持久化集成测试通过")
        return True
        
    except Exception as e:
        print(f"❌ 持久化集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主函数"""
    print("开始上下文管理器集成测试...")
    
    tests = [
        ("与文本预处理器集成测试", test_integration_with_preprocessor),
        ("与规则分析器集成测试", test_integration_with_rule_analyzer),
        ("多上下文工作流测试", test_multi_context_workflow),
        ("性能集成测试", test_performance_integration),
        ("持久化集成测试", test_persistence_integration)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{'='*60}")
        print(f"开始 {test_name}")
        print(f"{'='*60}")
        
        if test_func():
            passed += 1
            print(f"✅ {test_name} 通过")
        else:
            print(f"❌ {test_name} 失败")
    
    print(f"\n{'='*60}")
    print(f"集成测试结果: {passed}/{total} 通过")
    print(f"{'='*60}")
    
    if passed == total:
        print("🎉 所有集成测试通过！上下文管理器集成成功！")
        return True
    else:
        print("⚠️  部分集成测试失败，需要进一步调试")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)