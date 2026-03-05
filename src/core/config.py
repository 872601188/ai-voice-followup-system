"""
核心配置模块
"""
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置"""
    
    # 应用配置
    APP_NAME: str = "智能AI语音回访系统"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # CORS配置
    CORS_ORIGINS: List[str] = ["*"]
    
    # 数据库配置
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost/voice_followup"
    
    # Redis配置
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Kimi API配置
    KIMI_API_KEY: str = ""
    KIMI_API_BASE: str = "https://api.moonshot.cn/v1"
    KIMI_MODEL: str = "kimi-coding/k2p5"
    
    # ASR配置
    ASR_PROVIDER: str = "whisper"  # whisper / aliyun
    ASR_MODEL: str = "base"
    
    # TTS配置
    TTS_PROVIDER: str = "edge"  # edge / aliyun
    TTS_VOICE: str = "zh-CN-XiaoxiaoNeural"
    
    # 语音配置
    AUDIO_SAMPLE_RATE: int = 16000
    AUDIO_CHANNELS: int = 1
    AUDIO_FORMAT: str = "pcm"
    
    # 通话配置
    MAX_CALL_DURATION: int = 600  # 最大通话时长（秒）
    SILENCE_TIMEOUT: int = 10  # 静音超时（秒）
    
    # 文件存储配置
    STORAGE_TYPE: str = "local"  # local / minio / oss
    STORAGE_PATH: str = "./storage"
    
    # JWT配置
    JWT_SECRET: str = "your-secret-key"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24  # 24小时
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# 全局配置实例
settings = Settings()
