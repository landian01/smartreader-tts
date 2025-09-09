# -*- coding: utf-8 -*-
"""
Text Preprocessor Tests
文本预处理器测试
"""

import unittest
import time
import tempfile
import os
from pathlib import Path
from unittest.mock import patch, MagicMock

from .preprocessor import TextPreprocessor, PreprocessingConfig, TextFormat, TextType, TextFeatures
from .models.text_segment import TextSegment, SegmentType, EmotionType
from .preprocessing_config import PreprocessingConfigManager, create_default_config


class TestTextPreprocessor(unittest.TestCase):
    """文本预处理器测试"""
    
    def setUp(self):
        """测试设置"""
        self.config = PreprocessingConfig()
        self.preprocessor = TextPreprocessor(self.config)
    
    def test_init_with_config(self):
        """测试配置初始化"""
        config = PreprocessingConfig(
            remove_extra_whitespace=False,
            max_segment_length=1000
        )
        processor = TextPreprocessor(config)
        self.assertEqual(processor.config.remove_extra_whitespace, False)
        self.assertEqual(processor.config.max_segment_length, 1000)
    
    def test_init_without_config(self):
        """测试默认配置初始化"""
        processor = TextPreprocessor()
        self.assertIsInstance(processor.config, PreprocessingConfig)
        self.assertTrue(processor.config.remove_extra_whitespace)
    
    def test_clean_text_basic(self):
        """测试基础文本清洗"""
        input_text = "  Hello   World  \n\n  Test  "
        expected = "Hello World Test"
        result = self.preprocessor._clean_text(input_text)
        self.assertEqual(result, expected)
    
    def test_clean_text_zero_width_chars(self):
        """测试零宽字符清洗"""
        input_text = "Hello\u200bWorld\u200cTest"
        expected = "HelloWorldTest"
        result = self.preprocessor._clean_text(input_text)
        self.assertEqual(result, expected)
    
    def test_clean_text_control_chars(self):
        """测试控制字符清洗"""
        input_text = "Hello\x00World\x07Test"
        expected = "HelloWorldTest"
        result = self.preprocessor._clean_text(input_text)
        self.assertEqual(result, expected)
    
    def test_clean_text_quote_normalization(self):
        """测试引号标准化"""
        config = PreprocessingConfig(normalize_quotes=True)
        processor = TextPreprocessor(config)
        
        input_text = "「Hello」\"World\""
        expected = '"Hello""World"'
        result = processor._clean_text(input_text)
        self.assertEqual(result, expected)
    
    def test_segment_by_dialogue_simple(self):
        """测试简单对话分段"""
        text = '这是一个旁白。"这是一段对话。"这是另一个旁白。'
        segments = self.preprocessor._segment_by_dialogue(text)
        
        self.assertEqual(len(segments), 3)
        self.assertEqual(segments[0][1], SegmentType.NARRATION)
        self.assertEqual(segments[1][1], SegmentType.DIALOGUE)
        self.assertEqual(segments[2][1], SegmentType.NARRATION)
    
    def test_segment_by_dialogue_mixed_quotes(self):
        """测试混合引号对话分段"""
        text = '旁白开始。"这是中文引号对话"。然后是"英文引号对话"。'
        segments = self.preprocessor._segment_by_dialogue(text)
        
        # 应该识别出3个片段
        self.assertEqual(len(segments), 3)
        self.assertEqual(segments[0][1], SegmentType.NARRATION)
        self.assertEqual(segments[1][1], SegmentType.DIALOGUE)
        self.assertEqual(segments[2][1], SegmentType.DIALOGUE)
    
    def test_segment_by_dialogue_unclosed_quotes(self):
        """测试未闭合引号处理"""
        text = '旁白开始。"这是一段未闭合的对话。后面还有旁白。'
        segments = self.preprocessor._segment_by_dialogue(text)
        
        # 未闭合引号应该被当作对话
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[0][1], SegmentType.NARRATION)
        self.assertEqual(segments[1][1], SegmentType.DIALOGUE)
    
    def test_segment_by_paragraph(self):
        """测试段落分段"""
        text = "第一段。\n\n第二段。\n\n第三段。"
        segments = self.preprocessor._segment_by_paragraph(text)
        
        self.assertEqual(len(segments), 3)
        self.assertEqual(segments[0][0], "第一段。")
        self.assertEqual(segments[1][0], "第二段。")
        self.assertEqual(segments[2][0], "第三段。")
    
    def test_segment_by_sentence(self):
        """测试句子分段"""
        text = "第一句。第二句！第三句？第四句。"
        segments = self.preprocessor._segment_by_sentence(text)
        
        self.assertEqual(len(segments), 4)
        self.assertEqual(segments[0][0], "第一句")
        self.assertEqual(segments[1][0], "第二句")
        self.assertEqual(segments[2][0], "第三句")
        self.assertEqual(segments[3][0], "第四句")
    
    def test_split_long_segments(self):
        """测试长片段分割"""
        # 创建一个长文本
        long_text = "这是一个很长的句子。" * 100
        segments = [(long_text, SegmentType.NARRATION)]
        
        config = PreprocessingConfig(max_segment_length_hard=1000)
        processor = TextPreprocessor(config)
        
        result = processor._split_long_segments(segments)
        
        # 应该被分割成多个片段
        self.assertGreater(len(result), 1)
        for text, segment_type in result:
            self.assertLess(len(text), 1000)
            self.assertEqual(segment_type, SegmentType.NARRATION)
    
    def test_preprocess_text_basic(self):
        """测试基础文本预处理"""
        text = '这是一个测试。"这是一段对话"。'
        segments = self.preprocessor.preprocess_text(text)
        
        self.assertIsInstance(segments, list)
        self.assertGreater(len(segments), 0)
        
        for segment in segments:
            self.assertIsInstance(segment, TextSegment)
            self.assertIsInstance(segment.text, str)
            self.assertIsInstance(segment.type, SegmentType)
            self.assertGreaterEqual(segment.confidence, 0.0)
            self.assertLessEqual(segment.confidence, 1.0)
    
    def test_preprocess_text_empty(self):
        """测试空文本预处理"""
        segments = self.preprocessor.preprocess_text("")
        
        # 空文本应该返回一个未知类型的片段
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].type, SegmentType.UNKNOWN)
        self.assertEqual(segments[0].text, "")
    
    def test_preprocess_text_chinese(self):
        """测试中文文本预处理"""
        text = '这是一个中文文本的测试。"这是一段中文对话"。'
        segments = self.preprocessor.preprocess_text(text)
        
        self.assertGreater(len(segments), 0)
        self.assertTrue(any('中文' in segment.text for segment in segments))
    
    def test_preprocess_text_english(self):
        """测试英文文本预处理"""
        text = 'This is an English test. "This is a dialogue."'
        segments = self.preprocessor.preprocess_text(text)
        
        self.assertGreater(len(segments), 0)
        self.assertTrue(any('English' in segment.text for segment in segments))
    
    def test_extract_features_basic(self):
        """测试基础特征提取"""
        text = "Hello World. This is a test."
        segments = [("Hello World.", SegmentType.NARRATION), ("This is a test.", SegmentType.NARRATION)]
        
        features = self.preprocessor._extract_features(text, segments)
        
        self.assertIsInstance(features, TextFeatures)
        self.assertEqual(features.char_count, len(text))
        self.assertGreater(features.word_count, 0)
        self.assertGreater(features.sentence_count, 0)
    
    def test_extract_features_dialogue_ratio(self):
        """测试对话比率计算"""
        text = "Narration. \"Dialogue.\" More narration."
        segments = [
            ("Narration.", SegmentType.NARRATION),
            ("Dialogue.", SegmentType.DIALOGUE),
            ("More narration.", SegmentType.NARRATION)
        ]
        
        features = self.preprocessor._extract_features(text, segments)
        
        self.assertEqual(features.dialogue_count, 1)
        self.assertEqual(features.paragraph_count, 3)
        self.assertAlmostEqual(features.dialogue_ratio, 1/3, places=2)
    
    def test_detect_text_type_dialogue(self):
        """测试对话类型检测"""
        text = '"Hello." "Hi there." "How are you?"'
        segments = [(text, SegmentType.DIALOGUE)]
        
        text_type = self.preprocessor._detect_text_type(text, segments)
        self.assertEqual(text_type, TextType.DIALOGUE)
    
    def test_detect_text_type_novel(self):
        """测试小说类型检测"""
        text = "第一章 这是一个很长的小说文本，有很多描述和对话。"
        segments = [(text, SegmentType.NARRATION)]
        
        text_type = self.preprocessor._detect_text_type(text, segments)
        self.assertEqual(text_type, TextType.NOVEL)
    
    def test_calculate_readability(self):
        """测试可读性计算"""
        text = "This is a simple sentence. This is another simple sentence."
        readability = self.preprocessor._calculate_readability(text)
        
        self.assertIsInstance(readability, float)
        self.assertGreaterEqual(readability, 0.0)
        self.assertLessEqual(readability, 100.0)
    
    def test_calculate_confidence_dialogue(self):
        """测试对话置信度计算"""
        # 带引号的短对话应该有高置信度
        text = '"Hello."'
        confidence = self.preprocessor._calculate_confidence(text, SegmentType.DIALOGUE)
        self.assertGreater(confidence, 0.8)
        
        # 不带引号的长文本应该有低置信度
        text = "This is a very long text without quotes that should not be considered dialogue."
        confidence = self.preprocessor._calculate_confidence(text, SegmentType.DIALOGUE)
        self.assertLess(confidence, 0.8)
    
    def test_calculate_confidence_narration(self):
        """测试旁白置信度计算"""
        # 不带引号的文本应该有高置信度
        text = "This is a narration text without quotes."
        confidence = self.preprocessor._calculate_confidence(text, SegmentType.NARRATION)
        self.assertGreater(confidence, 0.8)
        
        # 非常短的文本应该有低置信度
        text = "Hi"
        confidence = self.preprocessor._calculate_confidence(text, SegmentType.NARRATION)
        self.assertLess(confidence, 0.8)
    
    def test_preprocess_file_txt(self):
        """测试TXT文件预处理"""
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write('这是一个测试文件。"这是一段对话"。')
            temp_path = f.name
        
        try:
            segments, features = self.preprocessor.preprocess_file(temp_path)
            
            self.assertIsInstance(segments, list)
            self.assertIsInstance(features, TextFeatures)
            self.assertGreater(len(segments), 0)
            self.assertEqual(features.format_type, TextFormat.PLAIN)
            
        finally:
            os.unlink(temp_path)
    
    def test_preprocess_file_markdown(self):
        """测试Markdown文件预处理"""
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as f:
            f.write('# 标题\n\n这是一个测试。"这是一段对话"。')
            temp_path = f.name
        
        try:
            segments, features = self.preprocessor.preprocess_file(temp_path)
            
            self.assertIsInstance(segments, list)
            self.assertIsInstance(features, TextFeatures)
            self.assertEqual(features.format_type, TextFormat.MARKDOWN)
            
        finally:
            os.unlink(temp_path)
    
    def test_preprocess_file_not_found(self):
        """测试文件不存在的情况"""
        with self.assertRaises(FileNotFoundError):
            self.preprocessor.preprocess_file("nonexistent_file.txt")
    
    def test_preprocess_performance(self):
        """测试预处理性能"""
        # 创建一个较长的文本
        long_text = "这是一个测试句子。" * 1000
        
        start_time = time.time()
        segments = self.preprocessor.preprocess_text(long_text)
        end_time = time.time()
        
        processing_time = end_time - start_time
        
        # 处理时间应该在合理范围内
        self.assertLess(processing_time, 1.0)  # 1秒内完成
        
        # 应该生成了合理的分段
        self.assertGreater(len(segments), 0)
        self.assertLess(len(segments), 100)  # 不应该有太多小片段
    
    def test_get_stats(self):
        """测试统计信息"""
        # 处理一些文本来生成统计信息
        text = "Test text for statistics."
        self.preprocessor.preprocess_text(text)
        
        stats = self.preprocessor.get_stats()
        
        self.assertIsInstance(stats, dict)
        self.assertIn('total_processed', stats)
        self.assertIn('total_time', stats)
        self.assertIn('avg_time_per_char', stats)
        self.assertGreater(stats['total_processed'], 0)
        self.assertGreater(stats['total_time'], 0)
    
    def test_preprocess_batch_sequential(self):
        """测试顺序批量预处理"""
        config = PreprocessingConfig(enable_parallel_processing=False)
        processor = TextPreprocessor(config)
        
        texts = [
            "First text.",
            "Second text.",
            "Third text."
        ]
        
        results = processor.preprocess_batch(texts)
        
        self.assertEqual(len(results), 3)
        for result in results:
            self.assertIsInstance(result, list)
            self.assertGreater(len(result), 0)
    
    def test_preprocess_batch_parallel(self):
        """测试并行批量预处理"""
        texts = [
            "First text.",
            "Second text.",
            "Third text.",
            "Fourth text.",
            "Fifth text."
        ]
        
        # 由于这是异步测试，我们需要运行事件循环
        import asyncio
        results = asyncio.run(self.preprocessor.preprocess_batch(texts))
        
        self.assertEqual(len(results), 5)
        for result in results:
            self.assertIsInstance(result, list)
            self.assertGreater(len(result), 0)
    
    def test_error_handling(self):
        """测试错误处理"""
        # 测试异常情况下的处理
        with patch.object(self.preprocessor, '_clean_text', side_effect=Exception("Test error")):
            segments = self.preprocessor.preprocess_text("test text")
            
            # 应该返回一个未知类型的片段
            self.assertEqual(len(segments), 1)
            self.assertEqual(segments[0].type, SegmentType.UNKNOWN)
            self.assertIn('error', segments[0].raw_analysis)


