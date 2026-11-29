from app.db.message_dto import AiMessage


class ContextBuilder:

    def __init__(self, system_prompt: str, recent_turns: int = 2):
        self.system_prompt = system_prompt
        self.recent_turns = recent_turns

    def build(self, conversation, history, message: str) -> list[dict]:


        return messages
