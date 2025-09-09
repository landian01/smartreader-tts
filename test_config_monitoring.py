# -*- coding: utf-8 -*-
"""
Simple Configuration and Monitoring Test
简单配置和监控测试
"""

import sys
import os
import time
import tempfile
import yaml
from datetime import datetime

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_config_management():
    """测试配置管理功能"""
    print("🧪 测试配置管理功能...")
    
    try:
        from backend.utils.config import get_config, get_server_config, get_logging_config
        from backend.utils.config_validation import ConfigValidator
        
        # 创建临时配置文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            config_data = {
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
            yaml.dump(config_data, f)
            temp_config_file = f.name
        
        # 测试配置获取
        config = get_config(temp_config_file)
        print(f"✅ 配置获取成功: {len(config)} 个配置项")
        
        # 测试特定配置获取
        server_config = get_server_config()
        print(f"✅ 服务器配置: {server_config.get('host')}:{server_config.get('port')}")
        
        logging_config = get_logging_config()
        print(f"✅ 日志配置: 级别={logging_config.get('level')}, 文件={logging_config.get('file')}")
        
        # 测试配置验证
        validator = ConfigValidator()
        is_valid, errors = validator.validate_config(config)
        
        if is_valid:
            print("✅ 配置验证通过")
        else:
            print(f"❌ 配置验证失败: {len(errors)} 个错误")
            for error in errors:
                print(f"   - {error}")
        
        # 清理临时文件
        os.unlink(temp_config_file)
        
        return True
        
    except Exception as e:
        print(f"❌ 配置管理测试失败: {str(e)}")
        return False

def test_structured_logging():
    """测试结构化日志功能"""
    print("🧪 测试结构化日志功能...")
    
    try:
        from backend.utils.logger import SmartReaderLogger, StructuredFormatter
        
        # 创建日志器
        logger = SmartReaderLogger("test_logger")
        
        # 测试基本日志方法
        logger.info("这是一条信息日志")
        logger.warning("这是一条警告日志")
        logger.error("这是一条错误日志")
        
        # 测试结构化日志
        logger.log_structured("INFO", "结构化日志消息", 
                             user_id="123", action="test")
        
        # 测试性能日志
        logger.log_performance("test_operation", 1.5, "测试操作")
        
        # 测试指标记录
        logger.log_metric("test_metric", 42.0, tag="test")
        
        # 测试事件记录
        logger.log_event("test_event", {"key": "value"})
        
        # 测试API请求记录
        logger.log_request("GET", "/api/test", 200, 0.1, "test-agent")
        
        print("✅ 结构化日志功能测试完成")
        
        # 获取性能指标
        metrics = logger.get_performance_metrics()
        print(f"✅ 性能指标: {len(metrics)} 个指标类型")
        
        summary = logger.get_performance_summary()
        print(f"✅ 性能摘要: {len(summary)} 个指标摘要")
        
        return True
        
    except Exception as e:
        print(f"❌ 结构化日志测试失败: {str(e)}")
        return False

def test_health_check():
    """测试健康检查功能"""
    print("🧪 测试健康检查功能...")
    
    try:
        from backend.utils.health_check import (
            SystemHealthCheck, HealthCheckManager, 
            HealthStatus, get_health_manager
        )
        
        # 创建系统健康检查
        system_check = SystemHealthCheck()
        result = system_check.check()
        
        print(f"✅ 系统健康检查: {result.get('status')}")
        print(f"   - CPU使用率: {result.get('metrics', {}).get('cpu_percent', 'N/A'):.1f}%")
        print(f"   - 内存使用率: {result.get('metrics', {}).get('memory_percent', 'N/A'):.1f}%")
        print(f"   - 磁盘使用率: {result.get('metrics', {}).get('disk_percent', 'N/A'):.1f}%")
        
        # 创建健康检查管理器
        health_manager = HealthCheckManager()
        health_manager.add_check(system_check)
        
        # 启动管理器
        health_manager.start()
        
        # 获取健康状态
        status = health_manager.get_health_status()
        print(f"✅ 健康状态: {status.get('status')}")
        print(f"   - 活跃检查: {status.get('healthy_checks')}/{status.get('total_checks')}")
        
        # 停止管理器
        health_manager.stop()
        
        return True
        
    except Exception as e:
        print(f"❌ 健康检查测试失败: {str(e)}")
        return False

