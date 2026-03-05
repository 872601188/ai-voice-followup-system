"""
Kimi API 客户端
支持流式响应
"""
import json
from typing import AsyncGenerator, Dict, List, Optional, Any

import httpx

from src.core.config import settings


class KimiClient:
    """Kimi API客户端"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.api_key = api_key or settings.KIMI_API_KEY
        self.base_url = base_url or settings.KIMI_API_BASE
        self.model = model or settings.KIMI_MODEL
        
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=60.0,
        )

    async def close(self):
        """关闭HTTP客户端"""
        await self.client.aclose()

    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """
        非流式对话
        
        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            stream: 是否流式输出
            
        Returns:
            API响应
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": stream,
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens

        response = await self.client.post(
            "/chat/completions",
            json=payload
        )
        response.raise_for_status()
        
        return response.json()

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """
        流式对话
        
        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            
        Yields:
            生成的文本片段
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens

        async with self.client.stream(
            "POST",
            "/chat/completions",
            json=payload
        ) as response:
            response.raise_for_status()
            
            async for line in response.aiter_lines():
                line = line.strip()
                if not line or line.startswith(":"):
                    continue
                
                if line.startswith("data: "):
                    data = line[6:]
                    
                    if data == "[DONE]":
                        break
                    
                    try:
                        chunk = json.loads(data)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue

    async def generate_dialog_response(
        self,
        system_prompt: str,
        conversation_history: List[Dict[str, str]],
        user_input: str,
        stream: bool = False,
    ) -> str:
        """
        生成对话回复
        
        Args:
            system_prompt: 系统提示词
            conversation_history: 对话历史
            user_input: 用户输入
            stream: 是否流式输出
            
        Returns:
            AI回复文本
        """
        messages = [
            {"role": "system", "content": system_prompt},
            *conversation_history,
            {"role": "user", "content": user_input}
        ]
        
        if stream:
            full_response = []
            async for chunk in self.chat_stream(messages):
                full_response.append(chunk)
            return "".join(full_response)
        else:
            response = await self.chat(messages, stream=False)
            return response["choices"][0]["message"]["content"]

    async def extract_information(
        self,
        text: str,
        extraction_schema: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        从文本中提取结构化信息
        
        Args:
            text: 要分析的文本
            extraction_schema: 提取模式定义
            
        Returns:
            提取的结构化数据
        """
        system_prompt = f"""你是一个信息提取助手。请从用户提供的对话文本中提取指定信息。
提取模式：{json.dumps(extraction_schema, ensure_ascii=False, indent=2)}

请严格按照JSON格式返回提取结果，不要包含其他内容。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"请从以下文本中提取信息：\n\n{text}"}
        ]
        
        response = await self.chat(messages, temperature=0.1, stream=False)
        result_text = response["choices"][0]["message"]["content"]
        
        # 尝试解析JSON
        try:
            # 清理可能的markdown代码块
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0]
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0]
            
            return json.loads(result_text.strip())
        except json.JSONDecodeError:
            # 如果解析失败，返回原始文本
            return {"raw_text": result_text, "error": "JSON解析失败"}

    async def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """
        情感分析
        
        Args:
            text: 要分析的文本
            
        Returns:
            情感分析结果
        """
        system_prompt = """你是一个情感分析助手。请分析用户提供的文本的情感倾向。
返回JSON格式：{"sentiment": "positive/negative/neutral", "confidence": 0-1, "keywords": ["关键词"]}
只返回JSON，不要其他内容。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text}
        ]
        
        response = await self.chat(messages, temperature=0.1, stream=False)
        result_text = response["choices"][0]["message"]["content"]
        
        try:
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0]
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0]
            
            return json.loads(result_text.strip())
        except json.JSONDecodeError:
            return {"sentiment": "unknown", "confidence": 0, "raw_text": result_text}
