from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.message_repository import MessageRepository
from app.repositories.session_repository import SessionRepository
from app.repositories.turn_repository import TurnRepository
from pythoncore.config import SUMMARY_TURN_THRESHOLD


class MemoryManager:
    def __init__(self, llm, token: str = ""):
        self.llm = llm
        self.token = token

    async def maybe_update_summary(self, db: AsyncSession, session_id: str) -> None:
        session_repo = SessionRepository(db)
        turn_repo = TurnRepository(db)
        message_repo = MessageRepository(db)

        session = await session_repo.get_by_id(session_id)
        if session is None:
            return

        turns = await turn_repo.get_completed_after(
            session_id=session_id,
            after_turn_id=session.summary_upto_turn_id,
            limit=SUMMARY_TURN_THRESHOLD + 2,
        )
        if len(turns) < SUMMARY_TURN_THRESHOLD:
            return

        messages = await message_repo.get_by_turns([turn.id for turn in turns])
        new_text = self._format_messages(messages)

        prompt = (
            "请将以下对话整理成简洁、连续的会话摘要。"
            "保留用户目标、重要事实、已完成事项和待处理问题。"
            "不要编造信息。\n\n"
            f"原有摘要：{session.summary or '无'}\n\n"
            f"新增对话：\n{new_text}"
        )
        try:
            response = await self.llm.chat(
                messages=[{"role": "USER", "contents": [{"type": "TEXT", "text": prompt}]}],
                token=self.token,
            )
        except Exception:
            return
        new_summary = response.get("content") or ""
        if not new_summary:
            return

        await session_repo.update_summary(
            session_id=session_id,
            summary=new_summary,
            summary_upto_turn_id=turns[-1].id,
            expected_upto_turn_id=session.summary_upto_turn_id,
        )
        await db.commit()

    async def extract_important_info(self, db: AsyncSession, turn_id: str) -> None:
        turn_repo = TurnRepository(db)
        message_repo = MessageRepository(db)

        turn = await turn_repo.get_by_id(turn_id)
        if turn is None:
            return

        messages = await message_repo.get_by_turn(turn_id)
        text = self._format_messages(messages)
        prompt = (
            "请从以下对话中提取重要信息，只返回 JSON，格式为："
            '{"facts": [], "decisions": [], "preferences": []}\n\n'
            f"{text}"
        )
        try:
            response = await self.llm.chat(
                messages=[{"role": "USER", "contents": [{"type": "TEXT", "text": prompt}]}],
                token=self.token,
            )
        except Exception:
            return
        content = response.get("content") or ""
        info = self._parse_important_info(content)
        if info is not None:
            await turn_repo.update(turn_id, important_info=info)
            await db.commit()

    def _format_messages(self, messages) -> str:
        lines: list[str] = []
        for message in messages:
            role = message.role.upper()
            content = message.content or {}
            text = content.get("result") if role == "TOOL" else self._text_from_parts(content.get("parts", []))
            if text:
                lines.append(f"{role}: {text}")
        return "\n".join(lines)

    def _text_from_parts(self, parts: list) -> str:
        texts: list[str] = []
        for part in parts or []:
            if isinstance(part, dict) and part.get("type") == "text":
                texts.append(part.get("text", ""))
        return "\n".join(texts)

    def _parse_important_info(self, content: str):
        import json

        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            try:
                start = content.find("{")
                end = content.rfind("}")
                data = json.loads(content[start : end + 1]) if start >= 0 and end >= start else None
            except json.JSONDecodeError:
                data = None
        if isinstance(data, dict):
            return data
        return None
