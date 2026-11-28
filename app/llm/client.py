import json

import httpx

from app.core import config
from app.core.token_manager import TokenManager


class LLMClient:
    def __init__(self):
        pass

    def _headers(self):
        return {
            "Authorization": f"Bearer {TokenManager.get_token()}",
            "Content-Type": "application/json",
        }

    def _req_data(self, model_id: str, messages: list, tools=None, options=None):
        data = {
            "modelId": model_id,
            "messages": messages,
        }
        if tools:
            data["tools"] = tools
        if options:
            data["options"] = options
        return data

    async def models(self):
        async with httpx.AsyncClient(timeout=config.REQUEST_TIMEOUT) as client:
            response = await client.post(
                f"{config.BASE_URL}/api/llm/models",
                headers=self._headers()
            )
            response.raise_for_status()
            return response.json()

    async def chat(self, messages: list, model_id: str = "deepseek-flash", tools=None, options=None) -> dict:
        req_data = self._req_data(model_id, messages, tools, options)
        print(f"request ================== {req_data}")
        async with httpx.AsyncClient(timeout=config.REQUEST_TIMEOUT) as client:
            response = await client.post(
                f"{config.BASE_URL}/api/llm/chat",
                headers=self._headers(),
                json=req_data
            )
            response.raise_for_status()
            data = response.json()
            print(f"response ================== {data}")
            return data

    async def chatStream(self, messages: list, model_id: str = "deepseek-flash", tools=None, options=None):
        req_data = self._req_data(model_id, messages, tools, options)
        print(f"request ================== {req_data}")
        async with httpx.AsyncClient(timeout=config.REQUEST_TIMEOUT).stream(
                "POST",
                f"{config.BASE_URL}/api/llm/chat/stream",
                headers=self._headers(),
                json=req_data,
                timeout=config.REQUEST_TIMEOUT
            ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if not data or data == "[DONE]":
                    continue
                yield json.loads(data)
