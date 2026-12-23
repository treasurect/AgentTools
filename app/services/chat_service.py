import json
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.context_builder import ContextBuilder
from app.agent.memory_manager import MemoryManager
from pythoncore.error_code import ErrorCode
from pythoncore.exceptions import AgentExecutionError, NotFoundError
from app.repositories.message_repository import MessageRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.session_repository import SessionRepository
from app.repositories.turn_repository import TurnRepository
from pythoncore.config import DEFAULT_MODEL, RECENT_TURNS


class ChatService:
    def __init__(self, db: AsyncSession, llm, tool_registry, system_prompt: str | None = None, token: str = "", options: dict | None = None):
        self.db = db
        self.llm = llm
        self.tool_registry = tool_registry
        self.token = token
        self.options = options
        self.context_builder = ContextBuilder(system_prompt or "你是一个乐于助人的AI助手。")
        self.memory_manager = MemoryManager(llm, token=token)
        self.project_repo = ProjectRepository(db)
        self.session_repo = SessionRepository(db)
        self.turn_repo = TurnRepository(db)
        self.message_repo = MessageRepository(db)

    async def chat(self, project_id: str, messages: list[dict], session_id: str | None = None, model_id: str | None = None):
        project, session, turn, model_id = await self._prepare_chat(project_id, messages, session_id, model_id)
        context = await self._build_context(session, messages)
        working_messages = list(context)

        try:
            while True:
                response = await self.llm.chat(
                    messages=working_messages,
                    model_id=model_id,
                    tools=self.tool_registry.get_schemas(),
                    token=self.token,
                    options=self.options
                )
                content = response.get("content") or ""
                tool_calls = response.get("toolCalls") or []
                self._apply_usage(turn, response.get("usage") or {})

                if not tool_calls:
                    if not content.strip():
                        raise AgentExecutionError("模型未返回回答内容")
                    sequence = await self._next_sequence(turn.id)
                    await self._save_assistant_text(turn, content, sequence)
                    await self.turn_repo.update(
                        turn.id,
                        status="completed",
                        completed_at=datetime.utcnow(),
                    )
                    await self._finish_session(session.id, messages)
                    await self.db.commit()
                    await self.memory_manager.maybe_update_summary(self.db, session.id)
                    return {
                        "project_id": project.id,
                        "session_id": session.id,
                        "turn_id": turn.id,
                        "content": content,
                    }

                sequence = await self._next_sequence(turn.id)
                await self._save_assistant_tool_calls(turn, content, tool_calls, sequence)
                working_messages.append(self._assistant_tool_calls_message(content, tool_calls))

                for result in await self._execute_tools(tool_calls):
                    sequence = await self._next_sequence(turn.id)
                    await self._save_tool_result(turn, result, sequence)
                    working_messages.append(self._tool_message(result))

        except Exception as exc:
            error_message = self._error_message(exc)
            await self._save_assistant_failure(turn, error_message)
            await self.turn_repo.mark_failed(turn.id, error_message)
            await self.db.commit()
            raise AgentExecutionError(ErrorCode.INTERNAL_ERROR.message) from exc

    async def chat_stream(self, project_id: str, messages: list[dict], session_id: str | None = None, model_id: str | None = None):
        project, session, turn, model_id = await self._prepare_chat(project_id, messages, session_id, model_id)
        context = await self._build_context(session, messages)
        working_messages = list(context)

        try:
            while True:
                response = None
                async for event in self._iter_stream_step(working_messages, model_id):
                    if event.get("_result"):
                        response = event["_result"]
                    else:
                        yield event
                if response is None:
                    raise AgentExecutionError("流式响应未返回结果")
                content = response.get("content") or ""
                tool_calls = response.get("toolCalls") or []
                self._apply_usage(turn, response.get("usage") or {})

                if not tool_calls:
                    if not content.strip():
                        raise AgentExecutionError("模型未返回回答内容")
                    sequence = await self._next_sequence(turn.id)
                    await self._save_assistant_text(turn, content, sequence)
                    await self.turn_repo.update(
                        turn.id,
                        status="completed",
                        completed_at=datetime.utcnow(),
                    )
                    await self._finish_session(session.id, messages)
                    await self.db.commit()
                    await self.memory_manager.maybe_update_summary(self.db, session.id)
                    yield {
                        "type": "DONE",
                        "project_id": project.id,
                        "session_id": session.id,
                        "turn_id": turn.id,
                        "content": content,
                    }
                    return

                sequence = await self._next_sequence(turn.id)
                await self._save_assistant_tool_calls(turn, content, tool_calls, sequence)
                working_messages.append(self._assistant_tool_calls_message(content, tool_calls))
                yield {"type": "TOOL_CALL", "toolCalls": tool_calls}

                for result in await self._execute_tools(tool_calls):
                    sequence = await self._next_sequence(turn.id)
                    await self._save_tool_result(turn, result, sequence)
                    working_messages.append(self._tool_message(result))
                    yield {"type": "TOOL_RESULT", "result": result}

        except Exception as exc:
            error_message = self._error_message(exc)
            await self._save_assistant_failure(turn, error_message)
            await self.turn_repo.mark_failed(turn.id, error_message)
            await self.db.commit()
            yield {
                "type": "ERROR",
                "message": error_message,
                "content": self._failure_text(error_message),
            }

    async def _prepare_chat(self, project_id: str, messages: list[dict], session_id: str | None, model_id: str | None):
        project = await self.project_repo.get_by_id(project_id)
        if project is None:
            raise NotFoundError(ErrorCode.NOT_FOUND.message)

        if session_id is None:
            session = await self.session_repo.create(project_id=project_id, title="新会话")
            await self.db.commit()
            session = await self.session_repo.get_by_id(session.id)
        else:
            session = await self.session_repo.get_by_id(session_id)
            if session is None or session.project_id != project_id:
                raise NotFoundError(ErrorCode.NOT_FOUND.message)

        session = await self.session_repo.lock_by_id(session.id)
        if session is None:
            raise NotFoundError(ErrorCode.NOT_FOUND.message)

        final_model_id = model_id or session.model_id or DEFAULT_MODEL
        turn_index = await self.turn_repo.get_next_turn_index(session.id)
        turn = await self.turn_repo.create(session.id, turn_index, final_model_id)
        await self._save_user_message(turn, messages, sequence=1)
        await self.db.commit()
        return project, session, turn, final_model_id

    async def _build_context(self, session, messages: list[dict]):
        recent_turns = await self.turn_repo.get_completed_after(
            session.id,
            after_turn_id=session.summary_upto_turn_id,
            limit=RECENT_TURNS,
        )
        recent_messages = await self.message_repo.get_by_turns([turn.id for turn in recent_turns])
        return self.context_builder.build(session, recent_turns, recent_messages, messages)

    async def _save_user_message(self, turn, messages: list[dict], sequence: int):
        has_image = any(message.get("type") == "IMAGE_URL" for message in messages)
        await self.message_repo.create(
            turn_id=turn.id,
            session_id=turn.session_id,
            role="user",
            content={"parts": messages},
            message_type="multimodal" if has_image else "text",
            sequence=sequence,
            status="completed",
        )

    async def _save_assistant_text(self, turn, content: str, sequence: int):
        await self.message_repo.create(
            turn_id=turn.id,
            session_id=turn.session_id,
            role="assistant",
            content={"parts": [{"type": "text", "text": content}]},
            message_type="text",
            sequence=sequence,
            status="completed",
        )

    async def _save_assistant_failure(self, turn, error_message: str):
        sequence = await self._next_sequence(turn.id)
        await self.message_repo.create(
            turn_id=turn.id,
            session_id=turn.session_id,
            role="assistant",
            content={"parts": [{"type": "text", "text": self._failure_text(error_message)}]},
            message_type="text",
            sequence=sequence,
            status="failed",
            error_message=error_message,
        )

    def _error_message(self, exc: Exception) -> str:
        return str(exc).strip() or ErrorCode.INTERNAL_ERROR.message

    def _failure_text(self, error_message: str) -> str:
        if error_message.startswith("AI 回复失败"):
            return error_message
        return f"AI 回复失败：{error_message}"

    async def _save_assistant_tool_calls(self, turn, content: str, tool_calls: list, sequence: int):
        message_content: dict = {"tool_calls": tool_calls}
        if content:
            message_content["parts"] = [{"type": "text", "text": content}]

        await self.message_repo.create(
            turn_id=turn.id,
            session_id=turn.session_id,
            role="assistant",
            content=message_content,
            message_type="tool_call",
            sequence=sequence,
            status="completed",
        )

    async def _save_tool_result(self, turn, result: dict, sequence: int):
        await self.message_repo.create(
            turn_id=turn.id,
            session_id=turn.session_id,
            role="tool",
            content=result,
            message_type="tool_result",
            sequence=sequence,
            status="completed",
        )

    async def _next_sequence(self, turn_id: str) -> int:
        messages = await self.message_repo.get_by_turn(turn_id)
        return len(messages) + 1

    async def _finish_session(self, session_id: str, messages: list[dict]) -> None:
        await self.session_repo.touch(session_id)
        session = await self.session_repo.get_by_id(session_id)
        if session is not None and session.title == "新会话":
            title = self._title_from_messages(messages)
            await self.session_repo.update(session_id, title=title)

    def _title_from_messages(self, messages: list[dict]) -> str:
        for message in messages:
            if message.get("type") == "TEXT" and message.get("text"):
                return str(message["text"])[:50]
        return "[图片]"

    async def _execute_tools(self, tool_calls: list[dict]) -> list[dict]:
        results: list[dict] = []
        for tool_call in tool_calls:
            tool_id = tool_call.get("id")
            tool_name = tool_call.get("name")
            arguments = tool_call.get("arguments") or {}
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    arguments = {}

            result = await self.tool_registry.execute(tool_name, token=self.token, **arguments)
            if not isinstance(result, str):
                result = json.dumps(result, ensure_ascii=False)
            results.append({
                "tool_call_id": tool_id,
                "result": result,
            })
        return results

    async def _iter_stream_step(self, messages: list, model_id: str):
        content_parts: list[str] = []
        tool_calls: dict[int, dict] = {}
        usage = None
        finish_reason = None

        async for event in self.llm.chatStream(
            messages=messages,
            model_id=model_id,
            tools=self.tool_registry.get_schemas(),
            token=self.token,
            options=self.options
        ):
            event_type = event.get("type")
            if event_type == "CONTENT":
                text = event.get("content") or ""
                if text:
                    content_parts.append(text)
                    yield {"type": "CONTENT", "content": text}
            elif event_type == "TOOL_CALL":
                tool_call = event.get("toolCall") or {}
                index = tool_call.get("index", 0)
                item = tool_calls.setdefault(index, {
                    "id": None,
                    "name": None,
                    "arguments": "",
                })
                if tool_call.get("id"):
                    item["id"] = tool_call["id"]
                if tool_call.get("name"):
                    item["name"] = tool_call["name"]
                if tool_call.get("arguments"):
                    item["arguments"] += tool_call["arguments"]
            elif event_type == "USAGE":
                usage = event.get("usage")
            elif event_type == "COMPLETE":
                finish_reason = event.get("finishReason")
            elif event_type == "ERROR":
                raise RuntimeError(
                    event.get("errorMessage")
                    or event.get("message")
                    or "LLM 流式请求失败"
                )

        built_tool_calls = []
        for index in sorted(tool_calls.keys()):
            item = tool_calls[index]
            built_tool_calls.append({
                "id": item["id"],
                "name": item["name"],
                "arguments": item["arguments"],
            })

        yield {
            "_result": {
                "content": "".join(content_parts),
                "toolCalls": built_tool_calls,
                "usage": usage,
                "finishReason": finish_reason,
            }
        }

    def _apply_usage(self, turn, usage: dict) -> None:
        if not isinstance(usage, dict):
            return
        input_tokens = usage.get("inputTokens") or usage.get("promptTokens") or 0
        output_tokens = usage.get("outputTokens") or usage.get("completionTokens") or 0
        total_tokens = usage.get("totalTokens") or (int(input_tokens) + int(output_tokens))
        turn.input_tokens = int(turn.input_tokens or 0) + int(input_tokens)
        turn.output_tokens = int(turn.output_tokens or 0) + int(output_tokens)
        turn.total_tokens = int(turn.total_tokens or 0) + int(total_tokens)

    def _assistant_tool_calls_message(self, content: str, tool_calls: list[dict]) -> dict:
        contents = []
        if content:
            contents.append({"type": "TEXT", "text": content})
        return {"role": "ASSISTANT", "contents": contents, "toolCalls": tool_calls}

    def _tool_message(self, result: dict) -> dict:
        return {
            "role": "TOOL",
            "contents": [{"type": "TEXT", "text": result["result"]}],
            "toolCallId": result["tool_call_id"],
        }
