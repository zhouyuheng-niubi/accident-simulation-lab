"""全局及核心配置区 (Core Configuration)"""
import os

# DeepSeek API
DEEPSEEK_API_KEY=<REDACTED_CREDENTIAL>s.getenv("DEEPSEEK_API_KEY", "<REDACTED_CREDENTIAL>")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# 服务配置
HOST = "0.0.0.0"
PORT = 8000
