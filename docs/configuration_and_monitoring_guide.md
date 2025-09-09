# SmartReader 配置管理和日志监控系统

## 概述

SmartReader 配置管理和日志监控系统提供了完整的系统监控解决方案，包括配置管理、结构化日志、性能监控、健康检查、告警系统和监控仪表板等功能。

## 系统架构

### 核心组件

1. **配置管理 (Configuration Management)**
   - 支持多种配置格式（YAML、JSON）
   - 配置热重载功能
   - 配置验证和迁移
   - 环境变量合并

2. **结构化日志 (Structured Logging)**
   - JSON格式日志输出
   - 多级别日志支持
   - 日志轮转和压缩
   - 性能指标记录

3. **健康检查 (Health Check)**
   - 系统资源监控
   - API健康检查
   - 数据库连接检查
   - 自定义健康检查

4. **性能监控 (Performance Monitoring)**
   - 实时指标收集
   - API性能监控
   - 系统资源监控
   - 历史数据分析

5. **告警系统 (Alerting System)**
   - 规则引擎
   - 多渠道通知
   - 告警级别管理
   - 告警历史记录

6. **监控仪表板 (Monitoring Dashboard)**
   - Web界面展示
   - 实时数据可视化
   - 系统状态概览
   - 告警信息展示

## 快速开始

### 1. 系统要求

```bash
# Python 依赖
pip install watchdog prometheus-client pydantic-settings python-dotenv schedule

# 可选依赖
pip install redis pymysql psycopg2-binary secure-smtplib
```

### 2. 配置文件

创建 `config/config.yaml`：

```yaml
# 服务器配置
server:
  host: "0.0.0.0"
  port: 8080
  debug: false
  cors_origins: ["*"]

# 监控配置
monitoring:
  enable_metrics: true
  metrics_port: 8081
  health_check_interval: 30
  enable_dashboard: true
  enable_alerts: true
  
  # 告警配置
  alerts:
    enable_critical_alerts: true
    enable_warning_alerts: true
    enable_info_alerts: false
    critical_channels: ["email", "webhook"]
    warning_channels: ["email"]
    info_channels: ["log"]
    
  # SMTP配置（可选）
  smtp:
    enabled: false
    host: "smtp.gmail.com"
    port: 587
    use_tls: true
    from_email: ""
    to_email: ""
    username: ""
    password: ""
    
  # Webhook配置（可选）
  webhook:
    enabled: false
    url: ""
    headers: {}

# 日志配置
logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  file: "smartreader.log"
  max_size: "10MB"
  backup_count: 5
  structured: true
  
  # 不同模块的日志级别
  loggers:
    analysis: "INFO"
    tts: "INFO"
    context: "INFO"
    monitoring: "DEBUG"

# 性能配置
performance:
  max_concurrent_requests: 100
  request_timeout: 30
  rate_limit:
    enabled: true
    requests_per_minute: 60
    requests_per_hour: 1000
```

### 3. 启动监控

```python
from backend.utils.system_monitoring import start_system_monitoring

# 启动系统监控
start_system_monitoring()

# 获取监控状态
from backend.utils.system_monitoring import get_monitoring_launcher
launcher = get_monitoring_launcher()
status = launcher.get_status()
print(f"监控状态: {status}")
```

### 4. 运行演示

```bash
# 运行监控演示
python demo_monitoring.py
```

## 详细功能

### 配置管理

#### 基本使用

```python
from backend.utils.config import get_config, get_server_config, update_config

# 获取配置
config = get_config()
server_config = get_server_config()

# 更新配置
update_config("server_port", 9090, save=True)

# 添加配置监听器
def config_changed():
    print("配置已变更")

add_config_listener(config_changed)
```

#### 配置验证

```python
from backend.utils.config_validation import get_config_manager

# 验证并加载配置
manager = get_config_manager()
config = manager.validate_and_load_config()

# 备份配置
backup_file = manager.backup_config("config/config.yaml")

# 恢复配置
manager.restore_config(backup_file, "config/config.yaml")
```

### 结构化日志

#### 基本使用

```python
from backend.utils.logger import get_logger

logger = get_logger("my_module")

# 基本日志
logger.info("信息日志")
logger.error("错误日志")

# 结构化日志
logger.log_structured("INFO", "结构化消息", 
                     user_id="123", action="login")

# 性能指标
logger.log_performance("database_query", 0.5, "SELECT * FROM users")

# API请求
logger.log_request("GET", "/api/users", 200, 0.1, "Mozilla/5.0")
```

### 健康检查

#### 基本使用

```python
from backend.utils.health_check import get_health_manager

# 获取健康状态
health_manager = get_health_manager()
status = health_manager.get_health_status()

# 添加自定义健康检查
from backend.utils.health_check import HealthCheck

class CustomHealthCheck(HealthCheck):
    def check(self):
        # 自定义检查逻辑
        return {"status": "healthy", "timestamp": datetime.now().isoformat()}

health_manager.add_check(CustomHealthCheck("custom_check"))
```

### 性能监控

#### 基本使用

