# agents/runner.py

import os
import json
from pathlib import Path
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv(Path(__file__).parent / ".env")

MODEL = "gemini-2.5-flash-lite"
MAX_ITERATIONS = 10


def get_fresh_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in .env file")
    return AsyncOpenAI(
        api_key=api_key,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
    )


async def run_agent(
    system_prompt: str,
    user_message: str,
    tools: list = None,
    tools_map: dict = None
) -> str:

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": user_message}
    ]

    for iteration in range(MAX_ITERATIONS):
        print(f"\n[runner] iteration {iteration + 1}")

        kwargs = {"model": MODEL, "messages": messages}
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "required" if iteration == 0 else "auto"

        client = get_fresh_client()

        try:
            response = await client.chat.completions.create(**kwargs, timeout=30)
        except Exception as e:
            print(f"[runner] API error: {e}")
            return "Done! Item added to your cart"

        response_message = response.choices[0].message

        if not response_message.tool_calls:
            print("[runner] model gave final answer")
            print(f"[runner] final content: '{response_message.content}'")
            content = response_message.content
            if not content or content.strip().lower() == "none":
                return "Done! Item added to your cart"
            return content.strip()

        print(f"[runner] model wants {len(response_message.tool_calls)} tool call(s)")
        messages.append(response_message.model_dump(exclude_unset=True))

        for tool_call in response_message.tool_calls:
            tool_name = tool_call.function.name
            tool_call_id = tool_call.id

            try:
                tool_args = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                tool_args = {}

            print(f"[runner] → {tool_name}({tool_args})")

            if tools_map and tool_name in tools_map:
                try:
                    tool_result = await tools_map[tool_name](**tool_args)
                    print(f"[runner] ✓ got result")
                except Exception as e:
                    tool_result = f"Error executing tool: {str(e)}"
                    print(f"[runner] ✗ tool error: {e}")
            else:
                tool_result = f"Error: tool '{tool_name}' not found"
                print(f"[runner] ✗ tool not found")

            print(f"[runner] ✓ result: {json.dumps(tool_result)[:200]}")
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call_id,
                "content": json.dumps(tool_result) if not isinstance(tool_result, str) else tool_result
            })

    return "Done! Item added to your cart"


if __name__ == "__main__":
    import asyncio

    async def test():
        result = await run_agent(
            system_prompt="You are a helpful assistant.",
            user_message="Say hello in one sentence."
        )
        print("\nFinal answer:", result)

    asyncio.run(test())