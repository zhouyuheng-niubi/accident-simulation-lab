#!/usr/bin/env python3
"""事故模拟推演智能分析决策系统 - 一键启动入口"""
import uvicorn
import socket
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.api.simulation import router as sim_router
from app.api.ai_analysis import router as ai_router
from app.api.environment_api import router as environment_router
import os, logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("server")

app = FastAPI(title="事故模拟推演智能分析决策系统", version="1.0.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

# 注册API路由
app.include_router(sim_router)
app.include_router(ai_router)
app.include_router(environment_router)

# 静态文件
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/api/settings/devices")
async def mock_devices():
    """Mock endpoint to suppress 404 errors from other user browser tabs polling this port"""
    return []


def get_local_ip():
    return "10.0.0.1"


if __name__ == "__main__":
    ip = get_local_ip()
    port = 8000
    print("\n" + "=" * 60)
    print("  事故模拟推演智能分析决策系统 v1.0")
    print("=" * 60)
    print(f"  本机访问:   http://127.0.0.1:{port}")
    print(f"  局域网访问: http://{ip}:{port}")
    print("=" * 60 + "\n")
    uvicorn.run(app, host="0.0.0.0", port=port)
