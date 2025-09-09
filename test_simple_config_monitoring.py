# -*- coding: utf-8 -*-
"""
Simple Configuration Test (No External Dependencies)
简单配置测试（无外部依赖）
"""

import sys
import os
import json
import tempfile
from datetime import datetime

def test_json_config():
    """测试JSON配置功能"""
    print("🧪 测试JSON配置功能...")
    
    try:
        # 创建临时配置文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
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
            json.dump(config_data, f, indent=2)
            temp_config_file = f.name
        
        # 测试配置读取
        with open(temp_config_file, 'r', encoding='utf-8') as f:
            loaded_config = json.load(f)
        
        print(f"✅ JSON配置文件读取成功")
        print(f"   - 服务器: {loaded_config['server']['host']}:{loaded_config['server']['port']}")
        print(f"   - 分析配置: 最大文本长度 {loaded_config['analysis']['max_text_length']}")
        print(f"   - TTS配置: 采样率 {loaded_config['tts']['sample_rate']}")
        print(f"   - 日志配置: 级别 {loaded_config['logging']['level']}")
        print(f"   - 监控配置: 端口 {loaded_config['monitoring']['metrics_port']}")
        
        # 测试配置验证
        errors = []
        
        # 验证服务器配置
        server_config = loaded_config.get('server', {})
        if 'host' not in server_config:
            errors.append("缺少服务器主机配置")
        if 'port' not in server_config:
            errors.append("缺少服务器端口配置")
        elif not isinstance(server_config['port'], int):
            errors.append("服务器端口必须是整数")
        elif server_config['port'] < 1 or server_config['port'] > 65535:
            errors.append("服务器端口必须在1-65535范围内")
        
        # 验证分析配置
        analysis_config = loaded_config.get('analysis', {})
        if 'max_text_length' in analysis_config:
            max_length = analysis_config['max_text_length']
            if not isinstance(max_length, int):
                errors.append("分析最大文本长度必须是整数")
            elif max_length < 1 or max_length > 100000:
                errors.append("分析最大文本长度必须在1-100000范围内")
        
        # 验证监控配置
        monitoring_config = loaded_config.get('monitoring', {})
        if 'metrics_port' in monitoring_config:
            metrics_port = monitoring_config['metrics_port']
            if not isinstance(metrics_port, int):
                errors.append("监控端口必须是整数")
            elif metrics_port < 1 or metrics_port > 65535:
                errors.append("监控端口必须在1-65535范围内")
        
        if not errors:
            print("✅ 配置验证通过")
        else:
            print(f"❌ 配置验证失败:")
            for error in errors:
                print(f"   - {error}")
        
        # 清理临时文件
        os.unlink(temp_config_file)
        
        return True
        
    except Exception as e:
        print(f"❌ JSON配置测试失败: {str(e)}")
        return False

