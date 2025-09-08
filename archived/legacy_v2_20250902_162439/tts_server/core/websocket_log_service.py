# -*- coding: utf-8 -*-
"""
WebSocket日志推送服务
实时将日志推送到前端监控面板
"""

import json
import asyncio
from typing import Dict, List, Set, Optional, Any, Callable
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
from enum import Enum

from tts_server.logger_config import get_logger
from tts_server.core.text_analysis_logger import (
    TextAnalysisCategory, AnalysisStage
)


class LogLevel(str, Enum):
    """日志级别枚举"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogWebSocketManager:
    """WebSocket日志管理器"""
    
    def __init__(self):
        self.logger = get_logger("websocket_log_manager")
        
        # 活跃的WebSocket连接
        self.active_connections: Dict[str, WebSocket] = {}
        
        # 连接过滤器设置
        self.connection_filters: Dict[str, Dict[str, Any]] = {}
        
        # 日志缓冲区（为新连接提供最近的日志）
        self.log_buffer: List[Dict[str, Any]] = []
        self.buffer_size = 1000
        
        # 日志订阅回调
        self.log_subscribers: List[Callable] = []
        
    async def connect(self, websocket: WebSocket, client_id: str):
        """新的WebSocket连接"""
        await websocket.accept()
        self.active_connections[client_id] = websocket
        
        # 初始化默认过滤器
        self.connection_filters[client_id] = {
            "levels": [],  # 空数组表示所有级别
            "categories": [],  # 空数组表示所有分类
            "search_term": "",
            "session_filter": ""
        }
        
        self.logger.info(f"WebSocket客户端连接: {client_id}")
        
        # 发送最近的日志给新连接
        await self._send_recent_logs(websocket)
        
    def disconnect(self, client_id: str):
        """WebSocket连接断开"""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            del self.connection_filters[client_id]
            self.logger.info(f"WebSocket客户端断开: {client_id}")
    
    async def update_client_filters(self, client_id: str, filters: Dict[str, Any]):
        """更新客户端过滤器"""
        if client_id in self.connection_filters:
            self.connection_filters[client_id].update(filters)
            self.logger.debug(f"更新客户端 {client_id} 过滤器: {filters}")
    
    async def _send_recent_logs(self, websocket: WebSocket, count: int = 50):
        """向新连接发送最近的日志"""
        recent_logs = self.log_buffer[-count:] if len(self.log_buffer) > count else self.log_buffer
        
        if recent_logs:
            message = {
                "type": "initial_logs",
                "logs": recent_logs,
                "timestamp": datetime.now().isoformat()
            }
            try:
                await websocket.send_text(json.dumps(message, ensure_ascii=False))
            except Exception as e:
                self.logger.error(f"发送初始日志失败: {e}")
    
    def _should_send_to_client(self, log_entry: Dict[str, Any], client_id: str) -> bool:
        """判断日志是否应该发送给特定客户端"""
        if client_id not in self.connection_filters:
            return True
            
        filters = self.connection_filters[client_id]
        
        # 级别过滤
        if filters.get("levels") and log_entry.get("level") not in filters["levels"]:
            return False
        
        # 分类过滤
        if filters.get("categories") and log_entry.get("category") not in filters["categories"]:
            return False
        
        # 搜索词过滤
        search_term = filters.get("search_term", "").lower()
        if search_term:
            message = log_entry.get("message", "").lower()
            if search_term not in message:
                return False
        
        # 会话过滤
        session_filter = filters.get("session_filter")
        if session_filter and log_entry.get("session_id") != session_filter:
            return False
        
        return True
    
    async def broadcast_log(self, log_entry: Dict[str, Any]):
        """广播日志到所有连接的客户端"""
        
        # 添加到缓冲区
        self.log_buffer.append(log_entry)
        if len(self.log_buffer) > self.buffer_size:
            self.log_buffer.pop(0)
        
        # 准备WebSocket消息
        message = {
            "type": "new_log",
            "log": log_entry,
            "timestamp": datetime.now().isoformat()
        }
        message_text = json.dumps(message, ensure_ascii=False)
        
        # 发送给符合过滤条件的客户端
        disconnected_clients = []
        
        for client_id, websocket in self.active_connections.items():
            try:
                if self._should_send_to_client(log_entry, client_id):
                    await websocket.send_text(message_text)
            except WebSocketDisconnect:
                disconnected_clients.append(client_id)
            except Exception as e:
                self.logger.error(f"发送日志到客户端 {client_id} 失败: {e}")
                disconnected_clients.append(client_id)
        
        # 清理断开的连接
        for client_id in disconnected_clients:
            self.disconnect(client_id)
    
    async def broadcast_analysis_event(self, event_type: str, session_id: str, 
                                     stage: AnalysisStage, category: TextAnalysisCategory,
                                     data: Dict[str, Any]):
        """广播文本分析事件"""
        event_data = {
            "type": "analysis_event",
            "event_type": event_type,
            "session_id": session_id,
            "stage": stage.value,
            "category": category.value,
            "data": data,
            "timestamp": datetime.now().isoformat()
        }
        
        message_text = json.dumps(event_data, ensure_ascii=False)
        
        # 发送给所有连接的客户端
        disconnected_clients = []
        
        for client_id, websocket in self.active_connections.items():
            try:
                await websocket.send_text(message_text)
            except WebSocketDisconnect:
                disconnected_clients.append(client_id)
            except Exception as e:
                self.logger.error(f"发送分析事件到客户端 {client_id} 失败: {e}")
                disconnected_clients.append(client_id)
        
        # 清理断开的连接
        for client_id in disconnected_clients:
            self.disconnect(client_id)
    
    def subscribe_to_logs(self, callback: Callable):
        """订阅日志事件"""
        self.log_subscribers.append(callback)
    
    def unsubscribe_from_logs(self, callback: Callable):
        """取消订阅日志事件"""
        if callback in self.log_subscribers:
            self.log_subscribers.remove(callback)
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """获取连接统计信息"""
        return {
            "active_connections": len(self.active_connections),
            "buffer_size": len(self.log_buffer),
            "connections": list(self.active_connections.keys())
        }


class WebSocketLogHandler:
    """WebSocket日志处理器"""
    
    def __init__(self, websocket_manager: LogWebSocketManager):
        self.websocket_manager = websocket_manager
        self.logger = get_logger("websocket_log_handler")
        
    async def handle_log_entry(self, level: LogLevel, category: str, 
                             message: str, metadata: Optional[Dict[str, Any]] = None):
        """处理日志条目并推送到WebSocket"""
        
        log_entry = {
            "id": f"{datetime.now().timestamp()}_{hash(message) % 10000}",
            "timestamp": datetime.now().isoformat(),
            "level": level.value,
            "category": category,
            "message": message,
            "metadata": metadata or {},
            "source": "tts_server"
        }
        
        await self.websocket_manager.broadcast_log(log_entry)
    
    async def handle_text_analysis_log(self, session_id: str, stage: AnalysisStage,
                                     category: TextAnalysisCategory, message: str,
                                     data: Dict[str, Any]):
        """处理文本分析专用日志"""
        
        # 构建增强的日志条目
        log_entry = {
            "id": f"{session_id}_{stage.value}_{datetime.now().timestamp()}",
            "timestamp": datetime.now().isoformat(),
            "level": self._get_log_level_for_stage(stage).value,
            "category": category.value,
            "message": message,
            "session_id": session_id,
            "analysis_stage": stage.value,
            "metadata": data,
            "source": "text_analysis"
        }
        
        # 推送日志
        await self.websocket_manager.broadcast_log(log_entry)
        
        # 推送分析事件
        await self.websocket_manager.broadcast_analysis_event(
            "stage_complete", session_id, stage, category, data
        )
    
    def _get_log_level_for_stage(self, stage: AnalysisStage) -> LogLevel:
        """根据分析阶段确定日志级别"""
        if stage == AnalysisStage.ERROR_OCCURRED:
            return LogLevel.ERROR
        elif stage in [AnalysisStage.FALLBACK_TRIGGERED]:
            return LogLevel.WARNING
        else:
            return LogLevel.INFO


# 全局实例
_log_websocket_manager: Optional[LogWebSocketManager] = None
_websocket_log_handler: Optional[WebSocketLogHandler] = None

def get_log_websocket_manager() -> LogWebSocketManager:
    """获取全局WebSocket日志管理器"""
    global _log_websocket_manager
    if _log_websocket_manager is None:
        _log_websocket_manager = LogWebSocketManager()
    return _log_websocket_manager

def get_websocket_log_handler() -> WebSocketLogHandler:
    """获取全局WebSocket日志处理器"""
    global _websocket_log_handler
    if _websocket_log_handler is None:
        manager = get_log_websocket_manager()
        _websocket_log_handler = WebSocketLogHandler(manager)
    return _websocket_log_handler

# 便捷函数
async def broadcast_log(level: LogLevel, category: str, message: str, 
                       metadata: Optional[Dict[str, Any]] = None):
    """广播日志的便捷函数"""
    handler = get_websocket_log_handler()
    await handler.handle_log_entry(level, category, message, metadata)

async def broadcast_analysis_log(session_id: str, stage: AnalysisStage,
                               category: TextAnalysisCategory, message: str,
                               data: Dict[str, Any]):
    """广播文本分析日志的便捷函数"""
    handler = get_websocket_log_handler()
    await handler.handle_text_analysis_log(session_id, stage, category, message, data)