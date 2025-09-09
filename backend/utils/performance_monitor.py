# -*- coding: utf-8 -*-
"""
Performance Monitoring Utility
性能监控工具模块
"""

import time
import threading
import psutil
import gc
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from .logger import get_logger
from .config import get_config, get_performance_config
from .exceptions import SmartReaderException

logger = get_logger("performance_monitor")


@dataclass
class MetricData:
    """指标数据"""
    name: str
    value: float
    timestamp: datetime
    tags: Dict[str, str]
    metadata: Dict[str, Any]


@dataclass
class PerformanceMetrics:
    """性能指标集合"""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    memory_used: int
    memory_available: int
    disk_usage: float
    network_sent: int
    network_received: int
    process_count: int
    thread_count: int
    gc_count: int
    gc_time: float


class MetricsCollector:
    """指标收集器"""
    
    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self.metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=max_size))
        self.lock = threading.Lock()
        self.callbacks: List[Callable] = []
        
    def add_metric(self, metric: MetricData) -> None:
        """
        添加指标
        
        Args:
            metric: 指标数据
        """
        with self.lock:
            self.metrics[metric.name].append(metric)
            
        # 触发回调
        for callback in self.callbacks:
            try:
                callback(metric)
            except Exception as e:
                logger.error(f"❌ 指标回调执行失败: {str(e)}")
                
    def get_metrics(self, name: Optional[str] = None, 
                   start_time: Optional[datetime] = None,
                   end_time: Optional[datetime] = None) -> List[MetricData]:
        """
        获取指标
        
        Args:
            name: 指标名称
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            List[MetricData]: 指标列表
        """
        with self.lock:
            if name:
                metrics_list = list(self.metrics.get(name, []))
            else:
                metrics_list = []
                for metric_queue in self.metrics.values():
                    metrics_list.extend(metric_queue)
                    
            # 时间过滤
            if start_time:
                metrics_list = [m for m in metrics_list if m.timestamp >= start_time]
            if end_time:
                metrics_list = [m for m in metrics_list if m.timestamp <= end_time]
                
            return sorted(metrics_list, key=lambda x: x.timestamp)
            
    def get_metric_summary(self, name: str, 
                          start_time: Optional[datetime] = None,
                          end_time: Optional[datetime] = None) -> Dict[str, float]:
        """
        获取指标摘要统计
        
        Args:
            name: 指标名称
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            Dict[str, float]: 统计信息
        """
        metrics = self.get_metrics(name, start_time, end_time)
        
        if not metrics:
            return {}
            
        values = [m.value for m in metrics]
        
        return {
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "avg": sum(values) / len(values),
            "sum": sum(values),
            "p50": sorted(values)[int(len(values) * 0.5)],
            "p90": sorted(values)[int(len(values) * 0.9)],
            "p95": sorted(values)[int(len(values) * 0.95)],
            "p99": sorted(values)[int(len(values) * 0.99)]
        }
        
    def add_callback(self, callback: Callable) -> None:
        """
        添加指标回调
        
        Args:
            callback: 回调函数
        """
        self.callbacks.append(callback)
        
    def clear_metrics(self, name: Optional[str] = None) -> None:
        """
        清除指标
        
        Args:
            name: 指标名称，如果为None则清除所有指标
        """
        with self.lock:
            if name:
                self.metrics[name].clear()
            else:
                self.metrics.clear()


