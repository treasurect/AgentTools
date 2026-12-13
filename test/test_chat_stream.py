import asyncio

from app.services.chat_service import ChatService


class FakeLLM:
    async def chatStream(self, messages, model_id, tools=None, options=None, token=""):
        yield {"type": "CONTENT", "content": "你"}
        yield {"type": "CONTENT", "content": "好"}
        yield {"type": "USAGE", "usage": {"inputTokens": 10, "outputTokens": 2, "totalTokens": 12}}
        yield {"type": "COMPLETE", "finishReason": "stop"}


class FakeRegistry:
    def get_schemas(self):
        return []


async def main():
    service = ChatService(None, FakeLLM(), FakeRegistry())
    events = []
    async for event in service._iter_stream_step([], "deepseek-flash"):
        events.append(event)

    assert events[0] == {"type": "CONTENT", "content": "你"}
    assert events[1] == {"type": "CONTENT", "content": "好"}
    assert events[2]["_result"]["content"] == "你好"
    print("stream test passed")


if __name__ == "__main__":
    asyncio.run(main())
