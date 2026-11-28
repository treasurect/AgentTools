import json

from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.context_builder import ContextBuilder
from app.repositories import ConversationRepository, MessageRepository
from app.services.summary_service import SummaryService


class ChatService:

    system_prompt = "你是一个乐于助人的AI助手。"

    def __init__(self, llm, tool_registry):
        self.llm = llm
        self.tool_registry = tool_registry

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

    async def _save_message(self, db: AsyncSession, conversation_id: int, role: str, content: str, status: str = "COMPLETED", extra: dict | None = None):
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
        history = await message_repo.get_after_id(
            conversation.id,
            conversation.summary_upto_message_id or 0,
        )
        context_builder = ContextBuilder(self.system_prompt)
        return context_builder.build(conversation, history, message)

    async def _update_summary(self, db: AsyncSession, conversation):
        conversation_repo = ConversationRepository(db)
        message_repo = MessageRepository(db)
        summary_service = SummaryService(self.llm, conversation_repo, message_repo)
        return await summary_service.update_summary(conversation)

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

    async def _run_chat_loop(self, db: AsyncSession, conversation, messages: list[dict], model_id: str | None) -> str:
        working_messages = list(messages)

        while True:
            response = await self.llm.chat(
                messages=working_messages,
                model_id=model_id or "deepseek-flash",
                tools=self.tool_registry.get_schemas(),
            )

            content = response.get("content") or ""
            tool_calls = response.get("toolCalls") or []

            if not tool_calls:
                await self._save_message(db,conversation.id,"ASSISTANT",content)
                return content

            await self._save_message(db,conversation.id,"ASSISTANT",content,extra={"toolCalls": tool_calls})

            await self._append_assistant(working_messages, content, tool_calls)

            for tool_result in await self._execute_tools(tool_calls):
                await self._save_message(db,conversation.id,"TOOL",tool_result["result"],extra={"toolCallId": tool_result["id"]})

                await self._append_tool(working_messages,tool_result["id"],tool_result["result"])

    async def _stream_llm(self, messages: list[dict], model_id: str | None):
        content_parts = []
        tool_calls = {}
        usage = None
        finish_reason = None

        async for event in self.llm.chatStream(
            messages=messages,
            model_id=model_id or "deepseek-flash",
            tools=self.tool_registry.get_schemas(),
        ):
            event_type = event.get("type")

            if event_type == "CONTENT":
                text = event.get("content") or ""
                if text:
                    content_parts.append(text)
                    yield "content", text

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

        yield "done", {
            "content": "".join(content_parts),
            "toolCalls": built_tool_calls,
            "usage": usage,
            "finishReason": finish_reason,
        }

    @staticmethod
    def _sse_event(event: dict) -> str:
        return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    async def chat(self, db: AsyncSession, user_id: int, message: str, conversation_id: int | None = None, model_id: str | None = None) -> dict:
        conversation = await self._get_or_create_conversation(db, user_id, conversation_id)

        await self._save_message(db, conversation.id, "USER", message)

        conversation = await self._update_summary(db, conversation)

        messages = await self._build_messages(db, conversation, message)

        content = await self._run_chat_loop(db, conversation, messages, model_id)

        return {
            "conversationId": conversation.id,
            "content": content,
        }

    async def chat_stream(self, db: AsyncSession, user_id: int, message: str, conversation_id: int | None = None, model_id: str | None = None):
        conversation = await self._get_or_create_conversation(db, user_id, conversation_id)

        await self._save_message(db, conversation.id, "USER", message)

        conversation = await self._update_summary(db, conversation)

        messages = await self._build_messages(db, conversation, message)

        working_messages = list(messages)

        while True:
            response = None
            async for stream_item in self._stream_llm(working_messages, model_id):
                item_type, payload = stream_item
                if item_type == "content":
                    yield self._sse_event({
                        "type": "CONTENT",
                        "content": payload,
                    })
                else:
                    response = payload

            content = response.get("content") or ""
            tool_calls = response.get("toolCalls") or []

            if not tool_calls:
                await self._save_message(db,conversation.id,"ASSISTANT",content,)
                yield self._sse_event({
                    "type": "DONE",
                    "conversationId": conversation.id,
                    "content": content,
                })
                yield "data: [DONE]\n\n"
                return

            await self._save_message(
                db,
                conversation.id,
                "ASSISTANT",
                content,
                extra={"toolCalls": tool_calls},
            )

            await self._append_assistant(working_messages, content, tool_calls)

            for tool_result in await self._execute_tools(tool_calls):
                await self._save_message(
                    db,
                    conversation.id,
                    "TOOL",
                    tool_result["result"],
                    extra={"toolCallId": tool_result["id"]},
                )
                await self._append_tool(
                    working_messages,
                    tool_result["id"],
                    tool_result["result"],
                )
