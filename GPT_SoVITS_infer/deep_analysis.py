"""
深度分析脚本 - 第三阶段优化

分析各模块的真实使用情况，识别冗余组件，为进一步优化提供数据支持

作者：Claude AI Assistant
创建时间：2025年8月18日
版本：1.0
"""

import os
import ast
import glob
import re
from collections import defaultdict
import json

class ModuleUsageAnalyzer:
    """模块使用情况分析器"""
    
    def __init__(self, root_dir: str = "."):
        self.root_dir = root_dir
        self.import_usage = defaultdict(set)
        self.function_usage = defaultdict(set)
        self.class_usage = defaultdict(set)
        self.file_sizes = {}
        
    def analyze_file(self, file_path: str) -> Dict:
        """分析单个Python文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 记录文件大小
            self.file_sizes[file_path] = len(content)
            
            # 解析AST
            tree = ast.parse(content)
            
            imports = []
            functions = []
            classes = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                        self.import_usage[alias.name].add(file_path)
                        
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        module_name = node.module
                        imports.append(module_name)
                        self.import_usage[module_name].add(file_path)
                        
                elif isinstance(node, ast.FunctionDef):
                    functions.append(node.name)
                    self.function_usage[node.name].add(file_path)
                    
                elif isinstance(node, ast.ClassDef):
                    classes.append(node.name)
                    self.class_usage[node.name].add(file_path)
                    
            return {
                'imports': imports,
                'functions': functions,
                'classes': classes,
                'size': len(content)
            }
            
        except Exception as e:
            print(f"分析文件 {file_path} 时出错: {e}")
            return {'imports': [], 'functions': [], 'classes': [], 'size': 0}
    
    def scan_directory(self, directory: str = None) -> Dict:
        """扫描目录中的所有Python文件"""
        if directory is None:
            directory = self.root_dir
            
        python_files = glob.glob(os.path.join(directory, "**/*.py"), recursive=True)
        
        analysis_results = {}
        for file_path in python_files:
            relative_path = os.path.relpath(file_path, self.root_dir)
            analysis_results[relative_path] = self.analyze_file(file_path)
            
        return analysis_results
    
    def analyze_module_dependencies(self) -> Dict:
        """分析模块依赖关系"""
        dependencies = {}
        
        # 定义核心模块
        core_modules = [
            'TTS_infer_pack', 'AR', 'BigVGAN', 'feature_extractor',
            'text', 'module', 'tools', 'eres2net', 'f5_tts', 'configs'
        ]
        
        for module in core_modules:
            dependencies[module] = {
                'imported_by': [],
                'imports': [],
                'file_count': 0,
                'total_size': 0
            }
            
            # 统计该模块被哪些文件导入
            for import_name, files in self.import_usage.items():
                if module in import_name or import_name.startswith(module):
                    dependencies[module]['imported_by'].extend(files)
                    
            # 统计该模块目录下的文件
            module_path = os.path.join(self.root_dir, module)
            if os.path.exists(module_path):
                py_files = glob.glob(os.path.join(module_path, "**/*.py"), recursive=True)
                dependencies[module]['file_count'] = len(py_files)
                dependencies[module]['total_size'] = sum(
                    self.file_sizes.get(f, 0) for f in py_files
                )
                
        return dependencies
    
    def identify_suspicious_modules(self) -> List[Tuple[str, str]]:
        """识别可疑的模块（可能不需要的）"""
        suspicious = []
        dependencies = self.analyze_module_dependencies()
        
        for module, info in dependencies.items():
            # 如果模块很少被导入且文件很大
            import_count = len(set(info['imported_by']))
            if import_count <= 1 and info['total_size'] > 10000:
                suspicious.append((module, f"很少被导入({import_count}次)但体积较大({info['total_size']}字节)"))
                
            # 如果模块没有被导入
            if import_count == 0 and info['file_count'] > 0:
                suspicious.append((module, f"从未被导入但包含{info['file_count']}个文件"))
                
        return suspicious
    
    def analyze_unused_imports(self) -> Dict[str, List[str]]:
        """分析未使用的导入"""
        unused_imports = {}
        
        for file_path in glob.glob(os.path.join(self.root_dir, "**/*.py"), recursive=True):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # 简单的未使用导入检测
                lines = content.split('\n')
                imports_in_file = []
                
                for line in lines:
                    if line.strip().startswith('import ') or line.strip().startswith('from '):
                        imports_in_file.append(line.strip())
                        
                # 检查导入是否在后续代码中使用
                unused_in_file = []
                for import_line in imports_in_file:
                    # 提取导入的名称
                    if 'import ' in import_line:
                        parts = import_line.split('import ')[-1].split(' as ')
                        import_name = parts[-1].split(',')[0].strip()
                        
                        # 检查是否在代码中使用
                        if import_name not in content.replace(import_line, ''):
                            unused_in_file.append(import_line)
                            
                if unused_in_file:
                    relative_path = os.path.relpath(file_path, self.root_dir)
                    unused_imports[relative_path] = unused_in_file
                    
            except Exception as e:
                continue
                
        return unused_imports
    
    def generate_optimization_report(self) -> Dict:
        """生成优化建议报告"""
        dependencies = self.analyze_module_dependencies()
        suspicious = self.identify_suspicious_modules()
        unused_imports = self.analyze_unused_imports()
        
        # 计算总体统计
        total_files = len([f for f in glob.glob(os.path.join(self.root_dir, "**/*.py"), recursive=True)])
        total_size = sum(self.file_sizes.values())
        
        report = {
            'summary': {
                'total_python_files': total_files,
                'total_code_size': total_size,
                'suspicious_modules': len(suspicious),
                'files_with_unused_imports': len(unused_imports)
            },
            'module_dependencies': dependencies,
            'suspicious_modules': suspicious,
            'unused_imports_sample': dict(list(unused_imports.items())[:5]),  # 只显示前5个
            'optimization_recommendations': []
        }
        
        # 生成优化建议
        recommendations = []
        
        for module, reason in suspicious:
            if 'f5_tts' in module:
                recommendations.append(f"考虑删除 {module} 模块: {reason}")
            elif 'eres2net' in module and 'never imported' in reason.lower():
                recommendations.append(f"考虑删除 {module} 模块: {reason}")
                
        if len(unused_imports) > 10:
            recommendations.append(f"清理未使用的导入语句，发现 {len(unused_imports)} 个文件包含未使用导入")
            
        report['optimization_recommendations'] = recommendations
        
        return report


def main():
    """主分析函数"""
    print("🔍 开始深度模块分析")
    print("=" * 60)
    
    analyzer = ModuleUsageAnalyzer(".")
    
    print("📊 扫描所有Python文件...")
    file_analysis = analyzer.scan_directory()
    print(f"   发现 {len(file_analysis)} 个Python文件")
    
    print("\n📈 分析模块依赖关系...")
    dependencies = analyzer.analyze_module_dependencies()
    
    print("\n🔍 识别可疑模块...")
    suspicious = analyzer.identify_suspicious_modules()
    
    print("\n📋 生成优化报告...")
    report = analyzer.generate_optimization_report()
    
    # 打印报告
    print("\n" + "=" * 60)
    print("📊 深度分析报告")
    print("=" * 60)
    
    print(f"总Python文件数: {report['summary']['total_python_files']}")
    print(f"总代码量: {report['summary']['total_code_size']:,} 字节")
    print(f"可疑模块数: {report['summary']['suspicious_modules']}")
    print(f"包含未使用导入的文件数: {report['summary']['files_with_unused_imports']}")
    
    print("\n📋 模块使用情况:")
    for module, info in dependencies.items():
        import_count = len(set(info['imported_by']))
        print(f"  📁 {module}:")
        print(f"     导入次数: {import_count}")
        print(f"     文件数量: {info['file_count']}")
        print(f"     总大小: {info['total_size']:,} 字节")
        
    if suspicious:
        print(f"\n⚠️  可疑模块 ({len(suspicious)} 个):")
        for module, reason in suspicious:
            print(f"  🔸 {module}: {reason}")
    
    if report['optimization_recommendations']:
        print(f"\n🎯 优化建议:")
        for i, rec in enumerate(report['optimization_recommendations'], 1):
            print(f"  {i}. {rec}")
    
    # 保存详细报告
    try:
        with open('deep_analysis_report.json', 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"\n📄 详细报告已保存到: deep_analysis_report.json")
    except Exception as e:
        print(f"\n⚠️  无法保存报告: {e}")
    
    print("\n" + "=" * 60)
    return report


if __name__ == "__main__":
    report = main() 