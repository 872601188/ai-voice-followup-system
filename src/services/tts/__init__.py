"""
TTS工厂
"""
from src.core.config import settings
from src.services.tts.base import TTSProvider
from src.services.tts.edge_tts import EdgeTTS


async def get_tts_provider() -> TTSProvider:
    """获取TTS提供者实例"""
    provider_name = settings.TTS_PROVIDER.lower()
    
    if provider_name == "edge":
        provider = EdgeTTS()
    elif provider_name == "aliyun":
        from src.services.tts.aliyun_tts import AliyunTTS
        provider = AliyunTTS()
    else:
        raise ValueError(f"不支持的TTS提供者: {provider_name}")
    
    await provider.initialize()
    return provider
