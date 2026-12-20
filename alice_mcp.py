import asyncio
import json
import subprocess

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


def yc(*args):
    return subprocess.check_output(["yc", *args], text=True).strip()


async def main():
    folder = yc("config", "get", "folder-id")
    token = yc("iam", "create-token")
    model = f"gpt://{folder}/aliceai-llm-flash"
    url = "https://ai.api.cloud.yandex.net/v1/chat/completions"
    question = "Где встречается клуб с идентификатором orbit?"

    headers = {
        "Authorization": "Bearer " + token,
        "OpenAI-Project": folder
    }

    async with streamable_http_client("http://127.0.0.1:18000/mcp") as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            available = await session.list_tools()

            tools = [
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.input_schema
                    }
                }
                for tool in available.tools
                if tool.name == "lookup_club_room"
            ]

            print("Клиент: Python MCP SDK")
            print("Модель: Alice AI Flash")
            print("Подключение: SSH, Streamable HTTP")
            print("Инструменты:", json.dumps(tools, ensure_ascii=False, indent=2))
            print("Пользователь:", question)

            messages = [
                {
                    "role": "system",
                    "content": (
                        "Проверяй аудиторию клуба через доступный инструмент. "
                        "Не придумывай ответ."
                    )
                },
                {
                    "role": "user",
                    "content": question
                }
            ]

            async with httpx2.AsyncClient(headers=headers, timeout=90) as client:
                for step in range(3):
                    response = await client.post(url, json={
                        "model": model,
                        "messages": messages,
                        "tools": tools,
                        "tool_choice": "auto"
                    })

                    if response.is_error:
                        print("Ошибка API:", response.status_code)
                        return

                    answer = response.json()["choices"][0]["message"]
                    calls = answer.get("tool_calls") or []

                    if not calls:
                        print("Алиса:", answer.get("content"))
                        return

                    messages.append({
                        "role": "assistant",
                        "content": answer.get("content") or "",
                        "tool_calls": calls
                    })

                    for call in calls:
                        name = call["function"]["name"]
                        args = call["function"]["arguments"]

                        if isinstance(args, str):
                            args = json.loads(args)

                        if name != "lookup_club_room":
                            raise ValueError("Неизвестный инструмент")

                        print("Вызванный инструмент:", name)
                        print("Аргументы:", json.dumps(args, ensure_ascii=False))

                        result = await session.call_tool(name, args)
                        data = result.model_dump(mode="json", by_alias=True)

                        print(
                            "Результат MCP:",
                            json.dumps(data, ensure_ascii=False, indent=2)
                        )

                        if data.get("isError"):
                            raise RuntimeError("Ошибка MCP")

                        messages.append({
                            "role": "tool",
                            "tool_call_id": call["id"],
                            "content": data["content"][0]["text"]
                        })


asyncio.run(main())
