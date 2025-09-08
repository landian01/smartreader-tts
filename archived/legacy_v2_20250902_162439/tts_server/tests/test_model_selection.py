import pytest
import os
import json
from unittest.mock import patch, MagicMock
from typing import Any, Dict, List, Optional

# 假设 main.py 在项目根目录，tts_server/tests 在 tts_server 目录下
# 需要调整导入路径以使其在测试环境中工作
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import main # 导入 main 模块以访问其全局变量（如果需要，尽管目标是减少直接访问）
from main import select_best_model_for_new_speaker # 直接导入函数
from tts_server.core.data_models import VoiceCharacteristicType, SpeakerDetail # 导入 VoiceCharacteristicType 和 SpeakerDetail

# Mock MODELS_INFO 和 VOICE_MAP 全局变量
# 在实际运行中，这些会从文件中加载
MOCK_MODELS_INFO = {
    "男声青年沉稳": {
        "name": "男声青年沉稳",
        "language": "zh",
        "emotions": [],
        "metadata": {
            "gender": "男",
            "age_group": "青年",
            "voice_characteristic": "沉稳"
        }
    },
    "女声青年活泼": {
        "name": "女声青年活泼",
        "language": "zh",
        "emotions": [],
        "metadata": {
            "gender": "女",
            "age_group": "青年",
            "voice_characteristic": "活泼"
        }
    },
    "男声中年低沉": {
        "name": "男声中年低沉",
        "language": "zh",
        "emotions": [],
        "metadata": {
            "gender": "男",
            "age_group": "中年",
            "voice_characteristic": "低沉"
        }
    },
    "女声老年温柔": {
        "name": "女声老年温柔",
        "language": "zh",
        "emotions": [],
        "metadata": {
            "gender": "女",
            "age_group": "老年",
            "voice_characteristic": "温柔"
        }
    },
    "通用模型A": {
        "name": "通用模型A",
        "language": "zh",
        "emotions": [],
        "metadata": {
            "gender": "男",
            "age_group": "青年",
            "voice_characteristic": "活泼"
        }
    },
    "通用模型B": {
        "name": "通用模型B",
        "language": "zh",
        "emotions": [],
        "metadata": {
            "gender": "女",
            "age_group": "青年",
            "voice_characteristic": "甜美"
        }
    },
     "默认模型": {
        "name": "默认模型",
        "language": "zh",
        "emotions": [],
        "metadata": {
            "gender": "男",
            "age_group": "中年",
            "voice_characteristic": "中立"
        }
    }
}

MOCK_VOICE_MAP = {
    "default": {"model": "默认模型"},
    "general_purpose_models": ["通用模型A", "通用模型B"]
}

# 移除这些辅助变量，因为它们是 main.py 内部的，在测试中不应该直接引用
# gender_synonyms = {
#     '男': ['男性', '男子', '男人', '先生', '男孩', 'male', 'man', 'boy', 'gentleman'],
#     '女': ['女性', '女子', '女人', '女士', '小姐', '女孩', 'female', 'woman', 'girl', 'lady']
# }
# age_synonyms = {
#     '少年': ['青少年', '少年', '小孩', '孩子', '儿童', '年幼', 'child', 'kid', 'young', 'teen', 'teenage'],
#     '青年': ['年轻', '青年', '成年', '年轻人', 'youth', 'young adult', 'adult'],
#     '中年': ['中年', '壮年', '成熟', 'middle-aged', 'mature'],
#     '老年': ['老年', '年长', '长者', '老人', '老者', 'elderly', 'old', 'senior']
# }
# voice_synonyms = {
#     '温柔': ['温柔', '柔和', '轻柔', '柔美', '柔软', 'gentle', 'soft', 'tender', 'mild'],
#     '活泼': ['活泼', '开朗', '活力', '欢快', '元气', '朝气', 'lively', 'cheerful', 'energetic'],
#     '沉稳': ['沉稳', '稳重', '冷静', '沉着', '稳定', 'steady', 'calm', 'composed'],
#     '清脆': ['清脆', '清亮', '清澈', '明亮', 'clear', 'bright', 'crisp'],
#     '低沉': ['低沉', '浑厚', '深沉', '低音', 'deep', 'low', 'bass'],
#     '甜美': ['甜美', '甜蜜', '悦耳', '甜润', 'sweet', 'pleasant', 'melodious'],
#     '强势': ['强势', '霸气', '有力', '强硬', '威严', 'strong', 'powerful', 'authoritative'],
#     '成熟': ['成熟', '稳健', '老练', 'mature', 'experienced'],
#     '青涩': ['青涩', '稚嫩', '年轻', '稚气', 'young', 'immature', 'naive']
# }
# voice_similarity_groups = [
#     ["活泼"],
#     ["温柔", "甜美"],
#     ["沉稳", "成熟"],
#     ["清脆"],
#     ["低沉"],
#     ["强势"],
#     ["青涩"]
# ]

