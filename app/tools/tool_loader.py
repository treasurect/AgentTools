import importlib
import pkgutil
from app.tools.tool_registry import ToolRegistry
from app.tools.decorators import get_tool_classes
from app.tools import implementations
from app.tools.tool_factory import ToolFactory


def discover_tools():
    path = implementations.__path__
    name = implementations.__name__
    for module_info in pkgutil.iter_modules(path):
        module_name = f"{name}.{module_info.name}"
        importlib.import_module(module_name)


def load_tools(**kwargs) -> ToolRegistry:
    """
        创建工具实例，并统一注册到 Registry
    """
    discover_tools()

    tool_classes = get_tool_classes()

    factory = ToolFactory()

    for name, tool_class in tool_classes.items():
        # if name == "get_user_info":
        #     factory.register(name, lambda cls=tool_class: cls(base_url=kwargs["base_url"]))
        # else:
        factory.register(name, lambda cls=tool_class: cls())

    registry = ToolRegistry()
    for name in factory.get_names():
        tool = factory.create(name)
        if tool.name != name:
            raise ValueError(f"工具注册名称不一致: {name} != {tool.name}")
        registry.register(tool)
    return registry
