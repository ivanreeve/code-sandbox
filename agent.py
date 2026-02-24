import asyncio
import json
import os

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import OpenAI

load_dotenv()

OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]
MODEL = "openai/gpt-oss-120b"
PROMPT = "Calculate the first 10 fibonacci numbers using Python code."


def make_openai_tools(mcp_tools) -> list[dict]:
    """Convert MCP tool definitions to OpenAI tool format."""
    tools = []
    for tool in mcp_tools:
        tools.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.inputSchema,
            },
        })
    return tools


async def run_agent():
    server_params = StdioServerParameters(
        command="python3",
        args=["server.py"],
        cwd=os.path.dirname(os.path.abspath(__file__)),
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Fetch available tools from MCP server
            tools_result = await session.list_tools()
            openai_tools = make_openai_tools(tools_result.tools)

            client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=OPENROUTER_API_KEY,
            )

            messages = [{"role": "user", "content": PROMPT}]
            print(f"User: {PROMPT}\n")

            # Agentic loop
            while True:
                response = client.chat.completions.create(
                    model=MODEL,
                    messages=messages,
                    tools=openai_tools,
                    tool_choice="auto",
                )

                message = response.choices[0].message
                messages.append(message)

                if message.tool_calls:
                    for tool_call in message.tool_calls:
                        fn = tool_call.function
                        args = json.loads(fn.arguments)
                        print(f"[Tool call] {fn.name}({args})")

                        result = await session.call_tool(fn.name, args)
                        tool_output = result.content[0].text if result.content else ""
                        print(f"[Tool result]\n{tool_output}")

                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": tool_output,
                        })
                else:
                    # No more tool calls — final answer
                    print(f"\nAssistant: {message.content}")
                    break


if __name__ == "__main__":
    asyncio.run(run_agent())
