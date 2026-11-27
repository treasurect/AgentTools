from pydantic import BaseModel
from app.tools.base_tool import BaseTool

TOOL_CLASSES: dict[str, type[BaseModel]] = {}


def register_tool(name: str):
    """
        工具类注册装饰器

        根据工具名称，将工具类保存到 TOOL_CLASSES。
        """

    def decorator(cls: type[BaseModel]) -> type[BaseModel]:
        if not issubclass(cls, BaseTool): raise TypeError(f"{name} must be a subclass of BaseTool")
        if name in TOOL_CLASSES: raise TypeError(f"{name} already exists")
        TOOL_CLASSES[name] = cls
        return cls

    return decorator

def get_tool_classes() -> dict[str, type[BaseModel]]:
        return TOOL_CLASSES.copy()
