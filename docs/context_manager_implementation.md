# 上下文管理器实现文档

## 概述

上下文管理器（ContextManager）是 SmartReader 项目的核心组件之一，负责管理对话上下文和角色追踪。它提供了完整的上下文存储、检索、更新和持久化功能，支持多角色对话的状态管理和历史记录维护。

## 架构设计

### 核心组件

1. **ContextManager**: 主要的上下文管理器类
2. **DialogueContext**: 对话上下文数据模型
3. **SpeakerContext**: 说话人上下文数据模型
4. **ContextManagerConfig**: 配置管理

### 数据模型

#### DialogueContext
对话上下文模型，包含：
- 基础信息：ID、作用域、标题、描述
- 时间信息：创建时间、更新时间、过期时间
- 文本片段：片段列表和统计信息
- 说话人上下文：说话人信息的映射
- 上下文状态：当前说话人、对话流程
- 上下文特征：主导情感、情感分布、主题关键词

#### SpeakerContext
说话人上下文模型，包含：
- 说话人信息：姓名、性别、年龄段、音色特点
- 对话统计：总对话数、最近对话、情感历史
- 对话模式：对话模式统计、音色偏好
- 时间信息：首次出现、最后出现、活跃时间跨度
- 上下文关系：相关说话人、对话频率

### 作用域管理

支持多种上下文作用域：
- `SESSION`: 会话级别
- `CHAPTER`: 章节级别
- `SCENE`: 场景级别
- `PARAGRAPH`: 段落级别
- `DIALOGUE`: 对话级别

## 功能特性

### 1. 上下文管理

#### 创建上下文
```python
context_id = manager.create_context(
    scope=ContextScope.SESSION,
    title="测试会话",
    description="这是一个测试会话"
)
```

#### 添加片段
```python
segment = TextSegment(
    text="你好，世界！",
    type=SegmentType.DIALOGUE,
    speaker="张三",
    emotion=EmotionType.HAPPY,
    confidence=0.9,
    index=0
)
success = manager.add_segment_to_context(context_id, segment)
```

#### 获取上下文
```python
context = manager.get_context(context_id)
```

### 2. 说话人管理

#### 获取说话人上下文
```python
speaker_context = manager.get_speaker_context("张三", context_id)
```

#### 获取活跃说话人
```python
active_speakers = manager.get_active_speakers(timeout_minutes=30)
```

### 3. 搜索和查询

#### 搜索上下文
```python
results = manager.search_contexts(
    query="高兴",
    scope=ContextScope.SESSION,
    speaker="张三",
    emotion=EmotionType.HAPPY,
    limit=10
)
```

#### 按作用域获取
```python
contexts = manager.get_contexts_by_scope(ContextScope.SESSION)
```

#### 按说话人获取
```python
contexts = manager.get_contexts_by_speaker("张三")
```

### 4. 上下文合并

```python
success = manager.merge_contexts(target_context_id, [source_context_id1, source_context_id2])
```

### 5. 持久化支持

#### 导出上下文
```python
success = manager.export_context(context_id, "context_export.json")
```

#### 导入上下文
```python
context_id = manager.import_context("context_export.json")
```

#### 自动保存
```python
config = ContextManagerConfig(
    enable_persistence=True,
    persistence_path="data/contexts",
    auto_save_interval=5  # 5分钟自动保存
)
```

## 配置选项

### ContextManagerConfig

```python
@dataclass
class ContextManagerConfig:
    # 存储配置
    max_contexts: int = 1000                    # 最大上下文数量
    max_segments_per_context: int = 1000       # 每个上下文最大片段数
    max_speaker_contexts: int = 100            # 最大说话人上下文数
    
    # 过期配置
    default_context_timeout: int = 60          # 默认上下文超时（分钟）
    speaker_context_timeout: int = 30          # 说话人上下文超时（分钟）
    auto_cleanup_interval: int = 10            # 自动清理间隔（分钟）
    
    # 持久化配置
    enable_persistence: bool = True             # 启用持久化
    persistence_path: str = "data/contexts"     # 持久化路径
    auto_save_interval: int = 5                # 自动保存间隔（分钟）
    
    # 性能配置
    enable_parallel_processing: bool = True     # 启用并行处理
    max_workers: int = 4                       # 最大工作线程数
    enable_caching: bool = True                 # 启用缓存
    
    # 调试配置
    enable_debug_logging: bool = False         # 启用调试日志
    enable_metrics: bool = True                # 启用指标统计
```

## 性能优化

### 1. 索引结构
- 作用域索引：快速按作用域查找上下文
- 说话人索引：快速按说话人查找上下文
- 缓存机制：提高频繁访问的性能