# 移除调试函数，不再需要
# def debug_normalize_text(text: Any, synonyms: Dict[str, List[str]]) -> str:
#     if text is None:
#         return ''
#     if hasattr(text, 'value'):
#         text = text.value
#     if isinstance(text, list) and text:
#         text = text[0]
#     text = str(text).strip().lower()
#     for standard, syn_list in synonyms.items():
#         if text in [s.lower() for s in syn_list] or text == standard.lower():
#             return standard
#     return text

# def debug_get_match_score(model_meta, target_gender, target_age_group, target_voice_char):
#     if not isinstance(model_meta, dict) or "metadata" not in model_meta:
#         return 0
        
#     metadata = model_meta["metadata"]
#     voice_char_field = 'voice_characteristic' if 'voice_characteristic' in metadata else 'voice_characteristics'
    
#     model_gender = debug_normalize_text(metadata.get('gender', ''), gender_synonyms)
#     model_age_group = debug_normalize_text(metadata.get('age_group', ''), age_synonyms)
#     model_voice_char = debug_normalize_text(metadata.get(voice_char_field, ''), voice_synonyms)
    
#     score = 0
    
#     if target_gender:
#         if model_gender == target_gender:
#             score += 100
        
#     if target_age_group:
#         if model_age_group == target_age_group:
#             score += 50
        
#     if target_voice_char and model_voice_char:
#         if target_voice_char == model_voice_char:
#             score += 30
#         else:
#             for group in voice_similarity_groups:
#                 if target_voice_char in group and model_voice_char in group:
#                     score += 20
#                     break
                    
#             if score == 0 or (score > 0 and score < 20):
#                 score += 5
        
#     return score

