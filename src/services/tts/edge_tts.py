"""
Edge TTS 实现 - 使用微软Edge在线TTS服务
"""
import asyncio
from typing import AsyncGenerator, Optional

import edge_tts

from src.core.config import settings
from src.services.tts.base import TTSProvider


class EdgeTTS(TTSProvider):
    """微软Edge TTS实现"""

    # 中文音色列表
    CHINESE_VOICES = {
        "xiaoxiao": "zh-CN-XiaoxiaoNeural",      # 晓晓 - 女声，年轻
        "xiaoyi": "zh-CN-XiaoyiNeural",          # 晓伊 - 女声，儿童
        "yunjian": "zh-CN-YunjianNeural",        # 云健 - 男声，解说
        "yunxi": "zh-CN-YunxiNeural",            # 云希 - 男声，年轻
        "yunxia": "zh-CN-YunxiaNeural",          # 云夏 - 男声，儿童
        "yunyang": "zh-CN-YunyangNeural",        # 云扬 - 男声，新闻
        "liaoning": "zh-CN-liaoning-XiaobeiNeural",  # 晓北 - 东北话
        "shaanxi": "zh-CN-shaanxi-XiaoniNeural",     # 晓妮 - 陕西话
    }

    def __init__(self, default_voice: Optional[str] = None):
        self.default_voice = default_voice or settings.TTS_VOICE or "zh-CN-XiaoxiaoNeural"
        self.sample_rate = 24000
        self.communicate = None

    async def initialize(self) -> None:
        """初始化（Edge TTS不需要预初始化）"""
        pass

    async def close(self) -> None:
        """关闭资源"""
        pass

    def _get_voice_id(self, voice: Optional[str] = None) -> str:
        """获取音色ID"""
        voice = voice or self.default_voice
        # 如果是简称，转换为完整ID
        if voice in self.CHINESE_VOICES:
            return self.CHINESE_VOICES[voice]
        return voice

    async def synthesize(self, text: str, voice: Optional[str] = None) -> bytes:
        """
        合成语音
        
        Args:
            text: 要合成的文本
            voice: 音色ID（可选）
            
        Returns:
            MP3格式音频字节数据
        """
        voice_id = self._get_voice_id(voice)
        
        communicate = edge_tts.Communicate(text, voice_id)
        
        # 收集所有音频数据
        audio_chunks = []
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_chunks.append(chunk["data"])
        
        # 合并音频数据
        return b"".join(audio_chunks)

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
            MP3格式音频数据片段
        """
        voice_id = self._get_voice_id(voice)
        
        communicate = edge_tts.Communicate(text, voice_id)
        
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                yield chunk["data"]

    async def get_voices(self) -> list:
        """获取可用音色列表"""
        voices = await edge_tts.list_voices()
        # 筛选中文音色
        chinese_voices = [
            {
                "name": v["FriendlyName"],
                "id": v["ShortName"],
                "gender": v["Gender"],
                "locale": v["Locale"]
            }
            for v in voices
            if v["Locale"].startswith("zh")
        ]
        return chinese_voices
