# -*- coding: utf-8 -*-
"""
Speaker Model Tests
说话人数据模型测试
"""

import pytest
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../..")))

from backend.core.analysis.models.speaker import Speaker, VoiceCharacteristicType, GenderType, AgeGroup


class TestSpeaker:
    """Speaker模型测试类"""
    
    def test_create_basic_speaker(self):
        """测试创建基础说话人"""
        speaker = Speaker(
            name="张三"
        )
        
        assert speaker.name == "张三"
        assert speaker.gender is None
        assert speaker.age_group is None
        assert speaker.voice_characteristic is None
        assert speaker.personality is None
        assert speaker.confidence == 1.0
        assert speaker.voice_id is None
    
    def test_create_complete_speaker(self):
        """测试创建完整说话人"""
        speaker = Speaker(
            name="李四",
            gender=GenderType.MALE,
            age_group=AgeGroup.YOUNG_ADULT,
            voice_characteristic=VoiceCharacteristicType.STEADY,
            personality=["开朗", "正直"],
            confidence=0.9,
            voice_id="voice_001"
        )
        
        assert speaker.name == "李四"
        assert speaker.gender == GenderType.MALE
        assert speaker.age_group == AgeGroup.YOUNG_ADULT
        assert speaker.voice_characteristic == VoiceCharacteristicType.STEADY
        assert speaker.personality == ["开朗", "正直"]
        assert speaker.confidence == 0.9
        assert speaker.voice_id == "voice_001"
    
    def test_name_validation(self):
        """测试姓名验证"""
        # 测试空姓名
        with pytest.raises(ValueError):
            Speaker(name="")
        
        # 测试只有空格的姓名
        with pytest.raises(ValueError):
            Speaker(name="   ")
        
        # 测试姓名清理
        speaker = Speaker(name="  王五  ")
        assert speaker.name == "王五"
    
    def test_personality_validation(self):
        """测试性格特点验证"""
        # 测试空性格列表
        speaker = Speaker(name="测试", personality=[])
        assert speaker.personality is None
        
        # 测试包含空字符串的性格列表
        speaker = Speaker(
            name="测试",
            personality=["开朗", "", "正直", "   ", "开朗"]  # 包含重复和空值
        )
        assert speaker.personality == ["开朗", "正直"]
    
    def test_emotion_mapping_validation(self):
        """测试情感映射验证"""
        # 测试空情感映射
        speaker = Speaker(name="测试", emotion_mapping={})
        assert speaker.emotion_mapping is None
        
        # 测试包含空键值的情感映射
        speaker = Speaker(
            name="测试",
            emotion_mapping={
                "happy": "voice_001",
                "": "voice_002",
                "sad": "   ",
                "angry": "voice_003"
            }
        )
        expected_mapping = {
            "happy": "voice_001",
            "angry": "voice_003"
        }
        assert speaker.emotion_mapping == expected_mapping
    
    def test_confidence_validation(self):
        """测试置信度验证"""
        # 测试正常置信度
        speaker = Speaker(name="测试", confidence=0.8)
        assert speaker.confidence == 0.8
        
        # 测试超出范围的置信度
        with pytest.raises(ValueError):
            Speaker(name="测试", confidence=1.5)
        
        with pytest.raises(ValueError):
            Speaker(name="测试", confidence=-0.1)
    
    def test_get_voice_id_for_emotion(self):
        """测试根据情感获取音色ID"""
        speaker = Speaker(
            name="测试",
            voice_id="default_voice",
            emotion_mapping={
                "happy": "happy_voice",
                "sad": "sad_voice"
            }
        )
        
        # 测试有映射的情感
        assert speaker.get_voice_id_for_emotion("happy") == "happy_voice"
        assert speaker.get_voice_id_for_emotion("sad") == "sad_voice"
        
        # 测试没有映射的情感
        assert speaker.get_voice_id_for_emotion("angry") == "default_voice"
        
        # 测试空情感
        assert speaker.get_voice_id_for_emotion("") == "default_voice"
        assert speaker.get_voice_id_for_emotion(None) == "default_voice"
        
        # 测试没有情感映射的情况
        speaker_no_mapping = Speaker(name="测试", voice_id="default_voice")
        assert speaker_no_mapping.get_voice_id_for_emotion("happy") == "default_voice"
    
    def test_personality_trait_management(self):
        """测试性格特点管理"""
        speaker = Speaker(name="测试")
        
        # 测试添加性格特点
        speaker.add_personality_trait("开朗")
        assert speaker.personality == ["开朗"]
        
        # 测试添加重复性格特点
        speaker.add_personality_trait("开朗")
        assert speaker.personality == ["开朗"]
        
        # 测试添加多个性格特点
        speaker.add_personality_trait("正直")
        speaker.add_personality_trait("勇敢")
        assert speaker.personality == ["开朗", "正直", "勇敢"]
        
        # 测试添加空性格特点
        speaker.add_personality_trait("")
        speaker.add_personality_trait("   ")
        assert speaker.personality == ["开朗", "正直", "勇敢"]
        
        # 测试移除性格特点
        speaker.remove_personality_trait("正直")
        assert speaker.personality == ["开朗", "勇敢"]
        
        # 测试移除不存在的性格特点
        speaker.remove_personality_trait("不存在")
        assert speaker.personality == ["开朗", "勇敢"]
        
        # 测试移除所有性格特点
        speaker.remove_personality_trait("开朗")
        speaker.remove_personality_trait("勇敢")
        assert speaker.personality is None
    
    def test_emotion_mapping_management(self):
        """测试情感映射管理"""
        speaker = Speaker(name="测试")
        
        # 测试设置情感映射
        speaker.set_emotion_mapping("happy", "voice_001")
        assert speaker.emotion_mapping == {"happy": "voice_001"}
        
        # 测试设置多个情感映射
        speaker.set_emotion_mapping("sad", "voice_002")
        speaker.set_emotion_mapping("angry", "voice_003")
        assert speaker.emotion_mapping == {
            "happy": "voice_001",
            "sad": "voice_002",
            "angry": "voice_003"
        }
        
        # 测试覆盖已有映射
        speaker.set_emotion_mapping("happy", "voice_001_new")
        assert speaker.emotion_mapping["happy"] == "voice_001_new"
        
        # 测试设置空映射
        speaker.set_emotion_mapping("", "voice_004")
        speaker.set_emotion_mapping("calm", "")
        assert "calm" not in speaker.emotion_mapping
    
    def test_get_display_names(self):
        """测试获取显示名称"""
        speaker = Speaker(
            name="测试角色",
            gender=GenderType.FEMALE,
            age_group=AgeGroup.MIDDLE_AGED,
            voice_characteristic=VoiceCharacteristicType.GENTLE
        )
        
        assert speaker.get_gender_name() == "女"
        assert speaker.get_age_group_name() == "中年"
        assert speaker.get_voice_characteristic_name() == "温柔"
        
        # 测试空值情况
        speaker_empty = Speaker(name="测试")
        assert speaker_empty.get_gender_name() == "未知"
        assert speaker_empty.get_age_group_name() == "未知"
        assert speaker_empty.get_voice_characteristic_name() == "未知"
    
    def test_get_personality_string(self):
        """测试获取性格特点字符串"""
        # 测试有性格特点的情况
        speaker = Speaker(
            name="测试",
            personality=["开朗", "正直", "勇敢"]
        )
        assert speaker.get_personality_string() == "开朗、正直、勇敢"
        
        # 测试没有性格特点的情况
        speaker_empty = Speaker(name="测试")
        assert speaker_empty.get_personality_string() == ""
    
    def test_to_dict(self):
        """测试转换为字典"""
        speaker = Speaker(
            name="测试角色",
            gender=GenderType.MALE,
            age_group=AgeGroup.YOUNG_ADULT,
            voice_characteristic=VoiceCharacteristicType.LIVELY,
            personality=["开朗", "幽默"],
            confidence=0.85,
            voice_id="voice_001",
            emotion_mapping={"happy": "voice_001", "sad": "voice_002"},
            description="这是一个测试角色",
            role_type="主角",
            metadata={"created_by": "test"}
        )
        
        speaker_dict = speaker.to_dict()
        
        assert speaker_dict["name"] == "测试角色"
        assert speaker_dict["gender"] == "男"
        assert speaker_dict["age_group"] == "青年"
        assert speaker_dict["voice_characteristic"] == "活泼"
        assert speaker_dict["personality"] == ["开朗", "幽默"]
        assert speaker_dict["confidence"] == 0.85
        assert speaker_dict["voice_id"] == "voice_001"
        assert speaker_dict["emotion_mapping"] == {"happy": "voice_001", "sad": "voice_002"}
        assert speaker_dict["description"] == "这是一个测试角色"
        assert speaker_dict["role_type"] == "主角"
        assert speaker_dict["metadata"]["created_by"] == "test"
    
    def test_string_representation(self):
        """测试字符串表示"""
        # 测试完整信息
        speaker = Speaker(
            name="张三",
            gender=GenderType.MALE,
            age_group=AgeGroup.YOUNG_ADULT,
            voice_characteristic=VoiceCharacteristicType.STEADY,
            personality=["开朗", "正直"]
        )
        
        str_repr = str(speaker)
        assert "说话人: 张三" in str_repr
        assert "性别: 男" in str_repr
        assert "年龄: 青年" in str_repr
        assert "音色: 沉稳" in str_repr
        assert "性格: 开朗、正直" in str_repr
        
        # 测试最少信息
        speaker_minimal = Speaker(name="李四")
        str_repr = str(speaker_minimal)
        assert "说话人: 李四" in str_repr
        assert "性别:" not in str_repr
        assert "年龄:" not in str_repr
        
        repr_str = repr(speaker_minimal)
        assert "Speaker" in repr_str
        assert "李四" in repr_str
    
    def test_metadata_handling(self):
        """测试元数据处理"""
        speaker = Speaker(
            name="测试",
            metadata={
                "created_at": "2023-01-01",
                "tags": ["主角", "男性"],
                "confidence_score": 0.95
            }
        )
        
        assert speaker.metadata["created_at"] == "2023-01-01"
        assert speaker.metadata["tags"] == ["主角", "男性"]
        assert speaker.metadata["confidence_score"] == 0.95


if __name__ == "__main__":
    pytest.main([__file__, "-v"])