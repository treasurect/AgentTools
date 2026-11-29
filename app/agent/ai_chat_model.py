import json

from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.context_builder import ContextBuilder
from app.db.conversation_repository import ConversationRepository
from app.db.message_repository import MessageRepository
from app.db.message_dto import AiMessage


class AiChatModel:
    system_prompt = "你是一个乐于助人的AI助手。"

    def __init__(self, llm, tool_registry):
        self.llm = llm
        self.tool_registry = tool_registry

    async def chat(self, db: AsyncSession, user_id: int, message: str, conversation_id: int | None = None,
                   model_id: str | None = None):
        conversation = await self._get_or_create_conversation(db, user_id, conversation_id)
        await self._save_message(db, conversation.id, "USER", message)

        conversation = await self._update_summary(db, conversation)
        messages = await self._build_messages(db, conversation, message)

        while True:
            response = await self.llm.chat(
                messages=messages,
                model_id=model_id or "deepseek-flash",
                tools=self.tool_registry.get_schemas(),
            )

            content = response.get("content") or ""
            tool_calls = response.get("toolCalls") or []

            if not tool_calls:
                await self._save_message(db, conversation.id, "ASSISTANT", content)
                return {
                    "conversationId": conversation.id,
                    "content": content,
                }

            await self._save_message(db, conversation.id, "ASSISTANT", content, extra={"toolCalls": tool_calls})
            await self._append_assistant(messages, content, tool_calls)

            for tool_result in await self._execute_tools(tool_calls):
                await self._save_message(db, conversation.id, "TOOL", tool_result["result"],
                                         extra={"toolCallId": tool_result["id"]}, )
                await self._append_tool(messages, tool_result["id"], tool_result["result"])

    async def chat_stream(self, db: AsyncSession, user_id: int, message: str, conversation_id: int | None = None,
                          model_id: str | None = None):
        conversation = await self._get_or_create_conversation(db, user_id, conversation_id)
        await self._save_message(db, conversation.id, "USER", message)

        conversation = await self._update_summary(db, conversation)
        messages = await self._build_messages(db, conversation, message)

        working_messages = list(messages)

        while True:
            response = await self._stream_llm(working_messages, model_id)
            content = response.get("content") or ""
            tool_calls = response.get("toolCalls") or []

            if not tool_calls:
                await self._save_message(db, conversation.id, "ASSISTANT", content)
                for part in response.get("content_parts") or []:
                    yield self._sse_event({
                        "type": "CONTENT",
                        "content": part,
                    })
                yield self._sse_event({
                    "type": "DONE",
                    "conversationId": conversation.id,
                    "content": content,
                })
                yield "data: [DONE]\n\n"
                return

            await self._save_message(db, conversation.id, "ASSISTANT", content, extra={"toolCalls": tool_calls})
            await self._append_assistant(working_messages, content, tool_calls)

            for tool_result in await self._execute_tools(tool_calls):
                await self._save_message(db, conversation.id, "TOOL", tool_result["result"],
                                         extra={"toolCallId": tool_result["id"]})
                await self._append_tool(working_messages, tool_result["id"], tool_result["result"])

    @staticmethod
    def _sse_event(event: dict) -> str:
        return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    async def _get_or_create_conversation(self, db: AsyncSession, user_id: int, conversation_id: int | None):
        conversation_repo = ConversationRepository(db)

        if conversation_id is not None:
            conversation = await conversation_repo.get_by_id(conversation_id, user_id)
            if conversation is None:
                raise ValueError("会话不存在")
            return conversation

        conversation = await conversation_repo.create(user_id)
        await db.commit()
        return conversation

    async def _save_message(self, db: AsyncSession, conversation_id: int, role: str, content: str,
                            status: str = "COMPLETED", extra: dict | None = None):
        message_repo = MessageRepository(db)
        message = await message_repo.create(
            conversation_id=conversation_id,
            role=role,
            content=content,
            status=status,
            extra=extra,
        )
        await ConversationRepository(db).touch(conversation_id)
        await db.commit()
        return message

    async def _build_messages(self, db: AsyncSession, conversation, message: str) -> list[dict]:
        message_repo = MessageRepository(db)
        messages = [{
            "role": "SYSTEM",
            "contents": [{
                "type": "TEXT",
                "text": self.system_prompt,
            }],
        }]

        if conversation.summary:
            messages.append({
                "role": "SYSTEM",
                "contents": [{
                    "type": "TEXT",
                    "text": f"以下是此前对话的摘要：\n{conversation.summary}",
                }],
            })

        history = await message_repo.get_after_id(
            conversation.id,
            conversation.summary_upto_message_id or 0,
        )
        for message in history:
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

    async def _update_summary(self, db: AsyncSession, conversation):
        conversation_repo = ConversationRepository(db)
        message_repo = MessageRepository(db)

        old_cursor = conversation.summary_upto_message_id or 0
        messages = await message_repo.get_after_id(conversation.id, old_cursor)

        messages = [
            message for message in messages
            if message.status.upper() == "COMPLETED"
        ]

        turns = [
            turn for turn in group_turns(messages)
            if is_complete_turn(turn)
        ]

        if len(turns) <= 2:
            return conversation

        old_turns = turns[:-2]
        summary_text = "\n\n".join(format_turn_text(turn) for turn in old_turns)

        prompt = (
            "请将以下对话整理成简洁、连续的会话摘要。\n"
            "保留用户目标、重要事实、已完成事项和待处理问题。\n"
            "不要编造信息。\n\n"
            f"原有摘要：{conversation.summary or '无'}\n\n"
            f"新增对话：\n{summary_text}"
        )

        response = await self.llm.chat(
            messages=[{
                "role": "USER",
                "contents": [{
                    "type": "TEXT",
                    "text": prompt,
                }],
            }]
        )

        new_summary = response.get("content") or ""
        if not new_summary:
            return conversation

        usage = response.get("usage") or {}
        summary_tokens = usage.get("completionTokens") or len(new_summary)
        new_cursor = last_message_id(old_turns[-1])

        await conversation_repo.update_summary(
            conversation_id=conversation.id,
            summary=new_summary,
            summary_tokens=summary_tokens,
            summary_upto_message_id=new_cursor,
            expected_upto_message_id=conversation.summary_upto_message_id,
        )

        conversation.summary = new_summary
        conversation.summary_tokens = summary_tokens
        conversation.summary_upto_message_id = new_cursor

        await db.commit()
        return conversation

    async def _append_assistant(self, messages: list[dict], content: str, tool_calls: list[dict]):
        messages.append({
            "role": "ASSISTANT",
            "contents": [{
                "type": "TEXT",
                "text": content or "",
            }],
            "toolCalls": tool_calls,
        })

    async def _append_tool(self, messages: list[dict], tool_call_id: str, content: str):
        messages.append({
            "role": "TOOL",
            "contents": [{
                "type": "TEXT",
                "text": content,
            }],
            "toolCallId": tool_call_id,
        })

    async def _execute_tools(self, tool_calls: list[dict]) -> list[dict]:
        results = []
        for tool_call in tool_calls:
            tool_id = tool_call.get("id")
            tool_name = tool_call.get("name")
            arguments = tool_call.get("arguments")
            if isinstance(arguments, str):
                arguments = json.loads(arguments or "{}")

            result = await self.tool_registry.execute(tool_name, **arguments)
            if not isinstance(result, str):
                result = json.dumps(result, ensure_ascii=False)

            results.append({
                "id": tool_id,
                "name": tool_name,
                "result": result,
            })
        return results

    async def _stream_llm(self, messages: list[dict], model_id: str | None) -> dict:
        content_parts = []
        tool_calls = {}
        usage = None
        finish_reason = None

        async for event in self.llm.chatStream(messages=messages, model_id=model_id,
                                               tools=self.tool_registry.get_schemas()):
            event_type = event.get("type")

            if event_type == "CONTENT":
                text = event.get("content") or ""
                if text:
                    content_parts.append(text)

            elif event_type == "TOOL_CALL":
                tool_call = event.get("toolCall") or {}
                index = tool_call.get("index", 0)
                item = tool_calls.setdefault(index, {
                    "id": None,
                    "type": None,
                    "name": None,
                    "arguments": "",
                })
                if tool_call.get("id"):
                    item["id"] = tool_call["id"]
                if tool_call.get("type"):
                    item["type"] = tool_call["type"]
                if tool_call.get("name"):
                    item["name"] = tool_call["name"]
                if tool_call.get("arguments"):
                    item["arguments"] += tool_call["arguments"]

            elif event_type == "USAGE":
                usage = event.get("usage")

            elif event_type == "COMPLETE":
                finish_reason = event.get("finishReason")

        built_tool_calls = []
        for index in sorted(tool_calls.keys()):
            item = tool_calls[index]
            built_tool_calls.append({
                "id": item["id"],
                "type": item["type"],
                "name": item["name"],
                "arguments": item["arguments"],
            })

        return {
            "content": "".join(content_parts),
            "content_parts": content_parts,
            "toolCalls": built_tool_calls,
            "usage": usage,
            "finishReason": finish_reason,
        }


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
