from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
import uvicorn
import json
import asyncio
from typing import List, Dict, Any
import logging
from datetime import datetime

from app.core.config import settings
from app.api.v1.api import api_router
from app.core.database import engine, Base
from app.services.ai_service import AIService
from app.services.simulation_service import SimulationService
from app.services.websocket_manager import WebSocketManager

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# WebSocket连接管理器
websocket_manager = WebSocketManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时执行
    logger.info("正在启动事故模拟推演智能分析决策系统...")
    
    # 创建数据库表
    Base.metadata.create_all(bind=engine)
    
    # 初始化AI服务
    ai_service = AIService()
    app.state.ai_service = ai_service
    
    # 初始化模拟服务
    simulation_service = SimulationService()
    app.state.simulation_service = simulation_service
    
    logger.info("系统启动完成！")
    
    yield
    
    # 关闭时执行
    logger.info("正在关闭系统...")

# 创建FastAPI应用
app = FastAPI(
    title="事故模拟推演智能分析决策系统",
    description="基于AI大模型和数字孪生技术的智能化安全应急平台",
    version="1.0.0",
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境中应该设置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件服务
app.mount("/static", StaticFiles(directory="static"), name="static")

# API路由
app.include_router(api_router, prefix="/api/v1")

# WebSocket连接
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # 处理不同类型的消息
            if message["type"] == "simulation_start":
                await handle_simulation_start(websocket, message)
            elif message["type"] == "simulation_stop":
                await handle_simulation_stop(websocket, message)
            elif message["type"] == "ai_analysis":
                await handle_ai_analysis(websocket, message)
            else:
                await websocket.send_json({"type": "error", "message": "未知消息类型"})
                
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)

async def handle_simulation_start(websocket: WebSocket, message: Dict):
    """处理模拟开始"""
    try:
        scenario_data = message.get("data", {})
        
        # 发送开始状态
        await websocket.send_json({
            "type": "simulation_status",
            "status": "starting",
            "message": "正在初始化模拟场景..."
        })
        
        # 创建模拟
        simulation_id = await app.state.simulation_service.create_simulation(scenario_data)
        
        await websocket.send_json({
            "type": "simulation_status",
            "status": "running",
            "simulation_id": simulation_id,
            "message": "模拟已启动"
        })
        
        # 模拟数据推送
        await push_simulation_data(websocket, simulation_id)
        
    except Exception as e:
        logger.error(f"模拟启动失败: {e}")
        await websocket.send_json({
            "type": "error",
            "message": f"模拟启动失败: {str(e)}"
        })

async def handle_simulation_stop(websocket: WebSocket, message: Dict):
    """处理模拟停止"""
    try:
        simulation_id = message.get("simulation_id")
        await app.state.simulation_service.stop_simulation(simulation_id)
        
        await websocket.send_json({
            "type": "simulation_status",
            "status": "stopped",
            "message": "模拟已停止"
        })
        
    except Exception as e:
        logger.error(f"模拟停止失败: {e}")
        await websocket.send_json({
            "type": "error",
            "message": f"模拟停止失败: {str(e)}"
        })

async def handle_ai_analysis(websocket: WebSocket, message: Dict):
    """处理AI分析"""
    try:
        scenario_data = message.get("data", {})
        
        # 发送分析状态
        await websocket.send_json({
            "type": "ai_status",
            "status": "analyzing",
            "message": "正在进行AI智能分析..."
        })
        
        # 执行AI分析
        analysis_result = await app.state.ai_service.analyze_scenario(scenario_data)
        
        await websocket.send_json({
            "type": "ai_result",
            "status": "completed",
            "result": analysis_result
        })
        
    except Exception as e:
        logger.error(f"AI分析失败: {e}")
        await websocket.send_json({
            "type": "error",
            "message": f"AI分析失败: {str(e)}"
        })

async def push_simulation_data(websocket: WebSocket, simulation_id: str):
    """推送模拟数据"""
    try:
        while True:
            # 获取模拟数据
            sim_data = await app.state.simulation_service.get_simulation_data(simulation_id)
            
            if sim_data:
                await websocket.send_json({
                    "type": "simulation_data",
                    "data": sim_data
                })
            
            # 每100ms推送一次数据
            await asyncio.sleep(0.1)
            
    except Exception as e:
        logger.error(f"数据推送失败: {e}")

# 根路径重定向到前端
@app.get("/", response_class=HTMLResponse)
async def read_root():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>事故模拟推演智能分析决策系统</title>
        <meta http-equiv="refresh" content="0; url=/frontend">
    </head>
    <body>
        <h1>正在跳转到系统主页...</h1>
        <p>如果页面没有自动跳转，请点击 <a href="/frontend">这里</a></p>
    </body>
    </html>
    """

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "services": {
            "ai_service": "running",
            "simulation_service": "running",
            "database": "connected"
        }
    }

@app.get("/api/v1/system/info")
async def system_info():
    """系统信息"""
    return {
        "system_name": "事故模拟推演智能分析决策系统",
        "version": "1.0.0",
        "description": "基于AI大模型和数字孪生技术的智能化安全应急平台",
        "features": [
            "AI智能分析",
            "3D可视化推演",
            "实时风险评估",
            "应急决策支持",
            "培训演练系统"
        ],
        "tech_stack": {
            "backend": "FastAPI + Python",
            "frontend": "Vue.js + TypeScript",
            "ai": "DeepSeek + PyTorch",
            "3d": "Three.js + WebGL",
            "database": "PostgreSQL + Redis"
        }
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
