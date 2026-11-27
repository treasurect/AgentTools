from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel


class BaseTool(ABC):

    @property
    @abstractmethod
    def name(self) -> str:
        """工具名称"""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """工具描述"""
        pass

    @property
    @abstractmethod
    def args_schema(self) -> type[BaseModel]:
        pass


    @abstractmethod
    async def execute(self, **kwargs) -> Any:
            """执行工具"""
            pass

    @property
    def parameters(self) -> dict:
        return self.args_schema.model_json_schema()