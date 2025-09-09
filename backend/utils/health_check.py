# -*- coding: utf-8 -*-
"""
Health Check Utility
健康检查工具模块
"""

import time
import threading
import psutil
import requests
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from .logger import get_logger
from .config import get_config, get_monitoring_config
from .exceptions import SmartReaderException

logger = get_logger("health_check")


class HealthStatus:
    """健康状态枚举"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class HealthCheck:
    """健康检查基类"""
    
    def __init__(self, name: str, interval: int = 30):
        """
        初始化健康检查
        
        Args:
            name: 检查名称
            interval: 检查间隔（秒）
        """
        self.name = name
        self.interval = interval
        self.last_check = None
        self.last_result = None
        self.consecutive_failures = 0
        self.max_failures = 3
        
    def check(self) -> Dict[str, Any]:
        """
        执行健康检查
        
        Returns:
            Dict[str, Any]: 检查结果
        """
        raise NotImplementedError
        
    def is_healthy(self) -> bool:
        """
        检查是否健康
        
        Returns:
            bool: 是否健康
        """
        if self.last_result is None:
            return True
            
        return self.last_result.get("status") == HealthStatus.HEALTHY


class SystemHealthCheck(HealthCheck):
    """系统资源健康检查"""
    
    def __init__(self, name: str = "system", interval: int = 30):
        super().__init__(name, interval)
        self.cpu_threshold = 80.0  # CPU使用率阈值
        self.memory_threshold = 80.0  # 内存使用率阈值
        self.disk_threshold = 90.0  # 磁盘使用率阈值
        
    def check(self) -> Dict[str, Any]:
        """
        检查系统资源
        
        Returns:
            Dict[str, Any]: 检查结果
        """
        try:
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # 内存使用率
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # 磁盘使用率
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            
            # 判断健康状态
            is_healthy = (
                cpu_percent < self.cpu_threshold and
                memory_percent < self.memory_threshold and
                disk_percent < self.disk_threshold
            )
            
            status = HealthStatus.HEALTHY if is_healthy else HealthStatus.DEGRADED
            
            result = {
                "status": status,
                "timestamp": datetime.now().isoformat(),
                "metrics": {
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory_percent,
                    "disk_percent": disk_percent,
                    "memory_available": memory.available,
                    "disk_free": disk.free
                },
                "thresholds": {
                    "cpu_threshold": self.cpu_threshold,
                    "memory_threshold": self.memory_threshold,
                    "disk_threshold": self.disk_threshold
                }
            }
            
            self.last_check = datetime.now()
            self.last_result = result
            
            if is_healthy:
                self.consecutive_failures = 0
            else:
                self.consecutive_failures += 1
                
            return result
            
        except Exception as e:
            logger.error(f"❌ 系统健康检查失败: {str(e)}")
            return {
                "status": HealthStatus.UNHEALTHY,
                "timestamp": datetime.now().isoformat(),
                "error": str(e)
            }


class APIHealthCheck(HealthCheck):
    """API健康检查"""
    
    def __init__(self, url: str, name: str = "api", interval: int = 30, 
                 timeout: int = 10):
        super().__init__(name, interval)
        self.url = url
        self.timeout = timeout
        
    def check(self) -> Dict[str, Any]:
        """
        检查API可用性
        
        Returns:
            Dict[str, Any]: 检查结果
        """
        try:
            start_time = time.time()
            response = requests.get(self.url, timeout=self.timeout)
            response_time = time.time() - start_time
            
            status = HealthStatus.HEALTHY if response.status_code == 200 else HealthStatus.UNHEALTHY
            
            result = {
                "status": status,
                "timestamp": datetime.now().isoformat(),
                "url": self.url,
                "status_code": response.status_code,
                "response_time": response_time,
                "response_size": len(response.content)
            }
            
            self.last_check = datetime.now()
            self.last_result = result
            
            if status == HealthStatus.HEALTHY:
                self.consecutive_failures = 0
            else:
                self.consecutive_failures += 1
                
            return result
            
        except Exception as e:
            logger.error(f"❌ API健康检查失败: {str(e)}")
            self.consecutive_failures += 1
            
            return {
                "status": HealthStatus.UNHEALTHY,
                "timestamp": datetime.now().isoformat(),
                "url": self.url,
                "error": str(e)
            }


class DatabaseHealthCheck(HealthCheck):
    """数据库健康检查"""
    
    def __init__(self, connection_func: Callable, name: str = "database", 
                 interval: int = 30):
        super().__init__(name, interval)
        self.connection_func = connection_func
        
    def check(self) -> Dict[str, Any]:
        """
        检查数据库连接
        
        Returns:
            Dict[str, Any]: 检查结果
        """
        try:
            start_time = time.time()
            
            # 执行数据库连接检查
            result = self.connection_func()
            
            response_time = time.time() - start_time
            status = HealthStatus.HEALTHY if result else HealthStatus.UNHEALTHY
            
            check_result = {
                "status": status,
                "timestamp": datetime.now().isoformat(),
                "response_time": response_time,
                "connection_test": result
            }
            
            self.last_check = datetime.now()
            self.last_result = check_result
            
            if status == HealthStatus.HEALTHY:
                self.consecutive_failures = 0
            else:
                self.consecutive_failures += 1
                
            return check_result
            
        except Exception as e:
            logger.error(f"❌ 数据库健康检查失败: {str(e)}")
            self.consecutive_failures += 1
            
            return {
                "status": HealthStatus.UNHEALTHY,
                "timestamp": datetime.now().isoformat(),
                "error": str(e)
            }


class ServiceHealthCheck(HealthCheck):
    """服务健康检查"""
    
    def __init__(self, service_name: str, check_func: Callable, 
                 name: Optional[str] = None, interval: int = 30):
        super().__init__(name or f"service_{service_name}", interval)
        self.service_name = service_name
        self.check_func = check_func
        
    def check(self) -> Dict[str, Any]:
        """
        检查服务状态
        
        Returns:
            Dict[str, Any]: 检查结果
        """
        try:
            start_time = time.time()
            
            # 执行服务检查
            result = self.check_func()
            
            response_time = time.time() - start_time
            status = HealthStatus.HEALTHY if result else HealthStatus.UNHEALTHY
            
            check_result = {
                "status": status,
                "timestamp": datetime.now().isoformat(),
                "service_name": self.service_name,
                "response_time": response_time,
                "check_result": result
            }
            
            self.last_check = datetime.now()
            self.last_result = check_result
            
            if status == HealthStatus.HEALTHY:
                self.consecutive_failures = 0
            else:
                self.consecutive_failures += 1
                
            return check_result
            
        except Exception as e:
            logger.error(f"❌ 服务健康检查失败: {str(e)}")
            self.consecutive_failures += 1
            
            return {
                "status": HealthStatus.UNHEALTHY,
                "timestamp": datetime.now().isoformat(),
                "service_name": self.service_name,
                "error": str(e)
            }


class HealthCheckManager:
    """健康检查管理器"""
    
    def __init__(self):
        self.checks: Dict[str, HealthCheck] = {}
        self.running = False
        self.thread = None
        self.lock = threading.Lock()
        self.callbacks: List[Callable] = []
        
    def add_check(self, check: HealthCheck) -> None:
        """
        添加健康检查
        
        Args:
            check: 健康检查实例
        """
        with self.lock:
            self.checks[check.name] = check
            logger.info(f"✅ 健康检查已添加: {check.name}")
            
    def remove_check(self, name: str) -> None:
        """
        移除健康检查
        
        Args:
            name: 检查名称
        """
        with self.lock:
            if name in self.checks:
                del self.checks[name]
                logger.info(f"✅ 健康检查已移除: {name}")
                
    def add_callback(self, callback: Callable) -> None:
        """
        添加健康状态变更回调
        
        Args:
            callback: 回调函数
        """
        self.callbacks.append(callback)
        logger.info(f"✅ 健康状态回调已添加，当前回调数量: {len(self.callbacks)}")
        
    def start(self) -> None:
        """启动健康检查"""
        if self.running:
            return
            
        self.running = True
        self.thread = threading.Thread(target=self._run_checks, daemon=True)
        self.thread.start()
        logger.info("🚀 健康检查管理器已启动")
        
    def stop(self) -> None:
        """停止健康检查"""
        self.running = False
        if self.thread:
            self.thread.join()
        logger.info("🛑 健康检查管理器已停止")
        
    def _run_checks(self) -> None:
        """运行健康检查"""
        while self.running:
            try:
                for check in self.checks.values():
                    if not self.running:
                        break
                        
                    # 检查是否需要执行检查
                    if (check.last_check is None or 
                        (datetime.now() - check.last_check).total_seconds() >= check.interval):
                        
                        # 执行检查
                        old_status = check.last_result.get("status") if check.last_result else None
                        result = check.check()
                        
                        # 如果状态发生变化，触发回调
                        if old_status and old_status != result.get("status"):
                            self._notify_status_change(check.name, old_status, result.get("status"))
                            
                # 等待一段时间再进行下一轮检查
                time.sleep(10)
                
            except Exception as e:
                logger.error(f"❌ 健康检查运行失败: {str(e)}")
                time.sleep(30)
                
    def _notify_status_change(self, check_name: str, old_status: str, new_status: str) -> None:
        """
        通知状态变更
        
        Args:
            check_name: 检查名称
            old_status: 旧状态
            new_status: 新状态
        """
        logger.warning(f"⚠️ 健康状态变更: {check_name} {old_status} -> {new_status}")
        
        for callback in self.callbacks:
            try:
                callback(check_name, old_status, new_status)
            except Exception as e:
                logger.error(f"❌ 健康状态回调执行失败: {str(e)}")
                
    def get_health_status(self) -> Dict[str, Any]:
        """
        获取整体健康状态
        
        Returns:
            Dict[str, Any]: 健康状态
        """
        with self.lock:
            overall_status = HealthStatus.HEALTHY
            check_results = {}
            
            for name, check in self.checks.items():
                if check.last_result:
                    check_results[name] = check.last_result
                    
                    # 更新整体状态
                    if check.last_result.get("status") == HealthStatus.UNHEALTHY:
                        overall_status = HealthStatus.UNHEALTHY
                    elif (check.last_result.get("status") == HealthStatus.DEGRADED and 
                          overall_status == HealthStatus.HEALTHY):
                        overall_status = HealthStatus.DEGRADED
                        
            return {
                "status": overall_status,
                "timestamp": datetime.now().isoformat(),
                "checks": check_results,
                "total_checks": len(self.checks),
                "healthy_checks": len([r for r in check_results.values() if r.get("status") == HealthStatus.HEALTHY]),
                "unhealthy_checks": len([r for r in check_results.values() if r.get("status") == HealthStatus.UNHEALTHY])
            }
            
    def get_check_status(self, name: str) -> Optional[Dict[str, Any]]:
        """
        获取特定检查的状态
        
        Args:
            name: 检查名称
            
        Returns:
            Optional[Dict[str, Any]]: 检查结果
        """
        with self.lock:
            check = self.checks.get(name)
            if check:
                return check.last_result
            return None


# 全局健康检查管理器实例
health_manager = HealthCheckManager()


def get_health_manager() -> HealthCheckManager:
    """
    获取健康检查管理器实例
    
    Returns:
        HealthCheckManager: 健康检查管理器
    """
    return health_manager


def initialize_health_checks() -> None:
    """
    初始化健康检查
    """
    config = get_monitoring_config()
    
    # 添加系统资源检查
    if config.get("enable_system_check", True):
        system_check = SystemHealthCheck(
            interval=config.get("health_check_interval", 30)
        )
        health_manager.add_check(system_check)
        
    # 添加API健康检查
    if config.get("enable_api_check", True):
        api_check = APIHealthCheck(
            url="http://localhost:8080/health",
            interval=config.get("health_check_interval", 30)
        )
        health_manager.add_check(api_check)
        
    logger.info("✅ 健康检查初始化完成")