
from app.tools.tool_loader import load_tools


def test_tool_loader():

    registry = load_tools(
        base_url="http://localhost:8080"
    )

    print("工具名称：")
    print(registry.get_names())

    print("\n工具 Schema：")
    print(registry.get_schemas())


if __name__ == "__main__":
    test_tool_loader()
