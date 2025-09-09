#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Main Application Test
主应用测试文件
"""

import pytest
import asyncio
import tempfile
import os
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, MagicMock

# 导入主应用
from main import app

# 创建测试客户端
client = TestClient(app)

class TestMainApplication:
    """主应用测试类"""
    
    def test_root_endpoint(self):
        """测试根路径"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "SmartReader TTS API"
        assert data["version"] == "2.0.0"
        assert "endpoints" in data
    
    def test_health_check_legacy(self):
        """测试兼容性健康检查"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "smartreader"
        assert "version" in data
        assert "timestamp" in data
    
    def test_config_legacy(self):
        """测试兼容性配置接口"""
        response = client.get("/config")
        assert response.status_code == 200
        data = response.json()
        # 应该包含默认配置
        assert "speakers" in data
        assert "emotions" in data
        assert "languages" in data
    
    def test_api_v1_health_detailed(self):
        """测试详细健康检查"""
        response = client.get("/api/v1/health/detailed")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "system_resources" in data
        assert "modules_status" in data
        assert "uptime" in data
    
    def test_api_v1_health_ready(self):
        """测试就绪状态检查"""
        response = client.get("/api/v1/health/ready")
        assert response.status_code == 200
        data = response.json()
        assert "ready" in data
        assert "checks" in data
        assert "timestamp" in data
    
    def test_api_v1_health_live(self):
        """测试存活状态检查"""
        response = client.get("/api/v1/health/live")
        assert response.status_code == 200
        data = response.json()
        assert data["alive"] is True
        assert "timestamp" in data
    
    def test_api_v1_tts_config(self):
        """测试TTS配置接口"""
        response = client.get("/api/v1/tts/config")
        assert response.status_code == 200
        data = response.json()
        assert "speakers" in data
        assert "emotions" in data
        assert "languages" in data
        assert "default_speed" in data
    
    def test_api_v1_analysis_health(self):
        """测试分析服务健康检查"""
        response = client.get("/api/v1/analysis/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "text-analysis"
        assert "version" in data
    
    def test_api_v1_analysis_analyze_basic(self):
        """测试基础文本分析"""
        test_text = "小明说：你好世界。这是一个测试。"
        request_data = {
            "text": test_text,
            "analysis_type": "basic",
            "enable_context": False,
            "language": "zh"
        }
        
        response = client.post("/api/v1/analysis/analyze", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "analysis_result" in data
        assert "processing_time" in data
        
        # 验证分析结果
        result = data["analysis_result"]
        assert result["original_text"] == test_text
        assert len(result["segments"]) > 0
    
    def test_api_v1_analysis_segments(self):
        """测试获取文本片段"""
        test_text = "小明说：你好。小红说：世界。"
        params = {
            "text": test_text,
            "segment_type": "dialogue"
        }
        
        response = client.get("/api/v1/analysis/segments", params=params)
        assert response.status_code == 200
        data = response.json()
        assert "segments" in data
        assert "total_count" in data
        assert "filter_criteria" in data
    
    def test_api_v1_analysis_speakers(self):
        """测试获取说话人信息"""
        test_text = "小明说：你好。小红说：世界。"
        params = {"text": test_text}
        
        response = client.get("/api/v1/analysis/speakers", params=params)
        assert response.status_code == 200
        data = response.json()
        assert "speakers" in data
        assert "total_speakers" in data
        assert "summary" in data
    
    def test_api_v1_analysis_statistics(self):
        """测试获取分析统计信息"""
        test_text = "这是一个测试文本。包含多个句子。"
        params = {"text": test_text}
        
        response = client.get("/api/v1/analysis/statistics", params=params)
        assert response.status_code == 200
        data = response.json()
        assert "analysis_summary" in data
        assert "quality_metrics" in data
        assert "performance_metrics" in data
    
    def test_api_v1_tts_synthesize_post(self):
        """测试TTS合成（POST方式）"""
        request_data = {
            "text": "这是一个测试",
            "speaker": "旁白",
            "speed": 1.0,
            "emotion": "normal"
        }
        
        # 模拟TTS引擎
        with patch('backend.api.routes.tts.tts_engine') as mock_tts:
            mock_tts.infer.return_value = [0.1, 0.2, 0.3]  # 模拟音频数据
            
            response = client.post("/api/v1/tts/synthesize", json=request_data)
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "processing_time" in data
            assert data["speaker_used"] == "旁白"
    
    def test_api_v1_tts_synthesize_get_compatibility(self):
        """测试兼容性TTS合成（GET方式）"""
        # 模拟TTS引擎
        with patch('backend.api.routes.tts.tts_engine') as mock_tts:
            mock_tts.infer.return_value = [0.1, 0.2, 0.3]  # 模拟音频数据
            
            response = client.get("/?spk=旁白&text=测试文本&speed=1.0&emotion=normal")
            assert response.status_code == 200
            # 应该返回音频流
            assert response.headers["content-type"] == "audio/wav"
    
    def test_api_v1_tts_smart_synthesize(self):
        """测试智能TTS合成"""
        request_data = {
            "text": "小明说：你好。这是旁白。",
            "speed": 1.0,
            "default_speaker": "旁白",
            "enable_analysis": True
        }
        
        response = client.post("/api/v1/tts/smart-synthesize", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "processing_time" in data
    
    def test_api_v1_context_create(self):
        """测试创建上下文"""
        request_data = {
            "name": "测试上下文",
            "description": "这是一个测试上下文",
            "initial_text": "小明说：你好世界。",
            "language": "zh"
        }
        
        response = client.post("/api/v1/context/create", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "context_id" in data
        assert "context_info" in data
    
    def test_api_v1_context_list(self):
        """测试列出上下文"""
        response = client.get("/api/v1/context/list")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_api_v1_speakers_create(self):
        """测试创建说话人"""
        request_data = {
            "name": "测试说话人",
            "description": "这是一个测试说话人",
            "gender": "male",
            "age_group": "adult"
        }
        
        response = client.post("/api/v1/speakers/", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["speaker"]["name"] == "测试说话人"
    
    def test_api_v1_speakers_list(self):
        """测试列出说话人"""
        response = client.get("/api/v1/speakers/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_error_handling(self):
        """测试错误处理"""
        # 测试无效的分析请求
        request_data = {
            "text": "",  # 空文本
            "analysis_type": "basic"
        }
        
        response = client.post("/api/v1/analysis/analyze", json=request_data)
        assert response.status_code == 422  # 验证错误
    
    def test_cors_headers(self):
        """测试CORS头"""
        response = client.get("/")
        assert "access-control-allow-origin" in response.headers
        assert response.headers["access-control-allow-credentials"] == "true"
    
    def test_request_logging(self):
        """测试请求日志"""
        with patch('main.logger') as mock_logger:
            response = client.get("/")
            assert response.status_code == 200
            # 检查日志是否被调用
            mock_logger.info.assert_called()


class TestApplicationIntegration:
    """应用集成测试"""
    
    def test_full_analysis_workflow(self):
        """测试完整的分析工作流"""
        # 1. 创建上下文
        context_data = {
            "name": "完整测试上下文",
            "description": "用于测试完整工作流",
            "language": "zh"
        }
        
        context_response = client.post("/api/v1/context/create", json=context_data)
        assert context_response.status_code == 200
        context_id = context_response.json()["context_id"]
        
        # 2. 添加文本到上下文
        update_data = {
            "add_text": "小明说：你好世界。小红回答：你好小明。"
        }
        
        update_response = client.put(f"/api/v1/context/{context_id}", json=update_data)
        assert update_response.status_code == 200
        
        # 3. 使用上下文分析文本
        analysis_data = {
            "text": "小明说：今天天气真好。小红说：是啊，阳光明媚。",
            "analysis_type": "basic",
            "enable_context": True
        }
        
        analysis_response = client.post(f"/api/v1/context/{context_id}/analyze", json=analysis_data)
        assert analysis_response.status_code == 200
        analysis_result = analysis_response.json()
        assert analysis_result["success"] is True
        
        # 4. 获取上下文统计
        stats_response = client.get(f"/api/v1/context/{context_id}/statistics")
        assert stats_response.status_code == 200
        
        # 5. 清理上下文
        delete_response = client.delete(f"/api/v1/context/{context_id}")
        assert delete_response.status_code == 200
    
    def test_smart_tts_workflow(self):
        """测试智能TTS工作流"""
        # 1. 创建说话人
        speaker_data = {
            "name": "测试角色",
            "description": "用于测试的角色",
            "voice_id": "test_voice_001"
        }
        
        speaker_response = client.post("/api/v1/speakers/", json=speaker_data)
        assert speaker_response.status_code == 200
        
        # 2. 智能TTS合成
        tts_data = {
            "text": "测试角色说：这是一个智能TTS测试。旁白：测试完成。",
            "speed": 1.0,
            "default_speaker": "旁白",
            "enable_analysis": True
        }
        
        tts_response = client.post("/api/v1/tts/smart-synthesize", json=tts_data)
        assert tts_response.status_code == 200
        tts_result = tts_response.json()
        assert tts_result["success"] is True
        
        # 3. 获取说话人统计
        speaker_name = speaker_data["name"]
        stats_response = client.get(f"/api/v1/speakers/{speaker_name}/statistics")
        assert stats_response.status_code == 200
        
        # 4. 删除测试说话人
        delete_response = client.delete(f"/api/v1/speakers/{speaker_name}")
        assert delete_response.status_code == 200


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])