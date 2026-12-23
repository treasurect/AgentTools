import asyncio

from pydantic import ValidationError

from app.agent.context_builder import ContextBuilder
from app.agent.llm_client import _parse_chat_response
from app.schemas.agent import AgentChatRequest
from app.services.chat_service import ChatService


class FakeMessage:
    def __init__(self, role: str, content: dict):
        self.role = role
        self.content = content


class FakeMessageRepository:
    def __init__(self):
        self.created = []

    async def get_by_turn(self, turn_id: str):
        return []

    async def create(self, **values):
        self.created.append(values)


class FakeTurn:
    id = "turn-1"
    session_id = "session-1"


def test_agent_chat_request_accepts_multimodal_messages():
    payload = {
        "project_id": "project-1",
        "session_id": "session-1",
        "messages": [
            {"type": "TEXT", "text": "你好"},
            {"type": "IMAGE_URL", "imageUrl": "https://example.com/a.png"},
        ],
        "model_id": "deepseek-flash",
    }
    request = AgentChatRequest.model_validate(payload)

    assert [message.model_dump() for message in request.messages] == [
        {"type": "TEXT", "text": "你好"},
        {"type": "IMAGE_URL", "imageUrl": "https://example.com/a.png"},
    ]


def test_agent_chat_request_rejects_legacy_message_field():
    try:
        AgentChatRequest.model_validate({
            "project_id": "project-1",
            "message": "旧字段",
            "messages": [{"type": "TEXT", "text": "你好"}],
        })
    except ValidationError as exc:
        assert any("message" in str(error) for error in exc.errors())
    else:
        raise AssertionError("旧 message 字段应被拒绝")


def test_agent_chat_request_validates_message_blocks():
    for messages in [
        [{"type": "TEXT"}],
        [{"type": "IMAGE", "imageUrl": "https://example.com/a.png"}],
        [{"type": "IMAGE"}],
        [{"type": "AUDIO", "text": "你好"}],
        [],
    ]:
        try:
            AgentChatRequest.model_validate({
                "project_id": "project-1",
                "messages": messages,
            })
        except ValidationError:
            pass
        else:
            raise AssertionError(f"非法 messages 应被拒绝: {messages}")


def test_context_builder_maps_current_messages_to_llm():
    builder = ContextBuilder()
    result = builder._user_message([
        {"type": "TEXT", "text": "你好"},
        {"type": "IMAGE_URL", "imageUrl": "https://example.com/a.png"},
    ])

    assert result == {
        "role": "USER",
        "contents": [
            {"type": "TEXT", "text": "你好"},
            {"type": "IMAGE_URL", "imageUrl": "https://example.com/a.png"},
        ],
    }


def test_context_builder_maps_legacy_and_new_history_parts():
    builder = ContextBuilder()

    legacy = builder._message_to_llm(FakeMessage(
        role="user",
        content={"parts": [{"type": "text", "text": "旧消息"}]},
    ))
    current = builder._message_to_llm(FakeMessage(
        role="user",
        content={"parts": [{"type": "IMAGE_URL", "imageUrl": "https://example.com/b.png"}]},
    ))

    assert legacy["contents"] == [{"type": "TEXT", "text": "旧消息"}]
    assert current["contents"] == [{"type": "IMAGE_URL", "imageUrl": "https://example.com/b.png"}]


def test_context_builder_text_extraction_ignores_images():
    builder = ContextBuilder()
    text = builder._parts_to_text([
        {"type": "TEXT", "text": "看图"},
        {"type": "IMAGE_URL", "imageUrl": "https://example.com/c.png"},
    ])
    assert text == "看图"


def test_title_uses_first_text_or_image_fallback():
    service = ChatService.__new__(ChatService)

    assert service._title_from_messages([
        {"type": "IMAGE_URL", "imageUrl": "https://example.com/a.png"},
        {"type": "TEXT", "text": "你好"},
    ]) == "你好"
    assert service._title_from_messages([
        {"type": "IMAGE_URL", "imageUrl": "https://example.com/a.png"},
    ]) == "[图片]"


def test_llm_response_rejects_business_error_envelope():
    try:
        _parse_chat_response({
            "code": 502,
            "msg": "模型请求失败：unsupported image url",
            "data": None,
        })
    except RuntimeError as exc:
        assert "unsupported image url" in str(exc)
    else:
        raise AssertionError("业务错误响应应被拒绝")


def test_llm_response_rejects_empty_answer():
    try:
        _parse_chat_response({"content": "  ", "toolCalls": []})
    except RuntimeError as exc:
        assert "未返回回答内容" in str(exc)
    else:
        raise AssertionError("空回答应被拒绝")


def test_llm_response_allows_tool_calls_with_empty_content():
    payload = _parse_chat_response({
        "content": "",
        "toolCalls": [{"id": "call-1", "name": "lookup"}],
    })

    assert payload["toolCalls"][0]["id"] == "call-1"


def test_chat_service_saves_failed_assistant_message():
    service = ChatService.__new__(ChatService)
    service.message_repo = FakeMessageRepository()

    asyncio.run(service._save_assistant_failure(FakeTurn(), "模型未返回回答内容"))

    created = service.message_repo.created[0]
    assert created["role"] == "assistant"
    assert created["status"] == "failed"
    assert created["error_message"] == "模型未返回回答内容"
    assert created["content"] == {
        "parts": [{"type": "text", "text": "AI 回复失败：模型未返回回答内容"}]
    }


if __name__ == "__main__":
    test_agent_chat_request_accepts_multimodal_messages()
    test_agent_chat_request_rejects_legacy_message_field()
    test_agent_chat_request_validates_message_blocks()
    test_context_builder_maps_current_messages_to_llm()
    test_context_builder_maps_legacy_and_new_history_parts()
    test_context_builder_text_extraction_ignores_images()
    test_title_uses_first_text_or_image_fallback()
    test_llm_response_rejects_business_error_envelope()
    test_llm_response_rejects_empty_answer()
    test_llm_response_allows_tool_calls_with_empty_content()
    test_chat_service_saves_failed_assistant_message()
    print("chat messages tests passed")
