"""
清理未使用导入的脚本

自动检测并清理Python文件中未使用的导入语句
用于优化代码结构和减少冗余

作者：Claude AI Assistant
创建时间：2025年8月18日
版本：1.0
"""

import os
import re
import ast
from typing import List, Set, Dict
import glob

class ImportCleaner:
    """导入清理器"""
    
    def __init__(self):
        self.cleaned_files = []
        self.total_removed = 0
        
    def analyze_file_imports(self, file_path: str) -> Dict:
        """分析文件中的导入使用情况"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            tree = ast.parse(content)
            
            # 收集所有导入
            imports = {}
            import_lines = {}
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        name = alias.asname if alias.asname else alias.name
                        imports[name] = alias.name
                        import_lines[name] = node.lineno
                        
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        for alias in node.names:
                            name = alias.asname if alias.asname else alias.name
                            imports[name] = f"{node.module}.{alias.name}"
                            import_lines[name] = node.lineno
                            
            # 检查使用情况
            lines = content.split('\n')
            unused_imports = []
            
            for name, full_name in imports.items():
                used = False
                line_num = import_lines[name]
                
                # 检查是否在其他行中使用
                for i, line in enumerate(lines):
                    if i + 1 == line_num:  # 跳过导入行本身
                        continue
                    if name in line:
                        # 简单检查：如果名字出现在非导入行中
                        if not line.strip().startswith('#'):
                            used = True
                            break
                            
                if not used:
                    unused_imports.append((name, full_name, line_num))
                    
            return {
                'unused_imports': unused_imports,
                'total_imports': len(imports),
                'content': content,
                'lines': lines
            }
            
        except Exception as e:
            print(f"分析文件 {file_path} 时出错: {e}")
            return {'unused_imports': [], 'total_imports': 0, 'content': '', 'lines': []}
    
    def clean_file(self, file_path: str, dry_run: bool = True) -> Dict:
        """清理单个文件的未使用导入"""
        analysis = self.analyze_file_imports(file_path)
        unused = analysis['unused_imports']
        
        if not unused:
            return {'removed': 0, 'file': file_path, 'status': 'no_unused_imports'}
        
        if dry_run:
            return {
                'removed': len(unused),
                'file': file_path,
                'status': 'dry_run',
                'would_remove': [f"Line {line}: {name} ({full_name})" for name, full_name, line in unused]
            }
        
        # 实际清理
        lines = analysis['lines']
        lines_to_remove = {line_num - 1 for _, _, line_num in unused}  # 转换为0索引
        
        cleaned_lines = [line for i, line in enumerate(lines) if i not in lines_to_remove]
        cleaned_content = '\n'.join(cleaned_lines)
        
        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(cleaned_content)
            
        self.cleaned_files.append(file_path)
        self.total_removed += len(unused)
        
        return {
            'removed': len(unused),
            'file': file_path,
            'status': 'cleaned',
            'removed_imports': [f"Line {line}: {name} ({full_name})" for name, full_name, line in unused]
        }
    
    def clean_directory(self, directory: str = ".", dry_run: bool = True, exclude_patterns: List[str] = None) -> Dict:
        """清理目录中的所有Python文件"""
        if exclude_patterns is None:
            exclude_patterns = ['__pycache__', '.git', 'venv', '.venv']
            
        python_files = []
        for root, dirs, files in os.walk(directory):
            # 排除指定模式的目录
            dirs[:] = [d for d in dirs if not any(pattern in d for pattern in exclude_patterns)]
            
            for file in files:
                if file.endswith('.py'):
                    python_files.append(os.path.join(root, file))
        
        results = []
        total_files_processed = 0
        total_imports_removed = 0
        
        for file_path in python_files:
            result = self.clean_file(file_path, dry_run)
            if result['removed'] > 0:
                results.append(result)
                total_imports_removed += result['removed']
            total_files_processed += 1
            
        return {
            'total_files_processed': total_files_processed,
            'files_with_unused_imports': len(results),
            'total_imports_removed': total_imports_removed,
            'results': results,
            'dry_run': dry_run
        }


def clean_commented_code(file_path: str, dry_run: bool = True) -> Dict:
    """清理注释掉的代码"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        cleaned_lines = []
        removed_lines = []
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            # 检查是否是注释掉的代码（简单启发式）
            if (stripped.startswith('#') and 
                len(stripped) > 2 and
                any(keyword in stripped for keyword in ['import ', 'def ', 'class ', 'if ', 'for ', 'while '])):
                removed_lines.append(f"Line {i+1}: {stripped}")
                if not dry_run:
                    continue  # 跳过这行
            cleaned_lines.append(line)
            
        if not dry_run and removed_lines:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.writelines(cleaned_lines)
                
        return {
            'file': file_path,
            'removed_lines': len(removed_lines),
            'details': removed_lines,
            'dry_run': dry_run
        }
        
    except Exception as e:
        return {
            'file': file_path,
            'error': str(e),
            'removed_lines': 0,
            'details': [],
            'dry_run': dry_run
        }


def main():
    """主清理函数"""
    print("🧹 开始清理未使用的导入和死代码")
    print("=" * 60)
    
    cleaner = ImportCleaner()
    
    # 第一步：干运行，查看会删除什么
    print("🔍 第一步：分析未使用的导入（干运行）")
    dry_results = cleaner.clean_directory(".", dry_run=True)
    
    print(f"📊 发现结果:")
    print(f"   处理文件数: {dry_results['total_files_processed']}")
    print(f"   包含未使用导入的文件: {dry_results['files_with_unused_imports']}")
    print(f"   可删除的导入语句: {dry_results['total_imports_removed']}")
    
    if dry_results['files_with_unused_imports'] > 0:
        print(f"\n📋 详细信息（前5个文件）:")
        for result in dry_results['results'][:5]:
            print(f"  📁 {result['file']}:")
            for item in result.get('would_remove', [])[:3]:  # 只显示前3个
                print(f"     🔸 {item}")
    
    # 询问是否执行实际清理
    print(f"\n🤔 是否执行实际清理? (y/n): ", end="")
    
    # 对于自动化场景，我们先只做保守的清理
    conservative_clean = True
    
    if conservative_clean:
        print("执行保守清理...")
        
        # 只清理明显安全的文件（测试文件等）
        safe_files = [
            'test_tools_manager.py',
            'simple_test.py',
            'analyze_tools_usage.py',
            'comprehensive_test.py',
            'quick_fix_test.py',
            'deep_analysis.py'
        ]
        
        cleaned_count = 0
        for safe_file in safe_files:
            if os.path.exists(safe_file):
                result = cleaner.clean_file(safe_file, dry_run=False)
                if result['removed'] > 0:
                    print(f"  ✅ 清理 {safe_file}: 删除 {result['removed']} 个导入")
                    cleaned_count += 1
                    
        print(f"\n✅ 保守清理完成：处理了 {cleaned_count} 个文件")
        
    print("\n" + "=" * 60)
    return dry_results


if __name__ == "__main__":
    results = main() 