class SystemMetricsCollector:
    """系统指标收集器"""
    
    def __init__(self, collector: MetricsCollector):
        self.collector = collector
        self.running = False
        self.thread = None
        self.interval = 10  # 收集间隔（秒）
        
        # 网络统计基准
        self.network_stats = psutil.net_io_counters()
        
    def start(self) -> None:
        """启动收集器"""
        if self.running:
            return
            
        self.running = True
        self.thread = threading.Thread(target=self._collect_loop, daemon=True)
        self.thread.start()
        logger.info("🚀 系统指标收集器已启动")
        
    def stop(self) -> None:
        """停止收集器"""
        self.running = False
        if self.thread:
            self.thread.join()
        logger.info("🛑 系统指标收集器已停止")
        
    def _collect_loop(self) -> None:
        """收集循环"""
        while self.running:
            try:
                self._collect_system_metrics()
                time.sleep(self.interval)
            except Exception as e:
                logger.error(f"❌ 系统指标收集失败: {str(e)}")
                time.sleep(30)
                
    def _collect_system_metrics(self) -> None:
        """收集系统指标"""
        try:
            timestamp = datetime.now()
            
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            self.collector.add_metric(MetricData(
                name="system.cpu_percent",
                value=cpu_percent,
                timestamp=timestamp,
                tags={"type": "system"},
                metadata={}
            ))
            
            # 内存使用率
            memory = psutil.virtual_memory()
            self.collector.add_metric(MetricData(
                name="system.memory_percent",
                value=memory.percent,
                timestamp=timestamp,
                tags={"type": "system"},
                metadata={}
            ))
            
            self.collector.add_metric(MetricData(
                name="system.memory_used",
                value=memory.used,
                timestamp=timestamp,
                tags={"type": "system"},
                metadata={}
            ))
            
            # 磁盘使用率
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            self.collector.add_metric(MetricData(
                name="system.disk_percent",
                value=disk_percent,
                timestamp=timestamp,
                tags={"type": "system"},
                metadata={}
            ))
            
            # 网络统计
            current_net = psutil.net_io_counters()
            if self.network_stats:
                network_sent = current_net.bytes_sent - self.network_stats.bytes_sent
                network_received = current_net.bytes_recv - self.network_stats.bytes_recv
                
                self.collector.add_metric(MetricData(
                    name="system.network_sent",
                    value=network_sent,
                    timestamp=timestamp,
                    tags={"type": "system"},
                    metadata={}
                ))
                
                self.collector.add_metric(MetricData(
                    name="system.network_received",
                    value=network_received,
                    timestamp=timestamp,
                    tags={"type": "system"},
                    metadata={}
                ))
                
            self.network_stats = current_net
            
            # 进程数
            process_count = len(psutil.pids())
            self.collector.add_metric(MetricData(
                name="system.process_count",
                value=process_count,
                timestamp=timestamp,
                tags={"type": "system"},
                metadata={}
            ))
            
            # GC统计
            gc_stats = gc.get_stats()
            gc_count = sum(stat["count"] for stat in gc_stats)
            gc_time = sum(stat["time"] for stat in gc_stats)
            
            self.collector.add_metric(MetricData(
                name="system.gc_count",
                value=gc_count,
                timestamp=timestamp,
                tags={"type": "system"},
                metadata={}
            ))
            
            self.collector.add_metric(MetricData(
                name="system.gc_time",
                value=gc_time,
                timestamp=timestamp,
                tags={"type": "system"},
                metadata={}
            ))
            
        except Exception as e:
            logger.error(f"❌ 收集系统指标失败: {str(e)}")


class APIMetricsCollector:
    """API指标收集器"""
    
    def __init__(self, collector: MetricsCollector):
        self.collector = collector
        self.request_times = deque(maxlen=10000)
        self.request_counts = defaultdict(int)
        self.error_counts = defaultdict(int)
        self.lock = threading.Lock()
        
    def record_request(self, method: str, path: str, status_code: int, 
                      duration: float) -> None:
        """
        记录API请求
        
        Args:
            method: HTTP方法
            path: 请求路径
            status_code: 状态码
            duration: 响应时间
        """
        timestamp = datetime.now()
        
        with self.lock:
            self.request_times.append(duration)
            self.request_counts[f"{method} {path}"] += 1
            
            if status_code >= 400:
                self.error_counts[f"{method} {path}"] += 1
                
        # 记录指标
        self.collector.add_metric(MetricData(
            name="api.request_duration",
            value=duration,
            timestamp=timestamp,
            tags={"method": method, "path": path, "status_code": str(status_code)},
            metadata={}
        ))
        
        self.collector.add_metric(MetricData(
            name="api.request_count",
            value=1,
            timestamp=timestamp,
            tags={"method": method, "path": path},
            metadata={}
        ))
        
        # 记录错误率
        if status_code >= 400:
            self.collector.add_metric(MetricData(
                name="api.error_count",
                value=1,
                timestamp=timestamp,
                tags={"method": method, "path": path, "status_code": str(status_code)},
                metadata={}
            ))
            
    def get_request_summary(self, time_window: int = 300) -> Dict[str, Any]:
        """
        获取请求摘要
        
        Args:
            time_window: 时间窗口（秒）
            
        Returns:
            Dict[str, Any]: 请求摘要
        """
        with self.lock:
            # 过滤时间窗口内的请求
            cutoff_time = datetime.now() - timedelta(seconds=time_window)
            recent_requests = [t for t in self.request_times 
                             if datetime.now() - timedelta(seconds=t) >= cutoff_time]
            
            if not recent_requests:
                return {
                    "total_requests": 0,
                    "avg_response_time": 0,
                    "p95_response_time": 0,
                    "p99_response_time": 0,
                    "error_rate": 0,
                    "requests_per_second": 0
                }
                
            return {
                "total_requests": len(recent_requests),
                "avg_response_time": sum(recent_requests) / len(recent_requests),
                "p95_response_time": sorted(recent_requests)[int(len(recent_requests) * 0.95)],
                "p99_response_time": sorted(recent_requests)[int(len(recent_requests) * 0.99)],
                "error_rate": sum(self.error_counts.values()) / len(recent_requests) if recent_requests else 0,
                "requests_per_second": len(recent_requests) / time_window
            }


