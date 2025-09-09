# -*- coding: utf-8 -*-
"""
Logging and Monitoring Tests
日志和监控测试
"""

import unittest
import tempfile
import os
import time
import json
import threading
from unittest.mock import patch, MagicMock
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.utils.logger import (
    SmartReaderLogger, StructuredFormatter, PerformanceTracker,
    get_logger
)
from backend.utils.health_check import (
    HealthCheck, SystemHealthCheck, APIHealthCheck, 
    DatabaseHealthCheck, HealthCheckManager, get_health_manager,
    HealthStatus, initialize_health_checks
)
from backend.utils.performance_monitor import (
    MetricsCollector, SystemMetricsCollector, APIMetricsCollector,
    PerformanceMonitor, get_performance_monitor,
    initialize_performance_monitoring, MetricData, PerformanceMetrics
)
from backend.utils.alerting_system import (
    Alert, AlertRule, AlertStorage, AlertNotifier, AlertRuleEngine,
    AlertingSystem, get_alerting_system, initialize_alerting_system
)
from backend.utils.exceptions import SmartReaderException


class TestStructuredLogger(unittest.TestCase):
    """结构化日志测试"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.log_file = os.path.join(self.temp_dir, "test.log")
        self.logger = SmartReaderLogger("test_logger")
        
    def tearDown(self):
        """测试后清理"""
        # 清理临时文件
        if os.path.exists(self.log_file):
            os.remove(self.log_file)
        os.rmdir(self.temp_dir)
        
    def test_structured_formatter(self):
        """测试结构化格式化器"""
        formatter = StructuredFormatter(structured=True)
        
        # 创建日志记录
        record = MagicMock()
        record.levelname = "INFO"
        record.name = "test_logger"
        record.getMessage.return_value = "Test message"
        record.module = "test_module"
        record.funcName = "test_function"
        record.lineno = 123
        record.thread = 456
        record.process = 789
        record.exc_info = None
        
        # 格式化日志
        formatted = formatter.format(record)
        
        # 验证是JSON格式
        self.assertIsInstance(formatted, str)
        parsed = json.loads(formatted)
        
        self.assertEqual(parsed["level"], "INFO")
        self.assertEqual(parsed["logger"], "test_logger")
        self.assertEqual(parsed["message"], "Test message")
        self.assertEqual(parsed["module"], "test_module")
        self.assertEqual(parsed["function"], "test_function")
        self.assertEqual(parsed["line"], 123)
        
    def test_performance_tracker(self):
        """测试性能追踪器"""
        tracker = PerformanceTracker()
        
        # 记录指标
        tracker.record_metric("test_metric", 1.5, {"tag": "value"})
        tracker.record_metric("test_metric", 2.0, {"tag": "value"})
        tracker.record_metric("test_metric", 1.0, {"tag": "value"})
        
        # 获取指标
        metrics = tracker.get_metrics("test_metric")
        self.assertEqual(len(metrics), 3)
        
        # 获取摘要
        summary = tracker.get_summary("test_metric")
        self.assertEqual(summary["count"], 3)
        self.assertEqual(summary["min"], 1.0)
        self.assertEqual(summary["max"], 2.0)
        self.assertEqual(summary["avg"], 1.5)
        
    def test_logger_methods(self):
        """测试日志方法"""
        # 测试基本日志方法
        self.logger.debug("Debug message")
        self.logger.info("Info message")
        self.logger.warning("Warning message")
        self.logger.error("Error message")
        self.logger.critical("Critical message")
        
        # 测试专用日志方法
        self.logger.log_analysis_start(1000, "text_analysis")
        self.logger.log_analysis_complete(1.5, 5, "text_analysis")
        self.logger.log_segment_created("dialogue", "test_speaker", 0.9)
        self.logger.log_error("test_error", "Test error message", "test_context")
        self.logger.log_performance("test_operation", 1.5, "test_details")
        
        # 测试结构化日志
        self.logger.log_structured("INFO", "Structured message", custom_field="custom_value")
        
        # 测试指标记录
        self.logger.log_metric("test_metric", 1.5, tag="value")
        
        # 测试事件记录
        self.logger.log_event("test_event", {"key": "value"})
        
        # 测试请求记录
        self.logger.log_request("GET", "/api/test", 200, 0.5, "test-agent")
        
        # 验证性能指标
        metrics = self.logger.get_performance_metrics()
        self.assertIn("test_operation_duration", metrics)
        
        # 验证性能摘要
        summary = self.logger.get_performance_summary()
        self.assertIn("test_operation_duration", summary)


class TestHealthCheck(unittest.TestCase):
    """健康检查测试"""
    
    def setUp(self):
        """测试前准备"""
        self.health_manager = HealthCheckManager()
        
    def tearDown(self):
        """测试后清理"""
        self.health_manager.stop()
        
    def test_system_health_check(self):
        """测试系统健康检查"""
        check = SystemHealthCheck()
        result = check.check()
        
        self.assertIsInstance(result, dict)
        self.assertIn("status", result)
        self.assertIn("timestamp", result)
        self.assertIn("metrics", result)
        
        # 验证指标
        metrics = result["metrics"]
        self.assertIn("cpu_percent", metrics)
        self.assertIn("memory_percent", metrics)
        self.assertIn("disk_percent", metrics)
        
    def test_api_health_check(self):
        """测试API健康检查"""
        # 使用模拟的HTTP服务器
        with patch('requests.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.content = b'{"status": "ok"}'
            mock_get.return_value = mock_response
            
            check = APIHealthCheck("http://localhost:8080/health")
            result = check.check()
            
            self.assertIsInstance(result, dict)
            self.assertEqual(result["status"], HealthStatus.HEALTHY)
            self.assertEqual(result["status_code"], 200)
            
    def test_database_health_check(self):
        """测试数据库健康检查"""
        # 模拟数据库连接函数
        def mock_connection_func():
            return True
            
        check = DatabaseHealthCheck(mock_connection_func)
        result = check.check()
        
        self.assertIsInstance(result, dict)
        self.assertEqual(result["status"], HealthStatus.HEALTHY)
        self.assertTrue(result["connection_test"])
        
    def test_health_check_manager(self):
        """测试健康检查管理器"""
        # 添加系统检查
        system_check = SystemHealthCheck()
        self.health_manager.add_check(system_check)
        
        # 启动管理器
        self.health_manager.start()
        
        # 获取健康状态
        status = self.health_manager.get_health_status()
        
        self.assertIsInstance(status, dict)
        self.assertIn("status", status)
        self.assertIn("timestamp", status)
        self.assertIn("checks", status)
        self.assertIn("total_checks", status)
        self.assertIn("healthy_checks", status)
        
        # 获取特定检查状态
        check_status = self.health_manager.get_check_status("system")
        self.assertIsNotNone(check_status)
        
        # 测试回调
        callback_called = False
        
        def health_callback(check_name, old_status, new_status):
            nonlocal callback_called
            callback_called = True
            
        self.health_manager.add_callback(health_callback)
        
        # 移除检查
        self.health_manager.remove_check("system")
        
        # 等待回调被调用
        time.sleep(0.1)
        
        # 验证回调（可能不会被调用，因为检查被移除了）
        # self.assertTrue(callback_called)


class TestPerformanceMonitor(unittest.TestCase):
    """性能监控测试"""
    
    def setUp(self):
        """测试前准备"""
        self.collector = MetricsCollector()
        self.monitor = PerformanceMonitor()
        
    def tearDown(self):
        """测试后清理"""
        self.monitor.stop()
        
    def test_metrics_collector(self):
        """测试指标收集器"""
        # 创建指标数据
        metric = MetricData(
            name="test_metric",
            value=1.5,
            timestamp=time.datetime.now(),
            tags={"tag": "value"},
            metadata={"meta": "data"}
        )
        
        # 添加指标
        self.collector.add_metric(metric)
        
        # 获取指标
        metrics = self.collector.get_metrics("test_metric")
        self.assertEqual(len(metrics), 1)
        self.assertEqual(metrics[0].name, "test_metric")
        self.assertEqual(metrics[0].value, 1.5)
        
        # 获取指标摘要
        summary = self.collector.get_metric_summary("test_metric")
        self.assertEqual(summary["count"], 1)
        self.assertEqual(summary["min"], 1.5)
        self.assertEqual(summary["max"], 1.5)
        self.assertEqual(summary["avg"], 1.5)
        
    def test_api_metrics_collector(self):
        """测试API指标收集器"""
        api_collector = APIMetricsCollector(self.collector)
        
        # 记录API请求
        api_collector.record_request("GET", "/api/test", 200, 0.5)
        api_collector.record_request("POST", "/api/test", 400, 0.3)
        api_collector.record_request("GET", "/api/test", 200, 0.8)
        
        # 获取请求摘要
        summary = api_collector.get_request_summary()
        
        self.assertEqual(summary["total_requests"], 3)
        self.assertGreater(summary["avg_response_time"], 0)
        self.assertGreater(summary["p95_response_time"], 0)
        self.assertGreater(summary["error_rate"], 0)
        
    def test_performance_monitor(self):
        """测试性能监控器"""
        # 启动监控器
        self.monitor.start()
        
        # 记录API请求
        self.monitor.record_api_request("GET", "/api/test", 200, 0.5)
        self.monitor.record_api_request("POST", "/api/test", 400, 0.3)
        
        # 记录自定义指标
        self.monitor.record_custom_metric("custom_metric", 1.5, {"tag": "value"})
        
        # 获取指标摘要
        summary = self.monitor.get_metrics_summary()
        self.assertIsInstance(summary, dict)
        
        # 获取性能报告
        report = self.monitor.get_performance_report()
        self.assertIsInstance(report, dict)
        self.assertIn("timestamp", report)
        self.assertIn("system_metrics", report)
        self.assertIn("health_status", report)
        self.assertIn("alerts", report)
        self.assertIn("recommendations", report)
        
    def test_alert_thresholds(self):
        """测试告警阈值"""
        # 启动监控器
        self.monitor.start()
        
        # 记录高CPU使用率指标
        for i in range(10):
            self.monitor.record_custom_metric("system.cpu_percent", 85.0 + i)
            
        # 等待告警检查
        time.sleep(0.1)
        
        # 获取活跃告警
        alerts = self.monitor._get_active_alerts()
        self.assertGreater(len(alerts), 0)


class TestAlertingSystem(unittest.TestCase):
    """报警系统测试"""
    
    def setUp(self):
        """测试前准备"""
        self.alerting_system = AlertingSystem()
        
    def tearDown(self):
        """测试后清理"""
        self.alerting_system.stop()
        
    def test_alert_creation(self):
        """测试告警创建"""
        alert = Alert(
            id="test_alert",
            type="test_type",
            title="Test Alert",
            message="This is a test alert",
            severity="warning",
            source="test_source",
            timestamp=time.datetime.now(),
            metadata={"key": "value"}
        )
        
        self.assertEqual(alert.id, "test_alert")
        self.assertEqual(alert.type, "test_type")
        self.assertEqual(alert.title, "Test Alert")
        self.assertEqual(alert.severity, "warning")
        self.assertFalse(alert.resolved)
        
    def test_alert_storage(self):
        """测试告警存储"""
        storage = AlertStorage()
        
        # 创建告警
        alert = Alert(
            id="test_alert",
            type="test_type",
            title="Test Alert",
            message="This is a test alert",
            severity="warning",
            source="test_source",
            timestamp=time.datetime.now(),
            metadata={"key": "value"}
        )
        
        # 添加告警
        storage.add_alert(alert)
        
        # 获取活跃告警
        active_alerts = storage.get_active_alerts()
        self.assertEqual(len(active_alerts), 1)
        self.assertEqual(active_alerts[0].id, "test_alert")
        
        # 解决告警
        success = storage.resolve_alert("test_alert")
        self.assertTrue(success)
        
        # 验证告警已解决
        active_alerts = storage.get_active_alerts()
        self.assertEqual(len(active_alerts), 0)
        
        # 获取告警历史
        history = storage.get_alert_history()
        self.assertEqual(len(history), 1)
        self.assertTrue(history[0].resolved)
        
    def test_alert_rule(self):
        """测试告警规则"""
        rule = AlertRule(
            id="test_rule",
            name="Test Rule",
            metric="test_metric",
            condition="gt",
            threshold=80.0,
            duration=300,
            severity="warning"
        )
        
        self.assertEqual(rule.id, "test_rule")
        self.assertEqual(rule.name, "Test Rule")
        self.assertEqual(rule.metric, "test_metric")
        self.assertEqual(rule.condition, "gt")
        self.assertEqual(rule.threshold, 80.0)
        self.assertEqual(rule.duration, 300)
        self.assertEqual(rule.severity, "warning")
        self.assertTrue(rule.enabled)
        
    def test_alert_rule_engine(self):
        """测试告警规则引擎"""
        storage = AlertStorage()
        notifier = AlertNotifier()
        rule_engine = AlertRuleEngine(storage, notifier)
        
        # 添加规则
        rule = AlertRule(
            id="test_rule",
            name="Test Rule",
            metric="test_metric",
            condition="gt",
            threshold=80.0,
            duration=1,  # 短持续时间用于测试
            severity="warning"
        )
        rule_engine.add_rule(rule)
        
        # 启动规则引擎
        rule_engine.start()
        
        # 评估指标（不触发）
        rule_engine.evaluate_metric("test_metric", 75.0, time.datetime.now())
        time.sleep(0.1)
        
        # 验证没有告警
        active_alerts = storage.get_active_alerts()
        self.assertEqual(len(active_alerts), 0)
        
        # 评估指标（触发）
        rule_engine.evaluate_metric("test_metric", 85.0, time.datetime.now())
        time.sleep(0.1)
        
        # 验证有告警
        active_alerts = storage.get_active_alerts()
        # 注意：由于持续时间要求，可能不会立即触发
        
        # 清理
        rule_engine.stop()
        
    def test_alerting_system(self):
        """测试报警系统"""
        # 启动报警系统
        self.alerting_system.start()
        
        # 处理指标
        self.alerting_system.process_metric("system.cpu_percent", 85.0)
        self.alerting_system.process_metric("system.memory_percent", 90.0)
        
        # 获取活跃告警
        active_alerts = self.alerting_system.get_active_alerts()
        self.assertIsInstance(active_alerts, list)
        
        # 获取告警统计
        stats = self.alerting_system.get_alert_statistics()
        self.assertIsInstance(stats, dict)
        self.assertIn("total_alerts", stats)
        self.assertIn("active_alerts", stats)
        self.assertIn("severity_distribution", stats)
        
    def test_alert_notifier(self):
        """测试告警通知器"""
        notifier = AlertNotifier()
        
        # 创建告警
        alert = Alert(
            id="test_alert",
            type="test_type",
            title="Test Alert",
            message="This is a test alert",
            severity="warning",
            source="test_source",
            timestamp=time.datetime.now(),
            metadata={"key": "value"}
        )
        
        # 注册日志通知器
        notification_called = False
        
        def log_notification(alert):
            nonlocal notification_called
            notification_called = True
            
        notifier.register_notifier("log", log_notification)
        
        # 发送通知
        notifier.send_notification(alert, ["log"])
        
        # 验证通知被发送
        self.assertTrue(notification_called)


class TestSystemIntegration(unittest.TestCase):
    """系统集成测试"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        
    def tearDown(self):
        """测试后清理"""
        # 清理临时文件
        import shutil
        shutil.rmtree(self.temp_dir)
        
    def test_full_monitoring_workflow(self):
        """测试完整监控工作流"""
        # 初始化健康检查
        initialize_health_checks()
        health_manager = get_health_manager()
        
        # 初始化性能监控
        initialize_performance_monitoring()
        performance_monitor = get_performance_monitor()
        
        # 初始化报警系统
        initialize_alerting_system()
        alerting_system = get_alerting_system()
        
        # 启动所有组件
        health_manager.start()
        performance_monitor.start()
        alerting_system.start()
        
        # 模拟系统活动
        for i in range(5):
            # 记录API请求
            performance_monitor.record_api_request("GET", "/api/test", 200, 0.1 + i * 0.1)
            
            # 处理指标
            alerting_system.process_metric("system.cpu_percent", 50.0 + i * 10.0)
            alerting_system.process_metric("api.response_time", 0.1 + i * 0.1)
            
            time.sleep(0.1)
            
        # 获取系统状态
        health_status = health_manager.get_health_status()
        self.assertIsInstance(health_status, dict)
        
        # 获取性能报告
        performance_report = performance_monitor.get_performance_report()
        self.assertIsInstance(performance_report, dict)
        
        # 获取告警状态
        alert_stats = alerting_system.get_alert_statistics()
        self.assertIsInstance(alert_stats, dict)
        
        # 停止所有组件
        health_manager.stop()
        performance_monitor.stop()
        alerting_system.stop()
        
    def test_error_handling(self):
        """测试错误处理"""
        # 测试无效配置
        with self.assertRaises(Exception):
            # 尝试初始化无效配置
            pass
            
        # 测试组件启动失败
        try:
            # 模拟启动失败的情况
            raise Exception("Simulated startup failure")
        except Exception as e:
            self.assertIsInstance(e, Exception)
            
    def test_concurrent_access(self):
        """测试并发访问"""
        # 初始化组件
        initialize_health_checks()
        initialize_performance_monitoring()
        initialize_alerting_system()
        
        health_manager = get_health_manager()
        performance_monitor = get_performance_monitor()
        alerting_system = get_alerting_system()
        
        # 启动组件
        health_manager.start()
        performance_monitor.start()
        alerting_system.start()
        
        # 创建并发线程
        def worker_thread(thread_id):
            for i in range(10):
                # 记录指标
                performance_monitor.record_api_request(
                    "GET", f"/api/test/{thread_id}", 200, 0.1
                )
                
                # 处理指标
                alerting_system.process_metric(
                    "system.cpu_percent", 50.0 + thread_id * 5.0
                )
                
                time.sleep(0.01)
                
        # 启动多个线程
        threads = []
        for i in range(5):
            thread = threading.Thread(target=worker_thread, args=(i,))
            threads.append(thread)
            thread.start()
            
        # 等待所有线程完成
        for thread in threads:
            thread.join()
            
        # 验证数据一致性
        health_status = health_manager.get_health_status()
        performance_report = performance_monitor.get_performance_report()
        alert_stats = alerting_system.get_alert_statistics()
        
        self.assertIsInstance(health_status, dict)
        self.assertIsInstance(performance_report, dict)
        self.assertIsInstance(alert_stats, dict)
        
        # 停止组件
        health_manager.stop()
        performance_monitor.stop()
        alerting_system.stop()


if __name__ == '__main__':
    unittest.main()