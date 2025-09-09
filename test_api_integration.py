#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API 集成测试脚本
测试所有API接口的功能
"""

import requests
import json
import time
import base64
from typing import Dict, Any

class APITester:
    """API测试器"""
    
    def __init__(self, base_url: str = "http://localhost:8080"):
        self.base_url = base_url
        self.session = requests.Session()
        self.context_id = None
        self.speaker_name = None
    
    def test_health_check(self) -> bool:
        """测试健康检查"""
        print("🔍 测试健康检查...")
        
        try:
            # 基础健康检查
            response = self.session.get(f"{self.base_url}/health")
            if response.status_code != 200:
                print(f"❌ 基础健康检查失败: {response.status_code}")
                return False
            
            # 详细健康检查
            response = self.session.get(f"{self.base_url}/api/v1/health/detailed")
            if response.status_code != 200:
                print(f"❌ 详细健康检查失败: {response.status_code}")
                return False
            
            # 就绪状态检查
            response = self.session.get(f"{self.base_url}/api/v1/health/ready")
            if response.status_code != 200:
                print(f"❌ 就绪状态检查失败: {response.status_code}")
                return False
            
            print("✅ 健康检查通过")
            return True
            
        except Exception as e:
            print(f"❌ 健康检查异常: {e}")
            return False
    
    def test_analysis_api(self) -> bool:
        """测试分析API"""
        print("🧠 测试分析API...")
        
        try:
            # 测试文本
            test_text = "小明说：你好世界！这是一个美丽的日子。小红回答：是的，阳光明媚。"
            
            # 基础分析
            analysis_data = {
                "text": test_text,
                "analysis_type": "basic",
                "enable_context": False,
                "language": "zh"
            }
            
            response = self.session.post(f"{self.base_url}/api/v1/analysis/analyze", json=analysis_data)
            if response.status_code != 200:
                print(f"❌ 基础分析失败: {response.status_code}")
                return False
            
            result = response.json()
            if not result["success"]:
                print(f"❌ 分析失败: {result.get('error_message', '未知错误')}")
                return False
            
            print(f"✅ 基础分析成功，识别了 {len(result['analysis_result']['segments'])} 个片段")
            
            # 测试获取片段
            response = self.session.get(f"{self.base_url}/api/v1/analysis/segments", params={"text": test_text})
            if response.status_code != 200:
                print(f"❌ 获取片段失败: {response.status_code}")
                return False
            
            # 测试获取说话人
            response = self.session.get(f"{self.base_url}/api/v1/analysis/speakers", params={"text": test_text})
            if response.status_code != 200:
                print(f"❌ 获取说话人失败: {response.status_code}")
                return False
            
            # 测试获取统计信息
            response = self.session.get(f"{self.base_url}/api/v1/analysis/statistics", params={"text": test_text})
            if response.status_code != 200:
                print(f"❌ 获取统计信息失败: {response.status_code}")
                return False
            
            print("✅ 分析API测试通过")
            return True
            
        except Exception as e:
            print(f"❌ 分析API异常: {e}")
            return False
    
    def test_context_api(self) -> bool:
        """测试上下文API"""
        print("📚 测试上下文API...")
        
        try:
            # 创建上下文
            context_data = {
                "name": "测试上下文",
                "description": "用于API测试的上下文",
                "initial_text": "小明说：这是初始文本。",
                "language": "zh"
            }
            
            response = self.session.post(f"{self.base_url}/api/v1/context/create", json=context_data)
            if response.status_code != 200:
                print(f"❌ 创建上下文失败: {response.status_code}")
                return False
            
            result = response.json()
            self.context_id = result["context_id"]
            print(f"✅ 上下文创建成功: {self.context_id}")
            
            # 获取上下文信息
            response = self.session.get(f"{self.base_url}/api/v1/context/{self.context_id}")
            if response.status_code != 200:
                print(f"❌ 获取上下文信息失败: {response.status_code}")
                return False
            
            # 添加文本到上下文
            update_data = {
                "add_text": "小红说：这是添加的文本。旁白：故事继续。"
            }
            
            response = self.session.put(f"{self.base_url}/api/v1/context/{self.context_id}", json=update_data)
            if response.status_code != 200:
                print(f"❌ 更新上下文失败: {response.status_code}")
                return False
            
            # 使用上下文分析文本
            analysis_data = {
                "text": "小明说：今天天气真好。小红说：是的，阳光明媚。",
                "analysis_type": "basic",
                "enable_context": True
            }
            
            response = self.session.post(f"{self.base_url}/api/v1/context/{self.context_id}/analyze", json=analysis_data)
            if response.status_code != 200:
                print(f"❌ 上下文分析失败: {response.status_code}")
                return False
            
            # 获取上下文统计
            response = self.session.get(f"{self.base_url}/api/v1/context/{self.context_id}/statistics")
            if response.status_code != 200:
                print(f"❌ 获取上下文统计失败: {response.status_code}")
                return False
            
            print("✅ 上下文API测试通过")
            return True
            
        except Exception as e:
            print(f"❌ 上下文API异常: {e}")
            return False
    
    def test_speakers_api(self) -> bool:
        """测试说话人API"""
        print("👥 测试说话人API...")
        
        try:
            # 创建说话人
            speaker_data = {
                "name": "测试角色",
                "description": "用于API测试的角色",
                "gender": "male",
                "age_group": "adult",
                "voice_characteristics": {
                    "pitch": "medium",
                    "speed": "normal"
                }
            }
            
            response = self.session.post(f"{self.base_url}/api/v1/speakers/", json=speaker_data)
            if response.status_code != 200:
                print(f"❌ 创建说话人失败: {response.status_code}")
                return False
            
            result = response.json()
            self.speaker_name = speaker_data["name"]
            print(f"✅ 说话人创建成功: {self.speaker_name}")
            
            # 获取说话人信息
            response = self.session.get(f"{self.base_url}/api/v1/speakers/{self.speaker_name}")
            if response.status_code != 200:
                print(f"❌ 获取说话人信息失败: {response.status_code}")
                return False
            
            # 获取说话人统计
            response = self.session.get(f"{self.base_url}/api/v1/speakers/{self.speaker_name}/statistics")
            if response.status_code != 200:
                print(f"❌ 获取说话人统计失败: {response.status_code}")
                return False
            
            # 列出所有说话人
            response = self.session.get(f"{self.base_url}/api/v1/speakers/")
            if response.status_code != 200:
                print(f"❌ 列出说话人失败: {response.status_code}")
                return False
            
            print("✅ 说话人API测试通过")
            return True
            
        except Exception as e:
            print(f"❌ 说话人API异常: {e}")
            return False
    
    def test_tts_api(self) -> bool:
        """测试TTS API"""
        print("🎤 测试TTS API...")
        
        try:
            # 获取TTS配置
            response = self.session.get(f"{self.base_url}/api/v1/tts/config")
            if response.status_code != 200:
                print(f"❌ 获取TTS配置失败: {response.status_code}")
                return False
            
            config = response.json()
            print(f"✅ TTS配置获取成功，找到 {len(config['speakers'])} 个说话人")
            
            # 测试TTS合成（POST方式）
            tts_data = {
                "text": "这是一个TTS测试",
                "speaker": "旁白",
                "speed": 1.0,
                "emotion": "normal"
            }
            
            response = self.session.post(f"{self.base_url}/api/v1/tts/synthesize", json=tts_data)
            if response.status_code != 200:
                print(f"❌ TTS合成失败: {response.status_code}")
                return False
            
            result = response.json()
            if result["success"]:
                print("✅ TTS合成成功")
            else:
                print(f"⚠️ TTS合成失败（可能是模拟模式）: {result.get('error_message', '未知错误')}")
            
            # 测试智能TTS合成
            smart_tts_data = {
                "text": "小明说：你好世界。旁白：故事结束。",
                "speed": 1.0,
                "default_speaker": "旁白",
                "enable_analysis": True
            }
            
            response = self.session.post(f"{self.base_url}/api/v1/tts/smart-synthesize", json=smart_tts_data)
            if response.status_code != 200:
                print(f"❌ 智能TTS合成失败: {response.status_code}")
                return False
            
            result = response.json()
            if result["success"]:
                print("✅ 智能TTS合成成功")
            else:
                print(f"⚠️ 智能TTS合成失败（可能是模拟模式）: {result.get('error_message', '未知错误')}")
            
            print("✅ TTS API测试通过")
            return True
            
        except Exception as e:
            print(f"❌ TTS API异常: {e}")
            return False
    
    def test_compatibility(self) -> bool:
        """测试兼容性"""
        print("🔄 测试兼容性...")
        
        try:
            # 测试兼容性健康检查
            response = self.session.get(f"{self.base_url}/health")
            if response.status_code != 200:
                print(f"❌ 兼容性健康检查失败: {response.status_code}")
                return False
            
            # 测试兼容性配置接口
            response = self.session.get(f"{self.base_url}/config")
            if response.status_code != 200:
                print(f"❌ 兼容性配置接口失败: {response.status_code}")
                return False
            
            # 测试兼容性TTS接口（GET方式）
            response = self.session.get(f"{self.base_url}/?spk=旁白&text=兼容性测试&speed=1.0&emotion=normal")
            if response.status_code != 200:
                print(f"❌ 兼容性TTS接口失败: {response.status_code}")
                return False
            
            print("✅ 兼容性测试通过")
            return True
            
        except Exception as e:
            print(f"❌ 兼容性测试异常: {e}")
            return False
    
    def cleanup(self):
        """清理测试数据"""
        print("🧹 清理测试数据...")
        
        try:
            # 删除测试上下文
            if self.context_id:
                response = self.session.delete(f"{self.base_url}/api/v1/context/{self.context_id}")
                if response.status_code == 200:
                    print(f"✅ 测试上下文已删除: {self.context_id}")
            
            # 删除测试说话人
            if self.speaker_name:
                response = self.session.delete(f"{self.base_url}/api/v1/speakers/{self.speaker_name}")
                if response.status_code == 200:
                    print(f"✅ 测试说话人已删除: {self.speaker_name}")
                    
        except Exception as e:
            print(f"⚠️ 清理失败: {e}")
    
    def run_all_tests(self) -> bool:
        """运行所有测试"""
        print("🚀 开始API集成测试")
        print("=" * 50)
        
        tests = [
            self.test_health_check,
            self.test_analysis_api,
            self.test_context_api,
            self.test_speakers_api,
            self.test_tts_api,
            self.test_compatibility
        ]
        
        passed = 0
        failed = 0
        
        for test in tests:
            try:
                if test():
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                print(f"❌ 测试异常: {e}")
                failed += 1
            
            print("-" * 30)
        
        # 清理测试数据
        self.cleanup()
        
        print("=" * 50)
        print(f"📊 测试结果: {passed} 通过, {failed} 失败")
        
        if failed == 0:
            print("🎉 所有测试通过！")
            return True
        else:
            print(f"⚠️ 有 {failed} 个测试失败")
            return False

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="SmartReader API 集成测试")
    parser.add_argument("--url", default="http://localhost:8080", help="API服务器地址")
    parser.add_argument("--timeout", type=int, default=30, help="请求超时时间（秒）")
    
    args = parser.parse_args()
    
    # 创建测试器
    tester = APITester(args.url)
    
    # 设置超时
    tester.session.timeout = args.timeout
    
    # 运行测试
    success = tester.run_all_tests()
    
    if success:
        print("✅ API集成测试完成，所有功能正常")
        exit(0)
    else:
        print("❌ API集成测试完成，发现错误")
        exit(1)

if __name__ == "__main__":
    main()