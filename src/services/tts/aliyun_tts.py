"""
阿里云TTS实现（可选）
"""
import json
import time
from typing import AsyncGenerator, Optional

import httpx

from src.core.config import settings
from src.services.tts.base import TTSProvider


class AliyunTTS(TTSProvider):
    """阿里云语音合成服务实现"""

    # 中文音色列表
    CHINESE_VOICES = {
        "xiaoyun": "xiaoyun",      # 小云 - 标准女声
        "xiaogang": "xiaogang",    # 小刚 - 标准男声
        "ruoxi": "ruoxi",          # 若兮 - 温柔女声
        "sicheng": "sicheng",      # 思诚 - 标准男声
        "aiya": "aiya",            # 艾雅 - 严厉女声
        "aixia": "aixia",          # 艾夏 - 甜美女声
        "aimei": "aimei",          # 艾美 - 活泼女声
        "aiyu": "aiyu",            # 艾雨 - 成熟女声
        "aiyue": "aiyue",          # 艾悦 - 温柔女声
        "aijing": "aijing",        # 艾静 - 严厉女声
        "xiaomei": "xiaomei",      # 小美 - 甜美女声
        "aina": "aina",            # 艾娜 - 浙普女声
        "yina": "yina",            # 伊娜 - 浙普女声
        "sijing": "sijing",        # 思婧 - 严厉女声
        "sitong": "sitong",        # 思彤 - 儿童音
        "xiaobei": "xiaobei",      # 小北 - 东北话
        "xiaoni": "xiaoni",        # 晓妮 - 陕西话
        "aishuo": "aishuo",        # 艾硕 - 粤语男声
        "qingqing": "qingqing",    # 青青 - 台湾话女声
    }

    def __init__(
        self,
        app_key: Optional[str] = None,
        access_key_id: Optional[str] = None,
        access_key_secret: Optional[str] = None,
        default_voice: Optional[str] = None,
    ):
        self.app_key = app_key or settings.ALIYUN_APP_KEY
        self.access_key_id = access_key_id or settings.ALIYUN_ACCESS_KEY_ID
        self.access_key_secret = access_key_secret or settings.ALIYUN_ACCESS_KEY_SECRET
        self.default_voice = default_voice or settings.TTS_VOICE or "xiaoyun"
        
        self.token_url = "https://nls-meta.cn-shanghai.aliyuncs.com/pop/2019-02-28/tokens"
        self.api_url = "https://nls-gateway.cn-shanghai.aliyuncs.com/stream/v1/tts"
        self.token = None
        self.token_expire_time = 0
        self.sample_rate = 16000

    async def initialize(self) -> None:
        """初始化并获取Token"""
        await self._refresh_token()

    async def close(self) -> None:
        """关闭连接"""
        self.token = None

    async def _refresh_token(self) -> None:
        """刷新访问令牌"""
        import hmac
        import hashlib
        import base64

        # 构造签名
        timestamp = int(time.time() * 1000)
        string_to_sign = f"GET&%2F&{timestamp}"
        
        key = f"{self.access_key_secret}&"
        signature = base64.b64encode(
            hmac.new(
                key.encode(),
                string_to_sign.encode(),
                hashlib.sha1
            ).digest()
        ).decode()

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.token_url,
                headers={
                    "Content-Type": "application/json"
                },
                json={
                    "appkey": self.app_key,
                    "AccessKeyId": self.access_key_id,
                    "Signature": signature,
                    "SignatureMethod": "HMAC-SHA1",
                    "SignatureVersion": "1.0",
                    "SignatureNonce": str(timestamp),
                    "Timestamp": timestamp
                }
            )
            data = response.json()
            self.token = data.get("Token", {}).get("Id")
            self.token_expire_time = data.get("Token", {}).get("ExpireTime", 0)

    def _get_voice_id(self, voice: Optional[str] = None) -> str:
        """获取音色ID"""
        voice = voice or self.default_voice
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
            PCM格式音频字节数据
        """
        if not self.token or time.time() > self.token_expire_time - 60:
            await self._refresh_token()

        voice_id = self._get_voice_id(voice)
        
        headers = {
            "Content-Type": "application/json",
            "X-NLS-Token": self.token
        }
        
        payload = {
            "appkey": self.app_key,
            "text": text,
            "token": self.token,
            "format": "pcm",
            "sample_rate": self.sample_rate,
            "voice": voice_id,
            "volume": 50,
            "speech_rate": 0,
            "pitch_rate": 0
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=60.0
            )
            
            if response.status_code == 200:
                # 检查Content-Type判断是否为音频数据
                content_type = response.headers.get("Content-Type", "")
                if "audio" in content_type or "octet-stream" in content_type:
                    return response.content
                else:
                    # 可能是错误信息
                    error_data = response.json()
                    raise RuntimeError(f"TTS合成失败: {error_data}")
            else:
                raise RuntimeError(f"TTS请求失败: {response.status_code} - {response.text}")

    async def synthesize_stream(
        self, 
        text: str, 
        voice: Optional[str] = None
    ) -> AsyncGenerator[bytes, None]:
        """
        流式合成语音（阿里云TTS不支持真正的流式，这里模拟）
        
        Args:
            text: 要合成的文本
            voice: 音色ID（可选）
            
        Yields:
            PCM格式音频数据片段
        """
        # 阿里云TTS不支持流式，先完整合成再分段返回
        audio_data = await self.synthesize(text, voice)
        
        # 分段返回（每段约100ms的音频数据）
        chunk_size = self.sample_rate * 2 // 10  # 16bit = 2 bytes
        for i in range(0, len(audio_data), chunk_size):
            yield audio_data[i:i + chunk_size]
            await asyncio.sleep(0.01)
