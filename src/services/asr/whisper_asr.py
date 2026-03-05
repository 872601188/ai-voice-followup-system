"""
Whisper ASR 实现
"""
import io
import tempfile
from typing import AsyncGenerator, Optional

import numpy as np
import soundfile as sf
import whisper

from src.core.config import settings
from src.services.asr.base import ASRProvider


class WhisperASR(ASRProvider):
    """OpenAI Whisper ASR实现"""

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.ASR_MODEL or "base"
        self.model = None
        self.sample_rate = 16000

    async def initialize(self) -> None:
        """加载Whisper模型"""
        print(f"正在加载Whisper模型: {self.model_name}")
        self.model = whisper.load_model(self.model_name)
        print("Whisper模型加载完成")

    async def close(self) -> None:
        """释放资源"""
        self.model = None

    async def transcribe(self, audio_data: bytes) -> str:
        """
        转录音频数据 (PCM16格式)
        
        Args:
            audio_data: PCM16音频字节数据
            
        Returns:
            转写文本
        """
        if self.model is None:
            raise RuntimeError("Whisper模型未初始化")

        # 将PCM16转换为numpy数组
        audio_np = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

        # 转写
        result = self.model.transcribe(
            audio_np,
            language="zh",
            fp16=False,
            initial_prompt="这是一段中文语音"
        )

        return result["text"].strip()

    async def transcribe_stream(self, audio_stream: AsyncGenerator[bytes, None]) -> AsyncGenerator[str, None]:
        """
        流式转写（Whisper不支持真正的流式，这里模拟分段处理）
        
        Args:
            audio_stream: 音频流生成器
            
        Yields:
            转写文本片段
        """
        buffer = bytearray()
        chunk_duration = 3  # 每3秒处理一次
        bytes_per_second = self.sample_rate * 2  # 16bit = 2 bytes

        async for chunk in audio_stream:
            buffer.extend(chunk)

            # 当缓冲区达到指定时长时处理
            if len(buffer) >= bytes_per_second * chunk_duration:
                audio_np = np.frombuffer(buffer, dtype=np.int16).astype(np.float32) / 32768.0
                result = self.model.transcribe(
                    audio_np,
                    language="zh",
                    fp16=False
                )
                text = result["text"].strip()
                if text:
                    yield text
                buffer = bytearray()

        # 处理剩余数据
        if len(buffer) > 0:
            audio_np = np.frombuffer(buffer, dtype=np.int16).astype(np.float32) / 32768.0
            result = self.model.transcribe(
                audio_np,
                language="zh",
                fp16=False
            )
            text = result["text"].strip()
            if text:
                yield text

    async def transcribe_file(self, file_path: str) -> str:
        """
        转录音频文件
        
        Args:
            file_path: 音频文件路径
            
        Returns:
            转写文本
        """
        if self.model is None:
            raise RuntimeError("Whisper模型未初始化")

        result = self.model.transcribe(
            file_path,
            language="zh",
            fp16=False,
            initial_prompt="这是一段中文语音"
        )

        return result["text"].strip()

    def _pcm_to_wav(self, pcm_data: bytes, sample_rate: int = 16000) -> bytes:
        """将PCM数据转换为WAV格式"""
        audio_np = np.frombuffer(pcm_data, dtype=np.int16).astype(np.float32) / 32768.0
        
        # 使用BytesIO创建内存中的WAV文件
        wav_buffer = io.BytesIO()
        sf.write(wav_buffer, audio_np, sample_rate, format='WAV')
        wav_buffer.seek(0)
        
        return wav_buffer.read()
