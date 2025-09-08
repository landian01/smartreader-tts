"""
智能工具导入管理器

实现优先使用内部 tools，失败时自动回退到根目录 tools 的机制。
包含详细的使用日志记录和环境变量配置支持。

作者：Claude AI Assistant
创建时间：2024年
版本：1.0
"""

import os
import sys
import logging
import importlib
from typing import Any, Optional, Dict, List
from datetime import datetime

# 设置日志记录器
logger = logging.getLogger("tools_manager")


class ToolsManager:
    """
    智能工具导入管理器

    功能：
    1. 优先使用 GPT_SoVITS_infer/tools/ 中的模块
    2. 失败时自动回退到根目录 tools/ 中的模块
    3. 记录详细的使用日志
    4. 支持环境变量配置
    """

    def __init__(self):
        self.usage_log: List[Dict[str, str]] = []
        self.prefer_internal = os.getenv('TOOLS_PREFER_INTERNAL', 'true').lower() == 'true'
        self.force_external = os.getenv('TOOLS_FORCE_EXTERNAL', 'false').lower() == 'true'

        # 获取当前文件的目录（GPT_SoVITS_infer）
        self.current_dir = os.path.dirname(os.path.abspath(__file__))
        self.project_root = os.path.dirname(self.current_dir)

        # 定义路径
        self.internal_tools_path = os.path.join(self.current_dir, "tools")
        self.external_tools_path = os.path.join(self.project_root, "tools")

        logger.info(f"ToolsManager 初始化完成")
        logger.info(f"内部 tools 路径: {self.internal_tools_path}")
        logger.info(f"外部 tools 路径: {self.external_tools_path}")
        logger.info(f"优先使用内部 tools: {self.prefer_internal}")
        logger.info(f"强制使用外部 tools: {self.force_external}")

    def _log_usage(self, module_name: str, source: str, success: bool, error_msg: str = None):
        """记录模块使用情况"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'module': module_name,
            'source': source,
            'success': success,
            'error': error_msg or 'None'
        }
        self.usage_log.append(log_entry)

        if success:
            logger.info(f"成功导入 {module_name} 从 {source}")
        else:
            logger.warning(f"导入 {module_name} 从 {source} 失败: {error_msg}")

    def _try_import_from_path(self, module_name: str, base_path: str, source_name: str) -> Optional[Any]:
        """尝试从指定路径导入模块"""
        try:
            # 确保路径在 sys.path 中
            if base_path not in sys.path:
                sys.path.insert(0, base_path)

            # 动态导入模块
            module = importlib.import_module(module_name)
            self._log_usage(module_name, source_name, True)
            return module

        except Exception as e:
            self._log_usage(module_name, source_name, False, str(e))
            return None

    def import_module(self, module_name: str) -> Optional[Any]:
        """
        智能导入模块

        Args:
            module_name: 模块名称，如 'tools.my_utils' 或 'tools.i18n.i18n'

        Returns:
            导入的模块，如果失败返回 None
        """
        # 如果强制使用外部 tools
        if self.force_external:
            return self._try_import_from_path(module_name, self.external_tools_path, "外部tools（强制）")

        # 正常的智能导入逻辑
        if self.prefer_internal:
            # 优先尝试内部 tools
            module = self._try_import_from_path(module_name, self.internal_tools_path, "内部tools")
            if module is not None:
                return module

            # 回退到外部 tools
            logger.info(f"内部导入失败，回退到外部 tools: {module_name}")
            return self._try_import_from_path(module_name, self.external_tools_path, "外部tools（回退）")
        else:
            # 优先尝试外部 tools
            module = self._try_import_from_path(module_name, self.external_tools_path, "外部tools")
            if module is not None:
                return module

            # 回退到内部 tools
            logger.info(f"外部导入失败，回退到内部 tools: {module_name}")
            return self._try_import_from_path(module_name, self.internal_tools_path, "内部tools（回退）")

    def get_usage_statistics(self) -> Dict[str, Any]:
        """获取使用统计信息"""
        if not self.usage_log:
            return {
                "total_imports": 0, 
                "successful_imports": 0,
                "success_rate": 0,
                "by_source": {}
            }

        total_imports = len(self.usage_log)
        successful_imports = sum(1 for log in self.usage_log if log['success'])

        by_source = {}
        for log in self.usage_log:
            source = log['source']
            if source not in by_source:
                by_source[source] = {"total": 0, "success": 0}
            by_source[source]["total"] += 1
            if log['success']:
                by_source[source]["success"] += 1

        return {
            "total_imports": total_imports,
            "successful_imports": successful_imports,
            "success_rate": successful_imports / total_imports if total_imports > 0 else 0,
            "by_source": by_source
        }

    def print_usage_report(self):
        """打印使用报告"""
        stats = self.get_usage_statistics()

        print("\n" + "="*50)
        print("Tools Manager 使用报告")
        print("="*50)
        print(f"总导入次数: {stats['total_imports']}")
        print(f"成功导入次数: {stats['successful_imports']}")
        print(f"成功率: {stats['success_rate']:.2%}")

        print("\n按来源统计:")
        for source, data in stats['by_source'].items():
            success_rate = data['success'] / data['total'] if data['total'] > 0 else 0
            print(f"  {source}: {data['success']}/{data['total']} ({success_rate:.2%})")

        print("\n最近的导入记录:")
        for log in self.usage_log[-5:]:  # 显示最近5条记录
            status = "✓" if log['success'] else "✗"
            print(f"  {status} {log['timestamp'][:19]} | {log['module']} | {log['source']}")
            if not log['success']:
                print(f"    错误: {log['error']}")

        print("="*50)


# 创建全局实例
_tools_manager = ToolsManager()


def import_tools_module(module_name: str) -> Optional[Any]:
    """
    便捷函数：导入 tools 模块

    Args:
        module_name: 模块名称，如 'my_utils' 或 'i18n.i18n'

    Returns:
        导入的模块
    """
    full_module_name = f"tools.{module_name}" if not module_name.startswith('tools.') else module_name
    return _tools_manager.import_module(full_module_name)


def get_tools_usage_stats() -> Dict[str, Any]:
    """获取工具使用统计"""
    return _tools_manager.get_usage_statistics()


def print_tools_usage_report():
    """打印工具使用报告"""
    _tools_manager.print_usage_report()


# 导出主要接口
__all__ = [
    'ToolsManager',
    'import_tools_module',
    'get_tools_usage_stats',
    'print_tools_usage_report'
] 