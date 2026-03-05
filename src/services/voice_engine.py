"""
语音引擎服务
集成ASR、LLM、TTS
"""
import asyncio
import base64
import io
import logging
from typing import AsyncGenerator, Callable, Optional

import numpy as np

from src.core.config import settings

logger = logging.getLogger(__name__)


class VoiceEngine:
    """语音引擎"""
    
    def __init__(self):
        self.asr_engine = None
        self.tts_engine = None
        self.llm_client = None
        self.is_initialized = False
        
    async def initialize(self):
        """初始化引擎"""
        logger.info("正在初始化语音引擎...")
        
        # 初始化ASR引擎
        if settings.ASR_PROVIDER == "whisper":
            from src.services.asr.whisper_asr import WhisperASR
            self.asr_engine = WhisperASR(model_size=settings.ASR_MODEL)
        else:
            from src.services.asr.aliyun_asr import AliyunASR
            self.asr_engine = AliyunASR()
        
        await self.asr_engine.initialize()
        
        # 初始化TTS引擎
        if settings.TTS_PROVIDER == "edge":
            from src.services.tts.edge_tts import EdgeTTSEngine
            self.tts_engine = EdgeTTSEngine(voice=settings.TTS_VOICE)
        else:
            from src.services.tts.aliyun_tts import AliyunTTSEngine
            self.tts_engine = AliyunTTSEngine()
        
        await self.tts_engine.initialize()
        
        # 初始化LLM客户端
        from src.services.llm.kimi_client import KimiClient
        self.llm_client = KimiClient(
            api_key=settings.KIMI_API_KEY,
            base_url=settings.KIMI_API_BASE,
            model=settings.KIMI_MODEL
        )
        
        self.is_initialized = True
        logger.info("语音引擎初始化完成")
    
    async def close(self):
        """关闭引擎"""
        if self.asr_engine:
            await self.asr_engine.close()
        if self.tts_engine:
            await self.tts_engine.close()
        logger.info("语音引擎已关闭")
    
    async def transcribe(
        self, 
        audio_data: bytes,
        sample_rate: int = 16000
    ) -> str:
        """
        语音识别
        
        Args:
            audio_data: PCM音频数据
            sample_rate: 采样率
            
        Returns:
            识别文本
        """
        return await self.asr_engine.transcribe(audio_data, sample_rate)
    
    async def synthesize(
        self, 
        text: str,
        voice: Optional[str] = None
    ) -> bytes:
        """
        语音合成
        
        Args:
            text: 待合成文本
            voice: 音色
            
        Returns:
            PCM音频数据
        """
        return await self.tts_engine.synthesize(text, voice)
    
    async def generate_response(
        self,
        messages: list,
        system_prompt: Optional[str] = None
    ) -> str:
        """
        生成AI回复
        
        Args:
            messages: 对话历史
            system_prompt: 系统提示词
            
        Returns:
            AI回复文本
        """
        return await self.llm_client.chat_completion(
            messages=messages,
            system_prompt=system_prompt
        )
    
    async def stream_response(
        self,
        messages: list,
        system_prompt: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        流式生成AI回复
        
        Args:
            messages: 对话历史
            system_prompt: 系统提示词
            
        Yields:
            流式回复文本片段
        """
        async for chunk in self.llm_client.stream_chat_completion(
            messages=messages,
            system_prompt=system_prompt
        ):
            yield chunk
    
    async def process_audio_stream(
        self,
        audio_stream: AsyncGenerator[bytes, None],
        callback: Callable[[str], None],
        sample_rate: int = 16000
    ):
        """
        处理音频流
        
        Args:
            audio_stream: 音频流生成器
            callback: 识别结果回调
            sample_rate: 采样率
        """
        buffer = b""
        chunk_size = sample_rate * 2 * 2  # 2秒音频 (16bit, 单声道)
        
        async for chunk in audio_stream:
            buffer += chunk
            
            # 积累足够数据后识别
            if len(buffer) >= chunk_size:
                # 异步识别，不阻塞流
                asyncio.create_task(
                    self._recognize_chunk(buffer[:chunk_size], callback)
                )
                buffer = buffer[chunk_size:]
        
        # 处理剩余数据
        if buffer:
            await self._recognize_chunk(buffer, callback)
    
    async def _recognize_chunk(
        self, 
        audio_data: bytes, 
        callback: Callable[[str], None]
    ):
        """识别音频块"""
        try:
            text = await self.transcribe(audio_data)
            if text.strip():
                callback(text)
        except Exception as e:
            logger.error(f"识别失败: {e}")
