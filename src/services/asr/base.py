"""
ASR服务基类
"""
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Optional


class ASRProvider(ABC):
    """ASR提供者基类"""

    @abstractmethod
    async def initialize(self) -> None:
        """初始化ASR服务"""
        pass

    @abstractmethod
    async def close(self) -> None:
        """关闭ASR服务"""
        pass

    @abstractmethod
    async def transcribe(self, audio_data: bytes) -> str:
        """
        转录音频数据
        
        Args:
            audio_data: 音频字节数据 (PCM格式)
            
        Returns:
            转写文本
        """
        pass

    @abstractmethod
    async def transcribe_stream(self, audio_stream: AsyncGenerator[bytes, None]) -> AsyncGenerator[str, None]:
        """
        流式转录音频
        
        Args:
            audio_stream: 音频流生成器
            
        Yields:
            转写文本片段
        """
        pass

    @abstractmethod
    async def transcribe_file(self, file_path: str) -> str:
        """
        转录音频文件
        
        Args:
            file_path: 音频文件路径
            
        Returns:
            转写文本
        """
        pass
