from fastapi import WebSocket
from typing import List, Dict
import json
import logging

logger = logging.getLogger(__name__)

class WebSocketManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.connection_info: Dict[str, Dict] = {}
    
    async def connect(self, websocket: WebSocket):
        """接受WebSocket连接"""
        await websocket.accept()
        self.active_connections.append(websocket)
        
        connection_id = f"conn_{len(self.active_connections)}"
        self.connection_info[connection_id] = {
            "websocket": websocket,
            "connected_at": "now",
            "status": "active"
        }
        
        logger.info(f"WebSocket连接建立: {connection_id}")
        return connection_id
    
    def disconnect(self, websocket: WebSocket):
        """断开WebSocket连接"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            
            # 查找并移除连接信息
            to_remove = []
            for conn_id, info in self.connection_info.items():
                if info["websocket"] == websocket:
                    to_remove.append(conn_id)
            
            for conn_id in to_remove:
                del self.connection_info[conn_id]
                logger.info(f"WebSocket连接断开: {conn_id}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """发送个人消息"""
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"发送个人消息失败: {e}")
            self.disconnect(websocket)
    
    async def send_json(self, data: dict, websocket: WebSocket):
        """发送JSON消息"""
        try:
            await websocket.send_json(data)
        except Exception as e:
            logger.error(f"发送JSON消息失败: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: str):
        """广播消息给所有连接"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"广播消息失败: {e}")
                disconnected.append(connection)
        
        # 清理断开的连接
        for conn in disconnected:
            self.disconnect(conn)
    
    async def broadcast_json(self, data: dict):
        """广播JSON消息给所有连接"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(data)
            except Exception as e:
                logger.error(f"广播JSON消息失败: {e}")
                disconnected.append(connection)
        
        # 清理断开的连接
        for conn in disconnected:
            self.disconnect(conn)
    
    def get_connection_count(self) -> int:
        """获取连接数量"""
        return len(self.active_connections)
    
    def get_connection_info(self) -> Dict[str, Dict]:
        """获取连接信息"""
        return self.connection_info.copy()