def test_performance_monitor():
    """测试性能监控功能"""
    print("🧪 测试性能监控功能...")
    
    try:
        from backend.utils.performance_monitor import (
            PerformanceMonitor, MetricsCollector, 
            get_performance_monitor
        )
        
        # 创建性能监控器
        monitor = PerformanceMonitor()
        
        # 启动监控器
        monitor.start()
        
        # 模拟API请求
        monitor.record_api_request("GET", "/api/test", 200, 0.1)
        monitor.record_api_request("POST", "/api/users", 201, 0.2)
        monitor.record_api_request("GET", "/api/config", 500, 0.5)
        
        # 记录自定义指标
        monitor.record_custom_metric("custom_metric", 1.5, 
                                   tags={"environment": "test"})
        
        # 获取性能报告
        report = monitor.get_performance_report()
        print(f"✅ 性能报告生成成功")
        print(f"   - 健康状态: {report.get('health_status')}")
        print(f"   - 运行时间: {report.get('uptime', 0):.0f} 秒")
        
        # 获取指标摘要
        summary = monitor.get_metrics_summary()
        print(f"✅ 指标摘要: {len(summary)} 个指标类型")
        
        # 停止监控器
        monitor.stop()
        
        return True
        
    except Exception as e:
        print(f"❌ 性能监控测试失败: {str(e)}")
        return False

def test_alerting_system():
    """测试告警系统功能"""
    print("🧪 测试告警系统功能...")
    
    try:
        from backend.utils.alerting_system import (
            Alert, AlertRule, AlertingSystem, 
            get_alerting_system
        )
        
        # 创建告警系统
        alerting_system = AlertingSystem()
        
        # 启动告警系统
        alerting_system.start()
        
        # 处理一些指标
        alerting_system.process_metric("system.cpu_percent", 75.0)
        alerting_system.process_metric("system.memory_percent", 80.0)
        alerting_system.process_metric("api.response_time", 2.0)
        
        # 获取活跃告警
        active_alerts = alerting_system.get_active_alerts()
        print(f"✅ 活跃告警: {len(active_alerts)} 个")
        
        # 获取告警统计
        stats = alerting_system.get_alert_statistics()
        print(f"✅ 告警统计:")
        print(f"   - 总告警数: {stats.get('total_alerts', 0)}")
        print(f"   - 活跃告警数: {stats.get('active_alerts', 0)}")
        print(f"   - 解决率: {stats.get('resolution_rate', 0):.2%}")
        
        # 停止告警系统
        alerting_system.stop()
        
        return True
        
    except Exception as e:
        print(f"❌ 告警系统测试失败: {str(e)}")
        return False

def test_system_integration():
    """测试系统集成"""
    print("🧪 测试系统集成...")
    
    try:
        from backend.utils.system_monitoring import (
            get_monitoring_launcher, initialize_all_monitoring
        )
        
        # 初始化所有监控组件
        initialize_all_monitoring()
        print("✅ 监控组件初始化完成")
        
        # 获取监控启动器
        launcher = get_monitoring_launcher()
        
        # 启动监控
        launcher.start()
        
        # 获取状态
        status = launcher.get_status()
        print(f"✅ 监控状态: {status}")
        
        # 获取仪表板URL
        dashboard_url = launcher.get_dashboard_url()
        if dashboard_url:
            print(f"✅ 监控仪表板: {dashboard_url}")
        
        # 运行一段时间
        print("🔄 运行监控 5 秒...")
        time.sleep(5)
        
        # 停止监控
        launcher.stop()
        
        print("✅ 系统集成测试完成")
        
        return True
        
    except Exception as e:
        print(f"❌ 系统集成测试失败: {str(e)}")
        return False

def main():
    """主函数"""
    print("🚀 SmartReader 配置管理和日志监控系统测试")
    print("=" * 60)
    
    tests = [
        ("配置管理", test_config_management),
        ("结构化日志", test_structured_logging),
        ("健康检查", test_health_check),
        ("性能监控", test_performance_monitor),
        ("告警系统", test_alerting_system),
        ("系统集成", test_system_integration)
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        print(f"\\n{'='*20} {test_name} {'='*20}")
        
        try:
            if test_func():
                print(f"✅ {test_name} 测试通过")
                passed += 1
            else:
                print(f"❌ {test_name} 测试失败")
                failed += 1
        except Exception as e:
            print(f"❌ {test_name} 测试异常: {str(e)}")
            failed += 1
    
    print(f"\\n{'='*60}")
    print(f"📊 测试结果: {passed} 通过, {failed} 失败")
    
    if failed == 0:
        print("🎉 所有测试通过！配置管理和日志监控系统工作正常。")
    else:
        print("⚠️ 部分测试失败，请检查相关功能。")
    
    print(f"{'='*60}")

if __name__ == "__main__":
    main()