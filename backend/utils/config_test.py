# -*- coding: utf-8 -*-
"""
Configuration Management Tests
配置管理测试
"""

import unittest
import tempfile
import os
import time
import json
import yaml
from unittest.mock import patch, MagicMock
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.utils.config import (
    get_config, get_server_config, get_analysis_config, get_tts_config,
    get_logging_config, get_database_config, get_cache_config,
    reload_config, update_config, get_feature_flags, is_feature_enabled,
    add_config_listener, remove_config_listener, get_config_info,
    get_config_version, _validate_config, _start_file_watcher, _stop_file_watchers
)
from backend.utils.config_validation import (
    ConfigValidator, ConfigMigration, ConfigManager,
    get_config_manager
)
from backend.utils.exceptions import ConfigurationException


class TestConfigManagement(unittest.TestCase):
    """配置管理测试"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_file = os.path.join(self.temp_dir, "test_config.yaml")
        
        # 创建测试配置
        self.test_config = {
            "server": {
                "host": "0.0.0.0",
                "port": 8080,
                "debug": False,
                "cors_origins": ["*"]
            },
            "analysis": {
                "max_text_length": 10000,
                "cache_results": True,
                "cache_ttl": 3600
            },
            "tts": {
                "max_text_length": 5000,
                "sample_rate": 22050,
                "audio_format": "wav"
            },
            "logging": {
                "level": "INFO",
                "file": "test.log",
                "max_size": "10MB",
                "backup_count": 5
            },
            "monitoring": {
                "enable_metrics": True,
                "metrics_port": 8081,
                "health_check_interval": 30
            }
        }
        
        # 写入配置文件
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(self.test_config, f, default_flow_style=False)
            
    def tearDown(self):
        """测试后清理"""
        # 清理临时文件
        if os.path.exists(self.config_file):
            os.remove(self.config_file)
        os.rmdir(self.temp_dir)
        
        # 重置配置缓存
        import backend.utils.config as config_module
        config_module._config_cache = None
        config_module._config_file_path = None
        config_module._stop_file_watchers()
        
    def test_get_config_basic(self):
        """测试基本配置获取"""
        config = get_config(self.config_file)
        
        self.assertIsInstance(config, dict)
        self.assertEqual(config["server"]["host"], "0.0.0.0")
        self.assertEqual(config["server"]["port"], 8080)
        self.assertEqual(config["analysis"]["max_text_length"], 10000)
        
    def test_get_config_nonexistent_file(self):
        """测试获取不存在的配置文件"""
        nonexistent_file = os.path.join(self.temp_dir, "nonexistent.yaml")
        config = get_config(nonexistent_file)
        
        self.assertIsInstance(config, dict)
        self.assertEqual(len(config), 0)
        
    def test_get_config_invalid_format(self):
        """测试获取无效格式的配置文件"""
        invalid_file = os.path.join(self.temp_dir, "invalid.txt")
        with open(invalid_file, 'w') as f:
            f.write("invalid content")
            
        config = get_config(invalid_file)
        self.assertIsInstance(config, dict)
        self.assertEqual(len(config), 0)
        
    def test_get_server_config(self):
        """测试获取服务器配置"""
        server_config = get_server_config()
        
        self.assertIsInstance(server_config, dict)
        self.assertIn("host", server_config)
        self.assertIn("port", server_config)
        self.assertIn("debug", server_config)
        
    def test_get_analysis_config(self):
        """测试获取分析配置"""
        analysis_config = get_analysis_config()
        
        self.assertIsInstance(analysis_config, dict)
        self.assertIn("max_text_length", analysis_config)
        self.assertIn("cache_results", analysis_config)
        
    def test_get_tts_config(self):
        """测试获取TTS配置"""
        tts_config = get_tts_config()
        
        self.assertIsInstance(tts_config, dict)
        self.assertIn("max_text_length", tts_config)
        
    def test_get_logging_config(self):
        """测试获取日志配置"""
        logging_config = get_logging_config()
        
        self.assertIsInstance(logging_config, dict)
        self.assertIn("level", logging_config)
        self.assertIn("file", logging_config)
        
    def test_get_database_config(self):
        """测试获取数据库配置"""
        db_config = get_database_config()
        
        self.assertIsInstance(db_config, dict)
        self.assertIn("type", db_config)
        
    def test_get_cache_config(self):
        """测试获取缓存配置"""
        cache_config = get_cache_config()
        
        self.assertIsInstance(cache_config, dict)
        self.assertIn("type", cache_config)
        self.assertIn("ttl", cache_config)
        
    def test_get_feature_flags(self):
        """测试获取功能开关"""
        flags = get_feature_flags()
        
        self.assertIsInstance(flags, dict)
        self.assertIn("enable_llm_analysis", flags)
        self.assertIn("enable_context_management", flags)
        
    def test_is_feature_enabled(self):
        """测试检查功能是否启用"""
        # 测试启用的功能
        self.assertTrue(is_feature_enabled("enable_llm_analysis"))
        
        # 测试不存在的功能
        self.assertFalse(is_feature_enabled("nonexistent_feature"))
        
    def test_reload_config(self):
        """测试重新加载配置"""
        # 第一次加载
        config1 = get_config(self.config_file)
        
        # 修改配置文件
        self.test_config["server"]["port"] = 9090
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(self.test_config, f)
            
        # 重新加载
        reload_config()
        config2 = get_config(self.config_file)
        
        # 验证配置已更新
        self.assertEqual(config2["server"]["port"], 9090)
        
    def test_update_config(self):
        """测试更新配置"""
        config = get_config(self.config_file)
        
        # 更新配置
        update_config("server_port", 9090)
        
        # 验证配置已更新
        self.assertEqual(config["server"]["port"], 9090)
        
    def test_get_config_info(self):
        """测试获取配置信息"""
        info = get_config_info()
        
        self.assertIsInstance(info, dict)
        self.assertIn("config_file", info)
        self.assertIn("config_version", info)
        self.assertIn("is_watching", info)
        
    def test_get_config_version(self):
        """测试获取配置版本"""
        version = get_config_version()
        
        self.assertIsInstance(version, str)
        self.assertNotEqual(version, "unknown")
        
    def test_config_listener(self):
        """测试配置监听器"""
        callback_called = False
        
        def config_callback():
            nonlocal callback_called
            callback_called = True
            
        # 添加监听器
        add_config_listener(config_callback)
        
        # 触发配置变更
        reload_config()
        
        # 验证回调被调用
        self.assertTrue(callback_called)
        
        # 移除监听器
        remove_config_listener(config_callback)
        
    def test_validate_config(self):
        """测试配置验证"""
        # 测试有效配置
        is_valid, errors = _validate_config(self.test_config)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
        
        # 测试无效配置
        invalid_config = self.test_config.copy()
        invalid_config["server"]["port"] = "invalid_port"
        
        is_valid, errors = _validate_config(invalid_config)
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)
        
    def test_env_variable_merge(self):
        """测试环境变量合并"""
        with patch.dict(os.environ, {
            'SMARTREADER_SERVER_PORT': '9000',
            'SMARTREADER_ANALYSIS_MAX_TEXT_LENGTH': '20000'
        }):
            config = get_config(self.config_file)
            
            # 验证环境变量已合并
            self.assertEqual(config["server"]["port"], 9000)
            self.assertEqual(config["analysis"]["max_text_length"], 20000)


class TestConfigValidation(unittest.TestCase):
    """配置验证测试"""
    
    def setUp(self):
        """测试前准备"""
        self.validator = ConfigValidator()
        
    def test_validate_server_config(self):
        """测试服务器配置验证"""
        # 有效配置
        valid_config = {
            "host": "0.0.0.0",
            "port": 8080,
            "debug": False,
            "cors_origins": ["*"]
        }
        errors = self.validator._validate_server_config(valid_config)
        self.assertEqual(len(errors), 0)
        
        # 无效配置
        invalid_config = {
            "host": "invalid_ip",
            "port": "invalid_port",
            "debug": "invalid_bool",
            "cors_origins": "invalid_list"
        }
        errors = self.validator._validate_server_config(invalid_config)
        self.assertGreater(len(errors), 0)
        
    def test_validate_analysis_config(self):
        """测试分析配置验证"""
        # 有效配置
        valid_config = {
            "max_text_length": 10000,
            "cache_results": True,
            "cache_ttl": 3600
        }
        errors = self.validator._validate_analysis_config(valid_config)
        self.assertEqual(len(errors), 0)
        
        # 无效配置
        invalid_config = {
            "max_text_length": "invalid",
            "cache_results": "invalid",
            "cache_ttl": "invalid"
        }
        errors = self.validator._validate_analysis_config(invalid_config)
        self.assertGreater(len(errors), 0)
        
    def test_validate_tts_config(self):
        """测试TTS配置验证"""
        # 有效配置
        valid_config = {
            "max_text_length": 5000,
            "sample_rate": 22050,
            "audio_format": "wav"
        }
        errors = self.validator._validate_tts_config(valid_config)
        self.assertEqual(len(errors), 0)
        
        # 无效配置
        invalid_config = {
            "max_text_length": "invalid",
            "sample_rate": "invalid",
            "audio_format": "invalid"
        }
        errors = self.validator._validate_tts_config(invalid_config)
        self.assertGreater(len(errors), 0)
        
    def test_validate_logging_config(self):
        """测试日志配置验证"""
        # 有效配置
        valid_config = {
            "level": "INFO",
            "file": "test.log",
            "max_size": "10MB",
            "backup_count": 5
        }
        errors = self.validator._validate_logging_config(valid_config)
        self.assertEqual(len(errors), 0)
        
        # 无效配置
        invalid_config = {
            "level": "invalid",
            "file": 123,
            "max_size": "invalid",
            "backup_count": "invalid"
        }
        errors = self.validator._validate_logging_config(invalid_config)
        self.assertGreater(len(errors), 0)
        
    def test_full_config_validation(self):
        """测试完整配置验证"""
        # 有效配置
        valid_config = {
            "server": {
                "host": "0.0.0.0",
                "port": 8080,
                "debug": False
            },
            "analysis": {
                "max_text_length": 10000,
                "cache_results": True
            },
            "tts": {
                "max_text_length": 5000,
                "sample_rate": 22050
            },
            "logging": {
                "level": "INFO",
                "file": "test.log"
            }
        }
        
        is_valid, errors = self.validator.validate_config(valid_config)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
        
        # 缺少必需配置节
        invalid_config = {
            "server": {
                "host": "0.0.0.0",
                "port": 8080
            }
        }
        
        is_valid, errors = self.validator.validate_config(invalid_config)
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)


class TestConfigMigration(unittest.TestCase):
    """配置迁移测试"""
    
    def setUp(self):
        """测试前准备"""
        self.migration = ConfigMigration()
        
    def test_version_compare(self):
        """测试版本比较"""
        self.assertEqual(self.migration._version_compare("1.0.0", "1.0.0"), 0)
        self.assertEqual(self.migration._version_compare("1.0.1", "1.0.0"), 1)
        self.assertEqual(self.migration._version_compare("1.0.0", "1.0.1"), -1)
        
    def test_migrate_to_1_0_0(self):
        """测试迁移到1.0.0版本"""
        config = {}
        migrated = self.migration._migrate_to_1_0_0(config)
        
        self.assertIn("monitoring", migrated)
        self.assertIn("security", migrated)
        self.assertTrue(migrated["monitoring"]["enable_metrics"])
        self.assertTrue(migrated["security"]["enable_cors"])
        
    def test_migrate_to_1_1_0(self):
        """测试迁移到1.1.0版本"""
        config = {
            "analysis": {
                "cache_results": True
            }
        }
        migrated = self.migration._migrate_to_1_1_0(config)
        
        self.assertIn("performance", migrated)
        self.assertIn("cache_ttl", migrated["analysis"])
        self.assertEqual(migrated["analysis"]["cache_ttl"], 3600)
        
    def test_migrate_to_1_2_0(self):
        """测试迁移到1.2.0版本"""
        config = {
            "monitoring": {
                "enable_metrics": True
            }
        }
        migrated = self.migration._migrate_to_1_2_0(config)
        
        self.assertIn("alerts", migrated["monitoring"])
        self.assertIn("smtp", migrated["monitoring"])
        
    def test_full_migration(self):
        """测试完整迁移"""
        config = {}
        migrated = self.migration.migrate_config(config, "0.9.0", "1.2.0")
        
        # 验证所有迁移都已应用
        self.assertIn("monitoring", migrated)
        self.assertIn("security", migrated)
        self.assertIn("performance", migrated)
        self.assertIn("alerts", migrated["monitoring"])
        self.assertIn("smtp", migrated["monitoring"])


class TestConfigManager(unittest.TestCase):
    """配置管理器测试"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_file = os.path.join(self.temp_dir, "test_config.yaml")
        self.manager = ConfigManager()
        
        # 创建测试配置
        self.test_config = {
            "server": {
                "host": "0.0.0.0",
                "port": 8080,
                "debug": False
            },
            "analysis": {
                "max_text_length": 10000,
                "cache_results": True
            },
            "tts": {
                "max_text_length": 5000,
                "sample_rate": 22050
            },
            "logging": {
                "level": "INFO",
                "file": "test.log"
            }
        }
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(self.test_config, f)
            
    def tearDown(self):
        """测试后清理"""
        # 清理临时文件
        if os.path.exists(self.config_file):
            os.remove(self.config_file)
        os.rmdir(self.temp_dir)
        
    def test_validate_and_load_config(self):
        """测试验证并加载配置"""
        config = self.manager.validate_and_load_config(self.config_file)
        
        self.assertIsInstance(config, dict)
        self.assertEqual(config["server"]["host"], "0.0.0.0")
        self.assertEqual(config["server"]["port"], 8080)
        
    def test_validate_and_load_invalid_config(self):
        """测试验证并加载无效配置"""
        # 创建无效配置
        invalid_config = self.test_config.copy()
        invalid_config["server"]["port"] = "invalid_port"
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(invalid_config, f)
            
        # 应该抛出异常
        with self.assertRaises(ConfigurationException):
            self.manager.validate_and_load_config(self.config_file)
            
    def test_backup_config(self):
        """测试配置备份"""
        backup_file = self.manager.backup_config(self.config_file)
        
        self.assertTrue(os.path.exists(backup_file))
        self.assertTrue(backup_file.endswith(".backup_"))
        
        # 清理备份文件
        os.remove(backup_file)
        
    def test_restore_config(self):
        """测试配置恢复"""
        # 创建备份
        backup_file = self.manager.backup_config(self.config_file)
        
        # 修改原配置
        modified_config = self.test_config.copy()
        modified_config["server"]["port"] = 9090
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(modified_config, f)
            
        # 恢复配置
        self.manager.restore_config(backup_file, self.config_file)
        
        # 验证配置已恢复
        with open(self.config_file, 'r', encoding='utf-8') as f:
            restored_config = yaml.safe_load(f)
            
        self.assertEqual(restored_config["server"]["port"], 8080)
        
        # 清理备份文件
        os.remove(backup_file)
        
    def test_get_config_schema(self):
        """测试获取配置模式"""
        schema = self.manager.get_config_schema()
        
        self.assertIsInstance(schema, dict)
        self.assertIn("type", schema)
        self.assertIn("properties", schema)
        self.assertIn("server", schema["properties"])
        self.assertIn("analysis", schema["properties"])
        self.assertIn("tts", schema["properties"])
        self.assertIn("logging", schema["properties"])


if __name__ == '__main__':
    unittest.main()