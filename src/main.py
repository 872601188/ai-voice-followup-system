"""
智能AI语音回访系统 - 主入口
"""
import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api import router as api_router
from src.core.config import settings
from src.core.database import init_db
from src.services.voice_engine import VoiceEngine

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    logger.info("正在初始化系统...")
    await init_db()
    app.state.voice_engine = VoiceEngine()
    await app.state.voice_engine.initialize()
    logger.info("系统初始化完成")
    
    yield
    
    # 关闭时清理
    logger.info("正在关闭系统...")
    await app.state.voice_engine.close()
    logger.info("系统已关闭")


# 创建FastAPI应用
app = FastAPI(
    title="智能AI语音回访系统",
    description="基于多模态大模型的智能语音回访平台",
    version="1.0.0",
    lifespan=lifespan
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(api_router, prefix="/api/v1")


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": "智能AI语音回访系统",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "services": {
            "api": "up",
            "database": "up",
            "voice_engine": "up"
        }
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        workers=1 if settings.DEBUG else 4
    )
