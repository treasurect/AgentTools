
import asyncio
import os

from app.tools.tool_loader import load_tools


async def main():

    # 1. 加载所有工具
    registry = load_tools(
        base_url="https://api.treasurect.site"
    )

    user_info = await registry.execute("get_user_info", user_id=1)
    print(f"user_info -> {user_info}")

    weather = await registry.execute(
        "weather",
        city="青岛"
    )

    print(f"天气查询结果：\n{weather}")


if __name__ == "__main__":
    asyncio.run(main())
