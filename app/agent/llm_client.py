import json

import httpx

from pythoncore import config


def _parse_chat_response(payload) -> dict:
    if not isinstance(payload, dict):
        raise RuntimeError("LLM 返回数据格式错误")

    if "code" in payload:
        code = payload.get("code")
        if code != 200:
            raise RuntimeError(payload.get("msg") or f"LLM 请求失败：{code}")
        data = payload.get("data")
        if not isinstance(data, dict):
            raise RuntimeError("LLM 返回数据格式错误")
        payload = data

    content = payload.get("content")
    tool_calls = payload.get("toolCalls") or []
    if (not isinstance(content, str) or not content.strip()) and not tool_calls:
        raise RuntimeError("LLM 未返回回答内容")
    return payload


class LLMClient:
    def __init__(self):
        pass

    def _headers(self, token: str):
        return {
            "Authorization": f"Bearer {token}",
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

    async def models(self, token: str):
        async with httpx.AsyncClient(timeout=config.REQUEST_TIMEOUT) as client:
            response = await client.post(
                f"{config.BASE_URL}/api/llm/models",
                headers=self._headers(token)
            )
            response.raise_for_status()
            return response.json()

    async def chat(self, messages: list, model_id: str = config.DEFAULT_MODEL, tools=None, options=None, token: str = "") -> dict:
        async with httpx.AsyncClient(timeout=config.REQUEST_TIMEOUT) as client:
            response = await client.post(
                f"{config.BASE_URL}/api/llm/chat",
                headers=self._headers(token),
                json=self._req_data(model_id, messages, tools, options)
            )
            response.raise_for_status()
            return _parse_chat_response(response.json())

    async def chatStream(self, messages: list, model_id: str = config.DEFAULT_MODEL, tools=None, options=None, token: str = ""):
        async with httpx.AsyncClient(timeout=config.REQUEST_TIMEOUT).stream(
                "POST",
                f"{config.BASE_URL}/api/llm/chat/stream",
                headers=self._headers(token),
                json=self._req_data(model_id, messages, tools, options),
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
