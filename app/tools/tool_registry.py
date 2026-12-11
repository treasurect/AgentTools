from typing import Any

from app.tools.base_tool import BaseTool


class ToolRegistry:

    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool):
        """
        注册工具
        """

        if tool.name in self._tools:
            raise ValueError(
                f"工具已经注册: {tool.name}"
            )

        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool:
        """
        根据名称获取工具
        """

        if name not in self._tools:
            raise KeyError(
                f"找不到工具: {name}"
            )

        return self._tools[name]

    def get_all(self) -> list[BaseTool]:
        """
        获取所有工具
        """

        return list(self._tools.values())

    def get_names(self) -> list[str]:
        """
        获取所有工具名称
        """

        return list(self._tools.keys())

    def has(self, name: str) -> bool:
        """
        判断工具是否存在
        """

        return name in self._tools

    async def execute(self, name: str, token: str | None = None, **kwargs):
        """校验参数并执行工具"""

        tool = self.get(name)

        args = tool.args_schema.model_validate(kwargs)

        arguments = args.model_dump()

        return await tool.execute(**arguments, token=token)

    def get_schemas(self) -> list[dict[str, Any]]:
        """
        获取所有工具的 Function Calling Schema

        将 Python 工具定义转换成 LLM 可以识别的格式。
        """

        schemas = []

        for tool in self._tools.values():
            schemas.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters
                }
            })

        return schemas
