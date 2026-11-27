from abc import ABC
from typing import Literal, Any
from app.tools.decorators import register_tool
from pydantic import BaseModel, Field

from app.tools.base_tool import BaseTool


class CalculateArgs(BaseModel):
    a: float = Field(description="第一个操作数")
    b: float = Field(description="第二个操作数")
    operator: Literal["+", "-", "*", "/"] = Field(description="运算符，只允许 +、-、*、/")


@register_tool("calculate")
class calculateTool(BaseTool,ABC):
    @property
    def name(self) -> str:
        return "calculate"

    @property
    def description(self) -> str:
        return "执行两个浮点数之间的四则运算"

    @property
    def args_schema(self) -> type[BaseModel]:
        return CalculateArgs

    async def execute(self, **kwargs) -> float:
        a: float = kwargs["a"]
        b: float = kwargs["b"]
        operator: Literal["+", "-", "*", "/"] = kwargs["operator"]
        if operator == "+":
            return a + b
        elif operator == "-":
            return a - b
        elif operator == "*":
            return a * b
        elif operator == "/":
            if b == 0: raise ValueError("除数不能为零")
            return a / b
        else:
            raise ValueError(f"不支持的运算符: {operator}")
