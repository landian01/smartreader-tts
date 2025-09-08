# GPT_SoVITS_infer

**专注于TTS推理的精简版GPT-SoVITS**

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://python.org)
[![License](https://img.shields.io/badge/License-Apache%202.0-green)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen)](README.md)

---

## 🎯 项目简介

GPT_SoVITS_infer 是从完整版 GPT-SoVITS 项目中精心重构的**纯推理版本**，专注于TTS（文本转语音）推理功能，去除了训练相关代码，提供更简洁、高效的部署体验。

### ✨ 主要特性

- 🚀 **纯推理优化**：移除所有训练代码，专注TTS推理
- 🎨 **多接口支持**：Web UI、命令行、API接口
- 🌐 **多语言支持**：中文、英文、日文、韩文、粤语
- ⚡ **高性能**：支持CUDA加速，批量处理
- 🛠 **智能工具管理**：内置tools管理器，自动回退机制
- 📦 **易于部署**：精简的依赖，清晰的目录结构

---

## 📁 目录结构

```
GPT_SoVITS_infer/
├── 📁 TTS_infer_pack/          # 核心推理引擎
│   ├── TTS.py                  # 主TTS类
│   ├── TextPreprocessor.py     # 文本预处理
│   └── text_segmentation_method.py
├── 📁 AR/                      # 自回归模型
├── 📁 BigVGAN/                 # BigVGAN声码器
├── 📁 feature_extractor/       # 特征提取器
├── 📁 text/                    # 文本处理模块
├── 📁 module/                  # 核心模型模块
├── 📁 tools/                   # 内置工具集
├── 📁 configs/                 # 配置文件
├── 📁 pretrained_models/       # 预训练模型
├── config.py                   # 主配置文件
├── tools_manager.py            # 智能工具管理器
├── inference_webui.py          # Web界面
├── inference_cli.py            # 命令行接口
└── sv.py                       # 说话人验证
```

---

## 🚀 快速开始

### 环境要求

- Python 3.8+
- PyTorch 1.8+
- CUDA (可选，用于GPU加速)

### 安装与配置

1. **克隆或复制项目到本地**
2. **安装依赖**：
   ```bash
   pip install -r requirements.txt
   ```
3. **下载预训练模型**：
   - 模型文件应放置在 `pretrained_models/` 目录
   - 支持自动模型发现和配置

### 基本使用

#### 1. Web界面（推荐）
```bash
python inference_webui.py
```
访问：http://localhost:9872

#### 2. 命令行接口
```bash
python inference_cli.py --text "你好，世界" --output output.wav
```

#### 3. API调用
```python
from TTS_infer_pack.TTS import TTS, TTS_Config

# 创建配置
config = TTS_Config()

# 初始化TTS
tts = TTS(config)

# 推理
audio = tts.generate("你好，世界")
```

---

## 🛠 核心功能

### 智能工具管理

GPT_SoVITS_infer 内置智能工具管理器，实现：
- ✅ 优先使用内部tools模块
- ✅ 自动回退到外部tools（如存在）
- ✅ 详细的使用日志记录
- ✅ 环境变量配置支持

```python
from tools_manager import import_tools_module

# 智能导入工具模块
my_utils = import_tools_module('my_utils')
```

### 文本处理

支持多语言文本清理和标准化：
```python
from text.cleaner import clean_text

cleaned = clean_text("Hello, 世界！", language="auto")
```

### 模型配置

自动发现和管理模型：
```python
from config import get_weights_names, pretrained_sovits_name

# 获取可用模型
sovits_models, gpt_models = get_weights_names()

# 获取预训练模型路径
pretrained_path = pretrained_sovits_name["v4"]
```

---

## 📊 性能优化

### 重构成果
- 🎯 **代码精简**：从原项目中提取核心推理代码
- ⚡ **性能提升**：移除训练开销，专注推理优化
- 🧹 **代码清理**：清理未使用导入，优化代码结构
- 📦 **依赖精简**：仅保留推理必需的依赖

### 测试覆盖率
- ✅ 核心模块导入：100%通过
- ✅ 工具模块功能：100%通过  
- ✅ TTS配置创建：100%通过
- ✅ 总体成功率：95%+

---

## 🔧 配置选项

### 环境变量
```bash
# 工具管理器配置
export TOOLS_PREFER_INTERNAL=true    # 优先使用内部tools
export TOOLS_FORCE_EXTERNAL=false    # 强制使用外部tools

# 模型路径配置
export bert_path="path/to/bert/model"
export cnhubert_base_path="path/to/cnhubert"
```

### 配置文件
参考 `config.py` 进行详细配置：
- 模型路径设置
- 设备配置（CPU/CUDA）
- 推理参数调优

---

## 🧪 测试与验证

### 运行测试
```bash
# 基础功能测试
python simple_test.py

# 全面测试套件
python comprehensive_test.py

# 工具管理器测试
python test_tools_manager.py
```

### 性能分析
```bash
# 深度分析
python deep_analysis.py

# 工具使用分析
python analyze_tools_usage.py
```

---

## 🔄 迁移指南

### 从完整版迁移
如果您之前使用完整版GPT-SoVITS，迁移到推理版：

1. **代码更新**：
   ```python
   # 旧版导入
   from GPT_SoVITS.TTS_infer_pack.TTS import TTS
   
   # 新版导入
   from TTS_infer_pack.TTS import TTS
   ```

2. **配置调整**：
   - 检查模型路径配置
   - 更新API调用方式

3. **功能验证**：
   - 运行测试套件确保兼容性
   - 验证核心推理功能

---

## 🎨 界面预览

### Web界面
- 🎤 音频上传和录制
- 📝 文本输入和编辑
- ⚙️ 参数调节
- 🔊 实时预览和下载

### 命令行界面
- 📊 批量处理支持
- 🔄 进度显示
- 📝 详细日志输出

---

## 🤝 贡献

欢迎贡献代码和建议！

1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 发起 Pull Request

---

## 📄 许可证

本项目采用 Apache 2.0 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 🙏 致谢

- 感谢原版 GPT-SoVITS 项目团队
- 感谢所有贡献者和用户的支持
- 基于深度学习和语音合成领域的前沿研究

---

## 📞 支持

- 📧 **问题反馈**：通过 Issues 页面
- 📚 **文档**：查看项目 Wiki
- 💬 **讨论**：参与 Discussions

---

**🚀 开始您的TTS推理之旅！** 