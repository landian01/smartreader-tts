#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
分析协调器基础测试
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """测试导入"""
    print("测试导入...")
    
    try:
        from backend.core.analysis.coordinator import AnalysisCoordinator, CoordinatorConfig, AnalysisStrategy
        from backend.core.analysis.text_analyzer import UnifiedTextAnalyzer, TextAnalyzerConfig, AnalysisPriority
        print("✓ 所有模块导入成功")
        return True
    except Exception as e:
        print(f"❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_basic_creation():
    """测试基本创建"""
    print("\n测试基本创建...")
    
    try:
        from backend.core.analysis.coordinator import AnalysisCoordinator
        
        coordinator = AnalysisCoordinator()
        print("✓ 分析协调器创建成功")
        
        from backend.core.analysis.text_analyzer import UnifiedTextAnalyzer
        
        analyzer = UnifiedTextAnalyzer()
        print("✓ 统一文本分析器创建成功")
        
        return True
    except Exception as e:
        print(f"❌ 创建失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 分析协调器基础测试")
    print("=" * 40)
    
    tests = [
        test_imports,
        test_basic_creation
    ]
    
    passed = 0
    for test in tests:
        if test():
            passed += 1
    
    print(f"\n{'='*40}")
    print(f"结果: {passed}/{len(tests)} 通过")
    
    if passed == len(tests):
        print("🎉 基础测试通过！")
    else:
        print("⚠️  部分测试失败")

if __name__ == "__main__":
    main()