class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self):
        self.collector = MetricsCollector()
        self.system_collector = SystemMetricsCollector(self.collector)
        self.api_collector = APIMetricsCollector(self.collector)
        self.running = False
        self.alert_callbacks: List[Callable] = []
        self.alert_thresholds = {
            "cpu_percent": 80.0,
            "memory_percent": 85.0,
            "disk_percent": 90.0,
            "api_response_time": 5.0,
            "error_rate": 0.1
        }
        
    def start(self) -> None:
        """启动性能监控"""
        if self.running:
            return
            
        self.running = True
        self.system_collector.start()
        logger.info("🚀 性能监控器已启动")
        
    def stop(self) -> None:
        """停止性能监控"""
        self.running = False
        self.system_collector.stop()
        logger.info("🛑 性能监控器已停止")
        
    def record_api_request(self, method: str, path: str, status_code: int, 
                          duration: float) -> None:
        """
        记录API请求
        
        Args:
            method: HTTP方法
            path: 请求路径
            status_code: 状态码
            duration: 响应时间
        """
        self.api_collector.record_request(method, path, status_code, duration)
        
        # 检查告警阈值
        self._check_alerts()
        
    def record_custom_metric(self, name: str, value: float, 
                           tags: Optional[Dict[str, str]] = None,
                           metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        记录自定义指标
        
        Args:
            name: 指标名称
            value: 指标值
            tags: 标签
            metadata: 元数据
        """
        metric = MetricData(
            name=name,
            value=value,
            timestamp=datetime.now(),
            tags=tags or {},
            metadata=metadata or {}
        )
        
        self.collector.add_metric(metric)
        
    def get_metrics_summary(self) -> Dict[str, Any]:
        """
        获取指标摘要
        
        Returns:
            Dict[str, Any]: 指标摘要
        """
        summary = {}
        
        # 系统指标摘要
        system_metrics = [
            "system.cpu_percent",
            "system.memory_percent",
            "system.disk_percent",
            "system.network_sent",
            "system.network_received"
        ]
        
        for metric_name in system_metrics:
            summary[metric_name] = self.collector.get_metric_summary(metric_name)
            
        # API指标摘要
        summary["api"] = self.api_collector.get_request_summary()
        
        return summary
        
    def get_performance_report(self) -> Dict[str, Any]:
        """
        获取性能报告
        
        Returns:
            Dict[str, Any]: 性能报告
        """
        return {
            "timestamp": datetime.now().isoformat(),
            "uptime": time.time() - psutil.boot_time(),
            "system_metrics": self.get_metrics_summary(),
            "health_status": self._get_health_status(),
            "alerts": self._get_active_alerts(),
            "recommendations": self._get_recommendations()
        }
        
    def _check_alerts(self) -> None:
        """检查告警阈值"""
        try:
            # 检查CPU使用率
            cpu_summary = self.collector.get_metric_summary("system.cpu_percent")
            if cpu_summary and cpu_summary.get("avg", 0) > self.alert_thresholds["cpu_percent"]:
                self._trigger_alert("high_cpu_usage", f"CPU使用率过高: {cpu_summary['avg']:.1f}%")
                
            # 检查内存使用率
            memory_summary = self.collector.get_metric_summary("system.memory_percent")
            if memory_summary and memory_summary.get("avg", 0) > self.alert_thresholds["memory_percent"]:
                self._trigger_alert("high_memory_usage", f"内存使用率过高: {memory_summary['avg']:.1f}%")
                
            # 检查API响应时间
            api_summary = self.api_collector.get_request_summary()
            if api_summary and api_summary.get("p95_response_time", 0) > self.alert_thresholds["api_response_time"]:
                self._trigger_alert("high_api_response_time", f"API响应时间过长: {api_summary['p95_response_time']:.2f}s")
                
            # 检查错误率
            if api_summary and api_summary.get("error_rate", 0) > self.alert_thresholds["error_rate"]:
                self._trigger_alert("high_error_rate", f"API错误率过高: {api_summary['error_rate']:.2%}")
                
        except Exception as e:
            logger.error(f"❌ 检查告警阈值失败: {str(e)}")
            
    def _trigger_alert(self, alert_type: str, message: str) -> None:
        """
        触发告警
        
        Args:
            alert_type: 告警类型
            message: 告警消息
        """
        logger.warning(f"🚨 性能告警: {message}")
        
        for callback in self.alert_callbacks:
            try:
                callback(alert_type, message)
            except Exception as e:
                logger.error(f"❌ 告警回调执行失败: {str(e)}")
                
    def _get_health_status(self) -> str:
        """获取健康状态"""
        try:
            cpu_summary = self.collector.get_metric_summary("system.cpu_percent")
            memory_summary = self.collector.get_metric_summary("system.memory_percent")
            
            if (cpu_summary and cpu_summary.get("avg", 0) > 90) or \
               (memory_summary and memory_summary.get("avg", 0) > 95):
                return "critical"
            elif (cpu_summary and cpu_summary.get("avg", 0) > 80) or \
                 (memory_summary and memory_summary.get("avg", 0) > 85):
                return "warning"
            else:
                return "healthy"
                
        except Exception:
            return "unknown"
            
    def _get_active_alerts(self) -> List[Dict[str, Any]]:
        """获取活跃告警"""
        alerts = []
        
        # 检查系统资源告警
        cpu_summary = self.collector.get_metric_summary("system.cpu_percent")
        if cpu_summary and cpu_summary.get("avg", 0) > self.alert_thresholds["cpu_percent"]:
            alerts.append({
                "type": "high_cpu_usage",
                "message": f"CPU使用率过高: {cpu_summary['avg']:.1f}%",
                "severity": "warning" if cpu_summary['avg'] < 90 else "critical",
                "timestamp": datetime.now().isoformat()
            })
            
        memory_summary = self.collector.get_metric_summary("system.memory_percent")
        if memory_summary and memory_summary.get("avg", 0) > self.alert_thresholds["memory_percent"]:
            alerts.append({
                "type": "high_memory_usage",
                "message": f"内存使用率过高: {memory_summary['avg']:.1f}%",
                "severity": "warning" if memory_summary['avg'] < 95 else "critical",
                "timestamp": datetime.now().isoformat()
            })
            
        return alerts
        
    def _get_recommendations(self) -> List[str]:
        """获取优化建议"""
        recommendations = []
        
        try:
            cpu_summary = self.collector.get_metric_summary("system.cpu_percent")
            if cpu_summary and cpu_summary.get("avg", 0) > 70:
                recommendations.append("CPU使用率较高，建议检查是否有性能瓶颈")
                
            memory_summary = self.collector.get_metric_summary("system.memory_percent")
            if memory_summary and memory_summary.get("avg", 0) > 80:
                recommendations.append("内存使用率较高，建议检查内存泄漏或增加内存")
                
            api_summary = self.api_collector.get_request_summary()
            if api_summary and api_summary.get("p95_response_time", 0) > 2.0:
                recommendations.append("API响应时间较长，建议优化接口性能")
                
            if not recommendations:
                recommendations.append("系统性能良好，无需特殊优化")
                
        except Exception as e:
            logger.error(f"❌ 生成优化建议失败: {str(e)}")
            
        return recommendations
        
    def add_alert_callback(self, callback: Callable) -> None:
        """
        添加告警回调
        
        Args:
            callback: 回调函数
        """
        self.alert_callbacks.append(callback)
        logger.info(f"✅ 告警回调已添加，当前回调数量: {len(self.alert_callbacks)}")


# 全局性能监控器实例
performance_monitor = PerformanceMonitor()


def get_performance_monitor() -> PerformanceMonitor:
    """
    获取性能监控器实例
    
    Returns:
        PerformanceMonitor: 性能监控器
    """
    return performance_monitor


def initialize_performance_monitoring() -> None:
    """
    初始化性能监控
    """
    config = get_performance_config()
    
    if config.get("enable_metrics", True):
        performance_monitor.start()
        logger.info("✅ 性能监控初始化完成")