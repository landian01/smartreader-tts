# -*- coding: utf-8 -*-
"""
Monitoring Dashboard Utility
监控仪表板工具模块
"""

import json
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn
from .logger import get_logger
from .config import get_config, get_monitoring_config
from .health_check import get_health_manager
from .performance_monitor import get_performance_monitor
from .exceptions import SmartReaderException

logger = get_logger("monitoring_dashboard")


class MonitoringDashboard:
    """监控仪表板"""
    
    def __init__(self, host: str = "0.0.0.0", port: int = 8081):
        self.host = host
        self.port = port
        self.app = FastAPI(title="SmartReader Monitoring Dashboard", version="1.0.0")
        self.server = None
        self.setup_routes()
        
    def setup_routes(self):
        """设置路由"""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def dashboard_home(request: Request):
            """仪表板主页"""
            return self._generate_dashboard_html()
            
        @self.app.get("/api/health")
        async def get_health_status():
            """获取健康状态"""
            try:
                health_manager = get_health_manager()
                return health_manager.get_health_status()
            except Exception as e:
                logger.error(f"❌ 获取健康状态失败: {str(e)}")
                raise HTTPException(status_code=500, detail=str(e))
                
        @self.app.get("/api/metrics")
        async def get_metrics(
            metric_name: Optional[str] = None,
            start_time: Optional[str] = None,
            end_time: Optional[str] = None,
            summary: bool = False
        ):
            """获取指标数据"""
            try:
                monitor = get_performance_monitor()
                
                # 解析时间参数
                start_dt = None
                end_dt = None
                
                if start_time:
                    start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                if end_time:
                    end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
                    
                if summary:
                    if metric_name:
                        return monitor.collector.get_metric_summary(metric_name, start_dt, end_dt)
                    else:
                        # 返回所有指标的摘要
                        summaries = {}
                        for name in monitor.collector.metrics.keys():
                            summaries[name] = monitor.collector.get_metric_summary(name, start_dt, end_dt)
                        return summaries
                else:
                    metrics = monitor.collector.get_metrics(metric_name, start_dt, end_dt)
                    return {
                        "metrics": [asdict(metric) for metric in metrics],
                        "count": len(metrics)
                    }
                    
            except Exception as e:
                logger.error(f"❌ 获取指标数据失败: {str(e)}")
                raise HTTPException(status_code=500, detail=str(e))
                
        @self.app.get("/api/performance")
        async def get_performance_report():
            """获取性能报告"""
            try:
                monitor = get_performance_monitor()
                return monitor.get_performance_report()
            except Exception as e:
                logger.error(f"❌ 获取性能报告失败: {str(e)}")
                raise HTTPException(status_code=500, detail=str(e))
                
        @self.app.get("/api/system")
        async def get_system_info():
            """获取系统信息"""
            try:
                import psutil
                import platform
                
                return {
                    "system": {
                        "platform": platform.system(),
                        "platform_version": platform.version(),
                        "architecture": platform.machine(),
                        "processor": platform.processor(),
                        "hostname": platform.node(),
                        "python_version": platform.python_version()
                    },
                    "cpu": {
                        "count": psutil.cpu_count(),
                        "count_logical": psutil.cpu_count(logical=True),
                        "freq": psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None
                    },
                    "memory": psutil.virtual_memory()._asdict(),
                    "disk": psutil.disk_usage('/')._asdict(),
                    "network": psutil.net_io_counters()._asdict(),
                    "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat()
                }
            except Exception as e:
                logger.error(f"❌ 获取系统信息失败: {str(e)}")
                raise HTTPException(status_code=500, detail=str(e))
                
        @self.app.get("/api/logs")
        async def get_logs(
            level: Optional[str] = None,
            limit: int = 100,
            offset: int = 0
        ):
            """获取日志"""
            try:
                # 这里应该从日志存储中获取日志
                # 简化实现，返回示例数据
                return {
                    "logs": [],
                    "total": 0,
                    "level": level,
                    "limit": limit,
                    "offset": offset
                }
            except Exception as e:
                logger.error(f"❌ 获取日志失败: {str(e)}")
                raise HTTPException(status_code=500, detail=str(e))
                
        @self.app.get("/api/alerts")
        async def get_alerts():
            """获取告警信息"""
            try:
                monitor = get_performance_monitor()
                return {
                    "alerts": monitor._get_active_alerts(),
                    "health_status": monitor._get_health_status()
                }
            except Exception as e:
                logger.error(f"❌ 获取告警信息失败: {str(e)}")
                raise HTTPException(status_code=500, detail=str(e))
                
        @self.app.get("/api/config")
        async def get_config_info():
            """获取配置信息"""
            try:
                from .config import get_config_info
                return get_config_info()
            except Exception as e:
                logger.error(f"❌ 获取配置信息失败: {str(e)}")
                raise HTTPException(status_code=500, detail=str(e))
                
        @self.app.post("/api/config/reload")
        async def reload_config():
            """重新加载配置"""
            try:
                from .config import reload_config
                reload_config()
                return {"message": "配置已重新加载"}
            except Exception as e:
                logger.error(f"❌ 重新加载配置失败: {str(e)}")
                raise HTTPException(status_code=500, detail=str(e))
                
    def _generate_dashboard_html(self) -> str:
        """生成仪表板HTML"""
        return """
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>SmartReader 监控仪表板</title>
            <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    margin: 0;
                    padding: 20px;
                    background-color: #f5f5f5;
                }
                .header {
                    background-color: #2c3e50;
                    color: white;
                    padding: 20px;
                    text-align: center;
                    border-radius: 5px;
                    margin-bottom: 20px;
                }
                .dashboard {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                    gap: 20px;
                }
                .card {
                    background-color: white;
                    border-radius: 5px;
                    padding: 20px;
                    box-shadow: 0 2px 5px rgba(0,0,0,0.1);
                }
                .card h3 {
                    margin-top: 0;
                    color: #2c3e50;
                }
                .status-healthy { color: #27ae60; }
                .status-warning { color: #f39c12; }
                .status-critical { color: #e74c3c; }
                .metric {
                    display: flex;
                    justify-content: space-between;
                    margin: 10px 0;
                }
                .metric-value {
                    font-weight: bold;
                }
                .refresh-btn {
                    background-color: #3498db;
                    color: white;
                    border: none;
                    padding: 10px 20px;
                    border-radius: 5px;
                    cursor: pointer;
                    margin: 10px 0;
                }
                .refresh-btn:hover {
                    background-color: #2980b9;
                }
                .chart-container {
                    position: relative;
                    height: 300px;
                    margin: 20px 0;
                }
                .alert {
                    padding: 10px;
                    margin: 10px 0;
                    border-radius: 5px;
                }
                .alert-warning {
                    background-color: #fff3cd;
                    border: 1px solid #ffeaa7;
                    color: #856404;
                }
                .alert-critical {
                    background-color: #f8d7da;
                    border: 1px solid #f5c6cb;
                    color: #721c24;
                }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>SmartReader 监控仪表板</h1>
                <p>系统状态和性能监控</p>
            </div>
            
            <div class="dashboard">
                <!-- 系统状态卡片 -->
                <div class="card">
                    <h3>系统状态</h3>
                    <div id="system-status">
                        <div class="metric">
                            <span>整体状态:</span>
                            <span id="overall-status" class="status-healthy">健康</span>
                        </div>
                        <div class="metric">
                            <span>运行时间:</span>
                            <span id="uptime">--</span>
                        </div>
                        <div class="metric">
                            <span>最后更新:</span>
                            <span id="last-update">--</span>
                        </div>
                    </div>
                    <button class="refresh-btn" onclick="refreshData()">刷新数据</button>
                </div>
                
                <!-- 系统资源卡片 -->
                <div class="card">
                    <h3>系统资源</h3>
                    <div class="metric">
                        <span>CPU使用率:</span>
                        <span id="cpu-usage" class="metric-value">--%</span>
                    </div>
                    <div class="metric">
                        <span>内存使用率:</span>
                        <span id="memory-usage" class="metric-value">--%</span>
                    </div>
                    <div class="metric">
                        <span>磁盘使用率:</span>
                        <span id="disk-usage" class="metric-value">--%</span>
                    </div>
                    <div class="metric">
                        <span>进程数:</span>
                        <span id="process-count" class="metric-value">--</span>
                    </div>
                </div>
                
                <!-- API性能卡片 -->
                <div class="card">
                    <h3>API性能</h3>
                    <div class="metric">
                        <span>请求数:</span>
                        <span id="request-count" class="metric-value">--</span>
                    </div>
                    <div class="metric">
                        <span>平均响应时间:</span>
                        <span id="avg-response-time" class="metric-value">--</span>
                    </div>
                    <div class="metric">
                        <span>P95响应时间:</span>
                        <span id="p95-response-time" class="metric-value">--</span>
                    </div>
                    <div class="metric">
                        <span>错误率:</span>
                        <span id="error-rate" class="metric-value">--</span>
                    </div>
                </div>
                
                <!-- 告警信息卡片 -->
                <div class="card">
                    <h3>告警信息</h3>
                    <div id="alerts">
                        <p>暂无告警</p>
                    </div>
                </div>
                
                <!-- CPU使用率图表 -->
                <div class="card">
                    <h3>CPU使用率趋势</h3>
                    <div class="chart-container">
                        <canvas id="cpu-chart"></canvas>
                    </div>
                </div>
                
                <!-- 内存使用率图表 -->
                <div class="card">
                    <h3>内存使用率趋势</h3>
                    <div class="chart-container">
                        <canvas id="memory-chart"></canvas>
                    </div>
                </div>
            </div>
            
            <script>
                let cpuChart, memoryChart;
                
                // 初始化图表
                function initCharts() {
                    const cpuCtx = document.getElementById('cpu-chart').getContext('2d');
                    const memoryCtx = document.getElementById('memory-chart').getContext('2d');
                    
                    cpuChart = new Chart(cpuCtx, {
                        type: 'line',
                        data: {
                            labels: [],
                            datasets: [{
                                label: 'CPU使用率 (%)',
                                data: [],
                                borderColor: '#3498db',
                                backgroundColor: 'rgba(52, 152, 219, 0.1)',
                                tension: 0.1
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            scales: {
                                y: {
                                    beginAtZero: true,
                                    max: 100
                                }
                            }
                        }
                    });
                    
                    memoryChart = new Chart(memoryCtx, {
                        type: 'line',
                        data: {
                            labels: [],
                            datasets: [{
                                label: '内存使用率 (%)',
                                data: [],
                                borderColor: '#e74c3c',
                                backgroundColor: 'rgba(231, 76, 60, 0.1)',
                                tension: 0.1
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            scales: {
                                y: {
                                    beginAtZero: true,
                                    max: 100
                                }
                            }
                        }
                    });
                }
                
                // 刷新数据
                async function refreshData() {
                    try {
                        const [healthData, perfData, systemData] = await Promise.all([
                            fetch('/api/health').then(r => r.json()),
                            fetch('/api/performance').then(r => r.json()),
                            fetch('/api/system').then(r => r.json())
                        ]);
                        
                        updateSystemStatus(healthData, perfData);
                        updateSystemResources(perfData, systemData);
                        updateAPIPerformance(perfData);
                        updateAlerts(perfData);
                        updateCharts(perfData);
                        
                        document.getElementById('last-update').textContent = new Date().toLocaleString();
                        
                    } catch (error) {
                        console.error('刷新数据失败:', error);
                    }
                }
                
                // 更新系统状态
                function updateSystemStatus(healthData, perfData) {
                    const statusEl = document.getElementById('overall-status');
                    const uptimeEl = document.getElementById('uptime');
                    
                    statusEl.textContent = healthData.status === 'healthy' ? '健康' : 
                                        healthData.status === 'degraded' ? '降级' : '异常';
                    statusEl.className = `status-${healthData.status}`;
                    
                    const uptime = perfData.uptime;
                    const hours = Math.floor(uptime / 3600);
                    const minutes = Math.floor((uptime % 3600) / 60);
                    uptimeEl.textContent = `${hours}小时${minutes}分钟`;
                }
                
                // 更新系统资源
                function updateSystemResources(perfData, systemData) {
                    const metrics = perfData.system_metrics;
                    
                    if (metrics['system.cpu_percent'] && metrics['system.cpu_percent'].avg) {
                        document.getElementById('cpu-usage').textContent = 
                            metrics['system.cpu_percent'].avg.toFixed(1) + '%';
                    }
                    
                    if (metrics['system.memory_percent'] && metrics['system.memory_percent'].avg) {
                        document.getElementById('memory-usage').textContent = 
                            metrics['system.memory_percent'].avg.toFixed(1) + '%';
                    }
                    
                    if (systemData.disk) {
                        const diskUsage = (systemData.disk.used / systemData.disk.total) * 100;
                        document.getElementById('disk-usage').textContent = diskUsage.toFixed(1) + '%';
                    }
                    
                    if (systemData.system) {
                        document.getElementById('process-count').textContent = systemData.system.process_count || '--';
                    }
                }
                
                // 更新API性能
                function updateAPIPerformance(perfData) {
                    const apiData = perfData.system_metrics.api || {};
                    
                    document.getElementById('request-count').textContent = apiData.total_requests || '--';
                    document.getElementById('avg-response-time').textContent = 
                        apiData.avg_response_time ? apiData.avg_response_time.toFixed(3) + 's' : '--';
                    document.getElementById('p95-response-time').textContent = 
                        apiData.p95_response_time ? apiData.p95_response_time.toFixed(3) + 's' : '--';
                    document.getElementById('error-rate').textContent = 
                        apiData.error_rate ? (apiData.error_rate * 100).toFixed(2) + '%' : '--';
                }
                
                // 更新告警信息
                function updateAlerts(perfData) {
                    const alertsEl = document.getElementById('alerts');
                    const alerts = perfData.alerts || [];
                    
                    if (alerts.length === 0) {
                        alertsEl.innerHTML = '<p>暂无告警</p>';
                    } else {
                        alertsEl.innerHTML = alerts.map(alert => 
                            `<div class="alert alert-${alert.severity}">
                                <strong>${alert.type}:</strong> ${alert.message}
                                <br><small>${new Date(alert.timestamp).toLocaleString()}</small>
                            </div>`
                        ).join('');
                    }
                }
                
                // 更新图表
                function updateCharts(perfData) {
                    // 这里应该获取历史数据来更新图表
                    // 简化实现，只显示当前值
                    const now = new Date().toLocaleTimeString();
                    
                    if (perfData.system_metrics['system.cpu_percent'] && perfData.system_metrics['system.cpu_percent'].avg) {
                        const cpuValue = perfData.system_metrics['system.cpu_percent'].avg;
                        updateChart(cpuChart, now, cpuValue);
                    }
                    
                    if (perfData.system_metrics['system.memory_percent'] && perfData.system_metrics['system.memory_percent'].avg) {
                        const memoryValue = perfData.system_metrics['system.memory_percent'].avg;
                        updateChart(memoryChart, now, memoryValue);
                    }
                }
                
                // 更新单个图表
                function updateChart(chart, label, value) {
                    chart.data.labels.push(label);
                    chart.data.datasets[0].data.push(value);
                    
                    // 保持最近20个数据点
                    if (chart.data.labels.length > 20) {
                        chart.data.labels.shift();
                        chart.data.datasets[0].data.shift();
                    }
                    
                    chart.update();
                }
                
                // 初始化
                document.addEventListener('DOMContentLoaded', function() {
                    initCharts();
                    refreshData();
                    
                    // 每30秒自动刷新
                    setInterval(refreshData, 30000);
                });
            </script>
        </body>
        </html>
        """
        
    def start(self):
        """启动仪表板"""
        try:
            logger.info(f"🚀 启动监控仪表板: http://{self.host}:{self.port}")
            uvicorn.run(self.app, host=self.host, port=self.port, log_level="info")
        except Exception as e:
            logger.error(f"❌ 启动监控仪表板失败: {str(e)}")
            raise SmartReaderException(f"启动监控仪表板失败: {str(e)}")
            
    def stop(self):
        """停止仪表板"""
        if self.server:
            self.server.stop()
            logger.info("🛑 监控仪表板已停止")


# 全局监控仪表板实例
dashboard = None


def get_dashboard() -> MonitoringDashboard:
    """
    获取监控仪表板实例
    
    Returns:
        MonitoringDashboard: 监控仪表板
    """
    global dashboard
    if dashboard is None:
        config = get_monitoring_config()
        dashboard = MonitoringDashboard(
            host="0.0.0.0",
            port=config.get("metrics_port", 8081)
        )
    return dashboard


def start_monitoring_dashboard():
    """启动监控仪表板"""
    dashboard = get_dashboard()
    dashboard.start()


def initialize_monitoring():
    """
    初始化监控系统
    """
    try:
        # 初始化健康检查
        from .health_check import initialize_health_checks
        initialize_health_checks()
        
        # 初始化性能监控
        from .performance_monitor import initialize_performance_monitoring
        initialize_performance_monitoring()
        
        # 启动健康检查
        from .health_check import get_health_manager
        health_manager = get_health_manager()
        health_manager.start()
        
        logger.info("✅ 监控系统初始化完成")
        
    except Exception as e:
        logger.error(f"❌ 监控系统初始化失败: {str(e)}")
        raise SmartReaderException(f"监控系统初始化失败: {str(e)}")