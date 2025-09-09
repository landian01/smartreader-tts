#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SmartReader 智能文本分析系统测试运行器
提供全面的测试覆盖和质量保证
"""

import sys
import os
import time
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from enum import Enum

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入测试模块
from backend.core.analysis.rule_analyzer_test import run_tests as run_rule_analyzer_tests
from backend.core.analysis.preprocessor_test import run_tests as run_preprocessor_tests
from backend.core.analysis.context_manager_test import run_tests as run_context_manager_tests
from backend.core.analysis.coordinator_test import run_tests as run_coordinator_tests
from backend.core.analysis.text_analyzer_test import run_tests as run_text_analyzer_tests

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('test_results.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class TestLevel(Enum):
    """测试级别"""
    UNIT = "unit"          # 单元测试
    INTEGRATION = "integration"  # 集成测试
    PERFORMANCE = "performance"  # 性能测试
    STRESS = "stress"      # 压力测试
    END_TO_END = "end_to_end"  # 端到端测试


class TestStatus(Enum):
    """测试状态"""
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass
class TestResult:
    """测试结果"""
    test_name: str
    test_level: TestLevel
    status: TestStatus
    duration: float
    error_message: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'test_name': self.test_name,
            'test_level': self.test_level.value,
            'status': self.status.value,
            'duration': self.duration,
            'error_message': self.error_message,
            'details': self.details
        }


@dataclass
class TestSuite:
    """测试套件"""
    name: str
    description: str
    test_functions: List[callable]
    test_level: TestLevel
    enabled: bool = True
    timeout: float = 300.0  # 5分钟超时


class SmartReaderTestRunner:
    """SmartReader 测试运行器"""
    
    def __init__(self):
        """初始化测试运行器"""
        self.test_results: List[TestResult] = []
        self.test_suites: Dict[TestLevel, List[TestSuite]] = {}
        self.start_time = time.time()
        
        # 初始化测试套件
        self._initialize_test_suites()
        
        # 测试配置
        self.config = {
            'parallel_execution': True,
            'max_workers': 4,
            'enable_performance_tests': True,
            'enable_stress_tests': True,
            'verbose_logging': True,
            'save_detailed_results': True,
            'test_data_dir': 'test_data',
            'output_dir': 'test_output'
        }
        
        # 创建输出目录
        self._create_output_directories()
        
        logger.info("SmartReader 测试运行器初始化完成")
    
    def _initialize_test_suites(self):
        """初始化测试套件"""
        # 单元测试套件
        unit_tests = [
            TestSuite(
                name="rule_analyzer_unit",
                description="规则分析器单元测试",
                test_functions=[run_rule_analyzer_tests],
                test_level=TestLevel.UNIT
            ),
            TestSuite(
                name="preprocessor_unit",
                description="文本预处理器单元测试",
                test_functions=[run_preprocessor_tests],
                test_level=TestLevel.UNIT
            ),
            TestSuite(
                name="context_manager_unit",
                description="上下文管理器单元测试",
                test_functions=[run_context_manager_tests],
                test_level=TestLevel.UNIT
            ),
            TestSuite(
                name="coordinator_unit",
                description="分析协调器单元测试",
                test_functions=[run_coordinator_tests],
                test_level=TestLevel.UNIT
            ),
            TestSuite(
                name="text_analyzer_unit",
                description="统一文本分析器单元测试",
                test_functions=[run_text_analyzer_tests],
                test_level=TestLevel.UNIT
            )
        ]
        
        # 集成测试套件
        integration_tests = [
            TestSuite(
                name="analysis_pipeline_integration",
                description="分析管道集成测试",
                test_functions=[self._test_analysis_pipeline],
                test_level=TestLevel.INTEGRATION
            ),
            TestSuite(
                name="context_aware_integration",
                description="上下文感知集成测试",
                test_functions=[self._test_context_aware_analysis],
                test_level=TestLevel.INTEGRATION
            ),
            TestSuite(
                name="multi_strategy_integration",
                description="多策略分析集成测试",
                test_functions=[self._test_multi_strategy_analysis],
                test_level=TestLevel.INTEGRATION
            )
        ]
        
        # 性能测试套件
        performance_tests = [
            TestSuite(
                name="performance_benchmarks",
                description="性能基准测试",
                test_functions=[self._test_performance_benchmarks],
                test_level=TestLevel.PERFORMANCE
            ),
            TestSuite(
                name="concurrent_processing",
                description="并发处理性能测试",
                test_functions=[self._test_concurrent_processing],
                test_level=TestLevel.PERFORMANCE
            ),
            TestSuite(
                name="memory_usage",
                description="内存使用测试",
                test_functions=[self._test_memory_usage],
                test_level=TestLevel.PERFORMANCE
            )
        ]
        
        # 压力测试套件
        stress_tests = [
            TestSuite(
                name="large_volume_processing",
                description="大容量处理压力测试",
                test_functions=[self._test_large_volume_processing],
                test_level=TestLevel.STRESS
            ),
            TestSuite(
                name="edge_cases",
                description="边界情况压力测试",
                test_functions=[self._test_edge_cases],
                test_level=TestLevel.STRESS
            )
        ]
        
        # 端到端测试套件
        end_to_end_tests = [
            TestSuite(
                name="novel_analysis_workflow",
                description="小说分析工作流测试",
                test_functions=[self._test_novel_analysis_workflow],
                test_level=TestLevel.END_TO_END
            ),
            TestSuite(
                name="real_world_scenarios",
                description="真实场景测试",
                test_functions=[self._test_real_world_scenarios],
                test_level=TestLevel.END_TO_END
            )
        ]
        
        self.test_suites = {
            TestLevel.UNIT: unit_tests,
            TestLevel.INTEGRATION: integration_tests,
            TestLevel.PERFORMANCE: performance_tests,
            TestLevel.STRESS: stress_tests,
            TestLevel.END_TO_END: end_to_end_tests
        }
    
    def _create_output_directories(self):
        """创建输出目录"""
        output_dir = Path(self.config['output_dir'])
        test_data_dir = Path(self.config['test_data_dir'])
        
        output_dir.mkdir(exist_ok=True)
        test_data_dir.mkdir(exist_ok=True)
        
        # 创建子目录
        (output_dir / 'reports').mkdir(exist_ok=True)
        (output_dir / 'logs').mkdir(exist_ok=True)
        (output_dir / 'artifacts').mkdir(exist_ok=True)
        
        logger.info(f"输出目录已创建: {output_dir}")
    
    def run_all_tests(self) -> Dict[str, Any]:
        """运行所有测试"""
        logger.info("开始运行所有测试...")
        
        total_start_time = time.time()
        
        # 运行各个级别的测试
        for test_level, test_suites in self.test_suites.items():
            if self._should_run_test_level(test_level):
                self._run_test_level(test_level, test_suites)
            else:
                logger.info(f"跳过 {test_level.value} 级别测试")
        
        total_duration = time.time() - total_start_time
        
        # 生成测试报告
        report = self._generate_test_report(total_duration)
        
        logger.info(f"所有测试完成，总耗时: {total_duration:.2f}秒")
        
        return report
    
    def run_specific_tests(self, test_levels: List[TestLevel]) -> Dict[str, Any]:
        """运行指定级别的测试"""
        logger.info(f"开始运行指定级别测试: {[level.value for level in test_levels]}")
        
        total_start_time = time.time()
        
        for test_level in test_levels:
            if test_level in self.test_suites:
                self._run_test_level(test_level, self.test_suites[test_level])
            else:
                logger.warning(f"未找到测试级别: {test_level.value}")
        
        total_duration = time.time() - total_start_time
        
        # 生成测试报告
        report = self._generate_test_report(total_duration)
        
        logger.info(f"指定测试完成，总耗时: {total_duration:.2f}秒")
        
        return report
    
    def _should_run_test_level(self, test_level: TestLevel) -> bool:
        """判断是否应该运行某个级别的测试"""
        if test_level == TestLevel.PERFORMANCE:
            return self.config['enable_performance_tests']
        elif test_level == TestLevel.STRESS:
            return self.config['enable_stress_tests']
        else:
            return True
    
    def _run_test_level(self, test_level: TestLevel, test_suites: List[TestSuite]):
        """运行指定级别的所有测试套件"""
        logger.info(f"开始运行 {test_level.value} 级别测试...")
        
        if self.config['parallel_execution'] and len(test_suites) > 1:
            self._run_test_suites_parallel(test_level, test_suites)
        else:
            self._run_test_suites_sequential(test_level, test_suites)
    
    def _run_test_suites_parallel(self, test_level: TestLevel, test_suites: List[TestSuite]):
        """并行运行测试套件"""
        logger.info(f"并行运行 {len(test_suites)} 个测试套件...")
        
        with ThreadPoolExecutor(max_workers=self.config['max_workers']) as executor:
            # 提交任务
            future_to_suite = {
                executor.submit(self._run_test_suite, test_suite): test_suite
                for test_suite in test_suites if test_suite.enabled
            }
            
            # 收集结果
            for future in as_completed(future_to_suite):
                test_suite = future_to_suite[future]
                try:
                    suite_results = future.result()
                    self.test_results.extend(suite_results)
                except Exception as e:
                    logger.error(f"测试套件 {test_suite.name} 运行失败: {e}")
                    # 创建失败结果
                    error_result = TestResult(
                        test_name=test_suite.name,
                        test_level=test_level,
                        status=TestStatus.ERROR,
                        duration=0.0,
                        error_message=str(e)
                    )
                    self.test_results.append(error_result)
    
    def _run_test_suites_sequential(self, test_level: TestLevel, test_suites: List[TestSuite]):
        """顺序运行测试套件"""
        logger.info(f"顺序运行 {len(test_suites)} 个测试套件...")
        
        for test_suite in test_suites:
            if test_suite.enabled:
                try:
                    suite_results = self._run_test_suite(test_suite)
                    self.test_results.extend(suite_results)
                except Exception as e:
                    logger.error(f"测试套件 {test_suite.name} 运行失败: {e}")
                    # 创建失败结果
                    error_result = TestResult(
                        test_name=test_suite.name,
                        test_level=test_level,
                        status=TestStatus.ERROR,
                        duration=0.0,
                        error_message=str(e)
                    )
                    self.test_results.append(error_result)
    
    def _run_test_suite(self, test_suite: TestSuite) -> List[TestResult]:
        """运行单个测试套件"""
        logger.info(f"运行测试套件: {test_suite.name}")
        
        suite_results = []
        suite_start_time = time.time()
        
        for test_func in test_suite.test_functions:
            test_start_time = time.time()
            
            try:
                # 运行测试
                if self.config['verbose_logging']:
                    logger.info(f"  运行测试: {test_func.__name__}")
                
                result = test_func()
                
                test_duration = time.time() - test_start_time
                
                # 创建测试结果
                test_result = TestResult(
                    test_name=test_func.__name__,
                    test_level=test_suite.test_level,
                    status=TestStatus.PASSED if result else TestStatus.FAILED,
                    duration=test_duration,
                    details={'result': result}
                )
                
                suite_results.append(test_result)
                
                if test_result.status == TestStatus.PASSED:
                    logger.info(f"  ✓ {test_func.__name__} 通过 ({test_duration:.2f}s)")
                else:
                    logger.error(f"  ✗ {test_func.__name__} 失败 ({test_duration:.2f}s)")
                
            except Exception as e:
                test_duration = time.time() - test_start_time
                
                # 创建错误结果
                error_result = TestResult(
                    test_name=test_func.__name__,
                    test_level=test_suite.test_level,
                    status=TestStatus.ERROR,
                    duration=test_duration,
                    error_message=str(e)
                )
                
                suite_results.append(error_result)
                logger.error(f"  ✗ {test_func.__name__} 错误: {e}")
        
        suite_duration = time.time() - suite_start_time
        logger.info(f"测试套件 {test_suite.name} 完成，耗时: {suite_duration:.2f}s")
        
        return suite_results
    
    def _generate_test_report(self, total_duration: float) -> Dict[str, Any]:
        """生成测试报告"""
        logger.info("生成测试报告...")
        
        # 统计结果
        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results if r.status == TestStatus.PASSED)
        failed_tests = sum(1 for r in self.test_results if r.status == TestStatus.FAILED)
        error_tests = sum(1 for r in self.test_results if r.status == TestStatus.ERROR)
        skipped_tests = sum(1 for r in self.test_results if r.status == TestStatus.SKIPPED)
        
        # 按级别统计
        level_stats = {}
        for level in TestLevel:
            level_results = [r for r in self.test_results if r.test_level == level]
            level_stats[level.value] = {
                'total': len(level_results),
                'passed': sum(1 for r in level_results if r.status == TestStatus.PASSED),
                'failed': sum(1 for r in level_results if r.status == TestStatus.FAILED),
                'errors': sum(1 for r in level_results if r.status == TestStatus.ERROR),
                'average_duration': sum(r.duration for r in level_results) / len(level_results) if level_results else 0
            }
        
        # 生成报告
        report = {
            'summary': {
                'total_tests': total_tests,
                'passed_tests': passed_tests,
                'failed_tests': failed_tests,
                'error_tests': error_tests,
                'skipped_tests': skipped_tests,
                'success_rate': (passed_tests / total_tests * 100) if total_tests > 0 else 0,
                'total_duration': total_duration,
                'test_runner_version': '1.0.0'
            },
            'level_statistics': level_stats,
            'detailed_results': [result.to_dict() for result in self.test_results],
            'test_configuration': self.config,
            'timestamp': time.time()
        }
        
        # 保存报告
        if self.config['save_detailed_results']:
            self._save_test_report(report)
        
        # 输出摘要
        self._print_test_summary(report)
        
        return report
    
    def _save_test_report(self, report: Dict[str, Any]):
        """保存测试报告"""
        output_dir = Path(self.config['output_dir'])
        
        # 保存JSON报告
        json_report_path = output_dir / 'reports' / f'test_report_{int(time.time())}.json'
        with open(json_report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        # 保存HTML报告
        html_report_path = output_dir / 'reports' / f'test_report_{int(time.time())}.html'
        self._generate_html_report(report, html_report_path)
        
        logger.info(f"测试报告已保存: {json_report_path}")
    
    def _generate_html_report(self, report: Dict[str, Any], output_path: Path):
        """生成HTML报告"""
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>SmartReader 测试报告</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
                .summary {{ background-color: #e8f5e8; padding: 15px; margin: 10px 0; border-radius: 5px; }}
                .failed {{ background-color: #ffe8e8; padding: 15px; margin: 10px 0; border-radius: 5px; }}
                .test-result {{ margin: 5px 0; padding: 10px; border-left: 4px solid #ccc; }}
                .passed {{ border-left-color: #4CAF50; }}
                .failed {{ border-left-color: #f44336; }}
                .error {{ border-left-color: #ff9800; }}
                table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>SmartReader 智能文本分析系统测试报告</h1>
                <p>生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}</p>
                <p>总耗时: {report['summary']['total_duration']:.2f}秒</p>
            </div>
            
            <div class="summary">
                <h2>测试摘要</h2>
                <ul>
                    <li>总测试数: {report['summary']['total_tests']}</li>
                    <li>通过: {report['summary']['passed_tests']}</li>
                    <li>失败: {report['summary']['failed_tests']}</li>
                    <li>错误: {report['summary']['error_tests']}</li>
                    <li>跳过: {report['summary']['skipped_tests']}</li>
                    <li>成功率: {report['summary']['success_rate']:.1f}%</li>
                </ul>
            </div>
            
            <h2>按级别统计</h2>
            <table>
                <tr>
                    <th>测试级别</th>
                    <th>总数</th>
                    <th>通过</th>
                    <th>失败</th>
                    <th>错误</th>
                    <th>平均耗时</th>
                </tr>
        """
        
        for level, stats in report['level_statistics'].items():
            html_content += f"""
                <tr>
                    <td>{level}</td>
                    <td>{stats['total']}</td>
                    <td>{stats['passed']}</td>
                    <td>{stats['failed']}</td>
                    <td>{stats['errors']}</td>
                    <td>{stats['average_duration']:.2f}s</td>
                </tr>
            """
        
        html_content += """
            </table>
            
            <h2>详细结果</h2>
        """
        
        for result in report['detailed_results']:
            status_class = result['status']
            html_content += f"""
                <div class="test-result {status_class}">
                    <strong>{result['test_name']}</strong> ({result['test_level']}) - 
                    状态: {result['status']} - 
                    耗时: {result['duration']:.2f}s
                    {f" - 错误: {result['error_message']}" if result['error_message'] else ""}
                </div>
            """
        
        html_content += """
        </body>
        </html>
        """
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
    
    def _print_test_summary(self, report: Dict[str, Any]):
        """打印测试摘要"""
        print("\n" + "="*60)
        print("测试摘要")
        print("="*60)
        print(f"总测试数: {report['summary']['total_tests']}")
        print(f"通过: {report['summary']['passed_tests']}")
        print(f"失败: {report['summary']['failed_tests']}")
        print(f"错误: {report['summary']['error_tests']}")
        print(f"跳过: {report['summary']['skipped_tests']}")
        print(f"成功率: {report['summary']['success_rate']:.1f}%")
        print(f"总耗时: {report['summary']['total_duration']:.2f}秒")
        
        print("\n按级别统计:")
        for level, stats in report['level_statistics'].items():
            print(f"  {level}: {stats['passed']}/{stats['total']} 通过 (平均: {stats['average_duration']:.2f}s)")
        
        if report['summary']['failed_tests'] > 0 or report['summary']['error_tests'] > 0:
            print("\n失败的测试:")
            for result in report['detailed_results']:
                if result['status'] in ['failed', 'error']:
                    print(f"  ✗ {result['test_name']} ({result['test_level']})")
                    if result['error_message']:
                        print(f"    错误: {result['error_message']}")
        
        print("="*60)
    
    # 集成测试方法
    def _test_analysis_pipeline(self) -> bool:
        """测试分析管道"""
        try:
            from backend.core.analysis.coordinator import AnalysisCoordinator, AnalysisStrategy
            
            coordinator = AnalysisCoordinator()
            
            # 测试文本
            test_text = """
            张三说道："你好，今天天气真好！"
            李四回答："是啊，我们去公园吧。"
            他们一起走在路上，心情愉快。
            """
            
            # 测试不同的分析策略
            strategies = [
                AnalysisStrategy.RULE_BASED,
                AnalysisStrategy.HYBRID,
                AnalysisStrategy.CONTEXT_AWARE
            ]
            
            for strategy in strategies:
                result = coordinator.analyze_text(test_text, strategy=strategy)
                
                if not result.segments:
                    return False
                
                if result.average_confidence < 0.5:
                    return False
            
            logger.info("分析管道集成测试通过")
            return True
            
        except Exception as e:
            logger.error(f"分析管道集成测试失败: {e}")
            return False
    
    def _test_context_aware_analysis(self) -> bool:
        """测试上下文感知分析"""
        try:
            from backend.core.analysis.coordinator import AnalysisCoordinator, AnalysisStrategy
            
            coordinator = AnalysisCoordinator()
            
            # 测试多轮对话
            conversation = [
                '张三说："你好！"',
                '李四回答："你好！"',
                '张三问："今天天气怎么样？"',
                '李四说："天气很好！"'
            ]
            
            context = ""
            for i, text in enumerate(conversation):
                result = coordinator.analyze_text(text, context=context, strategy=AnalysisStrategy.CONTEXT_AWARE)
                
                if not result.segments:
                    return False
                
                # 更新上下文
                context += f"\n{text}"
            
            logger.info("上下文感知分析测试通过")
            return True
            
        except Exception as e:
            logger.error(f"上下文感知分析测试失败: {e}")
            return False
    
    def _test_multi_strategy_analysis(self) -> bool:
        """测试多策略分析"""
        try:
            from backend.core.analysis.coordinator import AnalysisCoordinator, AnalysisStrategy
            
            coordinator = AnalysisCoordinator()
            
            # 测试复杂文本
            complex_text = """
            在一个阳光明媚的早晨，小明高兴地走在路上。
            突然，他遇到了好朋友小红。
            
            小明兴奋地说道："小红，好久不见！你最近怎么样？"
            小红笑着回答："我很好，谢谢！你看起来心情不错啊。"
            小明点头说："是啊，今天天气真好。"
            小红好奇地问："我们去公园吧？"
            
            小明高兴地说："好主意！"
            小红惊喜地说："太棒了！"
            """
            
            # 测试不同策略
            results = {}
            for strategy in AnalysisStrategy:
                try:
                    result = coordinator.analyze_text(complex_text, strategy=strategy)
                    results[strategy.value] = result
                except Exception as e:
                    logger.warning(f"策略 {strategy.value} 测试失败: {e}")
            
            # 至少要有两种策略成功
            successful_strategies = [k for k, v in results.items() if v.segments]
            if len(successful_strategies) < 2:
                return False
            
            logger.info("多策略分析测试通过")
            return True
            
        except Exception as e:
            logger.error(f"多策略分析测试失败: {e}")
            return False
    
    # 性能测试方法
    def _test_performance_benchmarks(self) -> bool:
        """测试性能基准"""
        try:
            import time
            from backend.core.analysis.coordinator import AnalysisCoordinator
            
            coordinator = AnalysisCoordinator()
            
            # 性能基准测试
            test_cases = [
                ("短文本", "张三说：'你好！'"),
                ("中等文本", "张三说：'你好！'李四回答：'很好！'" * 10),
                ("长文本", "张三说：'你好！'李四回答：'很好！'" * 100)
            ]
            
            for case_name, test_text in test_cases:
                start_time = time.time()
                result = coordinator.analyze_text(test_text)
                end_time = time.time()
                
                processing_time = end_time - start_time
                
                # 性能要求
                if case_name == "短文本" and processing_time > 0.1:
                    return False
                elif case_name == "中等文本" and processing_time > 1.0:
                    return False
                elif case_name == "长文本" and processing_time > 5.0:
                    return False
                
                logger.info(f"{case_name} 性能测试通过: {processing_time:.3f}s")
            
            return True
            
        except Exception as e:
            logger.error(f"性能基准测试失败: {e}")
            return False
    
    def _test_concurrent_processing(self) -> bool:
        """测试并发处理"""
        try:
            import time
            from backend.core.analysis.coordinator import AnalysisCoordinator
            import concurrent.futures
            
            coordinator = AnalysisCoordinator()
            
            # 测试文本
            test_texts = [
                "张三说：'你好！'",
                "李四回答：'很好！'",
                "王五问：'天气怎么样？'",
                "赵六说：'天气很好！'"
            ] * 5  # 20个文本
            
            # 并发处理
            start_time = time.time()
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
                futures = [executor.submit(coordinator.analyze_text, text) for text in test_texts]
                results = [future.result() for future in concurrent.futures.as_completed(futures)]
            end_time = time.time()
            
            concurrent_time = end_time - start_time
            
            # 顺序处理（作为基准）
            start_time = time.time()
            sequential_results = [coordinator.analyze_text(text) for text in test_texts]
            end_time = time.time()
            
            sequential_time = end_time - start_time
            
            # 并发处理应该更快
            if concurrent_time > sequential_time * 0.8:  # 并发应该至少快20%
                return False
            
            logger.info(f"并发处理测试通过: 并发{concurrent_time:.3f}s vs 顺序{sequential_time:.3f}s")
            return True
            
        except Exception as e:
            logger.error(f"并发处理测试失败: {e}")
            return False
    
    def _test_memory_usage(self) -> bool:
        """测试内存使用"""
        try:
            import psutil
            import os
            from backend.core.analysis.coordinator import AnalysisCoordinator
            
            coordinator = AnalysisCoordinator()
            
            # 获取初始内存使用
            process = psutil.Process(os.getpid())
            initial_memory = process.memory_info().rss / 1024 / 1024  # MB
            
            # 处理大量文本
            large_text = "张三说：'这是一个测试。'" * 1000
            for _ in range(10):
                coordinator.analyze_text(large_text)
            
            # 获取最终内存使用
            final_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = final_memory - initial_memory
            
            # 内存增加应该在合理范围内
            if memory_increase > 100:  # 超过100MB认为内存使用过高
                return False
            
            logger.info(f"内存使用测试通过: 增加{memory_increase:.2f}MB")
            return True
            
        except Exception as e:
            logger.error(f"内存使用测试失败: {e}")
            return False
    
    # 压力测试方法
    def _test_large_volume_processing(self) -> bool:
        """测试大容量处理"""
        try:
            import time
            from backend.core.analysis.coordinator import AnalysisCoordinator
            
            coordinator = AnalysisCoordinator()
            
            # 创建大量测试文本
            test_texts = []
            for i in range(100):
                test_texts.append(f"人物{i % 10}说：'这是第{i}个测试。'")
            
            # 批量处理
            start_time = time.time()
            results = coordinator.analyze_batch(test_texts)
            end_time = time.time()
            
            processing_time = end_time - start_time
            
            # 验证结果
            if len(results) != len(test_texts):
                return False
            
            # 性能要求
            if processing_time > 30:  # 30秒内完成
                return False
            
            logger.info(f"大容量处理测试通过: {len(test_texts)}个文本，{processing_time:.3f}s")
            return True
            
        except Exception as e:
            logger.error(f"大容量处理测试失败: {e}")
            return False
    
    def _test_edge_cases(self) -> bool:
        """测试边界情况"""
        try:
            from backend.core.analysis.coordinator import AnalysisCoordinator
            
            coordinator = AnalysisCoordinator()
            
            # 边界情况测试
            edge_cases = [
                "",  # 空文本
                "，。！？",  # 只有标点符号
                "A" * 10000,  # 超长文本
                "特殊字符：@#$%^&*()",  # 特殊字符
                "   ",  # 只有空格
                "张三说：\"\""  # 空引号
            ]
            
            for i, test_text in enumerate(edge_cases):
                try:
                    result = coordinator.analyze_text(test_text)
                    # 不应该崩溃
                    if result is None:
                        return False
                except Exception as e:
                    logger.error(f"边界情况{i}处理失败: {e}")
                    return False
            
            logger.info("边界情况测试通过")
            return True
            
        except Exception as e:
            logger.error(f"边界情况测试失败: {e}")
            return False
    
    # 端到端测试方法
    def _test_novel_analysis_workflow(self) -> bool:
        """测试小说分析工作流"""
        try:
            from backend.core.analysis.coordinator import AnalysisCoordinator
            
            coordinator = AnalysisCoordinator()
            
            # 模拟小说章节
            novel_chapter = """
            第一章：相遇
            
            在一个阳光明媚的早晨，林小雨背着书包走在上学的路上。
            突然，一个声音从后面传来："同学，请等一下！"
            
            林小雨回头一看，是一个陌生的男生。
            男生跑过来，气喘吁吁地说："同学，你的钱包掉了。"
            林小雨这才发现自己的钱包不在口袋里。
            她感激地说："谢谢你！我叫林小雨，是高一三班的学生。"
            男生微笑着回答："我叫王浩，是高一五班的。"
            
            就这样，两人开始了友谊。
            """
            
            # 分析整个章节
            result = coordinator.analyze_text(novel_chapter)
            
            # 验证分析结果
            if not result.segments:
                return False
            
            # 应该检测到对话和旁白
            dialogue_segments = [s for s in result.segments if hasattr(s, 'type') and s.type.value == 'dialogue']
            narration_segments = [s for s in result.segments if hasattr(s, 'type') and s.type.value == 'narration']
            
            if len(dialogue_segments) < 3:
                return False
            
            if len(narration_segments) < 2:
                return False
            
            # 应该检测到角色
            speakers = set()
            for segment in dialogue_segments:
                if hasattr(segment, 'speaker') and segment.speaker:
                    speakers.add(segment.speaker)
            
            if len(speakers) < 2:
                return False
            
            logger.info("小说分析工作流测试通过")
            return True
            
        except Exception as e:
            logger.error(f"小说分析工作流测试失败: {e}")
            return False
    
    def _test_real_world_scenarios(self) -> bool:
        """测试真实场景"""
        try:
            from backend.core.analysis.coordinator import AnalysisCoordinator
            
            coordinator = AnalysisCoordinator()
            
            # 真实场景测试用例
            scenarios = [
                {
                    "name": "对话密集场景",
                    "text": """
                    "你好！"张三热情地打招呼。
                    "你好！"李四回应道。
                    "今天天气真不错。"张三说。
                    "是啊，很适合出去走走。"李四赞同道。
                    "那我们去公园吧？"张三提议。
                    "好主意！"李四高兴地说。
                    """
                },
                {
                    "name": "叙述密集场景",
                    "text": """
                    这是一个关于友情的故事。故事发生在一个美丽的小镇上。
                    主人公是一个善良的女孩，她喜欢帮助别人。
                    有一天，她在街上遇到了一个需要帮助的老人。
                    她毫不犹豫地走上前去，询问老人是否需要帮助。
                    老人非常感激，他们聊了很久。
                    从那以后，女孩经常去看望老人，他们成为了好朋友。
                    """
                },
                {
                    "name": "混合场景",
                    "text": """
                    夜幕降临，华灯初上。李明站在车站前，焦急地等待着。
                    "李明！"一个熟悉的声音从背后传来。
                    李明回头一看，是多年未见的好友张华。
                    "张华！"李明惊喜地喊道，"你怎么会在这里？"
                    "我出差路过，想到你在这里工作，就来看看你。"张华笑着说。
                    "太好了！走，我们去喝一杯，好好聊聊。"李明热情地说。
                    """
                }
            ]
            
            for scenario in scenarios:
                result = coordinator.analyze_text(scenario["text"])
                
                if not result.segments:
                    return False
                
                # 每个场景都应该有合理的分析结果
                if result.average_confidence < 0.6:
                    return False
                
                logger.info(f"场景 {scenario['name']} 测试通过")
            
            return True
            
        except Exception as e:
            logger.error(f"真实场景测试失败: {e}")
            return False


def main():
    """主函数"""
    print("🚀 SmartReader 智能文本分析系统测试运行器")
    print("="*60)
    
    # 创建测试运行器
    runner = SmartReaderTestRunner()
    
    # 解析命令行参数
    if len(sys.argv) > 1:
        # 运行指定级别的测试
        test_levels = []
        for arg in sys.argv[1:]:
            try:
                level = TestLevel(arg)
                test_levels.append(level)
            except ValueError:
                print(f"无效的测试级别: {arg}")
                print(f"有效的测试级别: {[level.value for level in TestLevel]}")
                return 1
        
        if test_levels:
            report = runner.run_specific_tests(test_levels)
        else:
            report = runner.run_all_tests()
    else:
        # 运行所有测试
        report = runner.run_all_tests()
    
    # 输出最终结果
    if report['summary']['success_rate'] >= 90:
        print("🎉 测试完成！系统质量良好。")
        return 0
    elif report['summary']['success_rate'] >= 70:
        print("⚠️  测试完成！系统存在一些问题，需要改进。")
        return 1
    else:
        print("❌ 测试完成！系统存在严重问题，需要立即修复。")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)