### 2. 内存管理
- 限制最大上下文数量
- 限制每个上下文的片段数量
- 自动清理过期数据

### 3. 并发处理
- 线程安全的设计
- 支持并行处理
- 后台自动任务

## 使用示例

### 基本使用

```python
from backend.core.analysis import ContextManager, ContextManagerConfig, ContextScope
from backend.core.analysis.models.text_segment import TextSegment, SegmentType, EmotionType

# 创建配置
config = ContextManagerConfig(
    max_contexts=100,
    default_context_timeout=30,
    enable_persistence=True
)

# 创建上下文管理器
manager = ContextManager(config)

# 创建会话上下文
context_id = manager.create_context(
    scope=ContextScope.SESSION,
    title="小说阅读会话",
    description="《红楼梦》阅读会话"
)

# 添加对话片段
segment = TextSegment(
    text="林黛玉说道：'今天天气真好。'",
    type=SegmentType.DIALOGUE,
    speaker="林黛玉",
    emotion=EmotionType.HAPPY,
    confidence=0.9,
    index=0
)

manager.add_segment_to_context(context_id, segment)

# 获取说话人上下文
speaker_context = manager.get_speaker_context("林黛玉", context_id)
print(f"林黛玉的对话次数: {speaker_context.total_dialogues}")
print(f"林黛玉的主导情感: {speaker_context.get_dominant_emotion()}")
```

### 高级使用

```python
# 批量添加片段
segments = [
    TextSegment(text="片段1", type=SegmentType.DIALOGUE, speaker="A"),
    TextSegment(text="片段2", type=SegmentType.DIALOGUE, speaker="B"),
    TextSegment(text="片段3", type=SegmentType.NARRATION),
]
manager.add_segments_to_context(context_id, segments)

# 搜索上下文
results = manager.search_contexts("天气", speaker="林黛玉")

# 合并上下文
manager.merge_contexts(target_id, [source_id1, source_id2])

# 获取统计信息
stats = manager.get_statistics()
print(f"总上下文数: {stats['contexts']['total_contexts']}")
print(f"总片段数: {stats['contexts']['total_segments']}")
```

## 测试

### 运行测试

```bash
# 运行基本测试
python test_context_manager.py

# 运行完整单元测试
python -m unittest backend.core.analysis.context_manager_test
```

### 测试覆盖

- ✅ 基本功能测试
- ✅ 上下文创建和管理
- ✅ 片段添加和检索
- ✅ 说话人上下文管理
- ✅ 上下文过期机制
- ✅ 搜索和查询功能
- ✅ 上下文合并
- ✅ 持久化功能
- ✅ 并发访问测试
- ✅ 性能测试
- ✅ 边界情况测试

## 与现有组件的集成

### 与文本预处理器集成
```python
from backend.core.analysis import TextPreprocessor

preprocessor = TextPreprocessor()
segments = preprocessor.preprocess_text(text)
manager.add_segments_to_context(context_id, segments)
```

### 与规则分析器集成
```python
from backend.core.analysis import RuleAnalyzer

analyzer = RuleAnalyzer()
result = analyzer.analyze_text(text)
manager.add_segments_to_context(context_id, result.segments)
```

## 最佳实践

1. **合理设置超时时间**：根据使用场景设置合适的上下文超时时间
2. **定期清理过期数据**：启用自动清理功能，避免内存泄漏
3. **使用适当的持久化策略**：根据数据重要性选择是否启用持久化
4. **监控性能指标**：定期检查统计信息，优化性能
5. **合理配置并发**：根据系统资源调整并发处理参数

## 故障排除

### 常见问题

1. **上下文过期**
   - 检查超时时间设置
   - 确认系统时间是否正确

2. **内存占用过高**
   - 检查最大上下文数量设置
   - 启用自动清理功能

3. **持久化失败**
   - 检查文件权限
   - 确认磁盘空间充足

4. **性能问题**
   - 检查并发配置
   - 优化索引结构

### 调试模式

```python
config = ContextManagerConfig(
    enable_debug_logging=True,
    enable_metrics=True
)
```

## 未来扩展

1. **分布式上下文管理**：支持多实例共享上下文
2. **机器学习集成**：基于ML的上下文理解
3. **实时上下文同步**：WebSocket 实时同步
4. **上下文版本控制**：支持上下文历史版本
5. **上下文推荐系统**：基于上下文的智能推荐

## 总结

上下文管理器为 SmartReader 项目提供了强大的上下文管理能力，支持多角色对话的追踪、状态管理和持久化。通过合理的架构设计和性能优化，能够满足大规模小说阅读和对话分析的需求。