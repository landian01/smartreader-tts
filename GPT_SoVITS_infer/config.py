"""
GPT_SoVITS_infer 配置模块

提供模型路径配置、权重管理等功能
用于支持 inference_webui.py 的正常运行

作者：Claude AI Assistant
创建时间：2025年8月18日
版本：1.0
"""

import os
import glob
from typing import List, Tuple, Dict

# 预训练模型路径配置
pretrained_sovits_name = {
    "v3": "pretrained_models/s2Gv3.pth",
    "v4": "pretrained_models/gsv-v4-pretrained/s2Gv4.pth"
}

# 默认模型目录
MODELS_DIR = "models"
PRETRAINED_MODELS_DIR = "pretrained_models"

def get_weights_names() -> Tuple[List[str], List[str]]:
    """
    获取可用的SoVITS和GPT模型权重名称
    
    Returns:
        Tuple[List[str], List[str]]: (SoVITS_names, GPT_names)
    """
    # SoVITS模型文件搜索模式
    sovits_patterns = [
        "**/*.pth",
        "**/*SoVITS*.pth", 
        "**/*sovits*.pth",
        "**/*s2G*.pth"
    ]
    
    # GPT模型文件搜索模式 - 更精确的匹配
    gpt_patterns = [
        "**/*GPT*.ckpt",
        "**/*gpt*.ckpt", 
        "**/*t2s*.ckpt",
        "**/*text2semantic*.ckpt",
        "models/**/s1*.ckpt",  # 只在models目录下搜索s1模型
        "GPT_weights/**/*.ckpt"
    ]
    
    sovits_files = []
    gpt_files = []
    
    # 搜索SoVITS模型
    search_dirs = [MODELS_DIR, PRETRAINED_MODELS_DIR, "."]
    for search_dir in search_dirs:
        if os.path.exists(search_dir):
            for pattern in sovits_patterns:
                matches = glob.glob(os.path.join(search_dir, pattern), recursive=True)
                sovits_files.extend(matches)
    
    # 搜索GPT模型
    for search_dir in search_dirs:
        if os.path.exists(search_dir):
            for pattern in gpt_patterns:
                matches = glob.glob(os.path.join(search_dir, pattern), recursive=True)
                gpt_files.extend(matches)
    
    # 去重并排序
    sovits_files = sorted(list(set(sovits_files)))
    gpt_files = sorted(list(set(gpt_files)))
    
    # 如果没有找到文件，提供默认值
    if not sovits_files:
        sovits_files = [
            "pretrained_models/s2Gv3.pth",
            "pretrained_models/gsv-v4-pretrained/s2Gv4.pth",
            "pretrained_models/gsv-v2final-pretrained/s2G2333k.pth"
        ]
    
    if not gpt_files:
        gpt_files = [
            "pretrained_models/s1v3.ckpt",
            "pretrained_models/gsv-v2final-pretrained/s1bert25hz-5kh-longer-epoch=12-step=369668.ckpt"
        ]
    
    return sovits_files, gpt_files

def change_choices() -> Tuple[List[str], List[str]]:
    """
    刷新模型选择列表
    
    Returns:
        Tuple[List[str], List[str]]: 更新后的(SoVITS_names, GPT_names)
    """
    return get_weights_names()

# 初始化模型名称列表
SoVITS_names, GPT_names = get_weights_names()

# 创建名称到路径的映射
name2sovits_path = {os.path.basename(path): path for path in SoVITS_names}
name2gpt_path = {os.path.basename(path): path for path in GPT_names}

# 添加完整路径作为键（向后兼容）
for path in SoVITS_names:
    name2sovits_path[path] = path

for path in GPT_names:
    name2gpt_path[path] = path

def get_model_info() -> Dict:
    """
    获取模型信息摘要
    
    Returns:
        Dict: 包含模型数量和路径的信息
    """
    return {
        "sovits_count": len(SoVITS_names),
        "gpt_count": len(GPT_names),
        "sovits_models": SoVITS_names,
        "gpt_models": GPT_names,
        "pretrained_paths": pretrained_sovits_name
    }

def validate_model_paths() -> Dict[str, bool]:
    """
    验证模型路径是否存在
    
    Returns:
        Dict[str, bool]: 模型路径存在性检查结果
    """
    validation = {}
    
    # 检查预训练模型
    for version, path in pretrained_sovits_name.items():
        validation[f"pretrained_sovits_{version}"] = os.path.exists(path)
    
    # 检查找到的模型文件
    for i, path in enumerate(SoVITS_names[:3]):  # 只检查前3个
        validation[f"sovits_model_{i}"] = os.path.exists(path)
    
    for i, path in enumerate(GPT_names[:3]):  # 只检查前3个
        validation[f"gpt_model_{i}"] = os.path.exists(path)
    
    return validation

# 如果作为脚本运行，打印配置信息
if __name__ == "__main__":
    print("GPT_SoVITS_infer 配置信息")
    print("=" * 50)
    
    info = get_model_info()
    print(f"找到 SoVITS 模型: {info['sovits_count']} 个")
    print(f"找到 GPT 模型: {info['gpt_count']} 个")
    
    print("\nSoVITS 模型:")
    for model in info['sovits_models'][:5]:  # 只显示前5个
        print(f"  - {model}")
    
    print("\nGPT 模型:")
    for model in info['gpt_models'][:5]:  # 只显示前5个
        print(f"  - {model}")
    
    print("\n路径验证:")
    validation = validate_model_paths()
    for path, exists in validation.items():
        status = "✅" if exists else "❌"
        print(f"  {status} {path}") 