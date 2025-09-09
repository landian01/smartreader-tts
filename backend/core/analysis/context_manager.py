# -*- coding: utf-8 -*-
"""
Context Manager
上下文管理器，负责管理对话上下文和角色追踪
"""

import time
import logging
import uuid
import json
from typing import Dict, List, Optional, Any, Set, Tuple
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import threading

from .models.context_models import (
    DialogueContext, 
    SpeakerContext, 
    ContextScope,
    Speaker
)
from .models.text_segment import TextSegment, SegmentType, EmotionType
from .models.speaker import GenderType, AgeGroup, VoiceCharacteristicType

logger = logging.getLogger(__name__)


@dataclass
class ContextManagerConfig:
    """上下文管理器配置"""
    # 存储配置
    max_contexts: int = 1000                    # 最大上下文数量
    max_segments_per_context: int = 1000       # 每个上下文最大片段数
    max_speaker_contexts: int = 100            # 最大说话人上下文数
    
    # 过期配置
    default_context_timeout: int = 60          # 默认上下文超时（分钟）
    speaker_context_timeout: int = 30          # 说话人上下文超时（分钟）
    auto_cleanup_interval: int = 10            # 自动清理间隔（分钟）
    
    # 持久化配置
    enable_persistence: bool = True             # 启用持久化
    persistence_path: str = "data/contexts"     # 持久化路径
    auto_save_interval: int = 5                # 自动保存间隔（分钟）
    
    # 性能配置
    enable_parallel_processing: bool = True     # 启用并行处理
    max_workers: int = 4                       # 最大工作线程数
    enable_caching: bool = True                 # 启用缓存
    
    # 调试配置
    enable_debug_logging: bool = False         # 启用调试日志
    enable_metrics: bool = True                # 启用指标统计


