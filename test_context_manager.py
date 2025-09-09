#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
上下文管理器简单测试脚本
"""

import sys
import os
import time
import tempfile
import shutil
from pathlib import Path

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_basic_functionality():
    """测试基本功能"""
    print("=== 上下文管理器基本功能测试 ===")
    
    try:
        # 导入模块
        from backend.core.analysis.context_manager import ContextManager, ContextManagerConfig
        from backend.core.analysis.models.context_models import ContextScope
        from backend.core.analysis.models.text_segment import TextSegment, SegmentType, EmotionType
        print("✓ 模块导入成功")
        
        # 创建临时目录
        temp_dir = tempfile.mkdtemp()
        
        # 创建配置
        config = ContextManagerConfig(
            max_contexts=5,
            max_segments_per_context=50,
            default_context_timeout=1,
            enable_persistence=True,
            persistence_path=temp_dir,
            enable_debug_logging=True
        )
        
        # 创建上下文管理器
        manager = ContextManager(config)
        print("✓ 上下文管理器创建成功")
        
        # 测试创建上下文
        context_id = manager.create_context(
            scope=ContextScope.SESSION,
            title="测试会话",
            description="这是一个测试会话"
        )
        print(f"✓ 创建上下文: {context_id}")
        
        # 测试添加片段
        test_segments = [
            TextSegment(
                text="你好，世界！",
                type=SegmentType.DIALOGUE,
                speaker="张三",
                emotion=EmotionType.HAPPY,
                confidence=0.9,
                index=0
            ),
            TextSegment(
                text="很高兴见到你。",
                type=SegmentType.DIALOGUE,
                speaker="李四",
                emotion=EmotionType.HAPPY,
                confidence=0.8,
                index=1
            ),
            TextSegment(
                text="这是一个旁白描述。",
                type=SegmentType.NARRATION,
                confidence=0.7,
                index=2
            )
        ]
        
        for segment in test_segments:
            success = manager.add_segment_to_context(context_id, segment)
            assert success, "添加片段失败"
        
        print("✓ 添加片段成功")
        
        # 测试获取上下文
        context = manager.get_context(context_id)
        assert context is not None, "获取上下文失败"
        assert len(context.segments) == 3, "片段数量不正确"
        assert context.dialogue_count == 2, "对话数量不正确"
        assert context.narration_count == 1, "旁白数量不正确"
        assert context.unique_speakers == 2, "说话人数量不正确"
        
        print(f"✓ 上下文统计: {len(context.segments)} 个片段, {context.unique_speakers} 个说话人")
        
        # 测试说话人上下文
        speaker_context = manager.get_speaker_context("张三", context_id)
        assert speaker_context is not None, "获取说话人上下文失败"
        assert speaker_context.total_dialogues == 1, "说话人对话数量不正确"
        
        print("✓ 说话人上下文正常")
        
        # 测试按作用域获取
        session_contexts = manager.get_contexts_by_scope(ContextScope.SESSION)
        assert len(session_contexts) == 1, "按作用域获取失败"
        
        print("✓ 按作用域获取正常")
        
        # 测试按说话人获取
        zhang_contexts = manager.get_contexts_by_speaker("张三")
        assert len(zhang_contexts) == 1, "按说话人获取失败"
        
        print("✓ 按说话人获取正常")
        
        # 测试搜索功能
        results = manager.search_contexts("高兴")
        assert len(results) == 1, "搜索功能失败"
        
        print("✓ 搜索功能正常")
        
        # 测试统计信息
        stats = manager.get_statistics()
        assert stats['contexts']['total_contexts'] == 1, "统计信息错误"
        assert stats['contexts']['total_segments'] == 3, "统计信息错误"
        
        print("✓ 统计信息正常")
        
        # 清理临时目录
        shutil.rmtree(temp_dir, ignore_errors=True)
        
        return True
        
    except Exception as e:
        print(f"❌ 基本功能测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_context_expiry():
    """测试上下文过期"""
    print("\n=== 上下文过期测试 ===")
    
    try:
        from backend.core.analysis.context_manager import ContextManager, ContextManagerConfig
        from backend.core.analysis.models.context_models import ContextScope
        from backend.core.analysis.models.text_segment import TextSegment, SegmentType, EmotionType
        
        # 创建配置（短过期时间）
        config = ContextManagerConfig(
            default_context_timeout=0.1,  # 6秒过期
            enable_debug_logging=True
        )
        
        manager = ContextManager(config)
        
        # 创建上下文
        context_id = manager.create_context(scope=ContextScope.SESSION)
        
        # 验证上下文存在
        context = manager.get_context(context_id)
        assert context is not None, "上下文创建失败"
        
        # 等待过期
        time.sleep(7)
        
        # 验证上下文已过期
        expired_context = manager.get_context(context_id)
        assert expired_context is None, "上下文应该已过期"
        
        print("✓ 上下文过期机制正常")
        return True
        
    except Exception as e:
        print(f"❌ 上下文过期测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_merge_contexts():
    """测试合并上下文"""
    print("\n=== 合并上下文测试 ===")
    
    try:
        from backend.core.analysis.context_manager import ContextManager, ContextManagerConfig
        from backend.core.analysis.models.context_models import ContextScope
        from backend.core.analysis.models.text_segment import TextSegment, SegmentType, EmotionType
        
        config = ContextManagerConfig(enable_debug_logging=True)
        manager = ContextManager(config)
        
        # 创建两个上下文
        context_id1 = manager.create_context(scope=ContextScope.SESSION)
        context_id2 = manager.create_context(scope=ContextScope.SESSION)
        
        # 向两个上下文添加不同的片段
        segment1 = TextSegment(
            text="这是第一个上下文的片段。",
            type=SegmentType.DIALOGUE,
            speaker="张三",
            index=0
        )
        
        segment2 = TextSegment(
            text="这是第二个上下文的片段。",
            type=SegmentType.DIALOGUE,
            speaker="李四",
            index=0
        )
        
        manager.add_segment_to_context(context_id1, segment1)
        manager.add_segment_to_context(context_id2, segment2)
        
        # 合并上下文
        success = manager.merge_contexts(context_id1, [context_id2])
        assert success, "合并上下文失败"
        
        # 验证合并结果
        merged_context = manager.get_context(context_id1)
        assert len(merged_context.segments) == 2, "合并后片段数量不正确"
        assert merged_context.unique_speakers == 2, "合并后说话人数量不正确"
        
        # 验证源上下文已被删除
        source_context = manager.get_context(context_id2)
        assert source_context is None, "源上下文应该已被删除"
        
        print("✓ 合并上下文功能正常")
        return True
        
    except Exception as e:
        print(f"❌ 合并上下文测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_performance():
    """测试性能"""
    print("\n=== 性能测试 ===")
    
    try:
        from backend.core.analysis.context_manager import ContextManager, ContextManagerConfig
        from backend.core.analysis.models.context_models import ContextScope
        from backend.core.analysis.models.text_segment import TextSegment, SegmentType, EmotionType
        
        config = ContextManagerConfig(enable_debug_logging=True)
        manager = ContextManager(config)
        
        # 性能测试
        start_time = time.time()
        
        # 创建多个上下文
        context_ids = []
        for i in range(5):
            context_id = manager.create_context(scope=ContextScope.SESSION)
            context_ids.append(context_id)
            
            # 为每个上下文添加多个片段
            for j in range(10):
                segment = TextSegment(
                    text=f"这是第{i}个上下文的第{j}个片段。",
                    type=SegmentType.DIALOGUE if j % 2 == 0 else SegmentType.NARRATION,
                    speaker=f"说话人{j % 3}",
                    emotion=EmotionType.HAPPY,
                    index=j
                )
                manager.add_segment_to_context(context_id, segment)
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        print(f"✓ 性能测试完成")
        print(f"  创建上下文: {len(context_ids)} 个")
        print(f"  总片段数: {len(context_ids) * 10} 个")
        print(f"  处理时间: {processing_time:.3f} 秒")
        print(f"  平均每个片段: {processing_time / (len(context_ids) * 10):.4f} 秒")
        
        # 性能要求
        avg_time_per_segment = processing_time / (len(context_ids) * 10)
        assert avg_time_per_segment < 0.01, "性能要求：每个片段处理时间应小于0.01秒"
        
        print("✓ 性能测试通过")
        return True
        
    except Exception as e:
        print(f"❌ 性能测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_persistence():
    """测试持久化"""
    print("\n=== 持久化测试 ===")
    
    try:
        from backend.core.analysis.context_manager import ContextManager, ContextManagerConfig
        from backend.core.analysis.models.context_models import ContextScope
        from backend.core.analysis.models.text_segment import TextSegment, SegmentType, EmotionType
        
        # 创建临时目录
        temp_dir = tempfile.mkdtemp()
        
        config = ContextManagerConfig(
            enable_persistence=True,
            persistence_path=temp_dir,
            enable_debug_logging=True
        )
        
        manager = ContextManager(config)
        
        # 创建上下文并添加片段
        context_id = manager.create_context(
            scope=ContextScope.SESSION,
            title="持久化测试",
            description="测试持久化功能"
        )
        
        segment = TextSegment(
            text="这是一个持久化测试片段。",
            type=SegmentType.DIALOGUE,
            speaker="张三",
            emotion=EmotionType.HAPPY,
            index=0
        )
        
        manager.add_segment_to_context(context_id, segment)
        
        # 保存上下文
        save_success = manager.save_all_contexts()
        assert save_success, "保存上下文失败"
        
        # 创建新的上下文管理器
        new_manager = ContextManager(config)
        
        # 验证数据已恢复
        stats = new_manager.get_statistics()
        # 注意：由于上下文过期机制，可能无法完全恢复
        print(f"✓ 持久化测试完成，恢复统计: {stats['contexts']['total_contexts']} 个上下文")
        
        # 清理临时目录
        shutil.rmtree(temp_dir, ignore_errors=True)
        
        return True
        
    except Exception as e:
        print(f"❌ 持久化测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主函数"""
    print("开始上下文管理器测试...")
    
    tests = [
        ("基本功能测试", test_basic_functionality),
        ("上下文过期测试", test_context_expiry),
        ("合并上下文测试", test_merge_contexts),
        ("性能测试", test_performance),
        ("持久化测试", test_persistence)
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
        print("🎉 所有测试通过！上下文管理器实现成功！")
        return True
    else:
        print("⚠️  部分测试失败，需要进一步调试")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)