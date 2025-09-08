# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## SmartReader TTS 项目架构

SmartReader 是一个基于 GPT-SoVITS 的智能文本转语音 (TTS) 系统，目标是为小说提供富有表现力的阅读体验，支持多角色对话的智能语音合成。

### 项目愿景

构建一个智能的 TTS 系统，能够：
1. **智能文本分析**：识别并区分小说中的旁白和对话，进行角色、情感和性格分析
2. **动态音色分配**：为旁白分配默认音色，为每个角色智能选择独特的语音模型
3. **高质量语音合成**：利用 GPT-SoVITS 技术生成自然流畅、富有情感的语音

### 当前实现状态

**已实现功能（simple_tts_api.py）**：
- ✅ FastAPI 主服务器，提供兼容 WebTTS 格式的 API 接口
- ✅ 基础的角色-音色映射系统
- ✅ GPT-SoVITS 推理调用和音频生成
- ✅ 多情感支持和语速控制

**核心组件**：
- **simple_tts_api.py**: FastAPI 主服务器
- **GPT_SoVITS_infer/**: GPT-SoVITS 推理引擎模块
- **config/**: 配置文件目录
  - `tts_infer.yaml`: TTS 推理配置（模型版本、设备、权重路径）
  - `models.json`: 角色模型和情感配置
- **models/**: 训练好的角色模型和参考音频文件
- **archived/legacy_v2/**: 原项目完整实现（包含智能分析功能）

### 待重构功能（基于原项目）

**缺少的核心智能功能**：
- ❌ **智能文本分析**：旁白/对话分离，角色识别
- ❌ **动态语音分配**：新角色自动音色匹配
- ❌ **上下文管理**：连续对话的角色追踪
- ❌ **情感分析**：基于文本内容的情感识别

**原项目架构参考**：
- `AnalysisCoordinator`: 统筹文本分析流程，支持多种分析策略
- `UnifiedTextAnalyzer`: 整合规则和LLM分析器
- `SmartVoiceAllocator`: 智能语音分配器，支持角色特征匹配
- `TextSegment` 数据模型: 完整的文本片段和说话人信息模型

### API 架构

**当前 API**：
- `/config`: 获取说话人和情感配置
- `/?spk=角色名&text=文本&speed=1.0&emotion=normal`: TTS 推理
- `/health`: 健康检查

**计划扩展**：
- `/analyze`: 智能文本分析接口（旁白/对话分离）
- `/smart-tts`: 智能 TTS 接口（自动角色识别+语音合成）

### 项目目录结构

采用前后端分离的清晰分层架构，测试文件与业务文件同目录：

```
SmartReader/
├── main.py                    # 入口主程序（FastAPI应用）
├── main_test.py               # main.py 测试文件
├── requirements.txt           # Python依赖
├── .env.example              # 环境变量模板
├── 启动.bat                   # Windows启动脚本
├── README.md                 # 项目文档
│
├── backend/                   # 后端核心模块
│   ├── __init__.py
│   ├── api/                   # API接口层
│   │   ├── __init__.py
│   │   ├── routes/            # 路由定义
│   │   │   ├── __init__.py
│   │   │   ├── tts.py         # TTS相关接口
│   │   │   ├── tts_test.py    # TTS接口测试
│   │   │   ├── analysis.py    # 文本分析接口
│   │   │   ├── analysis_test.py # 分析接口测试
│   │   │   ├── health.py      # 健康检查接口
│   │   │   └── health_test.py # 健康检查测试
│   │   └── middleware/        # 中间件
│   │       ├── __init__.py
│   │       ├── cors.py        # CORS中间件
│   │       ├── cors_test.py   # CORS测试
│   │       ├── logging.py     # 日志中间件
│   │       └── logging_test.py # 日志测试
│   │
│   ├── core/                  # 核心业务逻辑
│   │   ├── __init__.py
│   │   ├── analysis/          # 智能文本分析
│   │   │   ├── __init__.py
│   │   │   ├── coordinator.py         # 分析协调器
│   │   │   ├── coordinator_test.py    # 协调器测试
│   │   │   ├── text_analyzer.py       # 统一文本分析器
│   │   │   ├── text_analyzer_test.py  # 分析器测试
│   │   │   ├── rule_analyzer.py       # 基于规则的分析器
│   │   │   ├── rule_analyzer_test.py  # 规则分析器测试
│   │   │   ├── llm_analyzer.py        # 基于LLM的分析器
│   │   │   ├── llm_analyzer_test.py   # LLM分析器测试
│   │   │   ├── preprocessor.py        # 文本预处理器
│   │   │   ├── preprocessor_test.py   # 预处理器测试
│   │   │   ├── context_manager.py     # 上下文管理器
│   │   │   └── context_manager_test.py # 上下文测试
│   │   │
│   │   ├── voice/             # 语音处理
│   │   │   ├── __init__.py
│   │   │   ├── allocator.py           # 智能语音分配器
│   │   │   ├── allocator_test.py      # 分配器测试
│   │   │   ├── speaker_agent.py       # 说话人代理
│   │   │   ├── speaker_agent_test.py  # 说话人测试
│   │   │   ├── model_manager.py       # 模型管理器
│   │   │   ├── model_manager_test.py  # 模型管理测试
│   │   │   ├── tts_engine.py          # TTS引擎封装
│   │   │   └── tts_engine_test.py     # TTS引擎测试
│   │   │
│   │   └── models/            # 数据模型
│   │       ├── __init__.py
│   │       ├── text_segment.py        # 文本片段模型
│   │       ├── text_segment_test.py   # 文本片段测试
│   │       ├── speaker.py             # 说话人模型
│   │       ├── speaker_test.py        # 说话人测试
│   │       ├── analysis_result.py     # 分析结果模型
│   │       └── analysis_result_test.py # 分析结果测试
│   │
│   ├── services/              # 服务层
│   │   ├── __init__.py
│   │   ├── tts_service.py     # TTS服务
│   │   ├── tts_service_test.py # TTS服务测试
│   │   ├── analysis_service.py # 分析服务
│   │   ├── analysis_service_test.py # 分析服务测试
│   │   ├── llm_service.py     # LLM服务
│   │   └── llm_service_test.py # LLM服务测试
│   │
│   └── utils/                 # 工具模块
│       ├── __init__.py
│       ├── logger.py          # 日志工具
│       ├── logger_test.py     # 日志测试
│       ├── config.py          # 配置管理
│       ├── config_test.py     # 配置测试
│       ├── exceptions.py      # 自定义异常
│       └── exceptions_test.py # 异常测试
│
├── frontend/                  # 前端界面（可选）
│   ├── static/                # 静态资源
│   │   ├── css/
│   │   ├── js/
│   │   └── img/
│   └── templates/             # 模板文件
│       ├── index.html         # 主页
│       ├── debug.html         # 调试页面
│       └── analysis.html      # 文本分析页面
│
├── config/                    # 配置文件
│   ├── tts_infer.yaml         # TTS推理配置
│   ├── models.json            # 模型配置
│   ├── voice_map.json         # 语音映射配置
│   └── analysis_config.yaml   # 分析配置
│
├── data/                      # 数据目录
│   ├── cache/                 # 缓存目录
│   ├── logs/                  # 日志文件
│   └── temp/                  # 临时文件
│
├── models/                    # 模型文件
│   ├── v2/                    # v2模型
│   └── v4/                    # v4模型
│
├── scripts/                   # 工具脚本
│   ├── setup.py               # 初始化脚本
│   ├── setup_test.py          # 初始化测试
│   ├── migrate.py             # 从legacy迁移脚本
│   └── migrate_test.py        # 迁移测试
│
├── docs/                      # 文档
│   ├── project_overview.md    # 项目概览
│   ├── api_docs.md            # API文档
│   └── development.md         # 开发指南
│
├── archived/                  # 归档文件
│   └── legacy_v2_20250902_162439/  # 原项目
│
├── GPT_SoVITS_infer/          # GPT-SoVITS推理引擎
└── python/                    # 内嵌Python环境
```

**设计特点**：
1. **同目录测试**：采用 `xxx_test.py` 命名规则，测试文件与被测试文件同目录
2. **清晰分层**：API层、服务层、核心业务逻辑、数据模型分层明确
3. **模块化设计**：智能分析和语音处理功能独立模块化
4. **便于扩展**：支持前端界面扩展和多种分析策略

### 重构计划

基于原项目 `archived/legacy_v2/` 的成熟架构，采用渐进式重构：

**阶段一：核心模块迁移**
1. 迁移数据模型（`TextSegment`, `SpeakerDetail` 等）
2. 添加基础文本分析功能（旁白/对话分离）

**阶段二：智能功能集成**  
1. 集成角色识别系统和上下文管理
2. 实现智能语音分配器

**阶段三：API 扩展**
1. 添加智能分析端点，保持向后兼容
2. 性能优化和阅读软件集成

### 开发环境

**启动服务**：
```bash
# Windows (使用内嵌Python)
启动.bat

# 或直接运行Python
./python/python.exe simple_tts_api.py
```

**环境配置**：
```bash
# 复制环境变量配置
cp .env.example .env

# 安装依赖
pip install -r requirements.txt
```

**测试API**：
```bash
# 健康检查
curl http://localhost:8080/health

# 获取配置
curl http://localhost:8080/config

# TTS推理测试
curl "http://localhost:8080/?spk=钟离&text=测试文本&speed=1.0&emotion=normal" -o test.wav
```

## USE SUB-AGENTS FOR CONTEXT OPTIMIZATION

### 1. Always use the file-analyzer sub-agent when asked to read files.
The file-analyzer agent is an expert in extracting and summarizing critical information from files, particularly log files and verbose outputs. It provides concise, actionable summaries that preserve essential information while dramatically reducing context usage.

### 2. Always use the code-analyzer sub-agent when asked to search code, analyze code, research bugs, or trace logic flow.

The code-analyzer agent is an expert in code analysis, logic tracing, and vulnerability detection. It provides concise, actionable summaries that preserve essential information while dramatically reducing context usage.

### 3. Always use the test-runner sub-agent to run tests and analyze the test results.

Using the test-runner agent ensures:

- Full test output is captured for debugging
- Main conversation stays clean and focused
- Context usage is optimized
- All issues are properly surfaced
- No approval dialogs interrupt the workflow

## Philosophy

### Error Handling

- **Fail fast** for critical configuration (missing text model)
- **Log and continue** for optional features (extraction model)
- **Graceful degradation** when external services unavailable
- **User-friendly messages** through resilience layer

### Testing

- Always use the test-runner agent to execute tests.
- Do not use mock services for anything ever.
- Do not move on to the next test until the current test is complete.
- If the test fails, consider checking if the test is structured correctly before deciding we need to refactor the codebase.
- Tests to be verbose so we can use them for debugging.


## Tone and Behavior

- Criticism is welcome. Please tell me when I am wrong or mistaken, or even when you think I might be wrong or mistaken.
- Please tell me if there is a better approach than the one I am taking.
- Please tell me if there is a relevant standard or convention that I appear to be unaware of.
- Be skeptical.
- Be concise.
- Short summaries are OK, but don't give an extended breakdown unless we are working through the details of a plan.
- Do not flatter, and do not give compliments unless I am specifically asking for your judgement.
- Occasional pleasantries are fine.
- Feel free to ask many questions. If you are in doubt of my intent, don't guess. Ask.

## ABSOLUTE RULES:

- NO PARTIAL IMPLEMENTATION
- NO SIMPLIFICATION : no "//This is simplified stuff for now, complete implementation would blablabla"
- NO CODE DUPLICATION : check existing codebase to reuse functions and constants Read files before writing new functions. Use common sense function name to find them easily.
- NO DEAD CODE : either use or delete from codebase completely
- IMPLEMENT TEST FOR EVERY FUNCTIONS
- NO CHEATER TESTS : test must be accurate, reflect real usage and be designed to reveal flaws. No useless tests! Design tests to be verbose so we can use them for debuging.
- NO INCONSISTENT NAMING - read existing codebase naming patterns.
- NO OVER-ENGINEERING - Don't add unnecessary abstractions, factory patterns, or middleware when simple functions would work. Don't think "enterprise" when you need "working"
- NO MIXED CONCERNS - Don't put validation logic inside API handlers, database queries inside UI components, etc. instead of proper separation
- NO RESOURCE LEAKS - Don't forget to close database connections, clear timeouts, remove event listeners, or clean up file handles
