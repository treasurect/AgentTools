import httpx
from app.core import config
from app.core.token_manager import TokenManager


class LLMClient:
    def __init__(self):
        pass

    async def chat(self, messages: list, tools=None) -> str:
        async with httpx.AsyncClient(timeout=config.REQUEST_TIMEOUT) as client:
            req_data = {
                "modelId": "deepseek-flash",
                "messages": messages,
                "tools": tools,
            }
            print(f"req_data: {req_data}")
            response = await client.post(
                f"{config.BASE_URL}/api/llm/chat",
                headers={
                    "Authorization": f"Bearer {TokenManager.get_token()}",
                    "Content-Type": "application/json"
                },
                json=req_data
            )
            response.raise_for_status()
            data = response.json()
            print(f"response: {data}")
            return data