@pytest.mark.asyncio
@patch('main.save_voice_map') # 模拟 save_voice_map 函数
@patch('main.random.choice', side_effect=lambda x: x[0] if x else None) # 确保每次都选择列表的第一个，便于测试
async def test_select_best_model_for_new_speaker(mock_random_choice, mock_save_voice_map):
    # 不再直接设置 main.MODELS_INFO 和 main.VOICE_MAP
    # 而是将 MOCK_MODELS_INFO 和 MOCK_VOICE_MAP 的副本直接传入函数

    # 测试完美匹配
    speaker_name = "关兴"
    llm_speaker_info = SpeakerDetail(name="关兴", gender="男", age_group="青年", voice_characteristic=VoiceCharacteristicType.STEADY, personality=[], confidence=1.0)
    
    print(f"\n--- 测试 '{speaker_name}' --- ")
    print(f"LLM Speaker Info: {llm_speaker_info}")

    # 移除手动计算预期模型得分的调试代码，因为 now select_best_model_for_new_speaker is pure function
    # 提取目标属性
    # target_gender = debug_normalize_text(llm_speaker_info.gender, gender_synonyms)
    # target_age_group = debug_normalize_text(llm_speaker_info.age_group, age_synonyms)
    # target_voice_char = debug_normalize_text(llm_speaker_info.voice_characteristic, voice_synonyms)

    # print(f"Target Normalized: Gender={target_gender}, Age={target_age_group}, VoiceChar={target_voice_char}")

    # for model_name, model_meta in main.MODELS_INFO.items():
    #     score = debug_get_match_score(model_meta, target_gender, target_age_group, target_voice_char)
    #     print(f"Model '{model_name}' score: {score}")

    # 将 MOCK 数据作为参数传入函数
    test_voice_map = MOCK_VOICE_MAP.copy() # 确保传入副本，而不是期望函数修改它
    selected_model = await select_best_model_for_new_speaker(speaker_name, llm_speaker_info, MOCK_MODELS_INFO, test_voice_map)
    
    print(f"Selected Model: {selected_model}")
    assert selected_model == "男声青年沉稳"
    # 移除关于 voice_map 修改的断言，因为 select_best_model_for_new_speaker 不应修改 voice_map
    # assert test_voice_map[speaker_name]["model"] == "男声青年沉稳"
    # 移除 save_voice_map 的 mock 断言，因为此函数不直接调用 save_voice_map
    # mock_save_voice_map.assert_called_once_with(test_voice_map)
    mock_save_voice_map.reset_mock() # 重置 mock 调用计数

    # 测试部分匹配 - 性别和年龄匹配，音色特点不完全匹配但相似
    speaker_name = "新青年女"
    llm_speaker_info = SpeakerDetail(name="新青年女", gender="女", age_group="青年", voice_characteristic=VoiceCharacteristicType.GENTLE, personality=[], confidence=1.0) # 温柔
    selected_model = await select_best_model_for_new_speaker(speaker_name, llm_speaker_info, MOCK_MODELS_INFO, test_voice_map)
    assert selected_model == "通用模型B"
    # 移除关于 voice_map 修改的断言
    # assert test_voice_map[speaker_name]["model"] == "女声青年活泼"
    # 移除 save_voice_map 的 mock 断言
    # mock_save_voice_map.assert_called_once_with(test_voice_map)
    mock_save_voice_map.reset_mock()

    # 测试没有匹配，回退到通用模型 (通用模型A)
    speaker_name = "未知角色"
    llm_speaker_info = SpeakerDetail(name="未知角色", gender="无", age_group="无", voice_characteristic=VoiceCharacteristicType.UNKNOWN, personality=[], confidence=1.0)
    selected_model = await select_best_model_for_new_speaker(speaker_name, llm_speaker_info, MOCK_MODELS_INFO, test_voice_map)
    assert selected_model == "通用模型A"
    # 移除关于 voice_map 修改的断言
    # assert test_voice_map[speaker_name]["model"] == "通用模型A"
    # 移除 save_voice_map 的 mock 断言
    # mock_save_voice_map.assert_called_once_with(test_voice_map)
    mock_save_voice_map.reset_mock()

    # 测试没有匹配，没有通用模型，回退到默认模型
    # 临时修改 VOICE_MAP，移除 general_purpose_models
    original_voice_map = test_voice_map.copy() # 保存原始 VOICE_MAP
    test_voice_map = {"default": {"model": "默认模型"}}
    
    # 创建一个只包含默认模型的临时 models_info
    temp_models_info_only_default = {
        "默认模型": MOCK_MODELS_INFO["默认模型"]
    }

    speaker_name = "另一个未知角色"
    llm_speaker_info = SpeakerDetail(name="另一个未知角色", gender="无", age_group="无", voice_characteristic=VoiceCharacteristicType.UNKNOWN, personality=[], confidence=1.0)
    selected_model = await select_best_model_for_new_speaker(speaker_name, llm_speaker_info, temp_models_info_only_default, test_voice_map)
    assert selected_model == "默认模型"
    # 移除关于 voice_map 修改的断言
    # assert test_voice_map[speaker_name]["model"] == "默认模型"
    # 移除 save_voice_map 的 mock 断言
    # mock_save_voice_map.assert_called_once_with(test_voice_map)
    mock_save_voice_map.reset_mock()
    test_voice_map = original_voice_map # 恢复原始 VOICE_MAP

    # 测试 llm_speaker_info 为 None
    speaker_name = "无信息角色"
    llm_speaker_info = None
    selected_model = await select_best_model_for_new_speaker(speaker_name, llm_speaker_info, MOCK_MODELS_INFO, test_voice_map)
    assert selected_model == "通用模型A"
    # 移除关于 voice_map 修改的断言
    # assert test_voice_map[speaker_name]["model"] == "通用模型A"
    # 移除 save_voice_map 的 mock 断言
    # mock_save_voice_map.assert_called_once_with(test_voice_map)
    mock_save_voice_map.reset_mock()
    
    # 测试 llm_speaker_info 缺少关键字段
    speaker_name = "部分信息角色"
    llm_speaker_info = SpeakerDetail(name="部分信息角色", gender="男", age_group=None, voice_characteristic=None, personality=[], confidence=1.0)
    selected_model = await select_best_model_for_new_speaker(speaker_name, llm_speaker_info, MOCK_MODELS_INFO, test_voice_map)
    assert selected_model == "男声青年沉稳" 
    # 移除关于 voice_map 修改的断言
    # assert test_voice_map[speaker_name]["model"] == "男声青年沉稳"
    # 移除 save_voice_map 的 mock 断言
    # mock_save_voice_map.assert_called_once_with(test_voice_map)
    mock_save_voice_map.reset_mock() 