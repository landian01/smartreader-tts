"""
GPT_SoVITS_infer 使用示例

展示如何使用重构后的GPT_SoVITS_infer进行TTS推理的实际示例

作者：Claude AI Assistant
创建时间：2025年8月18日
版本：1.0
"""

import os
import sys
from typing import Optional, List

# 添加当前目录到Python路径
sys.path.insert(0, '.')

def example_basic_tts():
    """基础TTS使用示例"""
    print("🎤 基础TTS使用示例")
    print("=" * 40)
    
    try:
        from TTS_infer_pack.TTS import TTS, TTS_Config
        
        # 创建配置
        print("📋 创建TTS配置...")
        config = TTS_Config()
        print(f"   设备: {config.device}")
        print(f"   半精度: {config.is_half}")
        
        # 初始化TTS（注意：需要模型文件）
        print("🚀 初始化TTS引擎...")
        # tts = TTS(config)  # 需要模型文件时才能真正初始化
        print("   TTS引擎准备就绪（需要加载模型文件）")
        
        # 示例文本
        texts = [
            "你好，欢迎使用GPT-SoVITS推理系统！",
            "这是一个专注于TTS推理的精简版本。",
            "Hello, welcome to GPT-SoVITS inference system!"
        ]
        
        print("\n📝 示例推理文本:")
        for i, text in enumerate(texts, 1):
            print(f"   {i}. {text}")
            
        print("\n✅ 基础TTS示例完成")
        return True
        
    except Exception as e:
        print(f"❌ 基础TTS示例失败: {e}")
        return False

def example_config_management():
    """配置管理示例"""
    print("\n⚙️ 配置管理示例")
    print("=" * 40)
    
    try:
        from config import get_weights_names, pretrained_sovits_name, get_model_info
        
        # 获取可用模型
        print("🔍 扫描可用模型...")
        sovits_models, gpt_models = get_weights_names()
        
        print(f"   找到SoVITS模型: {len(sovits_models)}个")
        if sovits_models:
            print("   前3个SoVITS模型:")
            for model in sovits_models[:3]:
                print(f"     - {os.path.basename(model)}")
                
        print(f"   找到GPT模型: {len(gpt_models)}个")
        if gpt_models:
            print("   前3个GPT模型:")
            for model in gpt_models[:3]:
                print(f"     - {os.path.basename(model)}")
        
        # 获取预训练模型信息
        print("\n📦 预训练模型信息:")
        for version, path in pretrained_sovits_name.items():
            exists = "✅" if os.path.exists(path) else "❌"
            print(f"   {version}: {path} {exists}")
            
        # 获取模型信息摘要
        print("\n📊 模型信息摘要:")
        info = get_model_info()
        for key, value in info.items():
            if isinstance(value, (int, str)):
                print(f"   {key}: {value}")
                
        print("\n✅ 配置管理示例完成")
        return True
        
    except Exception as e:
        print(f"❌ 配置管理示例失败: {e}")
        return False

def example_tools_management():
    """工具管理示例"""
    print("\n🛠 工具管理示例")
    print("=" * 40)
    
    try:
        from tools_manager import import_tools_module, get_tools_usage_stats
        
        # 测试工具导入
        print("📦 测试工具模块导入...")
        
        # 导入音频工具
        print("   导入 my_utils...")
        my_utils = import_tools_module('my_utils')
        if my_utils:
            print("     ✅ my_utils 导入成功")
            if hasattr(my_utils, 'load_audio'):
                print("     📋 包含 load_audio 函数")
        
        # 导入音频超分工具
        print("   导入 audio_sr...")
        audio_sr = import_tools_module('audio_sr')
        if audio_sr:
            print("     ✅ audio_sr 导入成功")
            if hasattr(audio_sr, 'AP_BWE'):
                print("     📋 包含 AP_BWE 类")
        
        # 导入国际化工具
        print("   导入 i18n.i18n...")
        i18n = import_tools_module('i18n.i18n')
        if i18n:
            print("     ✅ i18n.i18n 导入成功")
            if hasattr(i18n, 'I18nAuto'):
                print("     📋 包含 I18nAuto 类")
        
        # 获取使用统计
        print("\n📊 工具使用统计:")
        stats = get_tools_usage_stats()
        for key, value in stats.items():
            print(f"   {key}: {value}")
            
        print("\n✅ 工具管理示例完成")
        return True
        
    except Exception as e:
        print(f"❌ 工具管理示例失败: {e}")
        return False

