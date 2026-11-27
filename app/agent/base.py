from abc import ABC, abstractmethod


class BaseAgent(ABC):
    @abstractmethod
    async def run(self, message:str) -> str:
        """
        执行 Agent 任务
        """
        pass