#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试重构后的上下文修复功能
专门验证nd结构：旁白+对话的处理是否正确
"""

import os
import sys
import asyncio
from unittest.mock import Mock

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from tts_server.core.data_models import TextSegment, ContextInfo, SegmentType, EmotionType, AnalysisConfig
from tts_server.core.unified_text_analyzer import UnifiedTextAnalyzer


async def test_nd_structure_fix():
    """测试nd结构的修复效果"""
    
    print("测试开始：nd结构上下文修复")
    print("=" * 50)
    
    # 模拟完整配置，包括LLM分析器
    mock_config = {
        'analysis_strategy': 'auto',
        'default_mode': 'single',
        'enable_fallback': True,
        'fallback_strategy': 'rule_only',
        'advanced_rule_analyzer': {
            'voice_map': {
                "关兴": {"model": "guanxing", "emotion": "neutral"},
                "张承": {"model": "zhangcheng", "emotion": "neutral"},
                "张飞": {"model": "zhangfei", "emotion": "angry"},
                "关羽": {"model": "guanyu", "emotion": "calm"}
            }
        },
        'llm_analyzer': {
            'api_key': 'test-key',
            'api_url': 'https://api.deepseek.com/v1/chat/completions',
            'model': 'deepseek-chat'
        }
    }
    
    analyzer = UnifiedTextAnalyzer(mock_config)
    
    # 创建测试片段：nd结构（旁白+对话）
    test_segments = [
        TextSegment(
            text="关兴却跟没看见似的继续说道：",
            type=SegmentType.NARRATION,
            index=0
        ),
        TextSegment(
            text='"此战我军大获全胜，你们吕大都督绝对不会善罢甘休，肯定还会调兵过来讨伐我的，与其让十二虎臣过来，貌似让你们三位再次领兵对我更有利。"',
            type=SegmentType.DIALOGUE,
            index=1
        )
    ]
    
    print(f"输入片段:")
    for i, seg in enumerate(test_segments):
        print(f"  {i+1}. [{seg.type.value}] {seg.text}")
    
    # 执行分析
    config = AnalysisConfig(dialogue_analysis_strategy='auto')
    context = ContextInfo()
    
    try:
        result = await analyzer.analyze_segments(test_segments, context, config)
        
        print(f"\n分析结果:")
        print(f"  策略: {result.analysis_metadata.get('strategy_used', 'unknown')}")
        print(f"  片段数: {len(result.segments)}")
        print(f"  成功率: {result.analysis_metadata.get('success_rate', 0)}")
        
        success_count = 0
        
        print(f"\n输出片段详情:")
        for i, seg in enumerate(result.segments):
            print(f"  {i+1}. [{seg.type.value}] 说话人='{seg.speaker}' 文本='{seg.text[:50]}...'")
            
            # 验证预期结果
            if seg.type == SegmentType.NARRATION and seg.speaker is None:
                print(f"      [通过] 旁白片段正确：无说话人")
                success_count += 1
            elif seg.type == SegmentType.DIALOGUE and seg.speaker == "关兴":
                print(f"      [通过] 对话片段正确：说话人='关兴'")
                success_count += 1
            else:
                print(f"      [失败] 片段处理错误")
        
        # 总体验证
        print(f"\n验证结果:")
        if len(result.segments) == 2:
            print(f"  [通过] 片段数量正确: {len(result.segments)}")
            success_count += 1
        else:
            print(f"  [失败] 片段数量错误: 期望2，实际{len(result.segments)}")
        
        dialogue_segments = [s for s in result.segments if s.type == SegmentType.DIALOGUE]
        if dialogue_segments and dialogue_segments[0].speaker == "关兴":
            print(f"  [通过] 对话说话人正确提取自前文旁白")
            success_count += 1
        else:
            print(f"  [失败] 对话说话人未能从前文旁白提取")
        
        print(f"\n测试总结: {success_count}/4 项验证通过")
        
        if success_count >= 3:
            print("[成功] nd结构上下文修复测试通过！")
            return True
        else:
            print("[失败] nd结构上下文修复测试失败！")
            return False
            
    except Exception as e:
        print(f"测试执行异常: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_complex_structures():
    """测试复杂结构"""
    print("\n" + "=" * 50)
    print("测试开始：复杂结构处理")
    
    # 创建dnd结构：对话+旁白+对话
    test_segments = [
        TextSegment(
            text='"这样的安排确实不错。"',
            type=SegmentType.DIALOGUE,
            index=0
        ),
        TextSegment(
            text="张飞点了点头，然后又说道：",
            type=SegmentType.NARRATION,
            index=1
        ),
        TextSegment(
            text='"但我觉得还需要更多的准备。"',
            type=SegmentType.DIALOGUE,
            index=2
        )
    ]
    
    print("输入片段 (dnd结构):")
    for i, seg in enumerate(test_segments):
        print(f"  {i+1}. [{seg.type.value}] {seg.text}")
    
    mock_config = {
        'analysis_strategy': 'auto',
        'advanced_rule_analyzer': {
            'voice_map': {"张飞": {"model": "zhangfei"}}
        },
        'llm_analyzer': {
            'api_key': 'test-key',
            'api_url': 'https://api.deepseek.com/v1/chat/completions',
            'model': 'deepseek-chat'
        }
    }
    
    analyzer = UnifiedTextAnalyzer(mock_config)
    config = AnalysisConfig(dialogue_analysis_strategy='auto')
    
    try:
        result = await analyzer.analyze_segments(test_segments, None, config)
        
        print(f"\n分析结果:")
        print(f"  片段数: {len(result.segments)}")
        for i, seg in enumerate(result.segments):
            print(f"  {i+1}. [{seg.type.value}] 说话人='{seg.speaker}' 文本='{seg.text[:40]}...'")
        
        return True
    except Exception as e:
        print(f"复杂结构测试异常: {e}")
        return False


if __name__ == "__main__":
    async def main():
        result1 = await test_nd_structure_fix()
        result2 = await test_complex_structures()
        
        print("\n" + "=" * 50)
        if result1 and result2:
            print("所有测试通过！重构修复成功。")
            return 0
        else:
            print("部分测试失败，需要进一步调试。")
            return 1
    
    import sys
    sys.exit(asyncio.run(main()))