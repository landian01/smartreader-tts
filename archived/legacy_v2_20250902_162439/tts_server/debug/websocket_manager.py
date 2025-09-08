"""
WebSocket管理器占位符
"""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger("tts_server.debug.websocket_manager")

class DebugWebSocketManager:
    """调试WebSocket管理器占位符"""
    
    def __init__(self):
        self.connected = False
        logger.warning("DebugWebSocketManager使用占位符实现，WebSocket调试功能不可用")
    
    async def push_event(self, event: Any) -> bool:
        """推送事件（空操作）"""
        logger.debug(f"调试事件被忽略（占位符）: {type(event).__name__}")
        return True
    
    async def connect(self) -> bool:
        """连接（总是失败）"""
        logger.warning("WebSocket连接不可用（占位符）")
        return False
    
    async def disconnect(self):
        """断开连接"""
        pass
    
    def is_connected(self) -> bool:
        """检查连接状态"""
        return False

# 单例实例
_manager_instance = None

def get_debug_manager() -> DebugWebSocketManager:
    """获取调试管理器实例"""
    global _manager_instance
    if _manager_instance is None:
        _manager_instance = DebugWebSocketManager()
    return _manager_instance