class ContextManager:
    """上下文管理器"""
    
    def __init__(self, config: Optional[ContextManagerConfig] = None):
        """
        初始化上下文管理器
        
        Args:
            config: 上下文管理器配置
        """
        self.config = config or ContextManagerConfig()
        
        # 上下文存储
        self.contexts: Dict[str, DialogueContext] = {}
        self.speaker_contexts: Dict[str, SpeakerContext] = {}
        
        # 索引结构
        self.scope_index: Dict[ContextScope, Set[str]] = {}
        self.speaker_index: Dict[str, Set[str]] = {}
        
        # 锁机制
        self._lock = threading.RLock()
        
        # 性能统计
        self.metrics = {
            'total_contexts_created': 0,
            'total_segments_processed': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'persistence_operations': 0,
            'cleanup_operations': 0,
            'last_cleanup_time': None
        }
        
        # 初始化索引
        self._initialize_indexes()
        
        # 设置日志级别
        if self.config.enable_debug_logging:
            logging.getLogger().setLevel(logging.DEBUG)
            logger.debug("上下文管理器调试模式已启用")
        
        # 启动后台任务
        self._start_background_tasks()
        
        # 加载持久化数据
        if self.config.enable_persistence:
            self._load_persistent_data()
        
        logger.info(f"上下文管理器初始化完成，配置: {self.config}")
    
    def _initialize_indexes(self):
        """初始化索引结构"""
        for scope in ContextScope:
            self.scope_index[scope] = set()
    
    def _start_background_tasks(self):
        """启动后台任务"""
        if self.config.auto_cleanup_interval > 0:
            # 启动自动清理任务
            import threading
            cleanup_thread = threading.Thread(target=self._auto_cleanup_task, daemon=True)
            cleanup_thread.start()
        
        if self.config.enable_persistence and self.config.auto_save_interval > 0:
            # 启动自动保存任务
            auto_save_thread = threading.Thread(target=self._auto_save_task, daemon=True)
            auto_save_thread.start()
    
    def _auto_cleanup_task(self):
        """自动清理任务"""
        while True:
            try:
                time.sleep(self.config.auto_cleanup_interval * 60)  # 转换为秒
                self.cleanup_expired_contexts()
            except Exception as e:
                logger.error(f"自动清理任务失败: {e}")
    
    def _auto_save_task(self):
        """自动保存任务"""
        while True:
            try:
                time.sleep(self.config.auto_save_interval * 60)  # 转换为秒
                self.save_all_contexts()
            except Exception as e:
                logger.error(f"自动保存任务失败: {e}")
    
    def create_context(self, 
                      scope: ContextScope,
                      title: Optional[str] = None,
                      description: Optional[str] = None,
                      context_id: Optional[str] = None,
                      timeout_minutes: Optional[int] = None) -> str:
        """
        创建新的对话上下文
        
        Args:
            scope: 上下文作用域
            title: 上下文标题
            description: 上下文描述
            context_id: 上下文ID（可选，自动生成）
            timeout_minutes: 超时时间（分钟）
            
        Returns:
            str: 上下文ID
        """
        with self._lock:
            # 检查上下文数量限制
            if len(self.contexts) >= self.config.max_contexts:
                # 清理过期上下文
                self.cleanup_expired_contexts()
                
                # 如果仍然超过限制，删除最旧的上下文
                if len(self.contexts) >= self.config.max_contexts:
                    self._remove_oldest_context()
            
            # 生成上下文ID
            if not context_id:
                context_id = str(uuid.uuid4())
            
            # 检查ID是否已存在
            if context_id in self.contexts:
                raise ValueError(f"上下文ID已存在: {context_id}")
            
            # 创建上下文
            context = DialogueContext(
                context_id=context_id,
                scope=scope,
                title=title,
                description=description
            )
            
            # 设置过期时间
            if timeout_minutes:
                context.set_expiry(timeout_minutes)
            else:
                context.set_expiry(self.config.default_context_timeout)
            
            # 存储上下文
            self.contexts[context_id] = context
            
            # 更新索引
            self.scope_index[scope].add(context_id)
            
            # 更新统计
            self.metrics['total_contexts_created'] += 1
            
            logger.debug(f"创建上下文: {context_id} (scope={scope.value})")
            
            return context_id
    
    def get_context(self, context_id: str) -> Optional[DialogueContext]:
        """
        获取对话上下文
        
        Args:
            context_id: 上下文ID
            
        Returns:
            Optional[DialogueContext]: 对话上下文
        """
        with self._lock:
            context = self.contexts.get(context_id)
            
            if context:
                # 检查是否过期
                if context.is_expired():
                    logger.debug(f"上下文已过期: {context_id}")
                    self.remove_context(context_id)
                    return None
                
                # 更新访问时间
                context.updated_at = datetime.now()
                
                if self.config.enable_caching:
                    self.metrics['cache_hits'] += 1
            else:
                if self.config.enable_caching:
                    self.metrics['cache_misses'] += 1
            
            return context
    
    def add_segment_to_context(self, context_id: str, segment: TextSegment) -> bool:
        """
        向上下文添加文本片段
        
        Args:
            context_id: 上下文ID
            segment: 文本片段
            
        Returns:
            bool: 是否成功添加
        """
        with self._lock:
            context = self.get_context(context_id)
            if not context:
                logger.warning(f"上下文不存在: {context_id}")
                return False
            
            # 检查片段数量限制
            if len(context.segments) >= self.config.max_segments_per_context:
                logger.warning(f"上下文片段数量超限: {context_id}")
                return False
            
            # 添加片段
            context.add_segment(segment)
            
            # 更新说话人索引
            if segment.speaker:
                if segment.speaker not in self.speaker_index:
                    self.speaker_index[segment.speaker] = set()
                self.speaker_index[segment.speaker].add(context_id)
            
            # 更新统计
            self.metrics['total_segments_processed'] += 1
            
            logger.debug(f"添加片段到上下文: {context_id} (speaker={segment.speaker})")
            
            return True
    
    def add_segments_to_context(self, context_id: str, segments: List[TextSegment]) -> int:
        """
        向上下文批量添加文本片段
        
        Args:
            context_id: 上下文ID
            segments: 文本片段列表
            
        Returns:
            int: 成功添加的片段数量
        """
        success_count = 0
        
        for segment in segments:
            if self.add_segment_to_context(context_id, segment):
                success_count += 1
        
        return success_count
    
    def remove_context(self, context_id: str) -> bool:
        """
        移除上下文
        
        Args:
            context_id: 上下文ID
            
        Returns:
            bool: 是否成功移除
        """
        with self._lock:
            context = self.contexts.get(context_id)
            if not context:
                return False
            
            # 从索引中移除
            if context.scope in self.scope_index:
                self.scope_index[context.scope].discard(context_id)
            
            # 从说话人索引中移除
            for speaker in context.speaker_contexts.keys():
                if speaker in self.speaker_index:
                    self.speaker_index[speaker].discard(context_id)
            
            # 移除上下文
            del self.contexts[context_id]
            
            logger.debug(f"移除上下文: {context_id}")
            
            return True
    
    def get_contexts_by_scope(self, scope: ContextScope) -> List[DialogueContext]:
        """
        根据作用域获取上下文列表
        
        Args:
            scope: 上下文作用域
            
        Returns:
            List[DialogueContext]: 上下文列表
        """
        with self._lock:
            context_ids = self.scope_index.get(scope, set())
            contexts = []
            
            for context_id in context_ids:
                context = self.get_context(context_id)
                if context:
                    contexts.append(context)
            
            return contexts
    
    def get_contexts_by_speaker(self, speaker_name: str) -> List[DialogueContext]:
        """
        根据说话人获取上下文列表
        
        Args:
            speaker_name: 说话人名称
            
        Returns:
            List[DialogueContext]: 上下文列表
        """
        with self._lock:
            context_ids = self.speaker_index.get(speaker_name, set())
            contexts = []
            
            for context_id in context_ids:
                context = self.get_context(context_id)
                if context:
                    contexts.append(context)
            
            return contexts
    
    def get_speaker_context(self, speaker_name: str, context_id: Optional[str] = None) -> Optional[SpeakerContext]:
        """
        获取说话人上下文
        
        Args:
            speaker_name: 说话人名称
            context_id: 上下文ID（可选）
            
        Returns:
            Optional[SpeakerContext]: 说话人上下文
        """
        with self._lock:
            # 如果指定了上下文ID，从指定上下文获取
            if context_id:
                context = self.get_context(context_id)
                if context:
                    return context.get_speaker_context(speaker_name)
                return None
            
            # 否则聚合所有上下文中的说话人信息
            relevant_contexts = self.get_contexts_by_speaker(speaker_name)
            if not relevant_contexts:
                return None
            
            # 创建聚合的说话人上下文
            speaker_info = Speaker(name=speaker_name)
            aggregated_context = SpeakerContext(speaker=speaker_info)
            
            for context in relevant_contexts:
                speaker_context = context.get_speaker_context(speaker_name)
                if speaker_context:
                    aggregated_context.merge_context(speaker_context)
            
            return aggregated_context
    
    def get_active_speakers(self, timeout_minutes: int = 30) -> List[str]:
        """
        获取活跃说话人列表
        
        Args:
            timeout_minutes: 超时时间（分钟）
            
        Returns:
            List[str]: 活跃说话人列表
        """
        with self._lock:
            active_speakers = set()
            
            for context in self.contexts.values():
                if not context.is_expired():
                    context_active_speakers = context.get_active_speakers(timeout_minutes)
                    active_speakers.update(context_active_speakers)
            
            return sorted(list(active_speakers))
    
    def cleanup_expired_contexts(self) -> int:
        """
        清理过期上下文
        
        Returns:
            int: 清理的上下文数量
        """
        with self._lock:
            expired_contexts = []
            
            for context_id, context in self.contexts.items():
                if context.is_expired():
                    expired_contexts.append(context_id)
            
            for context_id in expired_contexts:
                self.remove_context(context_id)
            
            # 清理过期数据
            for context in self.contexts.values():
                context.clear_expired_data(self.config.speaker_context_timeout)
            
            # 更新统计
            self.metrics['cleanup_operations'] += 1
            self.metrics['last_cleanup_time'] = datetime.now()
            
            logger.info(f"清理过期上下文: {len(expired_contexts)} 个")
            
            return len(expired_contexts)
    
    def _remove_oldest_context(self) -> bool:
        """
        移除最旧的上下文
        
        Returns:
            bool: 是否成功移除
        """
        if not self.contexts:
            return False
        
        # 找到最旧的上下文
        oldest_context_id = min(self.contexts.keys(), 
                              key=lambda k: self.contexts[k].created_at)
        
        return self.remove_context(oldest_context_id)
    
    def search_contexts(self, 
                        query: str,
                        scope: Optional[ContextScope] = None,
                        speaker: Optional[str] = None,
                        emotion: Optional[EmotionType] = None,
                        limit: int = 10) -> List[DialogueContext]:
        """
        搜索上下文
        
        Args:
            query: 搜索查询
            scope: 作用域过滤
            speaker: 说话人过滤
            emotion: 情感过滤
            limit: 结果限制
            
        Returns:
            List[DialogueContext]: 匹配的上下文列表
        """
        with self._lock:
            results = []
            
            # 确定搜索范围
            if scope:
                contexts_to_search = self.get_contexts_by_scope(scope)
            elif speaker:
                contexts_to_search = self.get_contexts_by_speaker(speaker)
            else:
                contexts_to_search = list(self.contexts.values())
            
            # 搜索匹配的上下文
            for context in contexts_to_search:
                if self._matches_search_query(context, query, speaker, emotion):
                    results.append(context)
                    
                    if len(results) >= limit:
                        break
            
            return results
    
    def _matches_search_query(self, 
                            context: DialogueContext,
                            query: str,
                            speaker: Optional[str] = None,
                            emotion: Optional[EmotionType] = None) -> bool:
        """
        检查上下文是否匹配搜索查询
        
        Args:
            context: 对话上下文
            query: 搜索查询
            speaker: 说话人过滤
            emotion: 情感过滤
            
        Returns:
            bool: 是否匹配
        """
        # 检查情感过滤
        if emotion and context.dominant_emotion != emotion:
            return False
        
        # 检查说话人过滤
        if speaker and speaker not in context.speaker_contexts:
            return False
        
        # 检查文本匹配
        if query:
            query_lower = query.lower()
            
            # 搜索标题和描述
            if context.title and query_lower in context.title.lower():
                return True
            
            if context.description and query_lower in context.description.lower():
                return True
            
            # 搜索文本片段
            for segment in context.segments:
                if query_lower in segment.text.lower():
                    return True
        
        return True
    
    def merge_contexts(self, target_context_id: str, source_context_ids: List[str]) -> bool:
        """
        合并上下文
        
        Args:
            target_context_id: 目标上下文ID
            source_context_ids: 源上下文ID列表
            
        Returns:
            bool: 是否成功合并
        """
        with self._lock:
            target_context = self.get_context(target_context_id)
            if not target_context:
                logger.warning(f"目标上下文不存在: {target_context_id}")
                return False
            
            success = True
            
            for source_context_id in source_context_ids:
                if source_context_id == target_context_id:
                    continue
                
                source_context = self.get_context(source_context_id)
                if source_context:
                    target_context.merge_context(source_context)
                    self.remove_context(source_context_id)
                    logger.debug(f"合并上下文: {source_context_id} -> {target_context_id}")
                else:
                    success = False
            
            return success
    
    def export_context(self, context_id: str, file_path: str) -> bool:
        """
        导出上下文
        
        Args:
            context_id: 上下文ID
            file_path: 文件路径
            
        Returns:
            bool: 是否成功导出
        """
        try:
            context = self.get_context(context_id)
            if not context:
                return False
            
            # 导出为JSON
            export_data = {
                'context': context.to_dict(),
                'exported_at': datetime.now().isoformat(),
                'version': '1.0'
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            # 更新统计
            self.metrics['persistence_operations'] += 1
            
            logger.info(f"导出上下文: {context_id} -> {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"导出上下文失败: {e}")
            return False
    
    def import_context(self, file_path: str) -> Optional[str]:
        """
        导入上下文
        
        Args:
            file_path: 文件路径
            
        Returns:
            Optional[str]: 导入的上下文ID
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            context_data = import_data.get('context')
            if not context_data:
                return None
            
            # 创建新的上下文
            scope = ContextScope(context_data['scope'])
            context_id = self.create_context(
                scope=scope,
                title=context_data.get('title'),
                description=context_data.get('description')
            )
            
            # 导入文本片段（需要重新构建TextSegment对象）
            # 这里需要根据实际的数据结构进行调整
            
            # 更新统计
            self.metrics['persistence_operations'] += 1
            
            logger.info(f"导入上下文: {file_path} -> {context_id}")
            return context_id
            
        except Exception as e:
            logger.error(f"导入上下文失败: {e}")
            return None
    
    def save_all_contexts(self) -> bool:
        """
        保存所有上下文
        
        Returns:
            bool: 是否成功保存
        """
        if not self.config.enable_persistence:
            return False
        
        try:
            # 创建持久化目录
            persistence_dir = Path(self.config.persistence_path)
            persistence_dir.mkdir(parents=True, exist_ok=True)
            
            # 保存每个上下文
            for context_id, context in self.contexts.items():
                file_path = persistence_dir / f"{context_id}.json"
                self.export_context(context_id, str(file_path))
            
            # 保存索引信息
            index_data = {
                'contexts': list(self.contexts.keys()),
                'scope_index': {scope.value: list(context_ids) for scope, context_ids in self.scope_index.items()},
                'speaker_index': {speaker: list(context_ids) for speaker, context_ids in self.speaker_index.items()},
                'metrics': self.metrics,
                'saved_at': datetime.now().isoformat()
            }
            
            index_path = persistence_dir / "index.json"
            with open(index_path, 'w', encoding='utf-8') as f:
                json.dump(index_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"保存所有上下文: {len(self.contexts)} 个")
            return True
            
        except Exception as e:
            logger.error(f"保存所有上下文失败: {e}")
            return False
    
    def _load_persistent_data(self):
        """加载持久化数据"""
        if not self.config.enable_persistence:
            return
        
        try:
            persistence_dir = Path(self.config.persistence_path)
            if not persistence_dir.exists():
                return
            
            # 加载索引信息
            index_path = persistence_dir / "index.json"
            if index_path.exists():
                with open(index_path, 'r', encoding='utf-8') as f:
                    index_data = json.load(f)
                
                # 恢复指标
                self.metrics.update(index_data.get('metrics', {}))
            
            # 加载上下文文件
            for context_file in persistence_dir.glob("*.json"):
                if context_file.name == "index.json":
                    continue
                
                context_id = context_file.stem
                imported_id = self.import_context(str(context_file))
                
                if imported_id:
                    logger.debug(f"加载上下文: {context_id}")
            
            logger.info(f"加载持久化数据: {len(self.contexts)} 个上下文")
            
        except Exception as e:
            logger.error(f"加载持久化数据失败: {e}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        with self._lock:
            # 计算额外统计信息
            total_segments = sum(len(context.segments) for context in self.contexts.values())
            total_dialogues = sum(context.dialogue_count for context in self.contexts.values())
            total_narrations = sum(context.narration_count for context in self.contexts.values())
            
            # 缓存命中率
            total_cache_requests = self.metrics['cache_hits'] + self.metrics['cache_misses']
            cache_hit_rate = (self.metrics['cache_hits'] / total_cache_requests * 100) if total_cache_requests > 0 else 0
            
            return {
                'contexts': {
                    'total_contexts': len(self.contexts),
                    'total_segments': total_segments,
                    'total_dialogues': total_dialogues,
                    'total_narrations': total_narrations,
                    'unique_speakers': len(self.speaker_index),
                    'contexts_by_scope': {scope.value: len(context_ids) for scope, context_ids in self.scope_index.items()}
                },
                'performance': {
                    'cache_hit_rate': f"{cache_hit_rate:.1f}%",
                    'total_segments_processed': self.metrics['total_segments_processed'],
                    'persistence_operations': self.metrics['persistence_operations'],
                    'cleanup_operations': self.metrics['cleanup_operations']
                },
                'system': {
                    'max_contexts': self.config.max_contexts,
                    'max_segments_per_context': self.config.max_segments_per_context,
                    'default_context_timeout': self.config.default_context_timeout,
                    'persistence_enabled': self.config.enable_persistence,
                    'last_cleanup_time': self.metrics['last_cleanup_time']
                }
            }
    
    def clear_all_contexts(self) -> int:
        """
        清空所有上下文
        
        Returns:
            int: 清空的上下文数量
        """
        with self._lock:
            count = len(self.contexts)
            
            # 清空所有数据
            self.contexts.clear()
            self.speaker_contexts.clear()
            self.scope_index.clear()
            self.speaker_index.clear()
            
            # 重新初始化索引
            self._initialize_indexes()
            
            logger.info(f"清空所有上下文: {count} 个")
            
            return count
    
    def __str__(self) -> str:
        """字符串表示"""
        return f"ContextManager(contexts={len(self.contexts)}, speakers={len(self.speaker_index)})"
    
    def __repr__(self) -> str:
        """对象表示"""
        return f"ContextManager(contexts={len(self.contexts)}, config={self.config})"