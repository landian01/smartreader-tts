# -*- coding: utf-8 -*-
"""
System Monitoring Launcher
系统监控启动器
"""

import time
import signal
import threading
from typing import Optional
from .logger import get_logger
from .config import get_config, get_monitoring_config
from .health_check import get_health_manager, initialize_health_checks
from .performance_monitor import get_performance_monitor, initialize_performance_monitoring
from .alerting_system import get_alerting_system, initialize_alerting_system
from .monitoring_dashboard import get_dashboard, initialize_monitoring
from .exceptions import SmartReaderException

logger = get_logger("system_monitoring")


class SystemMonitoringLauncher:
    """系统监控启动器"""
    
    def __init__(self):
        self.health_manager = None
        self.performance_monitor = None
        self.alerting_system = None
        self.dashboard = None
        self.running = False
        self.monitoring_thread = None
        
    def start(self) -> None:
        """启动系统监控"""
        if self.running:
            logger.warning("系统监控已经在运行中")
            return
            
        try:
            logger.info("🚀 启动系统监控...")
            
            # 初始化配置
            config = get_config()
            monitoring_config = get_monitoring_config()
            
            # 初始化健康检查
            if monitoring_config.get("enable_health_check", True):
                initialize_health_checks()
                self.health_manager = get_health_manager()
                self.health_manager.start()
                logger.info("✅ 健康检查已启动")
                
            # 初始化性能监控
            if monitoring_config.get("enable_metrics", True):
                initialize_performance_monitoring()
                self.performance_monitor = get_performance_monitor()
                self.performance_monitor.start()
                logger.info("✅ 性能监控已启动")
                
            # 初始化报警系统
            if monitoring_config.get("enable_alerts", True):
                initialize_alerting_system()
                self.alerting_system = get_alerting_system()
                logger.info("✅ 报警系统已启动")
                
            # 初始化监控仪表板
            if monitoring_config.get("enable_dashboard", True):
                self.dashboard = get_dashboard()
                logger.info("✅ 监控仪表板已初始化")
                
            # 启动监控线程
            self.running = True
            self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
            self.monitoring_thread.start()
            
            # 注册信号处理
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)
            
            logger.info("🎉 系统监控启动完成")
            
        except Exception as e:
            logger.error(f"❌ 系统监控启动失败: {str(e)}")
            raise SmartReaderException(f"系统监控启动失败: {str(e)}")
            
    def stop(self) -> None:
        """停止系统监控"""
        if not self.running:
            return
            
        logger.info("🛑 停止系统监控...")
        
        self.running = False
        
        # 停止健康检查
        if self.health_manager:
            self.health_manager.stop()
            
        # 停止性能监控
        if self.performance_monitor:
            self.performance_monitor.stop()
            
        # 停止报警系统
        if self.alerting_system:
            self.alerting_system.stop()
            
        # 等待监控线程结束
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
            
        logger.info("✅ 系统监控已停止")
        
    def _monitoring_loop(self) -> None:
        """监控循环"""
        while self.running:
            try:
                # 定期收集和报告监控数据
                self._collect_and_report_metrics()
                
                # 检查系统健康状态
                self._check_system_health()
                
                # 清理过期数据
                self._cleanup_expired_data()
                
                # 等待下一个周期
                time.sleep(60)
                
            except Exception as e:
                logger.error(f"❌ 监控循环执行失败: {str(e)}")
                time.sleep(30)
                
    def _collect_and_report_metrics(self) -> None:
        """收集和报告指标"""
        if self.performance_monitor:
            try:
                # 获取性能报告
                report = self.performance_monitor.get_performance_report()
                
                # 记录关键指标
                logger.debug(f"📊 系统性能报告: {report['health_status']}")
                
                # 如果有报警系统，处理指标
                if self.alerting_system:
                    # 处理系统指标
                    system_metrics = report.get('system_metrics', {})
                    
                    # CPU使用率
                    if 'system.cpu_percent' in system_metrics:
                        cpu_summary = system_metrics['system.cpu_percent']
                        if cpu_summary and 'avg' in cpu_summary:
                            self.alerting_system.process_metric(
                                'system.cpu_percent',
                                cpu_summary['avg']
                            )
                            
                    # 内存使用率
                    if 'system.memory_percent' in system_metrics:
                        memory_summary = system_metrics['system.memory_percent']
                        if memory_summary and 'avg' in memory_summary:
                            self.alerting_system.process_metric(
                                'system.memory_percent',
                                memory_summary['avg']
                            )
                            
                    # 磁盘使用率
                    if 'system.disk_percent' in system_metrics:
                        disk_summary = system_metrics['system.disk_percent']
                        if disk_summary and 'avg' in disk_summary:
                            self.alerting_system.process_metric(
                                'system.disk_percent',
                                disk_summary['avg']
                            )
                            
                    # API性能指标
                    if 'api' in system_metrics:
                        api_metrics = system_metrics['api']
                        
                        # 响应时间
                        if 'p95_response_time' in api_metrics:
                            self.alerting_system.process_metric(
                                'api.response_time',
                                api_metrics['p95_response_time']
                            )
                            
                        # 错误率
                        if 'error_rate' in api_metrics:
                            self.alerting_system.process_metric(
                                'api.error_rate',
                                api_metrics['error_rate']
                            )
                            
            except Exception as e:
                logger.error(f"❌ 收集和报告指标失败: {str(e)}")
                
    def _check_system_health(self) -> None:
        """检查系统健康状态"""
        if self.health_manager:
            try:
                health_status = self.health_manager.get_health_status()
                
                # 记录健康状态
                if health_status['status'] != 'healthy':
                    logger.warning(f"⚠️ 系统健康状态: {health_status['status']}")
                    
                # 检查各个组件的健康状态
                for check_name, check_result in health_status.get('checks', {}).items():
                    if check_result.get('status') != 'healthy':
                        logger.warning(f"⚠️ 组件 {check_name} 状态异常: {check_result.get('status')}")
                        
            except Exception as e:
                logger.error(f"❌ 检查系统健康状态失败: {str(e)}")
                
    def _cleanup_expired_data(self) -> None:
        """清理过期数据"""
        try:
            # 清理性能监控数据
            if self.performance_monitor:
                # 清理7天前的数据
                from datetime import datetime, timedelta
                cutoff_time = datetime.now() - timedelta(days=7)
                
                # 这里可以添加数据清理逻辑
                # 目前由指标收集器的max_size参数自动控制
                
            # 清理告警历史
            if self.alerting_system:
                # 清理30天前的告警历史
                # 目前由告警存储的max_alerts参数自动控制
                pass
                
        except Exception as e:
            logger.error(f"❌ 清理过期数据失败: {str(e)}")
            
    def _signal_handler(self, signum, frame):
        """信号处理器"""
        logger.info(f"📡 收到信号 {signum}，正在停止系统监控...")
        self.stop()
        
    def get_status(self) -> dict:
        """获取监控状态"""
        return {
            "running": self.running,
            "health_check": self.health_manager is not None,
            "performance_monitor": self.performance_monitor is not None,
            "alerting_system": self.alerting_system is not None,
            "dashboard": self.dashboard is not None,
            "active_alerts": len(self.alerting_system.get_active_alerts()) if self.alerting_system else 0
        }
        
    def get_dashboard_url(self) -> Optional[str]:
        """获取仪表板URL"""
        if self.dashboard:
            config = get_monitoring_config()
            port = config.get("metrics_port", 8081)
            return f"http://localhost:{port}"
        return None


