from abc import ABC
import httpx
from pydantic import BaseModel, Field
from app.tools.decorators import register_tool

from app.tools.base_tool import BaseTool
from pythoncore import config


class getUserArgs(BaseModel):
    user_id: int = Field(
        ...,
        gt=0,
        description="用户ID，必须大于0"
    )


@register_tool("get_user_info")
class GetUserTool(BaseTool, ABC):
    def __init__(self):
        pass

    @property
    def name(self) -> str:
        return "get_user_info"

    @property
    def description(self) -> str:
        return "这是一个获取用户信息的工具"

    @property
    def args_schema(self) -> type[BaseModel]:
        return getUserArgs

    async def execute(self, **kwargs):
        token = kwargs.get("token")
        if not token:
            raise ValueError("缺少访问 token")
        url = f"{config.BASE_URL}/api/user/{kwargs['user_id']}"
        async with httpx.AsyncClient(
                headers={
                    "Authorization": f"Bearer {token}"
                },
                timeout=10
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
