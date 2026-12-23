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


class ErrorLLM:
    async def chatStream(self, messages, model_id, tools=None, options=None, token=""):
        yield {"type": "ERROR", "errorMessage": "unsupported image url"}


async def main():
    service = ChatService(None, FakeLLM(), FakeRegistry())
    events = []
    async for event in service._iter_stream_step([], "deepseek-flash"):
        events.append(event)

    assert events[0] == {"type": "CONTENT", "content": "你"}
    assert events[1] == {"type": "CONTENT", "content": "好"}
    assert events[2]["_result"]["content"] == "你好"

    error_service = ChatService(None, ErrorLLM(), FakeRegistry())
    try:
        async for _ in error_service._iter_stream_step([], "kimi-k3.1-pro"):
            pass
    except RuntimeError as exc:
        assert "unsupported image url" in str(exc)
    else:
        raise AssertionError("流式错误事件应抛出异常")

    print("stream test passed")


if __name__ == "__main__":
    asyncio.run(main())
