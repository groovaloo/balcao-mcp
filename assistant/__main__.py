"""Terminal assistant: python -m assistant "which invoices are pending?" """
import asyncio
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from assistant.agent import run_agent

ROOT = Path(__file__).resolve().parent.parent


def llm(messages, tools):
    """Any OpenAI-compatible endpoint; defaults to a local llama.cpp server."""
    body = {"model": os.environ.get("LLM_MODEL", "local"), "messages": messages, "temperature": 0,
            "max_tokens": int(os.environ.get("LLM_MAX_TOKENS", "1500"))}
    if tools:
        body["tools"] = tools
    headers = {"Content-Type": "application/json"}
    if os.environ.get("LLM_API_KEY"):
        headers["Authorization"] = f"Bearer {os.environ['LLM_API_KEY']}"
    url = os.environ.get("LLM_URL", "http://127.0.0.1:8080/v1") + "/chat/completions"
    request = urllib.request.Request(url, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(request, timeout=300) as response:
        message = json.load(response)["choices"][0]["message"]
    if message.get("content"):  # some local models leak their reasoning
        message["content"] = re.sub(r"(?s)^.*?</think>", "", message["content"]).strip()
    return message


def confirm(name, args):
    return input(f"\nAllow {name} {args}? [y/N] ").strip().lower() == "y"


async def ask(question, confirm=confirm, llm=llm, trace=False):
    server = StdioServerParameters(command=sys.executable, args=[str(ROOT / "server.py")],
                                   env={k: v for k, v in os.environ.items() if k != "LLM_API_KEY"},  # tools never see it
                                   cwd=str(ROOT))
    async with stdio_client(server) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        tools = [{"name": t.name, "description": t.description, "schema": t.inputSchema,
                  "read_only": bool(t.annotations and t.annotations.readOnlyHint)}
                 for t in (await session.list_tools()).tools]

        async def call_tool(name, args):
            result = await session.call_tool(name, args)
            text = "\n".join(c.text for c in result.content if c.type == "text")
            if trace:
                print(f"[tool] {name} {args} -> {'ok' if not result.isError else 'error'}")
            return not result.isError, text

        return await run_agent(question, llm, tools, call_tool, confirm)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('usage: python -m assistant "your question"')
    print(asyncio.run(ask(" ".join(sys.argv[1:]), trace=True)))
