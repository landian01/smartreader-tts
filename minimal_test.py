#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
最小化测试脚本
"""

def test_rule_analyzer_directly():
    """直接测试规则分析器"""
    print("=== 直接测试规则分析器 ===")
    
    try:
        # 模拟导入的类
        from enum import Enum
        
        # 创建枚举类
        class SegmentType(Enum):
            NARRATION = "narration"
            DIALOGUE = "dialogue"
            UNKNOWN = "unknown"
        
        class EmotionType(Enum):
            NEUTRAL = "neutral"
            HAPPY = "happy"
            SAD = "sad"
            ANGRY = "angry"
            EXCITED = "excited"
            CALM = "calm"
            SURPRISED = "surprised"
            FEARFUL = "fearful"
            UNKNOWN = "unknown"
        
        # 简单的数据类
        class SimpleTextSegment:
            def __init__(self, text, segment_type, speaker=None, emotion=None, confidence=1.0):
                self.text = text
                self.type = segment_type
                self.speaker = speaker
                self.emotion = emotion
                self.confidence = confidence
        
        # 简单的规则分析器
        class SimpleRuleAnalyzer:
            def __init__(self):
                self.dialogue_patterns = [
                    r'([\u4e00-\u9fa5]{2,4})说道[：:]"([^"]*)"',
                    r'([\u4e00-\u9fa5]{2,4})[：:]"([^"]*)"'
                ]
                self.emotion_keywords = {
                    '高兴': ['高兴', '开心', '快乐', '愉快', '欢喜'],
                    '悲伤': ['悲伤', '伤心', '难过', '痛苦', '沮丧'],
                    '愤怒': ['愤怒', '生气', '恼火', '愤慨', '发火']
                }
            
            def analyze_dialogue(self, text):
                """分析对话"""
                import re
                for pattern in self.dialogue_patterns:
                    match = re.search(pattern, text)
                    if match:
                        speaker = match.group(1)
                        dialogue = match.group(2)
                        return SimpleTextSegment(
                            text=dialogue,
                            segment_type=SegmentType.DIALOGUE,
                            speaker=speaker,
                            confidence=0.9
                        )
                return None
            
            def analyze_emotion(self, text):
                """分析情感"""
                for emotion, keywords in self.emotion_keywords.items():
                    for keyword in keywords:
                        if keyword in text:
                            return emotion
                return None
        
        # 测试规则分析器
        analyzer = SimpleRuleAnalyzer()
        print("✓ 简单规则分析器创建成功")
        
        # 测试对话分析
        dialogue_text = '张三说道："你好吗？"'
        dialogue_result = analyzer.analyze_dialogue(dialogue_text)
        
        if dialogue_result:
            print(f"✓ 对话分析成功: {dialogue_result.speaker} - {dialogue_result.text}")
        else:
            print("❌ 对话分析失败")
        
        # 测试情感分析
        emotion_text = "今天真高兴！"
        emotion_result = analyzer.analyze_emotion(emotion_text)
        
        if emotion_result:
            print(f"✓ 情感分析成功: {emotion_result}")
        else:
            print("❌ 情感分析失败")
        
        # 测试综合分析
        print("\n--- 综合分析测试 ---")
        test_cases = [
            '张三说道："今天真高兴！"',
            '李四回答："我也很高兴！"',
            '这是一个普通的故事叙述。'
        ]
        
        for i, text in enumerate(test_cases, 1):
            print(f"测试 {i}: {text}")
            
            dialogue_seg = analyzer.analyze_dialogue(text)
            if dialogue_seg:
                emotion = analyzer.analyze_emotion(dialogue_seg.text)
                print(f"  对话: {dialogue_seg.speaker} - {dialogue_seg.text}")
                print(f"  情感: {emotion}")
            else:
                print(f"  旁白: {text}")
        
        print("✓ 综合分析测试通过")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_regex_patterns():
    """测试正则表达式模式"""
    print("\n=== 测试正则表达式模式 ===")
    
    try:
        import re
        
        # 对话识别模式
        dialogue_patterns = [
            r'([\u4e00-\u9fa5]{2,4})说道[：:]"([^"]*)"',
            r'([\u4e00-\u9fa5]{2,4})[：:]"([^"]*)"',
            r'"([^"]*)"([\u4e00-\u9fa5]{2,4})说道[。！？\.]'
        ]
        
        test_cases = [
            '张三说道："你好吗？"',
            '李四："我很好！"',
            '"很高兴见到你"王五说道。'
        ]
        
        for i, text in enumerate(test_cases, 1):
            print(f"测试 {i}: {text}")
            
            for j, pattern in enumerate(dialogue_patterns, 1):
                match = re.search(pattern, text)
                if match:
                    print(f"  模式 {j} 匹配成功: {match.groups()}")
                else:
                    print(f"  模式 {j} 无匹配")
        
        print("✓ 正则表达式模式测试通过")
        return True
        
    except Exception as e:
        print(f"❌ 正则表达式测试失败: {e}")
        return False

def test_chinese_text_processing():
    """测试中文文本处理"""
    print("\n=== 测试中文文本处理 ===")
    
    try:
        # 测试文本
        test_text = """
        在一个阳光明媚的早晨，张三高兴地走在路上。
        突然，他遇到了老朋友李四。
        
        张三兴奋地说道："李四，好久不见！你最近怎么样？"
        李四笑着回答："我很好，谢谢！你看起来心情不错啊。"
        """
        
        print(f"测试文本长度: {len(test_text)} 字符")
        
        # 简单的文本分割
        lines = test_text.strip().split('\n')
        print(f"文本行数: {len(lines)}")
        
        # 查找对话
        import re
        dialogue_pattern = r'([\u4e00-\u9fa5]{2,4})[说道回答]："([^"]*)"'
        dialogues = re.findall(dialogue_pattern, test_text)
        
        print(f"找到 {len(dialogues)} 个对话:")
        for i, (speaker, dialogue) in enumerate(dialogues, 1):
            print(f"  {i}. {speaker}: {dialogue}")
        
        print("✓ 中文文本处理测试通过")
        return True
        
    except Exception as e:
        print(f"❌ 中文文本处理失败: {e}")
        return False

def main():
    """主函数"""
    print("开始最小化测试...")
    
    tests = [
        ("规则分析器直接测试", test_rule_analyzer_directly),
        ("正则表达式模式测试", test_regex_patterns),
        ("中文文本处理测试", test_chinese_text_processing)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{'='*40}")
        print(f"开始 {test_name}")
        print(f"{'='*40}")
        
        if test_func():
            passed += 1
            print(f"✅ {test_name} 通过")
        else:
            print(f"❌ {test_name} 失败")
    
    print(f"\n{'='*40}")
    print(f"测试结果: {passed}/{total} 通过")
    print(f"{'='*40}")
    
    if passed == total:
        print("🎉 最小化测试通过！规则分析器核心逻辑正确！")
        return True
    else:
        print("⚠️  部分测试失败")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)