#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SmartReader 测试运行器快速验证脚本
"""

import sys
import os
import time
import subprocess
from pathlib import Path

def run_basic_tests():
    """运行基本测试验证"""
    print("🚀 开始 SmartReader 基本测试验证")
    print("=" * 60)
    
    # 测试文件列表
    test_files = [
        "simple_test.py",
        "minimal_test.py", 
        "test_rule_analyzer.py"
    ]
    
    results = {}
    
    for test_file in test_files:
        print(f"\n📋 运行测试: {test_file}")
        print("-" * 40)
        
        try:
            start_time = time.time()
            result = subprocess.run([sys.executable, test_file], 
                                 capture_output=True, text=True, timeout=60)
            end_time = time.time()
            
            execution_time = end_time - start_time
            
            results[test_file] = {
                'success': result.returncode == 0,
                'execution_time': execution_time,
                'stdout': result.stdout,
                'stderr': result.stderr
            }
            
            if result.returncode == 0:
                print(f"✅ {test_file} 测试通过 ({execution_time:.2f}s)")
                print(f"   输出: {result.stdout.strip()[:100]}...")
            else:
                print(f"❌ {test_file} 测试失败 ({execution_time:.2f}s)")
                print(f"   错误: {result.stderr.strip()[:100]}...")
                
        except subprocess.TimeoutExpired:
            print(f"⏰ {test_file} 测试超时")
            results[test_file] = {
                'success': False,
                'execution_time': 60,
                'stdout': '',
                'stderr': '测试超时'
            }
        except Exception as e:
            print(f"💥 {test_file} 测试异常: {e}")
            results[test_file] = {
                'success': False,
                'execution_time': 0,
                'stdout': '',
                'stderr': str(e)
            }
    
    return results

def check_module_imports():
    """检查模块导入"""
    print(f"\n📦 检查核心模块导入")
    print("-" * 40)
    
    modules_to_check = [
        "backend.core.analysis.rule_analyzer",
        "backend.core.analysis.preprocessor", 
        "backend.core.analysis.context_manager",
        "backend.core.analysis.coordinator",
        "backend.core.analysis.text_analyzer",
        "backend.core.analysis.models.text_segment",
        "backend.core.analysis.models.speaker",
        "backend.core.analysis.models.analysis_result"
    ]
    
    import_results = {}
    
    for module in modules_to_check:
        try:
            __import__(module)
            print(f"✅ {module}")
            import_results[module] = True
        except Exception as e:
            print(f"❌ {module} - {e}")
            import_results[module] = False
    
    return import_results

def check_project_structure():
    """检查项目结构"""
    print(f"\n🏗️  检查项目结构")
    print("-" * 40)
    
    required_files = [
        "backend/core/analysis/__init__.py",
        "backend/core/analysis/rule_analyzer.py",
        "backend/core/analysis/preprocessor.py",
        "backend/core/analysis/context_manager.py",
        "backend/core/analysis/coordinator.py",
        "backend/core/analysis/text_analyzer.py",
        "backend/core/analysis/models/text_segment.py",
        "backend/core/analysis/models/speaker.py",
        "backend/core/analysis/models/analysis_result.py",
        "backend/core/analysis/rule_analyzer_test.py",
        "backend/core/analysis/preprocessor_test.py",
        "backend/core/analysis/context_manager_test.py",
        "backend/core/analysis/coordinator_test.py",
        "backend/core/analysis/text_analyzer_test.py"
    ]
    
    structure_results = {}
    
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"✅ {file_path}")
            structure_results[file_path] = True
        else:
            print(f"❌ {file_path} - 文件不存在")
            structure_results[file_path] = False
    
    return structure_results

def generate_test_summary(test_results, import_results, structure_results):
    """生成测试摘要"""
    print(f"\n📊 测试摘要")
    print("=" * 60)
    
    # 基本测试结果
    passed_tests = sum(1 for r in test_results.values() if r['success'])
    total_tests = len(test_results)
    test_success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
    
    print(f"📋 基本测试: {passed_tests}/{total_tests} 通过 ({test_success_rate:.1f}%)")
    
    # 模块导入结果
    passed_imports = sum(1 for r in import_results.values() if r)
    total_imports = len(import_results)
    import_success_rate = (passed_imports / total_imports * 100) if total_imports > 0 else 0
    
    print(f"📦 模块导入: {passed_imports}/{total_imports} 成功 ({import_success_rate:.1f}%)")
    
    # 项目结构结果
    passed_structure = sum(1 for r in structure_results.values() if r)
    total_structure = len(structure_results)
    structure_success_rate = (passed_structure / total_structure * 100) if total_structure > 0 else 0
    
    print(f"🏗️  项目结构: {passed_structure}/{total_structure} 完整 ({structure_success_rate:.1f}%)")
    
    # 总体评估
    overall_success_rate = (test_success_rate + import_success_rate + structure_success_rate) / 3
    
    print(f"\n🎯 总体评估: {overall_success_rate:.1f}%")
    
    if overall_success_rate >= 90:
        print("🎉 系统状态：优秀")
    elif overall_success_rate >= 70:
        print("✅ 系统状态：良好")
    elif overall_success_rate >= 50:
        print("⚠️  系统状态：一般")
    else:
        print("❌ 系统状态：需要改进")
    
    # 建议的后续步骤
    print(f"\n🔧 建议的后续步骤:")
    
    if test_success_rate < 100:
        print("  • 修复失败的测试用例")
    
    if import_success_rate < 100:
        print("  • 检查模块依赖关系")
        print("  • 修复导入错误")
    
    if structure_success_rate < 100:
        print("  • 补充缺失的文件")
        print("  • 完善项目结构")
    
    if overall_success_rate >= 80:
        print("  • 运行完整的测试套件: python test_runner.py")
        print("  • 运行特定级别测试: python test_runner.py unit integration")
        print("  • 查看详细测试报告")

def main():
    """主函数"""
    print("SmartReader 智能文本分析系统")
    print("测试运行器快速验证")
    print("=" * 60)
    
    # 检查项目结构
    structure_results = check_project_structure()
    
    # 检查模块导入
    import_results = check_module_imports()
    
    # 运行基本测试
    test_results = run_basic_tests()
    
    # 生成摘要
    generate_test_summary(test_results, import_results, structure_results)
    
    # 保存结果
    summary = {
        'timestamp': time.time(),
        'test_results': test_results,
        'import_results': import_results,
        'structure_results': structure_results
    }
    
    import json
    with open('test_verification_summary.json', 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"\n💾 详细结果已保存到: test_verification_summary.json")

if __name__ == "__main__":
    main()