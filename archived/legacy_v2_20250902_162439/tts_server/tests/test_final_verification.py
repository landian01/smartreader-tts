#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
端到端最终验证测试
模拟用户实际使用场景，验证"关兴摊手笑道"问题的完全修复
"""

import os
import sys
import asyncio

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from tts_server.core.analysis_coordinator import AnalysisCoordinator
from tts_server.core.analysis_strategies import AnalysisStrategy, AnalysisMode


async def test_user_scenario():
    """测试用户实际场景：原问题文本"""
    
    print("端到端测试：用户实际场景")
    print("=" * 60)
    
    # 用户的原始输入文本（问题文本）
    user_text = '关兴却跟没看见似的继续说道："此战我军大获全胜，你们吕大都督绝对不会善罢甘休，肯定还会调兵过来讨伐我的，与其让十二虎臣过来，貌似让你们三位再次领兵对我更有利。"'
    
    print(f"用户输入文本: {user_text}")
    print()
    
    try:
        # 创建分析协调器（模拟实际系统）
        coordinator = AnalysisCoordinator()
        
        print("开始分析...")
        result = await coordinator.analyze_text(user_text, strategy=AnalysisStrategy.AUTO, mode=AnalysisMode.SINGLE_SEGMENT)
        
        print(f"分析完成:")
        print(f"  策略: {result.analysis_metadata.get('strategy_used', 'unknown')}")
        print(f"  片段数: {len(result.segments)}")
        print(f"  成功率: {result.analysis_metadata.get('success_rate', 0)}")
        print()
        
        print("详细结果:")
        correct_results = 0
        total_checks = 0
        
        for i, segment in enumerate(result.segments):
            segment_type = segment.type.value if hasattr(segment.type, 'value') else str(segment.type)
            speaker = segment.speaker if segment.speaker else 'None'
            emotion = segment.emotion.value if hasattr(segment.emotion, 'value') else str(segment.emotion)
            
            print(f"  {i+1}. [{segment_type}] 说话人='{speaker}' 情感='{emotion}'")
            print(f"      文本: {segment.text}")
            
            total_checks += 1
            
            # 验证预期结果
            if '关兴却跟没看见似的继续说道：' in segment.text:
                # 这应该是旁白片段
                if segment_type == 'narration' and speaker == 'None':
                    print(f"      [通过] 旁白片段正确识别")
                    correct_results += 1
                else:
                    print(f"      [失败] 旁白片段错误: type={segment_type}, speaker={speaker}")
                    
            elif '此战我军大获全胜' in segment.text:
                # 这应该是对话片段，说话人应该是"关兴"
                if segment_type == 'dialogue' and speaker == '关兴':
                    print(f"      [通过] 对话片段正确: 说话人='关兴'")
                    correct_results += 1
                else:
                    print(f"      [失败] 对话片段错误: type={segment_type}, speaker={speaker}")
                    print(f"               应该是: type=dialogue, speaker=关兴")
            print()
        
        # 最终验证
        print("=" * 60)
        print(f"验证结果: {correct_results}/{total_checks}")
        
        success = False
        if correct_results >= total_checks:
            print("[SUCCESS] 用户问题完全修复！")
            print(f"      [通过] 旁白正确识别为旁白")
            print(f"      [通过] 对话正确识别说话人为'关兴'")  
            print(f"      [通过] 系统不再识别'关兴摊手'等错误说话人")
            success = True
        else:
            print("[FAILED] 用户问题未完全修复")
            
        return success
        
    except Exception as e:
        print(f"测试执行异常: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_complex_scenarios():
    """测试复杂场景"""
    print("\n" + "=" * 60)
    print("复杂场景测试")
    
    test_cases = [
        {
            'name': 'dn结构（对话+旁白）',
            'text': '"好的，我明白了。"张承点了点头。'
        },
        {
            'name': 'ndn结构（旁白+对话+旁白）', 
            'text': '关羽皱了皱眉，说道："这样不合适。"然后转身离开。'
        },
        {
            'name': '纯对话（需要上下文推断）',
            'text': '"确实如此，我们需要更多准备。"'
        }
    ]
    
    coordinator = AnalysisCoordinator()
    
    for case in test_cases:
        print(f"\n{case['name']}:")
        print(f"输入: {case['text']}")
        
        try:
            result = await coordinator.analyze_text(case['text'], strategy=AnalysisStrategy.AUTO)
            print(f"片段数: {len(result.segments)}")
            for i, seg in enumerate(result.segments):
                segment_type = seg.type.value if hasattr(seg.type, 'value') else str(seg.type)
                speaker = seg.speaker if seg.speaker else 'None'
                print(f"  {i+1}. [{segment_type}] '{speaker}' - {seg.text[:40]}...")
        except Exception as e:
            print(f"分析失败: {e}")


if __name__ == "__main__":
    async def main():
        result1 = await test_user_scenario()
        await test_complex_scenarios()
        
        print("\n" + "=" * 60)
        if result1:
            print("[SUCCESS] 用户问题完全修复！")
            print("系统现在能正确处理nd结构，从前文旁白提取说话人。")
            return 0
        else:
            print("[FAILED] 最终测试失败，还需要进一步优化。")
            return 1
    
    sys.exit(asyncio.run(main()))