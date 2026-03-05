"""
阿里云ASR实现（可选）
"""
import json
import time
from typing import AsyncGenerator, Optional

import httpx

from src.core.config import settings
from src.services.asr.base import ASRProvider


class AliyunASR(ASRProvider):
    """阿里云语音识别服务实现"""

    def __init__(
        self,
        app_key: Optional[str] = None,
        access_key_id: Optional[str] = None,
        access_key_secret: Optional[str] = None,
    ):
        self.app_key = app_key or settings.ALIYUN_APP_KEY
        self.access_key_id = access_key_id or settings.ALIYUN_ACCESS_KEY_ID
        self.access_key_secret = access_key_secret or settings.ALIYUN_ACCESS_KEY_SECRET
        self.token_url = "https://nls-meta.cn-shanghai.aliyuncs.com/pop/2019-02-28/tokens"
        self.ws_url = "wss://nls-gateway.cn-shanghai.aliyuncs.com/ws/v1"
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

    async def transcribe(self, audio_data: bytes) -> str:
        """
        转录音频数据
        
        Args:
            audio_data: PCM16音频字节数据
            
        Returns:
            转写文本
        """
        import websockets

        if not self.token or time.time() > self.token_expire_time - 60:
            await self._refresh_token()

        ws_url = f"{self.ws_url}?token={self.token}"
        
        async with websockets.connect(ws_url) as websocket:
            # 发送开始指令
            start_cmd = {
                "header": {
                    "message_id": f"start_{int(time.time() * 1000)}",
                    "task_id": f"task_{int(time.time() * 1000)}",
                    "namespace": "SpeechTranscriber",
                    "name": "StartTranscription",
                    "appkey": self.app_key
                },
                "payload": {
                    "format": "pcm",
                    "sample_rate": self.sample_rate,
                    "enable_intermediate_result": False,
                    "enable_punctuation_prediction": True,
                    "enable_inverse_text_normalization": True
                }
            }
            await websocket.send(json.dumps(start_cmd))

            # 发送音频数据
            chunk_size = 3200  # 100ms @ 16kHz 16bit
            for i in range(0, len(audio_data), chunk_size):
                chunk = audio_data[i:i + chunk_size]
                await websocket.send(chunk)
                await asyncio.sleep(0.1)

            # 发送停止指令
            stop_cmd = {
                "header": {
                    "message_id": f"stop_{int(time.time() * 1000)}",
                    "task_id": start_cmd["header"]["task_id"],
                    "namespace": "SpeechTranscriber",
                    "name": "StopTranscription",
                    "appkey": self.app_key
                }
            }
            await websocket.send(json.dumps(stop_cmd))

            # 接收结果
            full_text = []
            async for message in websocket:
                data = json.loads(message)
                header = data.get("header", {})
                
                if header.get("name") == "TranscriptionResultChanged":
                    result = data.get("payload", {}).get("result", "")
                    if result:
                        full_text.append(result)
                elif header.get("name") == "TranscriptionCompleted":
                    result = data.get("payload", {}).get("result", "")
                    if result:
                        full_text.append(result)
                    break

            return " ".join(full_text)

    async def transcribe_stream(self, audio_stream: AsyncGenerator[bytes, None]) -> AsyncGenerator[str, None]:
        """
        流式转写
        
        Args:
            audio_stream: 音频流生成器
            
        Yields:
            转写文本片段
        """
        import websockets
        import asyncio

        if not self.token or time.time() > self.token_expire_time - 60:
            await self._refresh_token()

        ws_url = f"{self.ws_url}?token={self.token}"
        
        async with websockets.connect(ws_url) as websocket:
            # 发送开始指令
            start_cmd = {
                "header": {
                    "message_id": f"start_{int(time.time() * 1000)}",
                    "task_id": f"task_{int(time.time() * 1000)}",
                    "namespace": "SpeechTranscriber",
                    "name": "StartTranscription",
                    "appkey": self.app_key
                },
                "payload": {
                    "format": "pcm",
                    "sample_rate": self.sample_rate,
                    "enable_intermediate_result": True,
                    "enable_punctuation_prediction": True,
                    "enable_inverse_text_normalization": True
                }
            }
            await websocket.send(json.dumps(start_cmd))

            # 启动音频发送任务
            async def send_audio():
                async for chunk in audio_stream:
                    await websocket.send(chunk)
                # 发送停止指令
                stop_cmd = {
                    "header": {
                        "message_id": f"stop_{int(time.time() * 1000)}",
                        "task_id": start_cmd["header"]["task_id"],
                        "namespace": "SpeechTranscriber",
                        "name": "StopTranscription",
                        "appkey": self.app_key
                    }
                }
                await websocket.send(json.dumps(stop_cmd))

            # 启动接收任务
            async def receive_results():
                async for message in websocket:
                    data = json.loads(message)
                    header = data.get("header", {})
                    
                    if header.get("name") in ["TranscriptionResultChanged", "SentenceBegin"]:
                        result = data.get("payload", {}).get("result", "")
                        if result:
                            yield result
                    elif header.get("name") == "TranscriptionCompleted":
                        result = data.get("payload", {}).get("result", "")
                        if result:
                            yield result
                        break

            # 并发执行发送和接收
            send_task = asyncio.create_task(send_audio())
            async for text in receive_results():
                yield text
            
            await send_task

    async def transcribe_file(self, file_path: str) -> str:
        """
        转录音频文件
        
        Args:
            file_path: 音频文件路径
            
        Returns:
            转写文本
        """
        with open(file_path, "rb") as f:
            audio_data = f.read()
        return await self.transcribe(audio_data)