# 全局监控启动器实例
monitoring_launcher = SystemMonitoringLauncher()


def get_monitoring_launcher() -> SystemMonitoringLauncher:
    """
    获取监控启动器实例
    
    Returns:
        SystemMonitoringLauncher: 监控启动器
    """
    return monitoring_launcher


def start_system_monitoring() -> None:
    """启动系统监控"""
    launcher = get_monitoring_launcher()
    launcher.start()


def stop_system_monitoring() -> None:
    """停止系统监控"""
    launcher = get_monitoring_launcher()
    launcher.stop()


def initialize_all_monitoring() -> None:
    """
    初始化所有监控组件
    """
    try:
        initialize_monitoring()
        logger.info("✅ 所有监控组件初始化完成")
    except Exception as e:
        logger.error(f"❌ 监控组件初始化失败: {str(e)}")
        raise SmartReaderException(f"监控组件初始化失败: {str(e)}")


# 使用示例
if __name__ == "__main__":
    try:
        # 启动系统监控
        start_system_monitoring()
        
        # 获取状态
        launcher = get_monitoring_launcher()
        print(f"监控状态: {launcher.get_status()}")
        
        # 获取仪表板URL
        dashboard_url = launcher.get_dashboard_url()
        if dashboard_url:
            print(f"监控仪表板: {dashboard_url}")
            
        # 保持运行
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\\n正在停止监控...")
            stop_system_monitoring()
            
    except Exception as e:
        print(f"启动监控失败: {str(e)}")