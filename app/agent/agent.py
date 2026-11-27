import json

from app.tools.tool_registry import ToolRegistry

from app.agent.base import BaseAgent


class Agent(BaseAgent):
    def __init__(self, llm, tool_registry: ToolRegistry):
        self.llm = llm
        self.tool_registry = tool_registry

    async def run(self, message: str) -> str:
        messages = [{
            "role": "USER",
            "contents": [
                {
                    "type": "TEXT",
                    "text": message
                }
            ]

        }]
        while True:
            response = await self.llm.chat(
                messages=messages,
                tools=self.tool_registry.get_schemas()
            )
            tool_calls = response.get("toolCalls", [])
            if not tool_calls:
                return response.get("content") or ""

            messages.append({
                "role": "ASSISTANT",
                "contents": [
                    {
                        "type": "TEXT",
                        "text": response.get("content") or ""
                    }
                ],
                "toolCalls": tool_calls
            })

            for tool_call in tool_calls:
                function = tool_call.get("function")
                tool_id = tool_call.get("id")
                tool_name = tool_call["name"]
                arguments = tool_call.get("arguments")
                if isinstance(arguments, str):
                    arguments = json.loads(arguments)
                result = await self.tool_registry.execute(tool_name, **arguments)
                if not isinstance(result, str):
                    result = json.dumps(result, ensure_ascii=False)
                messages.append({
                    "role": "TOOL",
                    "contents": [{
                        "type": "TEXT",
                        "text": result
                    }],
                    "toolCallId": tool_id
                })
