import os
import re
import json
import yaml
import logging
from pathlib import Path
from typing import List, Dict, Optional, Tuple

# 配置日志记录器
logger = logging.getLogger(__name__)

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 模型存放目录，指向用户实际的GPT-SoVITS模型目录
MODEL_DIR = os.path.join(os.path.dirname(__file__), '../../models')
# 统一将模型信息文件指向 config 目录
CONFIG_DIR = os.path.join(os.path.dirname(__file__), '../config')
MD_METADATA_FILE = os.path.join(os.path.dirname(__file__), '原神角色元数据.md')  # 元数据文件

# 定义参考音频目录（只从这里加载角色）
REF_AUDIO_DIR = os.path.join(MODEL_DIR, 'reference_audios', 'emotions')

# 确保模型信息文件所在的目录存在
os.makedirs(os.path.dirname(MD_METADATA_FILE), exist_ok=True)
os.makedirs(CONFIG_DIR, exist_ok=True)

# 定义已知的非角色标识符列表，用于过滤
KNOWN_NON_CHARACTERS = {'中文', 'chinese', 'zh', 'en', 'jp', 'kr', 'cn', 'tw', 'hk', 'e10', 
                        '英文', '日文', '韩文', '粤语', '闽南语', '台湾', '香港', '简体中文', '繁体中文'}