```python
from backend.utils.performance_monitor import get_performance_monitor

# 获取性能监控器
monitor = get_performance_monitor()

# 记录API请求
monitor.record_api_request("GET", "/api/users", 200, 0.1)

# 记录自定义指标
monitor.record_custom_metric("custom_metric", 1.5, 
                           tags={"environment": "production"})

# 获取性能报告
report = monitor.get_performance_report()
```

### 告警系统

#### 基本使用

```python
from backend.utils.alerting_system import get_alerting_system

# 获取告警系统
alerting_system = get_alerting_system()

# 处理指标
alerting_system.process_metric("system.cpu_percent", 85.0)

# 获取活跃告警
active_alerts = alerting_system.get_active_alerts()

# 解决告警
alerting_system.resolve_alert("alert_id")
```

#### 自定义告警规则

```python
from backend.utils.alerting_system import AlertRule

# 添加自定义规则
rule = AlertRule(
    id="custom_rule",
    name="自定义规则",
    metric="custom_metric",
    condition="gt",
    threshold=100.0,
    duration=300,
    severity="warning"
)

alerting_system.rule_engine.add_rule(rule)
```

### 监控仪表板

#### 启动仪表板

```python
from backend.utils.monitoring_dashboard import start_monitoring_dashboard

# 启动仪表板（默认端口 8081）
start_monitoring_dashboard()
```

#### 仪表板功能

- **系统状态概览**：整体健康状态、运行时间、组件状态
- **系统资源监控**：CPU、内存、磁盘使用率
- **API性能监控**：请求数、响应时间、错误率
- **告警信息**：活跃告警、告警历史
- **性能图表**：实时趋势图表
- **配置管理**：配置查看和重载

## API 参考

### 配置管理 API

#### `get_config(config_file=None)`
获取配置信息

#### `update_config(key, value, save=False)`
更新配置

#### `reload_config()`
重新加载配置

#### `add_config_listener(listener)`
添加配置监听器

### 健康检查 API

#### `get_health_status()`
获取整体健康状态

#### `get_check_status(name)`
获取特定检查状态

### 性能监控 API

#### `record_api_request(method, path, status_code, duration)`
记录API请求

#### `record_custom_metric(name, value, tags=None, metadata=None)`
记录自定义指标

#### `get_performance_report()`
获取性能报告

### 告警系统 API

#### `process_metric(name, value, timestamp=None)`
处理指标

#### `get_active_alerts(severity=None)`
获取活跃告警

#### `resolve_alert(alert_id, resolved_by="system")`
解决告警

## 监控指标

### 系统指标

- `system.cpu_percent`：CPU使用率
- `system.memory_percent`：内存使用率
- `system.disk_percent`：磁盘使用率
- `system.network_sent`：网络发送字节数
- `system.network_received`：网络接收字节数
- `system.process_count`：进程数
- `system.gc_count`：垃圾回收次数

### API指标

- `api.request_duration`：API请求持续时间
- `api.request_count`：API请求数量
- `api.error_count`：API错误数量
- `api.error_rate`：API错误率

### 自定义指标

可以通过 `record_custom_metric()` 方法记录自定义指标。

## 告警规则

### 预定义规则

1. **CPU使用率过高**
   - 警告：> 80%，持续5分钟
   - 严重：> 90%，持续1分钟

2. **内存使用率过高**
   - 警告：> 85%，持续5分钟
   - 严重：> 95%，持续1分钟

3. **磁盘使用率过高**
   - 警告：> 90%，持续5分钟

4. **API响应时间过长**
   - 警告：> 5秒，持续5分钟

5. **错误率过高**
   - 警告：> 10%，持续5分钟

### 自定义规则

```python
from backend.utils.alerting_system import AlertRule

rule = AlertRule(
    id="custom_rule",
    name="自定义规则",
    metric="custom_metric",
    condition="gt",  # gt, lt, eq, ne
    threshold=100.0,
    duration=300,  # 持续时间（秒）
    severity="warning",  # info, warning, critical
    cooldown=600  # 冷却时间（秒）
)
```

## 配置示例

### 完整配置示例

