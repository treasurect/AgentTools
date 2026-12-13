from pydantic import ValidationError

from app.agent.context_builder import ContextBuilder
from app.schemas.agent import AgentChatRequest
from app.services.chat_service import ChatService


class FakeMessage:
    def __init__(self, role: str, content: dict):
        self.role = role
        self.content = content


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


if __name__ == "__main__":
    test_agent_chat_request_accepts_multimodal_messages()
    test_agent_chat_request_rejects_legacy_message_field()
    test_agent_chat_request_validates_message_blocks()
    test_context_builder_maps_current_messages_to_llm()
    test_context_builder_maps_legacy_and_new_history_parts()
    test_context_builder_text_extraction_ignores_images()
    test_title_uses_first_text_or_image_fallback()
    print("chat messages tests passed")
