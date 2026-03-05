"""
TTS服务基类
"""
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Optional


class TTSProvider(ABC):
    """TTS提供者基类"""

    @abstractmethod
    async def initialize(self) -> None:
        """初始化TTS服务"""
        pass

    @abstractmethod
    async def close(self) -> None:
        """关闭TTS服务"""
        pass

    @abstractmethod
    async def synthesize(self, text: str, voice: Optional[str] = None) -> bytes:
        """
        合成语音
        
        Args:
            text: 要合成的文本
            voice: 音色ID（可选）
            
        Returns:
            音频字节数据 (PCM格式)
        """
        pass

    @abstractmethod
    async def synthesize_stream(
        self, 
        text: str, 
        voice: Optional[str] = None
    ) -> AsyncGenerator[bytes, None]:
        """
        流式合成语音
        
        Args:
            text: 要合成的文本
            voice: 音色ID（可选）
            
        Yields:
            音频数据片段
        """
        pass
