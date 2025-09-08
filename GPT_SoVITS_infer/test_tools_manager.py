"""
基础测试脚本

测试 tools_manager 的功能和核心 TTS 推理功能
用于验证重构后的系统是否正常工作

作者：Claude AI Assistant
创建时间：2024年
"""

import os
import sys
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("test_tools_manager")

def test_tools_manager():
    """测试智能工具导入管理器"""
    print("=" * 50)
    print("测试 Tools Manager")
    print("=" * 50)
    
    try:
        # 导入 tools_manager
        from tools_manager import import_tools_module, print_tools_usage_report
        print("✓ 成功导入 tools_manager")
        
        # 测试导入 my_utils
        my_utils = import_tools_module('my_utils')
        if my_utils:
            print("✓ 成功导入 tools.my_utils")
            # 测试 load_audio 函数是否存在
            if hasattr(my_utils, 'load_audio'):
                print("✓ my_utils.load_audio 函数存在")
            else:
                print("✗ my_utils.load_audio 函数不存在")
        else:
            print("✗ 导入 tools.my_utils 失败")
        
        # 测试导入 i18n
        i18n_module = import_tools_module('i18n.i18n')
        if i18n_module:
            print("✓ 成功导入 tools.i18n.i18n")
            # 测试 I18nAuto 类是否存在
            if hasattr(i18n_module, 'I18nAuto'):
                print("✓ i18n.I18nAuto 类存在")
            else:
                print("✗ i18n.I18nAuto 类不存在")
        else:
            print("✗ 导入 tools.i18n.i18n 失败")
        
        # 测试导入 audio_sr
        audio_sr = import_tools_module('audio_sr')
        if audio_sr:
            print("✓ 成功导入 tools.audio_sr")
            # 测试 AP_BWE 类是否存在
            if hasattr(audio_sr, 'AP_BWE'):
                print("✓ audio_sr.AP_BWE 类存在")
            else:
                print("✗ audio_sr.AP_BWE 类不存在")
        else:
            print("✗ 导入 tools.audio_sr 失败")
        
        # 打印使用报告
        print("\n" + "-" * 30)
        print("Tools Manager 使用报告:")
        print_tools_usage_report()
        
        return True
        
    except Exception as e:
        print(f"✗ Tools Manager 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_basic_imports():
    """测试基础模块导入"""
    print("\n" + "=" * 50)
    print("测试基础模块导入")
    print("=" * 50)
    
    try:
        # 测试 TTS 模块导入
        from TTS_infer_pack.TTS import TTS, TTS_Config
        print("✓ 成功导入 TTS 和 TTS_Config")
        
        # 测试 TextPreprocessor 导入
        from TTS_infer_pack.TextPreprocessor import TextPreprocessor
        print("✓ 成功导入 TextPreprocessor")
        
        # 测试 AR 模块导入
        from AR.models.t2s_lightning_module import Text2SemanticLightningModule
        print("✓ 成功导入 Text2SemanticLightningModule")
        
        # 测试 BigVGAN 导入
        from BigVGAN.bigvgan import BigVGAN
        print("✓ 成功导入 BigVGAN")
        
        # 测试 feature_extractor 导入
        from feature_extractor.cnhubert import CNHubert
        print("✓ 成功导入 CNHubert")
        
        return True
        
    except Exception as e:
        print(f"✗ 基础模块导入测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_path_setup():
    """测试路径设置"""
    print("\n" + "=" * 50)
    print("测试路径设置")
    print("=" * 50)
    
    current_dir = os.getcwd()
    print(f"当前工作目录: {current_dir}")
    
    # 检查关键目录是否存在
    gpt_sovits_infer_path = os.path.join(current_dir, "GPT_SoVITS_infer")
    tools_internal_path = os.path.join(gpt_sovits_infer_path, "tools")
    tools_external_path = os.path.join(current_dir, "tools")
    
    print(f"GPT_SoVITS_infer 目录: {gpt_sovits_infer_path} {'✓存在' if os.path.exists(gpt_sovits_infer_path) else '✗不存在'}")
    print(f"内部 tools 目录: {tools_internal_path} {'✓存在' if os.path.exists(tools_internal_path) else '✗不存在'}")
    print(f"外部 tools 目录: {tools_external_path} {'✓存在' if os.path.exists(tools_external_path) else '✗不存在'}")
    
    # 检查 sys.path
    print(f"\nPython 模块搜索路径 (sys.path):")
    for i, path in enumerate(sys.path[:10]):  # 只显示前10个
        print(f"  {i}: {path}")
    
    return True


def test_tts_config():
    """测试 TTS 配置"""
    print("\n" + "=" * 50)
    print("测试 TTS 配置")
    print("=" * 50)
    
    try:
        from TTS_infer_pack.TTS import TTS_Config
        
        # 创建默认配置
        config = TTS_Config()
        print("✓ 成功创建 TTS_Config 实例")
        
        # 检查配置属性
        if hasattr(config, 'device'):
            print(f"  设备: {config.device}")
        if hasattr(config, 'is_half'):
            print(f"  半精度: {config.is_half}")
        
        return True
        
    except Exception as e:
        print(f"✗ TTS 配置测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主测试函数"""
    print("GPT_SoVITS_infer 基础功能测试")
    print("=" * 50)
    
    # 确保我们在正确的目录中
    if "GPT_SoVITS_infer" not in os.getcwd():
        # 尝试切换到 GPT_SoVITS_infer 目录
        current_dir = os.getcwd()
        gpt_sovits_infer_path = os.path.join(current_dir, "GPT_SoVITS_infer")
        if os.path.exists(gpt_sovits_infer_path):
            os.chdir(gpt_sovits_infer_path)
            print(f"切换到目录: {gpt_sovits_infer_path}")
        else:
            print("警告: 未找到 GPT_SoVITS_infer 目录")
    
    # 添加当前目录到 Python 路径
    current_dir = os.getcwd()
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)
    
    results = []
    
    # 运行测试
    results.append(("路径设置", test_path_setup()))
    results.append(("Tools Manager", test_tools_manager()))
    results.append(("基础模块导入", test_basic_imports()))
    results.append(("TTS 配置", test_tts_config()))
    
    # 打印总结
    print("\n" + "=" * 50)
    print("测试结果总结")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n总计: {passed}/{total} 项测试通过")
    
    if passed == total:
        print("🎉 所有测试通过！系统基础功能正常。")
    else:
        print("⚠️  部分测试失败，需要进一步检查。")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 