class TestPreprocessingConfig(unittest.TestCase):
    """预处理配置测试"""
    
    def test_default_config(self):
        """测试默认配置"""
        config = PreprocessingConfig()
        
        self.assertTrue(config.remove_extra_whitespace)
        self.assertTrue(config.remove_zero_width_chars)
        self.assertTrue(config.enable_dialogue_detection)
        self.assertEqual(config.max_segment_length, 5000)
        self.assertEqual(config.max_workers, 4)
    
    def test_custom_config(self):
        """测试自定义配置"""
        config = PreprocessingConfig(
            remove_extra_whitespace=False,
            max_segment_length=1000,
            max_workers=2
        )
        
        self.assertFalse(config.remove_extra_whitespace)
        self.assertEqual(config.max_segment_length, 1000)
        self.assertEqual(config.max_workers, 2)


class TestPreprocessingConfigManager(unittest.TestCase):
    """预处理配置管理器测试"""
    
    def setUp(self):
        """测试设置"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_path = Path(self.temp_dir) / "test_config.yaml"
    
    def tearDown(self):
        """测试清理"""
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_init_without_path(self):
        """测试无路径初始化"""
        manager = PreprocessingConfigManager()
        self.assertIsNone(manager.config_path)
        self.assertIsInstance(manager.get_config(), PreprocessingConfig)
    
    def test_init_with_path(self):
        """测试带路径初始化"""
        manager = PreprocessingConfigManager(self.config_path)
        self.assertEqual(manager.config_path, self.config_path)
    
    def test_save_and_load_yaml(self):
        """测试YAML配置保存和加载"""
        manager = PreprocessingConfigManager(self.config_path)
        
        # 修改配置
        manager.update_config(
            remove_extra_whitespace=False,
            max_segment_length=1000,
            max_workers=2
        )
        
        # 保存配置
        manager.save_config()
        
        # 验证文件存在
        self.assertTrue(self.config_path.exists())
        
        # 创建新的管理器并加载配置
        new_manager = PreprocessingConfigManager(self.config_path)
        config = new_manager.get_config()
        
        self.assertFalse(config.remove_extra_whitespace)
        self.assertEqual(config.max_segment_length, 1000)
        self.assertEqual(config.max_workers, 2)
    
    def test_save_and_load_json(self):
        """测试JSON配置保存和加载"""
        json_path = Path(self.temp_dir) / "test_config.json"
        manager = PreprocessingConfigManager(json_path)
        
        # 修改配置
        manager.update_config(max_segment_length=2000)
        
        # 保存配置
        manager.save_config()
        
        # 验证文件存在
        self.assertTrue(json_path.exists())
        
        # 创建新的管理器并加载配置
        new_manager = PreprocessingConfigManager(json_path)
        config = new_manager.get_config()
        
        self.assertEqual(config.max_segment_length, 2000)
    
    def test_update_config(self):
        """测试配置更新"""
        manager = PreprocessingConfigManager()
        
        manager.update_config(
            remove_extra_whitespace=False,
            max_segment_length=1000
        )
        
        config = manager.get_config()
        self.assertFalse(config.remove_extra_whitespace)
        self.assertEqual(config.max_segment_length, 1000)
    
    def test_reset_to_default(self):
        """测试重置为默认配置"""
        manager = PreprocessingConfigManager()
        
        # 修改配置
        manager.update_config(remove_extra_whitespace=False)
        
        # 重置
        manager.reset_to_default()
        
        config = manager.get_config()
        self.assertTrue(config.remove_extra_whitespace)
    
    def test_get_config_dict(self):
        """测试获取配置字典"""
        manager = PreprocessingConfigManager()
        
        config_dict = manager.get_config_dict()
        
        self.assertIsInstance(config_dict, dict)
        self.assertIn('remove_extra_whitespace', config_dict)
        self.assertIn('max_segment_length', config_dict)
    
    def test_validate_config_valid(self):
        """测试有效配置验证"""
        manager = PreprocessingConfigManager()
        self.assertTrue(manager.validate_config())
    
    def test_validate_config_invalid(self):
        """测试无效配置验证"""
        manager = PreprocessingConfigManager()
        
        # 设置无效值
        manager.update_config(max_segment_length=-1)
        self.assertFalse(manager.validate_config())
    
    def test_unknown_config_parameter(self):
        """测试未知配置参数"""
        manager = PreprocessingConfigManager()
        
        # 应该忽略未知参数
        manager.update_config(unknown_parameter="value")
        
        # 不应该抛出异常
        config = manager.get_config()
        self.assertTrue(config.remove_extra_whitespace)  # 默认值应该保持不变


class TestUtilityFunctions(unittest.TestCase):
    """工具函数测试"""
    
    def test_create_default_config(self):
        """测试创建默认配置"""
        config = create_default_config()
        self.assertIsInstance(config, PreprocessingConfig)
        self.assertTrue(config.remove_extra_whitespace)
    
    def test_save_and_load_config_from_file(self):
        """测试从文件保存和加载配置"""
        import tempfile
        from .preprocessing_config import save_config_to_file, load_config_from_file
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            temp_path = f.name
        
        try:
            # 创建配置
            config = PreprocessingConfig(max_segment_length=3000)
            
            # 保存配置
            save_config_to_file(config, temp_path)
            
            # 加载配置
            loaded_config = load_config_from_file(temp_path)
            
            self.assertEqual(loaded_config.max_segment_length, 3000)
            
        finally:
            import os
            os.unlink(temp_path)


if __name__ == '__main__':
    # 运行测试
    unittest.main(verbosity=2)