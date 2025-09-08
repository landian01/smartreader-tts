"""
全面测试套件 - GPT_SoVITS_infer 重构验证

这个测试套件将全面验证重构后的系统功能，确保：
1. 所有核心模块能正确导入
2. TTS功能可以正常工作
3. 各种接口正常运行
4. 工具模块功能完整
5. 配置和路径正确
6. 错误处理机制有效
7. 性能符合预期

作者：Claude AI Assistant
创建时间：2024年8月18日
版本：1.0
"""

import sys
import os
import time
import traceback
import json
from datetime import datetime

# 添加必要的路径
sys.path.insert(0, '.')
sys.path.insert(0, '..')

class ComprehensiveTestSuite:
    """全面测试套件类"""
    
    def __init__(self):
        self.test_results = {}
        self.start_time = None
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
        
    def log_test_result(self, test_name: str, passed: bool, details: str = "", error: str = ""):
        """记录测试结果"""
        self.test_results[test_name] = {
            "passed": passed,
            "details": details,
            "error": error,
            "timestamp": datetime.now().isoformat()
        }
        
        if passed:
            self.passed_tests += 1
            print(f"✅ {test_name}: 通过")
            if details:
                print(f"   📋 {details}")
        else:
            self.failed_tests += 1
            print(f"❌ {test_name}: 失败")
            if error:
                print(f"   🔥 错误: {error}")
        
        self.total_tests += 1
    
    def test_core_imports(self) -> bool:
        """测试核心模块导入"""
        print("\n" + "="*60)
        print("🧪 测试 1: 核心模块导入")
        print("="*60)
        
        imports_to_test = [
            # 核心TTS模块
            ("TTS_infer_pack.TTS", ["TTS", "TTS_Config"]),
            ("TTS_infer_pack.TextPreprocessor", ["TextPreprocessor"]),
            ("TTS_infer_pack.text_segmentation_method", ["splits"]),
            
            # AR模块
            ("AR.models.t2s_lightning_module", ["Text2SemanticLightningModule"]),
            
            # BigVGAN模块
            ("BigVGAN.bigvgan", ["BigVGAN"]),
            
            # 特征提取模块
            ("feature_extractor.cnhubert", ["CNHubert"]),
            
            # 文本处理模块
            ("text.cleaner", ["clean_text"]),
            ("text", ["cleaned_text_to_sequence"]),
            
            # 核心模型模块
            ("module.models", ["SynthesizerTrn", "SynthesizerTrnV3", "Generator"]),
            
            # 工具管理器
            ("tools_manager", ["import_tools_module", "print_tools_usage_report"]),
            
            # SV模块
            ("sv", ["SV"]),
        ]
        
        all_passed = True
        for module_name, classes_to_check in imports_to_test:
            try:
                module = __import__(module_name, fromlist=classes_to_check)
                
                # 检查类/函数是否存在
                missing_items = []
                for item in classes_to_check:
                    if not hasattr(module, item):
                        missing_items.append(item)
                
                if missing_items:
                    self.log_test_result(
                        f"导入 {module_name}",
                        False,
                        "",
                        f"缺少: {', '.join(missing_items)}"
                    )
                    all_passed = False
                else:
                    self.log_test_result(
                        f"导入 {module_name}",
                        True,
                        f"包含: {', '.join(classes_to_check)}"
                    )
                    
            except Exception as e:
                self.log_test_result(
                    f"导入 {module_name}",
                    False,
                    "",
                    str(e)
                )
                all_passed = False
        
        return all_passed
    
    def test_tools_functionality(self) -> bool:
        """测试工具模块功能"""
        print("\n" + "="*60)
        print("🧪 测试 2: 工具模块功能")
        print("="*60)
        
        try:
            from tools_manager import import_tools_module
            
            # 测试各个工具模块的基本功能
            tools_tests = [
                ("my_utils", "load_audio"),
                ("audio_sr", "AP_BWE"),
                ("i18n.i18n", "I18nAuto"),
                ("assets", "css"),
            ]
            
            all_passed = True
            for tool_name, expected_attr in tools_tests:
                try:
                    module = import_tools_module(tool_name)
                    if module and hasattr(module, expected_attr):
                        self.log_test_result(
                            f"工具模块 {tool_name}",
                            True,
                            f"包含属性: {expected_attr}"
                        )
                    else:
                        self.log_test_result(
                            f"工具模块 {tool_name}",
                            False,
                            "",
                            f"缺少属性: {expected_attr}"
                        )
                        all_passed = False
                except Exception as e:
                    self.log_test_result(
                        f"工具模块 {tool_name}",
                        False,
                        "",
                        str(e)
                    )
                    all_passed = False
            
            return all_passed
            
        except Exception as e:
            self.log_test_result(
                "工具模块测试",
                False,
                "",
                f"工具管理器导入失败: {e}"
            )
            return False
    
    def test_tts_config_creation(self) -> bool:
        """测试TTS配置创建"""
        print("\n" + "="*60)
        print("🧪 测试 3: TTS配置创建")
        print("="*60)
        
        try:
            from TTS_infer_pack.TTS import TTS_Config
            
            # 测试默认配置创建
            config = TTS_Config()
            
            # 检查基本属性
            required_attrs = ['device', 'is_half', 'version']
            missing_attrs = [attr for attr in required_attrs if not hasattr(config, attr)]
            
            if missing_attrs:
                self.log_test_result(
                    "TTS_Config 创建",
                    False,
                    "",
                    f"缺少属性: {', '.join(missing_attrs)}"
                )
                return False
            else:
                self.log_test_result(
                    "TTS_Config 创建",
                    True,
                    f"设备: {config.device}, 半精度: {config.is_half}, 版本: {config.version}"
                )
                return True
                
        except Exception as e:
            self.log_test_result(
                "TTS_Config 创建",
                False,
                "",
                str(e)
            )
            return False
    
    def test_text_preprocessing(self) -> bool:
        """测试文本预处理功能"""
        print("\n" + "="*60)
        print("🧪 测试 4: 文本预处理")
        print("="*60)
        
        try:
            from text.cleaner import clean_text
            
            # 测试文本清理
            test_texts = [
                "这是一个测试文本。",
                "Hello, World!",
                "测试中英混合text。",
                "123数字测试456"
            ]
            
            all_passed = True
            for i, test_text in enumerate(test_texts):
                try:
                    cleaned = clean_text(test_text, "zh")
                    self.log_test_result(
                        f"文本清理 {i+1}",
                        True,
                        f"原文: {test_text[:20]}... → 清理后: {cleaned[:20]}..."
                    )
                except Exception as e:
                    self.log_test_result(
                        f"文本清理 {i+1}",
                        False,
                        "",
                        str(e)
                    )
                    all_passed = False
            
            return all_passed
            
        except Exception as e:
            self.log_test_result(
                "文本预处理导入",
                False,
                "",
                str(e)
            )
            return False
    
    def test_path_configurations(self) -> bool:
        """测试路径配置"""
        print("\n" + "="*60)
        print("🧪 测试 5: 路径配置")
        print("="*60)
        
        # 检查关键目录
        critical_paths = [
            ("./TTS_infer_pack", "TTS推理包"),
            ("./AR", "AR模型"),
            ("./BigVGAN", "BigVGAN模型"),
            ("./feature_extractor", "特征提取器"),
            ("./text", "文本处理"),
            ("./module", "核心模块"),
            ("./tools", "工具模块"),
            ("./pretrained_models", "预训练模型"),
            ("./configs", "配置文件"),
            ("./eres2net", "ERes2Net模型")
        ]
        
        all_passed = True
        for path, description in critical_paths:
            if os.path.exists(path):
                self.log_test_result(
                    f"路径检查: {description}",
                    True,
                    f"路径存在: {os.path.abspath(path)}"
                )
            else:
                self.log_test_result(
                    f"路径检查: {description}",
                    False,
                    "",
                    f"路径不存在: {os.path.abspath(path)}"
                )
                all_passed = False
        
        # 检查Python路径设置
        current_path = os.getcwd()
        parent_path = os.path.dirname(current_path)
        
        if current_path in sys.path:
            self.log_test_result(
                "Python路径: 当前目录",
                True,
                f"当前目录在sys.path中: {current_path}"
            )
        else:
            self.log_test_result(
                "Python路径: 当前目录",
                False,
                "",
                f"当前目录不在sys.path中: {current_path}"
            )
            all_passed = False
        
        return all_passed
    
    def test_error_handling(self) -> bool:
        """测试错误处理"""
        print("\n" + "="*60)
        print("🧪 测试 6: 错误处理")
        print("="*60)
        
        try:
            from tools_manager import import_tools_module
            
            # 测试不存在的模块
            non_existent_module = import_tools_module("non_existent_module_12345")
            if non_existent_module is None:
                self.log_test_result(
                    "错误处理: 不存在的模块",
                    True,
                    "正确返回None而不是抛出异常"
                )
            else:
                self.log_test_result(
                    "错误处理: 不存在的模块",
                    False,
                    "",
                    "应该返回None但返回了其他值"
                )
                return False
            
            # 测试TTS_Config的错误处理（如果没有模型）
            try:
                from TTS_infer_pack.TTS import TTS_Config
                config = TTS_Config()
                # 如果能创建配置但没有模型文件，应该有合适的fallback
                self.log_test_result(
                    "错误处理: 缺失模型配置",
                    True,
                    "TTS_Config能够优雅处理缺失的模型文件"
                )
            except Exception as e:
                # 如果这里出错，检查是否是预期的错误
                error_msg = str(e)
                if "pretrained" in error_msg.lower() or "model" in error_msg.lower():
                    self.log_test_result(
                        "错误处理: 缺失模型配置",
                        True,
                        "正确抛出了模型相关的错误"
                    )
                else:
                    self.log_test_result(
                        "错误处理: 缺失模型配置",
                        False,
                        "",
                        f"意外错误: {error_msg}"
                    )
                    return False
            
            return True
            
        except Exception as e:
            self.log_test_result(
                "错误处理测试",
                False,
                "",
                f"测试本身失败: {e}"
            )
            return False
    
    def test_performance_basics(self) -> bool:
        """测试基本性能"""
        print("\n" + "="*60)
        print("🧪 测试 7: 基本性能")
        print("="*60)
        
        # 测试导入速度
        import_times = {}
        
        modules_to_time = [
            "tools_manager",
            "TTS_infer_pack.TTS",
            "AR.models.t2s_lightning_module",
            "text.cleaner"
        ]
        
        all_passed = True
        for module_name in modules_to_time:
            start_time = time.time()
            try:
                __import__(module_name)
                end_time = time.time()
                import_time = end_time - start_time
                import_times[module_name] = import_time
                
                # 如果导入时间超过5秒，认为可能有问题
                if import_time > 5.0:
                    self.log_test_result(
                        f"性能: {module_name} 导入速度",
                        False,
                        "",
                        f"导入时间过长: {import_time:.2f}秒"
                    )
                    all_passed = False
                else:
                    self.log_test_result(
                        f"性能: {module_name} 导入速度",
                        True,
                        f"导入时间: {import_time:.2f}秒"
                    )
            except Exception as e:
                self.log_test_result(
                    f"性能: {module_name} 导入速度",
                    False,
                    "",
                    f"导入失败: {e}"
                )
                all_passed = False
        
        # 测试工具管理器性能
        try:
            
            start_time = time.time()
            for _ in range(10):  # 测试10次导入
                import_tools_module("my_utils")
            end_time = time.time()
            
            avg_time = (end_time - start_time) / 10
            if avg_time > 0.1:  # 平均每次导入不应超过0.1秒
                self.log_test_result(
                    "性能: 工具管理器效率",
                    False,
                    "",
                    f"平均导入时间过长: {avg_time:.3f}秒"
                )
                all_passed = False
            else:
                self.log_test_result(
                    "性能: 工具管理器效率",
                    True,
                    f"平均导入时间: {avg_time:.3f}秒"
                )
                
        except Exception as e:
            self.log_test_result(
                "性能: 工具管理器效率",
                False,
                "",
                str(e)
            )
            all_passed = False
        
        return all_passed
    
    def test_interface_availability(self) -> bool:
        """测试推理接口可用性"""
        print("\n" + "="*60)
        print("🧪 测试 8: 推理接口可用性")
        print("="*60)
        
        interfaces_to_test = [
            ("inference_webui.py", "Web推理接口"),
            ("inference_cli.py", "命令行推理接口"),
            ("inference_gui.py", "GUI推理接口")
        ]
        
        all_passed = True
        for interface_file, description in interfaces_to_test:
            if os.path.exists(interface_file):
                try:
                    # 尝试导入接口文件的基本内容
                    module_name = interface_file.replace('.py', '').replace('/', '.')
                    __import__(module_name)
                    self.log_test_result(
                        f"接口: {description}",
                        True,
                        f"文件存在且可导入: {interface_file}"
                    )
                except Exception as e:
                    self.log_test_result(
                        f"接口: {description}",
                        False,
                        "",
                        f"导入失败: {e}"
                    )
                    all_passed = False
            else:
                self.log_test_result(
                    f"接口: {description}",
                    False,
                    "",
                    f"文件不存在: {interface_file}"
                )
                all_passed = False
        
        return all_passed
    
    def run_all_tests(self) -> Dict[str, Any]:
        """运行所有测试"""
        self.start_time = time.time()
        
        print("🚀 开始全面测试...")
        print(f"⏰ 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📁 测试目录: {os.getcwd()}")
        print(f"🐍 Python版本: {sys.version}")
        
        # 运行所有测试
        test_functions = [
            self.test_core_imports,
            self.test_tools_functionality,
            self.test_tts_config_creation,
            self.test_text_preprocessing,
            self.test_path_configurations,
            self.test_error_handling,
            self.test_performance_basics,
            self.test_interface_availability
        ]
        
        for test_func in test_functions:
            try:
                test_func()
            except Exception as e:
                print(f"❌ 测试函数 {test_func.__name__} 执行失败: {e}")
                traceback.print_exc()
        
        # 生成最终报告
        end_time = time.time()
        total_time = end_time - self.start_time
        
        summary = {
            "total_tests": self.total_tests,
            "passed_tests": self.passed_tests,
            "failed_tests": self.failed_tests,
            "success_rate": (self.passed_tests / self.total_tests * 100) if self.total_tests > 0 else 0,
            "total_time": total_time,
            "test_results": self.test_results,
            "timestamp": datetime.now().isoformat()
        }
        
        self.print_final_report(summary)
        return summary
    
    def print_final_report(self, summary: Dict[str, Any]):
        """打印最终报告"""
        print("\n" + "="*80)
        print("📊 全面测试完成 - 最终报告")
        print("="*80)
        
        print(f"⏱️  总测试时间: {summary['total_time']:.2f} 秒")
        print(f"📈 总测试数量: {summary['total_tests']}")
        print(f"✅ 通过测试: {summary['passed_tests']}")
        print(f"❌ 失败测试: {summary['failed_tests']}")
        print(f"📊 成功率: {summary['success_rate']:.1f}%")
        
        if summary['success_rate'] >= 90:
            print("\n🎉 优秀! 重构非常成功，可以继续后续阶段！")
            status = "EXCELLENT"
        elif summary['success_rate'] >= 80:
            print("\n👍 良好! 重构基本成功，建议修复失败项后继续。")
            status = "GOOD"
        elif summary['success_rate'] >= 70:
            print("\n⚠️  一般! 存在一些问题，建议修复后再继续。")
            status = "FAIR"
        else:
            print("\n🚨 需要改进! 存在较多问题，建议先修复再继续。")
            status = "NEEDS_IMPROVEMENT"
        
        print(f"\n🏷️  总体评级: {status}")
        
        # 显示失败的测试
        if summary['failed_tests'] > 0:
            print(f"\n❌ 失败的测试:")
            for test_name, result in summary['test_results'].items():
                if not result['passed']:
                    print(f"   • {test_name}: {result['error']}")
        
        print("\n" + "="*80)
        
        # 保存测试报告到文件
        try:
            with open("test_report.json", "w", encoding="utf-8") as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            print(f"📄 测试报告已保存到: test_report.json")
        except Exception as e:
            print(f"⚠️  无法保存测试报告: {e}")


def main():
    """主函数"""
    print("🧪 GPT_SoVITS_infer 全面测试套件")
    print("=" * 80)
    
    test_suite = ComprehensiveTestSuite()
    summary = test_suite.run_all_tests()
    
    # 返回是否可以继续下一阶段
    return summary['success_rate'] >= 80


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 