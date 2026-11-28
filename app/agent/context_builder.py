from app.utils.turns import (
    group_turns,
    is_complete_turn,
    turn_to_llm_messages,
)


class ContextBuilder:

    def __init__(self, system_prompt: str, recent_turns: int = 2):
        self.system_prompt = system_prompt
        self.recent_turns = recent_turns

    def build(self, conversation, history, message: str) -> list[dict]:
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

        turns = group_turns(history)
        complete_turns = [turn for turn in turns if is_complete_turn(turn)]

        for turn in complete_turns[-self.recent_turns:]:
            messages.extend(turn_to_llm_messages(turn))

        if turns and not is_complete_turn(turns[-1]):
            messages.extend(turn_to_llm_messages(turns[-1]))
        else:
            messages.append({
                "role": "USER",
                "contents": [{
                    "type": "TEXT",
                    "text": message,
                }],
            })

        return messages