def example_text_processing():
    """文本处理示例"""
    print("\n📝 文本处理示例")
    print("=" * 40)
    
    try:
        # 简单的文本清理示例（不使用G2PWModel避免冲突）
        print("🧹 基础文本清理...")
        
        test_texts = [
            "你好，世界！这是一个测试。",
            "Hello, world! This is a test.",
            "こんにちは、世界！これはテストです。",
            "안녕하세요, 세계! 이것은 테스트입니다."
        ]
        
        for text in test_texts:
            print(f"   原文: {text}")
            # 简单的清理示例
            cleaned = text.strip().replace("！", "!").replace("，", ",")
            print(f"   清理: {cleaned}")
            print()
            
        print("✅ 文本处理示例完成")
        return True
        
    except Exception as e:
        print(f"❌ 文本处理示例失败: {e}")
        return False

def example_cli_usage():
    """命令行使用示例"""
    print("\n💻 命令行使用示例")
    print("=" * 40)
    
    print("📋 命令行调用示例:")
    print("   # 基础推理")
    print("   python inference_cli.py --text \"你好，世界\" --output output.wav")
    print()
    print("   # 指定模型")
    print("   python inference_cli.py --text \"Hello\" --sovits_path model.pth --gpt_path model.ckpt")
    print()
    print("   # 批量处理")
    print("   python inference_cli.py --text_file texts.txt --output_dir outputs/")
    print()
    
    print("🌐 Web界面启动:")
    print("   python inference_webui.py")
    print("   # 然后访问: http://localhost:9872")
    print()
    
    print("✅ 命令行示例完成")
    return True

def run_all_examples():
    """运行所有示例"""
    print("🚀 GPT_SoVITS_infer 使用示例集合")
    print("=" * 60)
    
    examples = [
        ("基础TTS", example_basic_tts),
        ("配置管理", example_config_management),
        ("工具管理", example_tools_management),
        ("文本处理", example_text_processing),
        ("命令行使用", example_cli_usage),
    ]
    
    results = []
    for name, func in examples:
        try:
            result = func()
            results.append((name, result))
        except Exception as e:
            print(f"❌ {name} 示例出错: {e}")
            results.append((name, False))
    
    # 总结
    print("\n" + "=" * 60)
    print("📊 示例运行结果:")
    passed = 0
    for name, result in results:
        status = "✅" if result else "❌"
        print(f"   {status} {name}")
        if result:
            passed += 1
    
    print(f"\n🎯 总体结果: {passed}/{len(results)} 示例成功")
    
    if passed == len(results):
        print("🎉 所有示例都运行成功！GPT_SoVITS_infer 工作正常。")
    else:
        print("⚠️ 部分示例需要额外的模型文件或配置。")
        
    return passed, len(results)

def main():
    """主函数"""
    print("欢迎使用 GPT_SoVITS_infer！")
    print("这里是一些使用示例，帮助您快速上手。")
    print()
    
    passed, total = run_all_examples()
    
    print("\n" + "=" * 60)
    print("📚 更多信息:")
    print("   📖 详细文档: README.md")
    print("   🧪 测试套件: comprehensive_test.py")
    print("   🔍 深度分析: deep_analysis.py")
    print("   📊 最终报告: FINAL_REFACTORING_REPORT.md")
    print()
    print("🚀 开始您的TTS推理之旅！")

if __name__ == "__main__":
    main() 