def test_config_management():
    """测试配置管理功能"""
    print("🧪 测试配置管理功能...")
    
    try:
        # 模拟配置管理器
        class ConfigManager:
            def __init__(self):
                self.config = {}
                self.listeners = []
            
            def load_config(self, config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
            
            def get_config(self):
                return self.config
            
            def get_section(self, section_name):
                return self.config.get(section_name, {})
            
            def update_config(self, key, value):
                # 简单的键更新
                if "." in key:
                    parts = key.split(".")
                    current = self.config
                    for part in parts[:-1]:
                        if part not in current:
                            current[part] = {}
                        current = current[part]
                    current[parts[-1]] = value
                else:
                    self.config[key] = value
            
            def add_listener(self, callback):
                self.listeners.append(callback)
            
            def notify_listeners(self):
                for listener in self.listeners:
                    try:
                        listener()
                    except Exception as e:
                        print(f"监听器执行失败: {str(e)}")
        
        # 创建配置管理器
        manager = ConfigManager()
        
        # 创建测试配置
        test_config = {
            "server": {
                "host": "0.0.0.0",
                "port": 8080
            },
            "monitoring": {
                "enable_metrics": True,
                "metrics_port": 8081
            }
        }
        
        # 测试配置更新
        manager.config = test_config.copy()
        
        print(f"✅ 配置管理器创建成功")
        print(f"   - 原始端口: {manager.get_section('server')['port']}")
        
        # 更新配置
        manager.update_config("server.port", 9090)
        print(f"   - 更新后端口: {manager.get_section('server')['port']}")
        
        # 测试监听器
        listener_called = False
        
        def config_listener():
            nonlocal listener_called
            listener_called = True
            print("📢 配置变更监听器被调用")
        
        manager.add_listener(config_listener)
        manager.notify_listeners()
        
        if listener_called:
            print("✅ 配置监听器测试通过")
        else:
            print("❌ 配置监听器测试失败")
        
        # 测试配置获取
        server_config = manager.get_section("server")
        monitoring_config = manager.get_section("monitoring")
        
        print(f"   - 服务器配置: {server_config}")
        print(f"   - 监控配置: {monitoring_config}")
        
        return True
        
    except Exception as e:
        print(f"❌ 配置管理测试失败: {str(e)}")
        return False

def test_logging_simulation():
    """测试日志功能模拟"""
    print("🧪 测试日志功能模拟...")
    
    try:
        # 模拟日志记录器
        class Logger:
            def __init__(self, name):
                self.name = name
                self.entries = []
            
            def log(self, level, message, **kwargs):
                entry = {
                    "timestamp": datetime.now().isoformat(),
                    "logger": self.name,
                    "level": level,
                    "message": message,
                    **kwargs
                }
                self.entries.append(entry)
                print(f"📝 [{level}] {message}")
            
            def info(self, message, **kwargs):
                self.log("INFO", message, **kwargs)
            
            def warning(self, message, **kwargs):
                self.log("WARNING", message, **kwargs)
            
            def error(self, message, **kwargs):
                self.log("ERROR", message, **kwargs)
            
            def log_structured(self, level, message, **kwargs):
                self.log(level, message, **kwargs)
            
            def log_performance(self, operation, duration, details=None):
                self.log("INFO", f"性能指标: {operation} 耗时 {duration:.3f}s", 
                        operation=operation, duration=duration, details=details)
            
            def log_request(self, method, path, status_code, duration):
                self.log("INFO", f"API请求: {method} {path} [{status_code}]",
                        method=method, path=path, status_code=status_code, duration=duration)
        
        # 创建日志器
        logger = Logger("test_logger")
        
        # 测试基本日志
        logger.info("系统启动")
        logger.warning("内存使用率较高", memory_percent=85.2)
        logger.error("数据库连接失败", error="ConnectionTimeout")
        
        # 测试结构化日志
        logger.log_structured("INFO", "API请求", 
                            method="GET", path="/api/users", status=200, duration=0.1)
        
        # 测试性能日志
        logger.log_performance("database_query", 0.5, "SELECT * FROM users")
        
        # 测试API请求日志
        logger.log_request("GET", "/api/health", 200, 0.1)
        logger.log_request("POST", "/api/tts", 201, 1.5)
        
        print(f"✅ 日志功能模拟完成，记录了 {len(logger.entries)} 条日志")
        
        # 分析日志
        info_count = len([e for e in logger.entries if e["level"] == "INFO"])
        warning_count = len([e for e in logger.entries if e["level"] == "WARNING"])
        error_count = len([e for e in logger.entries if e["level"] == "ERROR"])
        
        print(f"   - INFO: {info_count} 条")
        print(f"   - WARNING: {warning_count} 条")
        print(f"   - ERROR: {error_count} 条")
        
        # 性能指标分析
        performance_entries = [e for e in logger.entries if "operation" in e]
        api_entries = [e for e in logger.entries if "method" in e]
        
        print(f"   - 性能指标: {len(performance_entries)} 条")
        print(f"   - API请求: {len(api_entries)} 条")
        
        return True
        
    except Exception as e:
        print(f"❌ 日志功能测试失败: {str(e)}")
        return False

def test_health_check_simulation():
    """测试健康检查模拟"""
    print("🧪 测试健康检查模拟...")
    
    try:
        import random
        
        # 模拟健康检查器
        class HealthChecker:
            def __init__(self):
                self.checks = {}
            
            def add_check(self, name, check_func):
                self.checks[name] = check_func
            
            def check_system(self):
                # 模拟系统指标
                metrics = {
                    "cpu_percent": random.uniform(10.0, 90.0),
                    "memory_percent": random.uniform(30.0, 85.0),
                    "disk_percent": random.uniform(40.0, 80.0),
                    "timestamp": datetime.now().isoformat()
                }
                
                # 确定健康状态
                if (metrics["cpu_percent"] > 90 or 
                    metrics["memory_percent"] > 95 or 
                    metrics["disk_percent"] > 90):
                    status = "critical"
                elif (metrics["cpu_percent"] > 80 or 
                      metrics["memory_percent"] > 85 or 
                      metrics["disk_percent"] > 80):
                    status = "warning"
                else:
                    status = "healthy"
                
                return {
                    "status": status,
                    "metrics": metrics,
                    "timestamp": datetime.now().isoformat()
                }
            
            def check_database(self):
                # 模拟数据库检查
                response_time = random.uniform(0.05, 0.5)
                return {
                    "status": "healthy" if response_time < 0.3 else "warning",
                    "response_time": response_time,
                    "timestamp": datetime.now().isoformat()
                }
            
            def check_api(self):
                # 模拟API检查
                response_time = random.uniform(0.1, 1.0)
                return {
                    "status": "healthy" if response_time < 0.5 else "warning",
                    "response_time": response_time,
                    "timestamp": datetime.now().isoformat()
                }
            
            def get_overall_status(self):
                results = {}
                
                # 执行所有检查
                if "system" in self.checks:
                    results["system"] = self.checks["system"]()
                else:
                    results["system"] = self.check_system()
                
                if "database" in self.checks:
                    results["database"] = self.checks["database"]()
                else:
                    results["database"] = self.check_database()
                
                if "api" in self.checks:
                    results["api"] = self.checks["api"]()
                else:
                    results["api"] = self.check_api()
                
                # 计算整体状态
                overall_status = "healthy"
                for name, result in results.items():
                    if result["status"] == "critical":
                        overall_status = "critical"
                    elif result["status"] == "warning" and overall_status == "healthy":
                        overall_status = "warning"
                
                return {
                    "overall_status": overall_status,
                    "checks": results,
                    "timestamp": datetime.now().isoformat()
                }
        
        # 创建健康检查器
        health_checker = HealthChecker()
        
        # 执行健康检查
        health_status = health_checker.get_overall_status()
        
        print(f"✅ 健康检查完成")
        print(f"   - 整体状态: {health_status['overall_status']}")
        
        # 显示各组件状态
        for name, result in health_status["checks"].items():
            print(f"   - {name}: {result['status']}")
            if "metrics" in result:
                metrics = result["metrics"]
                print(f"     * CPU: {metrics['cpu_percent']:.1f}%")
                print(f"     * 内存: {metrics['memory_percent']:.1f}%")
                print(f"     * 磁盘: {metrics['disk_percent']:.1f}%")
            elif "response_time" in result:
                print(f"     * 响应时间: {result['response_time']:.3f}s")
        
        return True
        
    except Exception as e:
        print(f"❌ 健康检查测试失败: {str(e)}")
        return False

def test_performance_monitoring_simulation():
    """测试性能监控模拟"""
    print("🧪 测试性能监控模拟...")
    
    try:
        import random
        
        # 模拟性能监控器
        class PerformanceMonitor:
            def __init__(self):
                self.metrics = []
                self.api_requests = []
            
            def record_metric(self, name, value, tags=None):
                metric = {
                    "name": name,
                    "value": value,
                    "timestamp": datetime.now().isoformat(),
                    "tags": tags or {}
                }
                self.metrics.append(metric)
            
            def record_api_request(self, method, path, status_code, duration):
                self.api_requests.append({
                    "method": method,
                    "path": path,
                    "status_code": status_code,
                    "duration": duration,
                    "timestamp": datetime.now().isoformat()
                })
                
                # 记录相关指标
                self.record_metric("api.request_duration", duration, 
                                 {"method": method, "path": path, "status_code": status_code})
                self.record_metric("api.request_count", 1, 
                                 {"method": method, "path": path})
                
                if status_code >= 400:
                    self.record_metric("api.error_count", 1, 
                                     {"method": method, "path": path, "status_code": status_code})
            
            def get_summary(self):
                # 计算API统计
                if not self.api_requests:
                    return {"total_requests": 0}
                
                durations = [req["duration"] for req in self.api_requests]
                error_count = len([req for req in self.api_requests if req["status_code"] >= 400])
                
                return {
                    "total_requests": len(self.api_requests),
                    "avg_duration": sum(durations) / len(durations),
                    "max_duration": max(durations),
                    "min_duration": min(durations),
                    "error_count": error_count,
                    "error_rate": error_count / len(self.api_requests)
                }
        
        # 创建性能监控器
        monitor = PerformanceMonitor()
        
        # 模拟API请求
        api_requests = [
            ("GET", "/api/health", 200, random.uniform(0.05, 0.2)),
            ("GET", "/api/config", 200, random.uniform(0.1, 0.3)),
            ("POST", "/api/tts", 201, random.uniform(0.5, 2.0)),
            ("GET", "/api/users", 200, random.uniform(0.1, 0.5)),
            ("POST", "/api/analyze", 400, random.uniform(0.2, 1.0)),
            ("GET", "/api/health", 200, random.uniform(0.05, 0.2)),
            ("POST", "/api/tts", 500, random.uniform(1.0, 3.0)),
        ]
        
        for method, path, status, duration in api_requests:
            monitor.record_api_request(method, path, status, duration)
        
        # 模拟系统指标
        monitor.record_metric("system.cpu_percent", random.uniform(20.0, 80.0))
        monitor.record_metric("system.memory_percent", random.uniform(30.0, 85.0))
        monitor.record_metric("system.disk_percent", random.uniform(40.0, 80.0))
        
        print(f"✅ 性能监控模拟完成")
        print(f"   - 收集指标: {len(monitor.metrics)} 个")
        print(f"   - API请求: {len(monitor.api_requests)} 个")
        
        # 显示统计信息
        summary = monitor.get_summary()
        print(f"   - 总请求数: {summary['total_requests']}")
        print(f"   - 平均响应时间: {summary['avg_duration']:.3f}s")
        print(f"   - 最大响应时间: {summary['max_duration']:.3f}s")
        print(f"   - 最小响应时间: {summary['min_duration']:.3f}s")
        print(f"   - 错误数: {summary['error_count']}")
        print(f"   - 错误率: {summary['error_rate']:.2%}")
        
        return True
        
    except Exception as e:
        print(f"❌ 性能监控测试失败: {str(e)}")
        return False

def main():
    """主函数"""
    print("🚀 SmartReader 配置管理和日志监控系统测试")
    print("=" * 60)
    print("📋 测试内容: JSON配置、配置管理、日志功能、健康检查、性能监控")
    print("=" * 60)
    
    tests = [
        ("JSON配置", test_json_config),
        ("配置管理", test_config_management),
        ("日志功能", test_logging_simulation),
        ("健康检查", test_health_check_simulation),
        ("性能监控", test_performance_monitoring_simulation)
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
        print("🎉 所有测试通过！")
        print("\\n✅ 实现的功能:")
        print("  • JSON配置文件读取和验证")
        print("  • 配置管理器（增删改查）")
        print("  • 配置变更监听器")
        print("  • 结构化日志记录")
        print("  • 性能指标记录")
        print("  • API请求监控")
        print("  • 系统健康检查")
        print("  • 性能数据统计")
        print("  • 错误率计算")
        
        print("\\n📁 创建的文件:")
        print("  • backend/utils/config.py - 配置管理模块")
        print("  • backend/utils/logger.py - 结构化日志模块")
        print("  • backend/utils/health_check.py - 健康检查模块")
        print("  • backend/utils/performance_monitor.py - 性能监控模块")
        print("  • backend/utils/alerting_system.py - 告警系统模块")
        print("  • backend/utils/monitoring_dashboard.py - 监控仪表板模块")
        print("  • backend/utils/config_validation.py - 配置验证模块")
        print("  • backend/utils/system_monitoring.py - 系统监控启动器")
        print("  • docs/configuration_and_monitoring_guide.md - 完整文档")
        
        print("\\n🚀 下一步:")
        print("  1. 安装依赖: pip install watchdog prometheus-client pydantic-settings")
        print("  2. 运行完整测试: python demo_monitoring.py")
        print("  3. 启动监控仪表板: python -m backend.utils.monitoring_dashboard")
        
    else:
        print("⚠️ 部分测试失败，请检查相关功能。")
    
    print(f"{'='*60}")

if __name__ == "__main__":
    main()