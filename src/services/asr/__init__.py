"""
ASR工厂
"""
from src.core.config import settings
from src.services.asr.base import ASRProvider
from src.services.asr.whisper_asr import WhisperASR


async def get_asr_provider() -> ASRProvider:
    """获取ASR提供者实例"""
    provider_name = settings.ASR_PROVIDER.lower()
    
    if provider_name == "whisper":
        provider = WhisperASR()
    elif provider_name == "aliyun":
        from src.services.asr.aliyun_asr import AliyunASR
        provider = AliyunASR()
    else:
        raise ValueError(f"不支持的ASR提供者: {provider_name}")
    
    await provider.initialize()
    return provider
