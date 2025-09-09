# -*- coding: utf-8 -*-
"""
Alerting System Utility
报警系统工具模块
"""

import time
import threading
import smtplib
import requests
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
from .logger import get_logger
from .config import get_config, get_monitoring_config
from .exceptions import SmartReaderException

logger = get_logger("alerting_system")


@dataclass
class Alert:
    """告警信息"""
    id: str
    type: str
    title: str
    message: str
    severity: str  # info, warning, critical
    source: str
    timestamp: datetime
    metadata: Dict[str, Any]
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None


@dataclass
class AlertRule:
    """告警规则"""
    id: str
    name: str
    metric: str
    condition: str  # gt, lt, eq, ne
    threshold: float
    duration: int  # 持续时间（秒）
    severity: str
    enabled: bool = True
    cooldown: int = 300  # 冷却时间（秒）


class AlertStorage:
    """告警存储"""
    
    def __init__(self, max_alerts: int = 10000):
        self.max_alerts = max_alerts
        self.alerts: deque = deque(maxlen=max_alerts)
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        self.lock = threading.Lock()
        
    def add_alert(self, alert: Alert) -> None:
        """
        添加告警
        
        Args:
            alert: 告警信息
        """
        with self.lock:
            self.alerts.append(alert)
            
            # 如果是新的告警，添加到活跃告警
            if not alert.resolved:
                self.active_alerts[alert.id] = alert
                
            # 添加到历史记录
            self.alert_history.append(alert)
            
            # 保持历史记录大小
            if len(self.alert_history) > self.max_alerts:
                self.alert_history = self.alert_history[-self.max_alerts:]
                
        logger.warning(f"🚨 告警触发: {alert.title} - {alert.message}")
        
    def resolve_alert(self, alert_id: str, resolved_by: str = "system") -> bool:
        """
        解决告警
        
        Args:
            alert_id: 告警ID
            resolved_by: 解决者
            
        Returns:
            bool: 是否成功
        """
        with self.lock:
            if alert_id in self.active_alerts:
                alert = self.active_alerts[alert_id]
                alert.resolved = True
                alert.resolved_at = datetime.now()
                alert.resolved_by = resolved_by
                
                # 从活跃告警中移除
                del self.active_alerts[alert_id]
                
                logger.info(f"✅ 告警已解决: {alert.title}")
                return True
                
        return False
        
    def get_active_alerts(self, severity: Optional[str] = None) -> List[Alert]:
        """
        获取活跃告警
        
        Args:
            severity: 严重程度过滤
            
        Returns:
            List[Alert]: 活跃告警列表
        """
        with self.lock:
            alerts = list(self.active_alerts.values())
            if severity:
                alerts = [a for a in alerts if a.severity == severity]
            return alerts
            
    def get_alert_history(self, start_time: Optional[datetime] = None,
                         end_time: Optional[datetime] = None,
                         limit: int = 100) -> List[Alert]:
        """
        获取告警历史
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            limit: 限制数量
            
        Returns:
            List[Alert]: 告警历史
        """
        with self.lock:
            history = self.alert_history.copy()
            
            # 时间过滤
            if start_time:
                history = [a for a in history if a.timestamp >= start_time]
            if end_time:
                history = [a for a in history if a.timestamp <= end_time]
                
            # 按时间倒序排序
            history.sort(key=lambda x: x.timestamp, reverse=True)
            
            return history[:limit]
            
    def get_alert_statistics(self) -> Dict[str, Any]:
        """
        获取告警统计
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        with self.lock:
            total_alerts = len(self.alert_history)
            active_alerts = len(self.active_alerts)
            
            # 按严重程度统计
            severity_counts = defaultdict(int)
            for alert in self.alert_history:
                severity_counts[alert.severity] += 1
                
            # 按类型统计
            type_counts = defaultdict(int)
            for alert in self.alert_history:
                type_counts[alert.type] += 1
                
            # 最近24小时统计
            recent_time = datetime.now() - timedelta(hours=24)
            recent_alerts = [a for a in self.alert_history if a.timestamp >= recent_time]
            
            return {
                "total_alerts": total_alerts,
                "active_alerts": active_alerts,
                "resolved_alerts": total_alerts - active_alerts,
                "severity_distribution": dict(severity_counts),
                "type_distribution": dict(type_counts),
                "alerts_last_24h": len(recent_alerts),
                "resolution_rate": (total_alerts - active_alerts) / total_alerts if total_alerts > 0 else 0
            }


class AlertNotifier:
    """告警通知器"""
    
    def __init__(self):
        self.notifiers: Dict[str, Callable] = {}
        self.config = get_monitoring_config()
        
    def register_notifier(self, name: str, notifier: Callable) -> None:
        """
        注册通知器
        
        Args:
            name: 通知器名称
            notifier: 通知函数
        """
        self.notifiers[name] = notifier
        logger.info(f"✅ 通知器已注册: {name}")
        
    def send_notification(self, alert: Alert, channels: List[str]) -> None:
        """
        发送通知
        
        Args:
            alert: 告警信息
            channels: 通知渠道
        """
        for channel in channels:
            if channel in self.notifiers:
                try:
                    self.notifiers[channel](alert)
                    logger.info(f"✅ 告警通知已发送: {channel} - {alert.title}")
                except Exception as e:
                    logger.error(f"❌ 发送告警通知失败: {channel} - {str(e)}")
                    
    def send_email(self, alert: Alert, smtp_config: Dict[str, Any]) -> None:
        """
        发送邮件通知
        
        Args:
            alert: 告警信息
            smtp_config: SMTP配置
        """
        try:
            msg = MIMEMultipart()
            msg['From'] = smtp_config['from_email']
            msg['To'] = smtp_config['to_email']
            msg['Subject'] = f"[SmartReader告警] {alert.title}"
            
            body = f"""
