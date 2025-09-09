# -*- coding: utf-8 -*-
"""
System Monitoring Demo
系统监控演示
"""

import time
import threading
import random
from datetime import datetime, timedelta
from backend.utils.config import get_config, get_monitoring_config
from backend.utils.logger import get_logger
from backend.utils.health_check import get_health_manager
from backend.utils.performance_monitor import get_performance_monitor
from backend.utils.alerting_system import get_alerting_system
from backend.utils.system_monitoring import get_monitoring_launcher
from backend.utils.monitoring_dashboard import get_dashboard

logger = get_logger("monitoring_demo")


class MonitoringDemo:
    """监控演示"""
    
    def __init__(self):
        self.running = False
        self.demo_thread = None
        
    def start(self):
        """启动演示"""
        if self.running:
            logger.warning("演示已经在运行中")
            return
            
        logger.info("🚀 启动系统监控演示...")
        
        try:
            # 启动系统监控
            launcher = get_monitoring_launcher()
            launcher.start()
            
            # 获取各个组件
            self.health_manager = get_health_manager()
            self.performance_monitor = get_performance_monitor()
            self.alerting_system = get_alerting_system()
            self.dashboard = get_dashboard()
            
            # 启动演示线程
            self.running = True
            self.demo_thread = threading.Thread(target=self._demo_loop, daemon=True)
            self.demo_thread.start()
            
            logger.info("🎉 系统监控演示启动完成")
            self._print_status()
            
        except Exception as e:
            logger.error(f"❌ 启动演示失败: {str(e)}")
            
    def stop(self):
        """停止演示"""
        if not self.running:
            return
            
        logger.info("🛑 停止系统监控演示...")
        
        self.running = False
        
        if self.demo_thread:
            self.demo_thread.join(timeout=5)
            
        # 停止系统监控
        launcher = get_monitoring_launcher()
        launcher.stop()
        
        logger.info("✅ 系统监控演示已停止")
        
    def _demo_loop(self):
        """演示循环"""
        logger.info("🔄 开始演示循环...")
        
        while self.running:
            try:
                # 模拟系统活动
                self._simulate_system_activity()
                
                # 显示当前状态
                self._display_current_status()
                
                # 等待一段时间
                time.sleep(10)
                
            except Exception as e:
                logger.error(f"❌ 演示循环执行失败: {str(e)}")
                time.sleep(5)
                
    def _simulate_system_activity(self):
        """模拟系统活动"""
        # 模拟API请求
        self._simulate_api_requests()
        
        # 模拟系统指标
        self._simulate_system_metrics()
        
        # 模拟告警条件
        self._simulate_alert_conditions()
        
    def _simulate_api_requests(self):
        """模拟API请求"""
        endpoints = ["/api/health", "/api/config", "/api/tts", "/api/analyze"]
        methods = ["GET", "POST"]
        
        # 模拟多个API请求
        for i in range(5):
            method = random.choice(methods)
            endpoint = random.choice(endpoints)
            
            # 随机响应时间和状态码
            response_time = random.uniform(0.05, 2.0)
            status_code = 200 if random.random() > 0.1 else 500
            
            # 记录API请求
            self.performance_monitor.record_api_request(
                method, endpoint, status_code, response_time
            )
            
            time.sleep(0.1)
            
    def _simulate_system_metrics(self):
        """模拟系统指标"""
        # 模拟CPU使用率
        cpu_usage = random.uniform(20.0, 90.0)
        self.alerting_system.process_metric("system.cpu_percent", cpu_usage)
        
        # 模拟内存使用率
        memory_usage = random.uniform(30.0, 85.0)
        self.alerting_system.process_metric("system.memory_percent", memory_usage)
        
        # 模拟磁盘使用率
        disk_usage = random.uniform(40.0, 80.0)
        self.alerting_system.process_metric("system.disk_percent", disk_usage)
        
        # 模拟API响应时间
        api_response_time = random.uniform(0.1, 3.0)
        self.alerting_system.process_metric("api.response_time", api_response_time)
        
        # 模拟错误率
        error_rate = random.uniform(0.0, 0.2)
        self.alerting_system.process_metric("api.error_rate", error_rate)
        
    def _simulate_alert_conditions(self):
        """模拟告警条件"""
        # 随机触发高CPU使用率告警
        if random.random() < 0.1:  # 10%概率
            high_cpu = random.uniform(85.0, 95.0)
            self.alerting_system.process_metric("system.cpu_percent", high_cpu)
            logger.warning(f"🚨 模拟高CPU使用率: {high_cpu:.1f}%")
            
        # 随机触发高内存使用率告警
        if random.random() < 0.1:  # 10%概率
            high_memory = random.uniform(90.0, 98.0)
            self.alerting_system.process_metric("system.memory_percent", high_memory)
            logger.warning(f"🚨 模拟高内存使用率: {high_memory:.1f}%")
            
        # 随机触发API响应时间告警
        if random.random() < 0.1:  # 10%概率
            slow_response = random.uniform(5.0, 10.0)
            self.alerting_system.process_metric("api.response_time", slow_response)
            logger.warning(f"🚨 模拟慢API响应: {slow_response:.2f}s")
            
    def _display_current_status(self):
        """显示当前状态"""
        try:
            # 获取健康状态
            health_status = self.health_manager.get_health_status()
            
            # 获取性能报告
            performance_report = self.performance_monitor.get_performance_report()
            
            # 获取告警状态
            active_alerts = self.alerting_system.get_active_alerts()
            
            # 显示状态信息
            logger.info("📊 当前系统状态:")
            logger.info(f"  健康状态: {health_status['status']}")
            logger.info(f"  活跃检查: {health_status['healthy_checks']}/{health_status['total_checks']}")
            logger.info(f"  系统健康度: {performance_report['health_status']}")
            logger.info(f"  活跃告警: {len(active_alerts)}")
            
            # 显示性能指标
            system_metrics = performance_report.get('system_metrics', {})
            if 'api' in system_metrics:
                api_metrics = system_metrics['api']
                logger.info(f"  API请求数: {api_metrics.get('total_requests', 0)}")
                logger.info(f"  平均响应时间: {api_metrics.get('avg_response_time', 0):.3f}s")
                logger.info(f"  错误率: {api_metrics.get('error_rate', 0):.2%}")
                
            # 显示告警信息
            if active_alerts:
                logger.warning("⚠️ 当前活跃告警:")
                for alert in active_alerts:
                    logger.warning(f"  - {alert.title}: {alert.message}")
                    
        except Exception as e:
            logger.error(f"❌ 显示状态失败: {str(e)}")
            
    def _print_status(self):
        """打印状态信息"""
        launcher = get_monitoring_launcher()
        status = launcher.get_status()
        
        print("🎯 SmartReader 系统监控演示")
        print("=" * 50)
        print(f"✅ 监控状态: {'运行中' if status['running'] else '已停止'}")
        print(f"✅ 健康检查: {'已启用' if status['health_check'] else '已禁用'}")
        print(f"✅ 性能监控: {'已启用' if status['performance_monitor'] else '已禁用'}")
        print(f"✅ 报警系统: {'已启用' if status['alerting_system'] else '已禁用'}")
        print(f"✅ 监控仪表板: {'已启用' if status['dashboard'] else '已禁用'}")
        print(f"🚨 当前告警: {status['active_alerts']}")
        
        dashboard_url = launcher.get_dashboard_url()
        if dashboard_url:
            print(f"🌐 监控仪表板: {dashboard_url}")
            
        print("\\n📋 功能说明:")
        print("  • 实时系统资源监控 (CPU、内存、磁盘)")
        print("  • API性能监控 (响应时间、错误率)")
        print("  • 智能告警系统 (阈值检测、通知)")
        print("  • 健康检查机制 (组件状态监控)")
        print("  • 配置热重载 (配置文件变更监控)")
        print("  • 监控仪表板 (Web界面)")
        print("  • 结构化日志 (JSON格式日志)")
        print("  • 性能指标收集 (历史数据分析)")
        
        print("\\n🔄 演示内容:")
        print("  • 模拟API请求和响应")
        print("  • 模拟系统资源使用")
        print("  • 模拟告警条件触发")
        print("  • 实时状态监控和报告")
        
        print("\\n⚡ 快速操作:")
        print("  • 按 Ctrl+C 停止演示")
        print("  • 访问监控仪表板查看详细信息")
        print("  • 查看日志文件了解详细运行情况")
        
        print("\\n" + "=" * 50)


def main():
    """主函数"""
    demo = MonitoringDemo()
    
    try:
        # 启动演示
        demo.start()
        
        # 保持运行
        print("\\n🔄 演示正在运行中，按 Ctrl+C 停止...")
        
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\\n\\n🛑 收到停止信号，正在关闭演示...")
        demo.stop()
        print("✅ 演示已停止")
        
    except Exception as e:
        print(f"❌ 演示运行失败: {str(e)}")
        demo.stop()


if __name__ == "__main__":
    main()