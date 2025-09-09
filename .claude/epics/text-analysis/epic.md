---
name: text-analysis
status: backlog
created: 2025-09-08T18:18:38Z
progress: 0%
prd: .claude/prds/text-analysis.md
github: https://github.com/landian01/smartreader-tts/issues/1
---

# Epic: text-analysis

## Overview

智能文本分析模块的技术实现将基于现有的 SmartReader TTS 系统架构，通过复用 legacy_v2 项目中的成熟数据模型和分析算法，实现一个轻量级、高性能的文本分析引擎。该模块将无缝集成到现有的 FastAPI 服务器中，提供旁白/对话分离和角色识别功能，为多角色 TTS 合成提供结构化数据支持。

## Architecture Decisions

### 核心技术决策

1. **数据模型复用策略**
   - 直接采用 `legacy_v2/tts_server/core/data_models.py` 中的 `TextSegment`、`SpeakerDetail` 等成熟模型
   - 避免重新设计，确保数据结构的一致性和可靠性
   - 支持向后兼容和未来扩展

2. **分析引擎架构**
   - 采用协调器模式（AnalysisCoordinator）统一管理多种分析策略
   - 优先实现基于规则的分析器（RuleAnalyzer），保证基础功能和性能
   - 预留 LLM 分析器接口，支持未来智能扩展

3. **集成方式**
   - 作为独立模块集成到现有的 `simple_tts_api.py` 中
   - 保持 API 向后兼容，新增 `/analyze` 和 `/smart-tts` 端点
   - 通过依赖注入方式解耦分析逻辑和 TTS 逻辑

4. **性能优化策略**
   - 采用惰性初始化，减少启动时间
   - 实现分析结果缓存，避免重复计算
   - 支持异步处理，提高并发性能

### 技术栈选择

- **核心框架**: FastAPI (现有)
- **数据处理**: Pydantic (现有), 正则表达式
- **文本分析**: 自研规则引擎 + legacy_v2 算法
- **缓存机制**: 内存缓存 (LRU)
- **日志系统**: Python logging (现有)

## Technical Approach

### 后端服务架构

#### 1. 核心模块结构
```
backend/core/analysis/
├── __init__.py
├── coordinator.py          # 分析协调器
├── text_analyzer.py       # 统一文本分析器
├── rule_analyzer.py        # 基于规则的分析器
├── preprocessor.py        # 文本预处理器
├── context_manager.py     # 上下文管理器
└── models/                # 数据模型（复用legacy）
    ├── __init__.py
    ├── text_segment.py     # 从legacy迁移
    └── speaker.py         # 从legacy迁移
```

#### 2. API 接口设计
```python
# 新增接口
POST /analyze                    # 文本分析接口
POST /smart-tts                 # 智能TTS接口
GET  /analysis/health           # 分析模块健康检查

# 扩展现有接口
GET  /config                    # 增加分析配置信息
GET  /?text=...                # 支持智能分析参数
```

#### 3. 数据流设计
```
原始文本 → 预处理器 → 规则分析器 → 上下文管理器 → 结构化数据 → TTS合成
```

### 关键组件实现

#### 1. 文本预处理器 (TextPreprocessor)
- 清理文本中的冗余字符和格式标记
- 规范化标点符号和空格
- 识别并保留文本结构信息
- 支持中文文本的特殊处理

#### 2. 规则分析器 (RuleAnalyzer)
- 基于正则表达式的旁白/对话识别
- 支持中文引号（""）和其他对话标记
- 处理嵌套对话和复杂句式
- 实现基础的说话人识别逻辑

#### 3. 上下文管理器 (ContextManager)
- 跨段落角色信息追踪
- 新角色自动检测和记录
- 角色特征提取和缓存
- 对话历史维护和一致性保证

#### 4. 分析协调器 (AnalysisCoordinator)
- 统一管理分析策略选择
- 处理分析失败和降级逻辑
- 提供分析性能监控
- 支持分析结果验证

### 集成点设计

#### 1. 与现有 TTS 系统集成
```python
# 在 simple_tts_api.py 中集成
from backend.core.analysis.text_analyzer import TextAnalyzer

class SmartTTSHandler:
    def __init__(self):
        self.text_analyzer = TextAnalyzer()
        self.tts_engine = existing_tts_engine
    
    async def smart_tts(self, text: str) -> AudioResponse:
        segments = await self.text_analyzer.analyze(text)
        audio_chunks = []
        for segment in segments:
            audio = await self.tts_engine.synthesize(
                text=segment.text,
                speaker=segment.speaker,
                emotion=segment.emotion
            )
            audio_chunks.append(audio)
        return merge_audio_chunks(audio_chunks)
```

#### 2. 配置管理集成
```python
# 扩展现有配置系统
ANALYSIS_CONFIG = {
    "enabled": True,
    "strategy": "rule_based",
    "cache_size": 1000,
    "timeout": 500,  # ms
    "confidence_threshold": 0.8
}
```

## Implementation Strategy

### 开发阶段规划

#### 阶段1：基础架构搭建（3天）
- [ ] 创建项目目录结构
- [ ] 迁移数据模型（TextSegment, SpeakerDetail）
- [ ] 实现基础的依赖注入框架
- [ ] 设计和实现配置管理

#### 阶段2：核心分析功能（5天）
- [ ] 实现文本预处理器
- [ ] 开发规则分析器
- [ ] 创建上下文管理器
- [ ] 实现分析协调器

#### 阶段3：API 集成（3天）
- [ ] 新增 `/analyze` 接口
- [ ] 新增 `/smart-tts` 接口
- [ ] 扩展现有配置接口
- [ ] 实现健康检查接口