告警详情:
--------
类型: {alert.type}
标题: {alert.title}
消息: {alert.message}
严重程度: {alert.severity}
时间: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}
来源: {alert.source}

详细信息:
{alert.metadata}
            """
            
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            server = smtplib.SMTP(smtp_config['host'], smtp_config['port'])
            if smtp_config.get('use_tls', True):
                server.starttls()
            if smtp_config.get('username') and smtp_config.get('password'):
                server.login(smtp_config['username'], smtp_config['password'])
                
            server.send_message(msg)
            server.quit()
            
        except Exception as e:
            logger.error(f"❌ 发送邮件通知失败: {str(e)}")
            
    def send_webhook(self, alert: Alert, webhook_url: str, headers: Optional[Dict[str, str]] = None) -> None:
        """
        发送Webhook通知
        
        Args:
            alert: 告警信息
            webhook_url: Webhook URL
            headers: 请求头
        """
        try:
            payload = {
                "alert_id": alert.id,
                "type": alert.type,
                "title": alert.title,
                "message": alert.message,
                "severity": alert.severity,
                "source": alert.source,
                "timestamp": alert.timestamp.isoformat(),
                "metadata": alert.metadata
            }
            
            response = requests.post(
                webhook_url,
                json=payload,
                headers=headers or {},
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"✅ Webhook通知发送成功: {webhook_url}")
            else:
                logger.error(f"❌ Webhook通知发送失败: {response.status_code}")
                
        except Exception as e:
            logger.error(f"❌ 发送Webhook通知失败: {str(e)}")


class AlertRuleEngine:
    """告警规则引擎"""
    
    def __init__(self, storage: AlertStorage, notifier: AlertNotifier):
        self.storage = storage
        self.notifier = notifier
        self.rules: Dict[str, AlertRule] = {}
        self.rule_states: Dict[str, Dict[str, Any]] = {}
        self.running = False
        self.thread = None
        self.lock = threading.Lock()
        
    def add_rule(self, rule: AlertRule) -> None:
        """
        添加告警规则
        
        Args:
            rule: 告警规则
        """
        with self.lock:
            self.rules[rule.id] = rule
            self.rule_states[rule.id] = {
                "last_triggered": None,
                "trigger_count": 0,
                "consecutive_violations": 0
            }
        logger.info(f"✅ 告警规则已添加: {rule.name}")
        
    def remove_rule(self, rule_id: str) -> None:
        """
        移除告警规则
        
        Args:
            rule_id: 规则ID
        """
        with self.lock:
            if rule_id in self.rules:
                del self.rules[rule_id]
                del self.rule_states[rule_id]
        logger.info(f"✅ 告警规则已移除: {rule_id}")
        
    def evaluate_metric(self, metric_name: str, value: float, timestamp: datetime) -> None:
        """
        评估指标
        
        Args:
            metric_name: 指标名称
            value: 指标值
            timestamp: 时间戳
        """
        with self.lock:
            for rule_id, rule in self.rules.items():
                if not rule.enabled or rule.metric != metric_name:
                    continue
                    
                state = self.rule_states[rule_id]
                
                # 检查是否在冷却期
                if (state["last_triggered"] and 
                    (timestamp - state["last_triggered"]).total_seconds() < rule.cooldown):
                    continue
                    
                # 检查条件
                triggered = self._check_condition(rule.condition, value, rule.threshold)
                
                if triggered:
                    state["consecutive_violations"] += 1
                    
                    # 检查持续时间
                    if state["consecutive_violations"] >= rule.duration:
                        self._trigger_alert(rule, value, timestamp)
                        state["last_triggered"] = timestamp
                        state["trigger_count"] += 1
                        state["consecutive_violations"] = 0
                else:
                    state["consecutive_violations"] = 0
                    
    def _check_condition(self, condition: str, value: float, threshold: float) -> bool:
        """
        检查条件
        
        Args:
            condition: 条件类型
            value: 指标值
            threshold: 阈值
            
        Returns:
            bool: 是否满足条件
        """
        if condition == "gt":
            return value > threshold
        elif condition == "lt":
            return value < threshold
        elif condition == "eq":
            return abs(value - threshold) < 0.001
        elif condition == "ne":
            return abs(value - threshold) >= 0.001
        else:
            return False
            
    def _trigger_alert(self, rule: AlertRule, value: float, timestamp: datetime) -> None:
        """
        触发告警
        
        Args:
            rule: 告警规则
            value: 指标值
            timestamp: 时间戳
        """
        alert_id = f"{rule.id}_{int(timestamp.timestamp())}"
        
        alert = Alert(
            id=alert_id,
            type=rule.name,
            title=f"{rule.metric} 超出阈值",
            message=f"{rule.metric} 当前值 {value:.2f} {rule.condition} {rule.threshold}",
            severity=rule.severity,
            source="alert_engine",
            timestamp=timestamp,
            metadata={
                "rule_id": rule.id,
                "metric": rule.metric,
                "value": value,
                "threshold": rule.threshold,
                "condition": rule.condition
            }
        )
        
        self.storage.add_alert(alert)
        
        # 发送通知
        channels = self._get_notification_channels(rule.severity)
        self.notifier.send_notification(alert, channels)
        
    def _get_notification_channels(self, severity: str) -> List[str]:
        """
        获取通知渠道
        
        Args:
            severity: 严重程度
            
        Returns:
            List[str]: 通知渠道列表
        """
        config = get_monitoring_config()
        alert_config = config.get("alerts", {})
        
        channels = []
        
        if severity == "critical" and alert_config.get("enable_critical_alerts", True):
            channels.extend(alert_config.get("critical_channels", ["email", "webhook"]))
        elif severity == "warning" and alert_config.get("enable_warning_alerts", True):
            channels.extend(alert_config.get("warning_channels", ["email"]))
        elif severity == "info" and alert_config.get("enable_info_alerts", False):
            channels.extend(alert_config.get("info_channels", ["log"]))
            
        return channels
        
    def start(self) -> None:
        """启动规则引擎"""
        if self.running:
            return
            
        self.running = True
        self.thread = threading.Thread(target=self._run_engine, daemon=True)
        self.thread.start()
        logger.info("🚀 告警规则引擎已启动")
        
    def stop(self) -> None:
        """停止规则引擎"""
        self.running = False
        if self.thread:
            self.thread.join()
        logger.info("🛑 告警规则引擎已停止")
        
    def _run_engine(self) -> None:
        """运行引擎"""
        while self.running:
            try:
                # 清理过期的规则状态
                self._cleanup_rule_states()
                time.sleep(60)
            except Exception as e:
                logger.error(f"❌ 告警规则引擎运行失败: {str(e)}")
                time.sleep(30)
                
    def _cleanup_rule_states(self) -> None:
        """清理规则状态"""
        cleanup_time = datetime.now() - timedelta(hours=24)
        
        with self.lock:
            for rule_id, state in self.rule_states.items():
                if state["last_triggered"] and state["last_triggered"] < cleanup_time:
                    state["consecutive_violations"] = 0


class AlertingSystem:
    """报警系统"""
    
    def __init__(self):
        self.storage = AlertStorage()
        self.notifier = AlertNotifier()
        self.rule_engine = AlertRuleEngine(self.storage, self.notifier)
        self.running = False
        
        # 注册默认通知器
        self._register_default_notifiers()
        
        # 添加默认规则
        self._add_default_rules()
        
    def _register_default_notifiers(self) -> None:
        """注册默认通知器"""
        self.notifier.register_notifier("email", self._send_email_notification)
        self.notifier.register_notifier("webhook", self._send_webhook_notification)
        self.notifier.register_notifier("log", self._send_log_notification)
        
    def _add_default_rules(self) -> None:
        """添加默认规则"""
        default_rules = [
            AlertRule(
                id="cpu_high",
                name="CPU使用率过高",
                metric="system.cpu_percent",
                condition="gt",
                threshold=80.0,
                duration=300,
                severity="warning"
            ),
            AlertRule(
                id="cpu_critical",
                name="CPU使用率严重过高",
                metric="system.cpu_percent",
                condition="gt",
                threshold=90.0,
                duration=60,
                severity="critical"
            ),
            AlertRule(
                id="memory_high",
                name="内存使用率过高",
                metric="system.memory_percent",
                condition="gt",
                threshold=85.0,
                duration=300,
                severity="warning"
            ),
            AlertRule(
                id="memory_critical",
                name="内存使用率严重过高",
                metric="system.memory_percent",
                condition="gt",
                threshold=95.0,
                duration=60,
                severity="critical"
            ),
            AlertRule(
                id="disk_high",
                name="磁盘使用率过高",
                metric="system.disk_percent",
                condition="gt",
                threshold=90.0,
                duration=300,
                severity="warning"
            ),
            AlertRule(
                id="api_slow",
                name="API响应时间过长",
                metric="api.response_time",
                condition="gt",
                threshold=5.0,
                duration=300,
                severity="warning"
            ),
            AlertRule(
                id="error_rate_high",
                name="错误率过高",
                metric="api.error_rate",
                condition="gt",
                threshold=0.1,
                duration=300,
                severity="warning"
            )
        ]
        
        for rule in default_rules:
            self.rule_engine.add_rule(rule)
            
    def _send_email_notification(self, alert: Alert) -> None:
        """发送邮件通知"""
        config = get_monitoring_config()
        smtp_config = config.get("smtp", {})
        
        if smtp_config.get("enabled", False):
            self.notifier.send_email(alert, smtp_config)
            
    def _send_webhook_notification(self, alert: Alert) -> None:
        """发送Webhook通知"""
        config = get_monitoring_config()
        webhook_config = config.get("webhook", {})
        
        if webhook_config.get("enabled", False):
            self.notifier.send_webhook(
                alert, 
                webhook_config["url"],
                webhook_config.get("headers", {})
            )
            
    def _send_log_notification(self, alert: Alert) -> None:
        """发送日志通知"""
        logger.warning(f"🚨 告警通知: {alert.title} - {alert.message}")
        
    def process_metric(self, metric_name: str, value: float, timestamp: Optional[datetime] = None) -> None:
        """
        处理指标
        
        Args:
            metric_name: 指标名称
            value: 指标值
            timestamp: 时间戳
        """
        if timestamp is None:
            timestamp = datetime.now()
            
        self.rule_engine.evaluate_metric(metric_name, value, timestamp)
        
    def get_active_alerts(self) -> List[Alert]:
        """
        获取活跃告警
        
        Returns:
            List[Alert]: 活跃告警列表
        """
        return self.storage.get_active_alerts()
        
    def get_alert_statistics(self) -> Dict[str, Any]:
        """
        获取告警统计
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        return self.storage.get_alert_statistics()
        
    def resolve_alert(self, alert_id: str, resolved_by: str = "system") -> bool:
        """
        解决告警
        
        Args:
            alert_id: 告警ID
            resolved_by: 解决者
            
        Returns:
            bool: 是否成功
        """
        return self.storage.resolve_alert(alert_id, resolved_by)
        
    def start(self) -> None:
        """启动报警系统"""
        if self.running:
            return
            
        self.running = True
        self.rule_engine.start()
        logger.info("🚀 报警系统已启动")
        
    def stop(self) -> None:
        """停止报警系统"""
        self.running = False
        self.rule_engine.stop()
        logger.info("🛑 报警系统已停止")


# 全局报警系统实例
alerting_system = AlertingSystem()


def get_alerting_system() -> AlertingSystem:
    """
    获取报警系统实例
    
    Returns:
        AlertingSystem: 报警系统
    """
    return alerting_system


def initialize_alerting_system() -> None:
    """
    初始化报警系统
    """
    try:
        alerting_system.start()
        logger.info("✅ 报警系统初始化完成")
    except Exception as e:
        logger.error(f"❌ 报警系统初始化失败: {str(e)}")
        raise SmartReaderException(f"报警系统初始化失败: {str(e)}")