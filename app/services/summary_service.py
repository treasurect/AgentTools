from app.repositories import (
    ConversationRepository,
    MessageRepository,
)
from app.utils.turns import (
    format_turn_text,
    group_turns,
    is_complete_turn,
    last_message_id,
)


class SummaryService:

    def __init__(self, llm, conversation_repo, message_repo):
        self.llm = llm
        self.conversation_repo = conversation_repo
        self.message_repo = message_repo

    async def update_summary(self, conversation):
        old_cursor = conversation.summary_upto_message_id or 0

        messages = await self.message_repo.get_after_id(
            conversation.id,
            old_cursor,
        )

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

        await self.conversation_repo.update_summary(
            conversation_id=conversation.id,
            summary=new_summary,
            summary_tokens=summary_tokens,
            summary_upto_message_id=new_cursor,
            expected_upto_message_id=conversation.summary_upto_message_id,
        )

        conversation.summary = new_summary
        conversation.summary_tokens = summary_tokens
        conversation.summary_upto_message_id = new_cursor

        await self.conversation_repo.db.commit()
        return conversation
