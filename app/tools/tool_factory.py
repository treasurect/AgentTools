from typing import Callable
from app.tools.base_tool import BaseTool


class ToolFactory:
    """
    Tool 工厂

    负责创建 Tool 实例
    """

    def __init__(self):
        self.factories: dict[str, Callable[[], BaseTool]] = {}

    def register(self, name: str, factory: Callable[[], BaseTool]) -> None:
        if name in self.factories:
            raise ValueError(f"Tool {name} already exists")
        self.factories[name] = factory

    def create(self, name: str) -> BaseTool:
        factory = self.factories[name]
        if factory is None:
            raise KeyError(f"Tool {name} does not exist")
        return factory()

    def get_names(self) -> list[str]:
        return list(self.factories.keys())