def _parse_md_metadata(md_path: str) -> Dict[str, Dict[str, str]]:
    """
    解析元数据.md文件，返回角色元数据字典
    返回格式：{角色名: {gender:..., age_group:..., voice_characteristics:..., personality:...}}
    """
    if not os.path.exists(md_path):
        logger.warning(f"元数据文件不存在，跳过填充: {md_path}")
        return {}
    
    try:
        with open(md_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # 过滤掉表头分隔符和非表格行
        table_lines = [line for line in lines if '|' in line and not re.match(r'^\s*\|-+\|', line)]
        
        role_dict = {}
        for line in table_lines:
            parts = [x.strip() for x in line.strip().split('|') if x.strip()]
            if len(parts) < 4 or '角色名称' in parts[0]:
                continue
                
            # 角色名可能带括号英文名，去除
            name = re.sub(r'（.*?）|\(.*?\)', '', parts[0]).strip()
            gender = parts[1]
            age_group = parts[2]
            voice_characteristic = parts[3]
            # 根据原脚本逻辑，性格与音色特点使用相同的值
            role_dict[name] = {
                'gender': gender,
                'age_group': age_group,
                'voice_characteristic': voice_characteristic,
                'personality': voice_characteristic
            }
        logger.info(f"成功从 '{os.path.basename(md_path)}' 解析到 {len(role_dict)} 条角色元数据")
        return role_dict
    except Exception as e:
        logger.error(f"解析元数据文件 '{md_path}' 失败: {e}", exc_info=True)
        return {}

def _collect_reference_audios(character_dir: str) -> Dict[str, List[Dict[str, str]]]:
    """
    递归扫描角色目录下的所有子目录，收集情感音频
    返回格式：{情感名称: [{audio_path: ..., reference_text_content: ...}, ...]}
    """
    emotions_dict = {}
    
    if not os.path.exists(character_dir):
        return emotions_dict
        
    for ref_root, _, ref_files in os.walk(character_dir):
        for ref_file in ref_files:
            name, ext = os.path.splitext(ref_file)
            if ext.lower() != '.wav':
                continue

            wav_path = os.path.relpath(os.path.join(ref_root, ref_file)).replace('\\', '/')
            emotion_name = "默认"
            reference_text_content = name
            
            # 提取情感标签并从参考文本中移除
            match = re.match(r'【(.*?)】(.*)', name)
            if match:
                emotion_name = match.group(1).strip() or "默认"
                # 移除情感标记，只保留实际文本内容
                reference_text_content = match.group(2).strip()

            # 如果没有匹配到标准格式，尝试其他可能的格式
            if reference_text_content == name and '】' in name:
                # 尝试匹配其他格式，如【情感_emotion】文本内容
                parts = name.split('】', 1)
                if len(parts) > 1:
                    reference_text_content = parts[1].strip()

            # 合并同类情感
            if emotion_name not in emotions_dict:
                emotions_dict[emotion_name] = []
                
            # 避免重复
            if not any(r['audio_path'] == wav_path for r in emotions_dict[emotion_name]):
                emotions_dict[emotion_name].append({
                    "audio_path": wav_path,
                    "reference_text_content": reference_text_content
                })

    return emotions_dict

def _is_valid_character_name(name: str) -> bool:
    """
    判断名称是否为有效的角色名（而非语言标识符或其他非角色标识）
    """
    # 如果名称在已知的非角色标识符列表中，则不是有效角色名
    if name.lower() in [x.lower() for x in KNOWN_NON_CHARACTERS]:
        return False
    
    # 如果名称只包含简单的语言标识或数字，则不是有效角色名
    if re.match(r'^[a-zA-Z0-9]+$', name) and len(name) <= 5:
        return False
    
    # 如果名称是纯数字，则不是有效角色名
    if name.isdigit():
        return False
    
    return True

def scan_and_save_models(models_json_file=None):
    """
    扫描参考音频目录，为每个角色创建模型信息
    """
    if models_json_file is None:
        models_json_file = os.path.join(CONFIG_DIR, 'models.json')
    
    try:
        logger.info(f"开始扫描参考音频目录: {REF_AUDIO_DIR}")
        
        if not os.path.exists(REF_AUDIO_DIR):
            logger.error(f"参考音频目录不存在: {REF_AUDIO_DIR}")
            return
            
    except Exception as e:
        logger.error(f"扫描参考音频目录初始化失败: {e}", exc_info=True)
        return

    # 加载现有模型信息以保留手动添加的元数据
    models_info = {}
    if os.path.exists(models_json_file):
        try:
            with open(models_json_file, 'r', encoding='utf-8') as f:
                existing_models_list = json.load(f)
                if isinstance(existing_models_list, list):
                    models_info = {model['name']: model for model in existing_models_list if 'name' in model}
            logger.info(f"成功加载现有模型信息文件以保留元数据: {models_json_file}")
        except Exception as e:
            logger.warning(f"加载现有模型信息文件失败: {e}, 将忽略现有信息", exc_info=True)

    # 扫描参考音频目录，为每个角色创建模型信息
    character_dirs = [d for d in os.listdir(REF_AUDIO_DIR) if os.path.isdir(os.path.join(REF_AUDIO_DIR, d))]
        
    for character_name in character_dirs:
        if not _is_valid_character_name(character_name):
            logger.info(f"跳过非角色名目录: {character_name}")
            continue

        character_dir = os.path.join(REF_AUDIO_DIR, character_name)
        
        # 收集角色的参考音频
        emotions_dict = _collect_reference_audios(character_dir)
        if not emotions_dict:
            logger.warning(f"角色 '{character_name}' 没有找到有效的参考音频，跳过")
            continue
            
        # 创建或更新模型信息
        if character_name not in models_info:
            models_info[character_name] = {
                "name": character_name,
                "language": "zh",  # 默认使用中文
                "emotions": [],
                "metadata": {}
            }
        
        # 更新模型的情感音频信息
        models_info[character_name]['emotions'] = [
            {"emotion": k, "references": v} for k, v in emotions_dict.items()
        ]
        
        logger.info(f"成功为角色 '{character_name}' 创建模型信息，共 {len(emotions_dict)} 种情感")

    # 从MD文件填充元数据
    logger.info(f"尝试从Markdown文件填充模型元数据: {MD_METADATA_FILE}")
    role_metadata = _parse_md_metadata(MD_METADATA_FILE)
    if role_metadata:
        unmatched_models = set()
        matched_count = 0
        for model_name, model_info in models_info.items():
            if model_name in role_metadata:
                model_info['metadata'] = role_metadata[model_name]
                matched_count += 1
            else:
                unmatched_models.add(model_name)
        
        logger.info(f"元数据填充完成。成功匹配并更新 {matched_count} 个模型。")
        unmatched_to_report = sorted(list(unmatched_models))
        if unmatched_to_report:
            logger.warning(f"以下 {len(unmatched_to_report)} 个模型在元数据文件中未找到匹配项: {', '.join(unmatched_to_report)}")

    # 保存最终的模型信息列表
    models_list = list(models_info.values())
    try:
        with open(models_json_file, 'w', encoding='utf-8') as f:
            json.dump(models_list, f, indent=4, ensure_ascii=False)
        logger.info(f"模型信息已保存到: {models_json_file}")
        logger.info(f"共保存 {len(models_list)} 个模型的信息")
    except Exception as e:
        logger.error(f"保存模型信息失败: {e}", exc_info=True)
        raise

def load_models(models_json_file=None):
    """
    加载模型信息列表
    """
    if models_json_file is None:
        models_json_file = os.path.join(CONFIG_DIR, 'models.json')
        
    if not os.path.exists(models_json_file):
        logger.error(f"模型信息文件未找到: {models_json_file}")
        return []

    with open(models_json_file, 'r', encoding='utf-8') as f:
        return json.load(f)

# 示例用法 (如果直接运行此脚本)
if __name__ == "__main__":
    # 注意：logging.basicConfig已在模块顶部配置，这里不再重复配置
    config_path = os.path.join(CONFIG_DIR, 'models.json')
    scan_and_save_models(models_json_file=config_path)
    loaded_models = load_models(models_json_file=config_path)
    print("\n--- 加载的模型信息 --- ")
    print(json.dumps(loaded_models, indent=4, ensure_ascii=False))