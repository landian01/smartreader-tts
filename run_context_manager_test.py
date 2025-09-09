#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
运行上下文管理器测试
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    """主函数"""
    print("开始运行上下文管理器测试...")
    
    try:
        # 导入并运行测试
        from test_context_manager import main as test_main
        success = test_main()
        
        if success:
            print("\n🎉 上下文管理器测试完成！")
        else:
            print("\n❌ 测试失败")
            
        return success
        
    except Exception as e:
        print(f"❌ 运行测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)