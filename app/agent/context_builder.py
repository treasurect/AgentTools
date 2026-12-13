import json

from app.models.message import Message
from app.models.session import AgentSession
from app.models.turn import Turn


class ContextBuilder:
    def __init__(self, system_prompt: str = "你是一个乐于助人的AI助手。"):
        self.system_prompt = system_prompt

    def build(
        self,
        session: AgentSession,
        recent_turns: list[Turn],
        recent_messages: list[Message],
        current_messages: list[dict],
    ) -> list[dict]:
        messages: list[dict] = [self._system_message(self.system_prompt)]

        if session.summary:
            messages.append(self._system_message(f"以下是此前对话的摘要：\n{session.summary}"))

        # important_text = self._build_important_info_text(recent_turns)
        # if important_text:
        #     messages.append(self._system_message(f"以下是近期重要信息：\n{important_text}"))

        for message in recent_messages:
            messages.append(self._message_to_llm(message))

        messages.append(self._user_message(current_messages))
        return messages

    def _build_important_info_text(self, turns: list[Turn]) -> str:
        chunks: list[str] = []
        for turn in turns:
            info = turn.important_info or {}
            if not info:
                continue
            text = json.dumps(info, ensure_ascii=False)
            chunks.append(f"Turn {turn.turn_index}: {text}")
        return "\n".join(chunks)

    def _message_to_llm(self, message: Message) -> dict:
        role = message.role.upper()
        content = message.content or {}

        if role == "TOOL":
            return {
                "role": role,
                "contents": [{"type": "TEXT", "text": self._stringify(content.get("result", ""))}],
                "toolCallId": content.get("tool_call_id"),
            }

        if role == "ASSISTANT" and content.get("tool_calls"):
            contents = []
            text = self._parts_to_text(content.get("parts", []))
            if text:
                contents.append({"type": "TEXT", "text": text})
            return {
                "role": role,
                "contents": contents,
                "toolCalls": content["tool_calls"],
            }

        if role == "USER":
            return {
                "role": role,
                "contents": self._parts_to_llm(content.get("parts", [])),
            }

        return {
            "role": role,
            "contents": [{"type": "TEXT", "text": self._parts_to_text(content.get("parts", []))}],
        }

    def _parts_to_llm(self, parts: list) -> list[dict]:
        contents: list[dict] = []
        for part in parts or []:
            if isinstance(part, str):
                contents.append({"type": "TEXT", "text": part})
                continue

            part_type = str(part.get("type", "text")).upper()
            if part_type == "TEXT":
                text = part.get("text", part.get("content", ""))
                contents.append({"type": "TEXT", "text": str(text)})
            elif part_type == "IMAGE_URL":
                image_url = part.get("imageUrl", part.get("image_url", part.get("content", "")))
                contents.append({"type": "IMAGE_URL", "imageUrl": str(image_url)})
        return contents

    def _parts_to_text(self, parts: list) -> str:
        texts: list[str] = []
        for part in parts or []:
            if isinstance(part, str):
                texts.append(part)
            elif isinstance(part, dict) and str(part.get("type", "text")).upper() == "TEXT":
                texts.append(str(part.get("text", part.get("content", ""))))
        return "\n".join(texts)

    def _stringify(self, value) -> str:
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=False)

    def _system_message(self, text: str) -> dict:
        return {"role": "SYSTEM", "contents": [{"type": "TEXT", "text": text}]}

    def _user_message(self, messages: list[dict]) -> dict:
        return {"role": "USER", "contents": self._parts_to_llm(messages)}