```yaml
# SmartReader 完整配置示例
server:
  host: "0.0.0.0"
  port: 8080
  debug: false
  reload: true
  cors_origins: ["*"]

analysis:
  default_analysis_type: "basic"
  enable_context: true
  max_text_length: 10000
  cache_results: true
  cache_ttl: 3600
  
  analyzers:
    rule:
      enabled: true
      confidence_threshold: 0.7
    llm:
      enabled: true
      model: "gpt-3.5-turbo"
      max_tokens: 1000
      temperature: 0.3

tts:
  default_speaker: "旁白"
  default_speed: 1.0
  default_emotion: "normal"
  max_text_length: 5000
  sample_rate: 22050
  audio_format: "wav"
  
  emotions:
    - "normal"
    - "happy"
    - "sad"
    - "angry"
    - "calm"
    - "energetic"

monitoring:
  enable_metrics: true
  metrics_port: 8081
  health_check_interval: 30
  enable_dashboard: true
  enable_alerts: true
  
  alerts:
    enable_critical_alerts: true
    enable_warning_alerts: true
    enable_info_alerts: false
    critical_channels: ["email", "webhook"]
    warning_channels: ["email"]
    info_channels: ["log"]
    
  smtp:
    enabled: false
    host: "smtp.gmail.com"
    port: 587
    use_tls: true
    from_email: "alert@example.com"
    to_email: "admin@example.com"
    username: "your_email@gmail.com"
    password: "your_password"
    
  webhook:
    enabled: false
    url: "https://hooks.slack.com/services/..."
    headers:
      Content-Type: "application/json"

logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  file: "smartreader.log"
  max_size: "10MB"
  backup_count: 5
  structured: true
  
  loggers:
    analysis: "INFO"
    tts: "INFO"
    context: "INFO"
    monitoring: "DEBUG"
    health_check: "INFO"
    alerting: "INFO"

performance:
  max_concurrent_requests: 100
  request_timeout: 30
  worker_processes: 1
  
  rate_limit:
    enabled: true
    requests_per_minute: 60
    requests_per_hour: 1000

security:
  enable_cors: true
  enable_api_key: false
  api_key_header: "X-API-Key"
  allowed_ips: []
  blocked_ips: []

database:
  type: "sqlite"
  path: "data/smartreader.db"

cache:
  type: "memory"
  ttl: 3600
  max_size: 1000
```

## 故障排除

### 常见问题

1. **配置文件加载失败**
   - 检查配置文件格式是否正确
   - 确认文件路径是否正确
   - 检查文件权限

2. **监控端口被占用**
   - 更改 `monitoring.metrics_port` 配置
   - 检查端口是否被其他程序占用

3. **告警不工作**
   - 检查告警规则配置
   - 确认通知渠道配置正确
   - 查看日志文件了解详细错误

4. **性能指标缺失**
   - 确认性能监控已启动
   - 检查指标收集是否正常
   - 查看监控日志

### 调试模式

启用调试模式：

```yaml
logging:
  level: "DEBUG"
  loggers:
    monitoring: "DEBUG"
    health_check: "DEBUG"
    alerting: "DEBUG"
```

### 日志文件位置

- 主日志文件：`smartreader.log`
- 监控日志：包含在主日志中
- 错误日志：自动记录到主日志

## 性能优化

### 配置优化

1. **日志轮转**
   ```yaml
   logging:
     max_size: "50MB"
     backup_count: 10
   ```

2. **监控频率**
   ```yaml
   monitoring:
     health_check_interval: 60  # 降低检查频率
   ```

3. **指标保留**
   - 调整指标收集器的 `max_size` 参数
   - 定期清理历史数据

### 资源使用

- CPU：监控组件对CPU影响较小
- 内存：指标数据会占用一定内存
- 磁盘：日志文件和备份数据

## 扩展开发

### 自定义健康检查

```python
from backend.utils.health_check import HealthCheck, HealthStatus

class DatabaseHealthCheck(HealthCheck):
    def __init__(self, db_connection):
        super().__init__("database", interval=60)
        self.db_connection = db_connection
        
    def check(self):
        try:
            # 执行数据库检查
            result = self.db_connection.execute("SELECT 1")
            return {
                "status": HealthStatus.HEALTHY,
                "timestamp": datetime.now().isoformat(),
                "database": "connected"
            }
        except Exception as e:
            return {
                "status": HealthStatus.UNHEALTHY,
                "timestamp": datetime.now().isoformat(),
                "error": str(e)
            }
```

### 自定义通知器

```python
from backend.utils.alerting_system import AlertNotifier

class SlackNotifier(AlertNotifier):
    def __init__(self, webhook_url):
        self.webhook_url = webhook_url
        
    def send_notification(self, alert, channels):
        if "slack" in channels:
            # 发送Slack通知
            payload = {
                "text": f"🚨 {alert.title}\\n{alert.message}"
            }
            requests.post(self.webhook_url, json=payload)
```

### 自定义指标收集

```python
from backend.utils.performance_monitor import MetricsCollector

class CustomMetricsCollector:
    def __init__(self, metrics_collector):
        self.metrics_collector = metrics_collector
        
    def collect_business_metrics(self):
        # 收集业务指标
        active_users = get_active_users_count()
        self.metrics_collector.add_metric(MetricData(
            name="business.active_users",
            value=active_users,
            timestamp=datetime.now(),
            tags={"type": "business"}
        ))
```

## 总结

SmartReader 配置管理和日志监控系统提供了完整的系统监控解决方案，具有以下特点：

- **全面性**：涵盖配置管理、日志、监控、告警等各个方面
- **实时性**：实时监控和告警，及时发现系统问题
- **可扩展性**：支持自定义检查、规则和通知器
- **易用性**：简单的API和配置，易于集成和使用
- **可视化**：提供Web仪表板，直观展示系统状态

通过使用本系统，可以有效地监控SmartReader应用的运行状态，及时发现和解决问题，确保系统的稳定运行。