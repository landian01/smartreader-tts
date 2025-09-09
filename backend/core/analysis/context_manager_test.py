# -*- coding: utf-8 -*-
"""
Context Manager Test
上下文管理器测试
"""

import unittest
import tempfile
import shutil
import time
from datetime import datetime, timedelta
from pathlib import Path

from .context_manager import ContextManager, ContextManagerConfig
from .models.context_models import ContextScope, DialogueContext, SpeakerContext
from .models.text_segment import TextSegment, SegmentType, EmotionType
from .models.speaker import Speaker, GenderType, AgeGroup, VoiceCharacteristicType


class TestContextManager(unittest.TestCase):
    """上下文管理器测试类"""
    
    def setUp(self):
        """测试前准备"""
        # 创建临时目录用于测试
        self.temp_dir = tempfile.mkdtemp()
        
        # 创建测试配置
        self.config = ContextManagerConfig(
            max_contexts=10,
            max_segments_per_context=100,
            default_context_timeout=1,  # 1分钟过期，用于测试
            enable_persistence=True,
            persistence_path=self.temp_dir,
            enable_debug_logging=True
        )
        
        # 创建上下文管理器
        self.context_manager = ContextManager(self.config)
        
        # 创建测试数据
        self.test_segments = [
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
    
    def tearDown(self):
        """测试后清理"""
        # 清理临时目录
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_create_context(self):
        """测试创建上下文"""
        print("\n=== 测试创建上下文 ===")
        
        # 测试基本创建
        context_id = self.context_manager.create_context(
            scope=ContextScope.SESSION,
            title="测试会话",
            description="这是一个测试会话"
        )
        
        self.assertIsNotNone(context_id)
        self.assertIsInstance(context_id, str)
        
        # 验证上下文存在
        context = self.context_manager.get_context(context_id)
        self.assertIsNotNone(context)
        self.assertEqual(context.scope, ContextScope.SESSION)
        self.assertEqual(context.title, "测试会话")
        self.assertEqual(context.description, "这是一个测试会话")
        
        print(f"✓ 创建上下文成功: {context_id}")
        
        # 测试重复ID创建
        with self.assertRaises(ValueError):
            self.context_manager.create_context(
                scope=ContextScope.SESSION,
                context_id=context_id
            )
        
        print("✓ 重复ID检测正常")
    
    def test_add_segment_to_context(self):
        """测试添加片段到上下文"""
        print("\n=== 测试添加片段到上下文 ===")
        
        # 创建上下文
        context_id = self.context_manager.create_context(scope=ContextScope.SESSION)
        
        # 添加片段
        for segment in self.test_segments:
            success = self.context_manager.add_segment_to_context(context_id, segment)
            self.assertTrue(success)
        
        # 验证片段添加成功
        context = self.context_manager.get_context(context_id)
        self.assertEqual(len(context.segments), 3)
        self.assertEqual(context.dialogue_count, 2)
        self.assertEqual(context.narration_count, 1)
        self.assertEqual(context.unique_speakers, 2)
        
        # 验证说话人上下文
        self.assertIn("张三", context.speaker_contexts)
        self.assertIn("李四", context.speaker_contexts)
        
        print(f"✓ 添加片段成功: {len(context.segments)} 个片段")
        print(f"✓ 说话人统计: {context.unique_speakers} 个说话人")
    
    def test_batch_add_segments(self):
        """测试批量添加片段"""
        print("\n=== 测试批量添加片段 ===")
        
        # 创建上下文
        context_id = self.context_manager.create_context(scope=ContextScope.SESSION)
        
        # 批量添加片段
        success_count = self.context_manager.add_segments_to_context(
            context_id, self.test_segments
        )
        
        self.assertEqual(success_count, 3)
        
        # 验证结果
        context = self.context_manager.get_context(context_id)
        self.assertEqual(len(context.segments), 3)
        
        print(f"✓ 批量添加成功: {success_count} 个片段")
    
    def test_get_contexts_by_scope(self):
        """测试按作用域获取上下文"""
        print("\n=== 测试按作用域获取上下文 ===")
        
        # 创建不同作用域的上下文
        session_id = self.context_manager.create_context(scope=ContextScope.SESSION)
        chapter_id = self.context_manager.create_context(scope=ContextScope.CHAPTER)
        scene_id = self.context_manager.create_context(scope=ContextScope.SCENE)
        
        # 按作用域获取
        session_contexts = self.context_manager.get_contexts_by_scope(ContextScope.SESSION)
        chapter_contexts = self.context_manager.get_contexts_by_scope(ContextScope.CHAPTER)
        scene_contexts = self.context_manager.get_contexts_by_scope(ContextScope.SCENE)
        
        self.assertEqual(len(session_contexts), 1)
        self.assertEqual(len(chapter_contexts), 1)
        self.assertEqual(len(scene_contexts), 1)
        
        self.assertEqual(session_contexts[0].context_id, session_id)
        self.assertEqual(chapter_contexts[0].context_id, chapter_id)
        self.assertEqual(scene_contexts[0].context_id, scene_id)
        
        print("✓ 按作用域获取上下文正常")
    
    def test_get_contexts_by_speaker(self):
        """测试按说话人获取上下文"""
        print("\n=== 测试按说话人获取上下文 ===")
        
        # 创建上下文并添加片段
        context_id = self.context_manager.create_context(scope=ContextScope.SESSION)
        self.context_manager.add_segments_to_context(context_id, self.test_segments)
        
        # 按说话人获取
        zhang_contexts = self.context_manager.get_contexts_by_speaker("张三")
        li_contexts = self.context_manager.get_contexts_by_speaker("李四")
        unknown_contexts = self.context_manager.get_contexts_by_speaker("未知说话人")
        
        self.assertEqual(len(zhang_contexts), 1)
        self.assertEqual(len(li_contexts), 1)
        self.assertEqual(len(unknown_contexts), 0)
        
        self.assertEqual(zhang_contexts[0].context_id, context_id)
        self.assertEqual(li_contexts[0].context_id, context_id)
        
        print("✓ 按说话人获取上下文正常")
    
    def test_get_speaker_context(self):
        """测试获取说话人上下文"""
        print("\n=== 测试获取说话人上下文 ===")
        
        # 创建上下文并添加片段
        context_id = self.context_manager.create_context(scope=ContextScope.SESSION)
        self.context_manager.add_segments_to_context(context_id, self.test_segments)
        
        # 获取指定上下文中的说话人
        zhang_context = self.context_manager.get_speaker_context("张三", context_id)
        self.assertIsNotNone(zhang_context)
        self.assertEqual(zhang_context.speaker.name, "张三")
        self.assertEqual(zhang_context.total_dialogues, 1)
        
        # 获取聚合的说话人上下文
        aggregated_context = self.context_manager.get_speaker_context("张三")
        self.assertIsNotNone(aggregated_context)
        self.assertEqual(aggregated_context.speaker.name, "张三")
        
        print("✓ 获取说话人上下文正常")
    
    def test_context_expiry(self):
        """测试上下文过期"""
        print("\n=== 测试上下文过期 ===")
        
        # 创建短过期时间的上下文
        context_id = self.context_manager.create_context(
            scope=ContextScope.SESSION,
            timeout_minutes=0.1  # 6秒过期
        )
        
        # 验证上下文存在
        context = self.context_manager.get_context(context_id)
        self.assertIsNotNone(context)
        
        # 等待过期
        time.sleep(7)
        
        # 验证上下文已过期
        expired_context = self.context_manager.get_context(context_id)
        self.assertIsNone(expired_context)
        
        print("✓ 上下文过期机制正常")
    
    def test_cleanup_expired_contexts(self):
        """测试清理过期上下文"""
        print("\n=== 测试清理过期上下文 ===")
        
        # 创建多个短过期时间的上下文
        context_ids = []
        for i in range(3):
            context_id = self.context_manager.create_context(
                scope=ContextScope.SESSION,
                timeout_minutes=0.1  # 6秒过期
            )
            context_ids.append(context_id)
        
        # 验证上下文存在
        for context_id in context_ids:
            context = self.context_manager.get_context(context_id)
            self.assertIsNotNone(context)
        
        # 等待过期
        time.sleep(7)
        
        # 清理过期上下文
        cleaned_count = self.context_manager.cleanup_expired_contexts()
        self.assertEqual(cleaned_count, 3)
        
        # 验证上下文已被清理
        for context_id in context_ids:
            context = self.context_manager.get_context(context_id)
            self.assertIsNone(context)
        
        print(f"✓ 清理过期上下文成功: {cleaned_count} 个")
    
    def test_search_contexts(self):
        """测试搜索上下文"""
        print("\n=== 测试搜索上下文 ===")
        
        # 创建上下文并添加片段
        context_id = self.context_manager.create_context(
            scope=ContextScope.SESSION,
            title="测试对话",
            description="包含高兴情感的对话"
        )
        self.context_manager.add_segments_to_context(context_id, self.test_segments)
        
        # 搜索测试
        results = self.context_manager.search_contexts("高兴")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].context_id, context_id)
        
        # 按说话人搜索
        results = self.context_manager.search_contexts("", speaker="张三")
        self.assertEqual(len(results), 1)
        
        # 按情感搜索
        results = self.context_manager.search_contexts("", emotion=EmotionType.HAPPY)
        self.assertEqual(len(results), 1)
        
        print("✓ 搜索上下文功能正常")
    
    def test_merge_contexts(self):
        """测试合并上下文"""
        print("\n=== 测试合并上下文 ===")
        
        # 创建两个上下文
        context_id1 = self.context_manager.create_context(scope=ContextScope.SESSION)
        context_id2 = self.context_manager.create_context(scope=ContextScope.SESSION)
        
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
        
        self.context_manager.add_segment_to_context(context_id1, segment1)
        self.context_manager.add_segment_to_context(context_id2, segment2)
        
        # 合并上下文
        success = self.context_manager.merge_contexts(context_id1, [context_id2])
        self.assertTrue(success)
        
        # 验证合并结果
        merged_context = self.context_manager.get_context(context_id1)
        self.assertEqual(len(merged_context.segments), 2)
        self.assertEqual(merged_context.unique_speakers, 2)
        
        # 验证源上下文已被删除
        source_context = self.context_manager.get_context(context_id2)
        self.assertIsNone(source_context)
        
        print("✓ 合并上下文功能正常")
    
    def test_persistence(self):
        """测试持久化功能"""
        print("\n=== 测试持久化功能 ===")
        
        # 创建上下文并添加片段
        context_id = self.context_manager.create_context(
            scope=ContextScope.SESSION,
            title="持久化测试",
            description="测试持久化功能"
        )
        self.context_manager.add_segments_to_context(context_id, self.test_segments)
        
        # 导出上下文
        export_path = Path(self.temp_dir) / "export_test.json"
        export_success = self.context_manager.export_context(context_id, str(export_path))
        self.assertTrue(export_success)
        self.assertTrue(export_path.exists())
        
        # 创建新的上下文管理器并导入
        new_manager = ContextManager(self.config)
        imported_id = new_manager.import_context(str(export_path))
        self.assertIsNotNone(imported_id)
        
        # 验证导入的上下文
        imported_context = new_manager.get_context(imported_id)
        self.assertIsNotNone(imported_context)
        self.assertEqual(imported_context.title, "持久化测试")
        self.assertEqual(len(imported_context.segments), 3)
        
        print("✓ 持久化功能正常")
    
    def test_statistics(self):
        """测试统计功能"""
        print("\n=== 测试统计功能 ===")
        
        # 创建多个上下文并添加片段
        for i in range(3):
            context_id = self.context_manager.create_context(scope=ContextScope.SESSION)
            self.context_manager.add_segments_to_context(context_id, self.test_segments)
        
        # 获取统计信息
        stats = self.context_manager.get_statistics()
        
        self.assertEqual(stats['contexts']['total_contexts'], 3)
        self.assertEqual(stats['contexts']['total_segments'], 9)  # 3上下文 × 3片段
        self.assertEqual(stats['contexts']['total_dialogues'], 6)  # 3上下文 × 2对话
        self.assertEqual(stats['contexts']['unique_speakers'], 2)
        
        print("✓ 统计功能正常")
        print(f"  总上下文数: {stats['contexts']['total_contexts']}")
        print(f"  总片段数: {stats['contexts']['total_segments']}")
        print(f"  唯一说话人数: {stats['contexts']['unique_speakers']}")
    
    def test_concurrent_access(self):
        """测试并发访问"""
        print("\n=== 测试并发访问 ===")
        
        import threading
        import concurrent.futures
        
        # 创建上下文
        context_id = self.context_manager.create_context(scope=ContextScope.SESSION)
        
        # 并发添加片段
        def add_segments(thread_id):
            segments = []
            for i in range(5):
                segment = TextSegment(
                    text=f"线程{thread_id}的片段{i}",
                    type=SegmentType.DIALOGUE,
                    speaker=f"说话人{thread_id}",
                    index=thread_id * 5 + i
                )
                segments.append(segment)
            
            return self.context_manager.add_segments_to_context(context_id, segments)
        
        # 使用线程池并发执行
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            futures = [executor.submit(add_segments, i) for i in range(4)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # 验证结果
        self.assertEqual(sum(results), 20)  # 4线程 × 5片段
        
        context = self.context_manager.get_context(context_id)
        self.assertEqual(len(context.segments), 20)
        self.assertEqual(context.unique_speakers, 4)
        
        print("✓ 并发访问测试通过")
    
    def test_edge_cases(self):
        """测试边界情况"""
        print("\n=== 测试边界情况 ===")
        
        # 测试空片段
        empty_segment = TextSegment(
            text="",
            type=SegmentType.DIALOGUE,
            speaker="测试",
            index=0
        )
        
        # 应该失败，因为文本不能为空
        with self.assertRaises(ValueError):
            context_id = self.context_manager.create_context(scope=ContextScope.SESSION)
            self.context_manager.add_segment_to_context(context_id, empty_segment)
        
        # 测试超长文本
        long_text = "这是一个很长的文本。" * 1000
        long_segment = TextSegment(
            text=long_text,
            type=SegmentType.NARRATION,
            index=0
        )
        
        context_id = self.context_manager.create_context(scope=ContextScope.SESSION)
        success = self.context_manager.add_segment_to_context(context_id, long_segment)
        self.assertTrue(success)
        
        context = self.context_manager.get_context(context_id)
        self.assertEqual(len(context.segments), 1)
        self.assertEqual(len(context.segments[0].text), len(long_text))
        
        print("✓ 边界情况测试通过")
    
    def test_performance(self):
        """测试性能"""
        print("\n=== 测试性能 ===")
        
        import time
        
        # 创建大量上下文和片段
        start_time = time.time()
        
        context_ids = []
        for i in range(10):
            context_id = self.context_manager.create_context(scope=ContextScope.SESSION)
            context_ids.append(context_id)
            
            # 为每个上下文添加多个片段
            for j in range(20):
                segment = TextSegment(
                    text=f"这是第{i}个上下文的第{j}个片段。",
                    type=SegmentType.DIALOGUE if j % 2 == 0 else SegmentType.NARRATION,
                    speaker=f"说话人{j % 3}",
                    emotion=EmotionType.HAPPY,
                    index=j
                )
                self.context_manager.add_segment_to_context(context_id, segment)
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        print(f"✓ 性能测试完成")
        print(f"  创建上下文: {len(context_ids)} 个")
        print(f"  总片段数: {len(context_ids) * 20} 个")
        print(f"  处理时间: {processing_time:.3f} 秒")
        print(f"  平均每个片段: {processing_time / (len(context_ids) * 20):.4f} 秒")
        
        # 性能要求：每个片段处理时间应小于0.01秒
        avg_time_per_segment = processing_time / (len(context_ids) * 20)
        self.assertLess(avg_time_per_segment, 0.01, "性能要求：每个片段处理时间应小于0.01秒")


class TestSpeakerContext(unittest.TestCase):
    """说话人上下文测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.speaker = Speaker(name="张三")
        self.speaker_context = SpeakerContext(speaker=self.speaker)
        
        self.test_segments = [
            TextSegment(
                text="你好！",
                type=SegmentType.DIALOGUE,
                speaker="张三",
                emotion=EmotionType.HAPPY,
                confidence=0.9,
                index=0
            ),
            TextSegment(
                text="今天真高兴！",
                type=SegmentType.DIALOGUE,
                speaker="张三",
                emotion=EmotionType.EXCITED,
                confidence=0.8,
                index=1
            )
        ]
    
    def test_add_dialogue(self):
        """测试添加对话"""
        print("\n=== 测试添加对话 ===")
        
        # 添加对话片段
        for segment in self.test_segments:
            self.speaker_context.add_dialogue(segment)
        
        # 验证统计信息
        self.assertEqual(self.speaker_context.total_dialogues, 2)
        self.assertEqual(len(self.speaker_context.recent_dialogues), 2)
        self.assertEqual(len(self.speaker_context.emotion_history), 2)
        self.assertIsNotNone(self.speaker_context.first_appearance)
        self.assertIsNotNone(self.speaker_context.last_appearance)
        
        print("✓ 添加对话功能正常")
    
    def test_get_dominant_emotion(self):
        """测试获取主导情感"""
        print("\n=== 测试获取主导情感 ===")
        
        # 添加相同情感的多个片段
        for i in range(3):
            segment = TextSegment(
                text="我很高兴！",
                type=SegmentType.DIALOGUE,
                speaker="张三",
                emotion=EmotionType.HAPPY,
                index=i
            )
            self.speaker_context.add_dialogue(segment)
        
        # 添加不同情感的片段
        segment = TextSegment(
            text="我有点难过。",
            type=SegmentType.DIALOGUE,
            speaker="张三",
            emotion=EmotionType.SAD,
            index=3
        )
        self.speaker_context.add_dialogue(segment)
        
        # 获取主导情感
        dominant_emotion = self.speaker_context.get_dominant_emotion()
        self.assertEqual(dominant_emotion, EmotionType.HAPPY)
        
        print(f"✓ 主导情感检测: {dominant_emotion.value}")
    
    def test_merge_context(self):
        """测试合并上下文"""
        print("\n=== 测试合并上下文 ===")
        
        # 创建另一个说话人上下文
        other_speaker = Speaker(name="张三")
        other_context = SpeakerContext(speaker=other_speaker)
        
        # 向另一个上下文添加片段
        segment = TextSegment(
            text="这是另一个上下文的片段。",
            type=SegmentType.DIALOGUE,
            speaker="张三",
            emotion=EmotionType.CALM,
            index=0
        )
        other_context.add_dialogue(segment)
        
        # 合并上下文
        original_count = self.speaker_context.total_dialogues
        self.speaker_context.merge_context(other_context)
        
        # 验证合并结果
        self.assertEqual(self.speaker_context.total_dialogues, original_count + 1)
        self.assertIn(EmotionType.CALM, self.speaker_context.emotion_history)
        
        print("✓ 合并上下文功能正常")


def run_context_manager_tests():
    """运行上下文管理器测试"""
    print("开始上下文管理器测试...")
    
    # 创建测试套件
    test_suite = unittest.TestSuite()
    
    # 添加测试用例
    test_classes = [
        TestContextManager,
        TestSpeakerContext
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_context_manager_tests()
    if success:
        print("\n🎉 所有测试通过！上下文管理器实现成功！")
    else:
        print("\n❌ 部分测试失败，需要进一步调试")