#### 阶段4：测试和优化（3天）
- [ ] 单元测试覆盖
- [ ] 集成测试验证
- [ ] 性能优化和调优
- [ ] 文档完善

### 风险缓解策略

#### 1. 技术风险
- **风险**：分析准确性不足
- **缓解**：采用渐进式优化，先保证基础功能，再逐步提升准确率

#### 2. 性能风险
- **风险**：分析时间影响 TTS 响应速度
- **缓解**：实现异步处理和缓存机制，设置合理的超时限制

#### 3. 集成风险
- **风险**：与现有系统不兼容
- **缓解**：保持 API 向后兼容，采用渐进式集成方式

### 测试策略

#### 1. 单元测试
- 每个核心组件的独立功能测试
- 边界条件和异常情况测试
- 性能基准测试

#### 2. 集成测试
- 端到端的分析流程测试
- 与现有 TTS 系统的集成测试
- 并发和压力测试

#### 3. 用户测试
- 真实小说文本的测试验证
- 用户反馈收集和优化

## Task Breakdown

### 第一批核心架构任务

#### 001. 项目结构搭建和数据模型迁移
- **任务目标**: 搭建后端分层架构，迁移核心数据模型
- **预估工时**: 1.5天
- **关键产出**: 完整的backend目录结构、TextSegment/Speaker/AnalysisResult数据模型
- **验收标准**: 所有数据模型实现并通过测试，与现有API保持兼容

#### 002. 文本预处理器实现
- **任务目标**: 实现文本清洗、格式化、分段和基础特征提取
- **预估工时**: 1天
- **关键产出**: TextPreprocessor类，支持多种文本格式处理
- **验收标准**: 文本清洗功能完整，智能分段准确率>90%

#### 003. 规则分析器实现
- **任务目标**: 实现基于规则的文本分析器，提供旁白/对话分离、角色识别、情感分析
- **预估工时**: 1.5天
- **关键产出**: RuleAnalyzer类，规则引擎和分析算法
- **验收标准**: 旁白/对话分离准确率>95%，角色识别准确率>85%

#### 004. 上下文管理器实现
- **任务目标**: 实现文本分析上下文管理器，维护对话历史和角色状态
- **预估工时**: 1天
- **关键产出**: ContextManager类，上下文状态管理和一致性保证
- **验收标准**: 角色一致性检查准确率>90%，支持并发访问安全

### 后续开发任务
- [ ] **API 集成**: 新增分析接口和智能 TTS 接口
- [ ] **测试覆盖**: 集成测试和端到端测试
- [ ] **性能优化**: 缓存机制和异步处理
- [ ] **文档完善**: API 文档和开发指南

### 配置和部署任务
- [ ] **配置管理**: 分析参数的配置化管理
- [ ] **日志监控**: 分析过程的日志记录和监控
- [ ] **文档完善**: API 文档和开发指南

## Dependencies

### 内部依赖
- **现有 TTS 系统**: `simple_tts_api.py` 和相关模块
- **Legacy 代码**: `archived/legacy_v2/tts_server/core/` 中的数据模型和算法
- **配置系统**: 现有的 YAML 配置文件管理

### 外部依赖
- **Python 3.8+**: 运行环境
- **FastAPI**: Web 框架（现有）
- **Pydantic**: 数据验证（现有）
- **正则表达式库**: 文本处理基础工具

### 开发依赖
- **pytest**: 单元测试框架
- **black**: 代码格式化
- **flake8**: 代码质量检查

## Success Criteria (Technical)

### 性能指标
- **响应时间**: 单段文本分析 < 500ms
- **并发能力**: 支持 10 个并发分析请求
- **内存使用**: 分析模块内存占用 < 100MB
- **CPU 使用**: 分析过程 CPU 使用率 < 30%

### 质量指标
- **分析准确率**: 旁白/对话识别准确率 > 95%
- **角色识别准确率**: 有明显角色标识的对话 > 85%
- **测试覆盖率**: 单元测试覆盖率 > 90%
- **错误率**: 分析失败率 < 1%

### 集成指标
- **API 兼容性**: 现有 API 100% 向后兼容
- **部署成功率**: 在现有环境中一键部署成功
- **监控覆盖**: 关键指标 100% 监控覆盖

## Estimated Effort

### 时间估算
- **总体开发时间**: 14 天（3周）
- **核心功能开发**: 10 天
- **测试和优化**: 3 天
- **文档和部署**: 1 天

### 资源需求
- **主要开发者**: 1 人
- **测试资源**: 自动化测试为主
- **硬件需求**: 现有开发环境即可

### 关键路径
1. 数据模型迁移（1天）
2. 规则分析器开发（3天）
3. API 集成（3天）
4. 性能优化（2天）

### 里程碑
- **Week 1**: 完成核心分析功能
- **Week 2**: 完成 API 集成和测试
- **Week 3**: 性能优化和部署

## Tasks Created

### 核心架构任务
- [ ] **001.md** - 项目结构搭建和数据模型迁移 (parallel: false)
- [ ] **002.md** - 文本预处理器实现 (parallel: true)
- [ ] **003.md** - 规则分析器实现 (parallel: true)
- [ ] **004.md** - 上下文管理器实现 (parallel: true)

### 系统集成任务
- [ ] **005.md** - 分析协调器实现 (parallel: false)
- [ ] **006.md** - API接口开发和集成 (parallel: false)
- [ ] **007.md** - 配置管理和日志监控 (parallel: false)
- [ ] **008.md** - 测试覆盖和质量保证 (parallel: false)

**任务统计**:
- 总任务数: 8个
- 可并行任务: 3个 (002, 003, 004)
- 串行任务: 5个
- 预估总工时: 11天
- 通过并行优化后理论工期: 8天

**关键路径**:
001 → 002 → 003 → 005 → 006 → 007 → 008