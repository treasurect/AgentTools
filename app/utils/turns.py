from app.models.ai import AiMessage


def group_turns(messages: list[AiMessage]) -> list[list[AiMessage]]:
    """按 USER 消息切分对话轮次，TOOL/ASSISTANT 归入当前轮次。"""
    turns: list[list[AiMessage]] = []
    current: list[AiMessage] = []

    for message in messages:
        if message.role.upper() == "USER" and current:
            turns.append(current)
            current = []
        current.append(message)

    if current:
        turns.append(current)

    return turns


def is_complete_turn(turn: list[AiMessage]) -> bool:
    roles = {message.role.upper() for message in turn}
    return "USER" in roles and "ASSISTANT" in roles


def last_message_id(turn: list[AiMessage]) -> int:
    return max(message.id for message in turn)


def format_turn_text(turn: list[AiMessage]) -> str:
    lines: list[str] = []
    for message in turn:
        role = message.role.upper()
        content = message.content or ""
        if role == "USER":
            lines.append(f"用户：{content}")
        elif role == "ASSISTANT":
            lines.append(f"助手：{content}")
        elif role == "TOOL":
            lines.append(f"工具结果：{content}")
    return "\n".join(lines)


def turn_to_llm_messages(turn: list[AiMessage]) -> list[dict]:
    messages: list[dict] = []
    for message in turn:
        role = message.role.upper()
        llm_message = {
            "role": role,
            "contents": [{
                "type": "TEXT",
                "text": message.content or "",
            }],
        }

        if role == "ASSISTANT" and message.extra and "toolCalls" in message.extra:
            llm_message["toolCalls"] = message.extra["toolCalls"]

        if role == "TOOL" and message.extra and "toolCallId" in message.extra:
            llm_message["toolCallId"] = message.extra["toolCallId"]

        messages.append(llm_message)

    return messages
