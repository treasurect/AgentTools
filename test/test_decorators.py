
from app.tools.decorators import get_tool_classes

# 必须导入工具模块，才能触发类装饰器
from app.tools.implementations import calculate_tool
from app.tools.implementations import user_tool


def main():

    tool_classes = get_tool_classes()

    print("自动发现的工具：")

    for name, tool_class in tool_classes.items():

        print(
            f"工具名称: {name}, "
            f"工具类: {tool_class.__name__}"
        )


if __name__ == "__main__":
    main()
