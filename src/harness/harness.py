import os
import sys
from collections.abc import Sequence
from pathlib import Path

from harness.const import DEFAULT_MAX_TOKENS, MAX_TOOL_ROUNDS
from harness.errors import HarnessError
from harness.llm.anthropic_client import AnthropicClient
from harness.llm.client import LLMClient, LLMClientConfig, LLMStopReason
from harness.tools import Tool, ToolCall, run_tool
from harness.tools.files import file_tools


def load_tools() -> list[Tool]:
    return file_tools(Path.cwd())


def load_client(tools: Sequence[Tool]) -> LLMClient:
    config = LLMClientConfig(max_tokens=DEFAULT_MAX_TOKENS)
    return AnthropicClient(config, tools)


def run_exchange(client: LLMClient, tools: Sequence[Tool], user_input: str) -> str:
    """Send the user's message, then run tools until the model gives a final answer."""
    response = client.send_message(user_input)

    rounds = 0
    while response.stop_reason == LLMStopReason.TOOL_USE and response.tool_calls:
        if rounds == MAX_TOOL_ROUNDS:
            client.abort_exchange()
            return f"[Stopped after {MAX_TOOL_ROUNDS} tool rounds; this exchange was discarded.]"
        rounds += 1

        results = []
        for call in response.tool_calls:
            print(yellow(f"[tool] {format_tool_call(call)}"))
            results.append(run_tool(tools, call))
        response = client.send_message(results)

    return response.text


def yellow(text: str) -> str:
    # Plain text when piped or when NO_COLOR is set (https://no-color.org).
    if not sys.stdout.isatty() or os.getenv("NO_COLOR"):
        return text
    return f"\033[33m{text}\033[0m"


def format_tool_call(call: ToolCall, max_arg_chars: int = 60) -> str:
    """One-line view of a tool call, e.g. read_file(path='a.txt'), with long arguments cut short."""
    args = []
    for name, value in call.input.items():
        shown = repr(value)
        if len(shown) > max_arg_chars:
            shown = shown[: max_arg_chars - 1] + "…"
        args.append(f"{name}={shown}")
    return f"{call.name}({', '.join(args)})"


if __name__ == "__main__":
    tools = load_tools()
    client = load_client(tools)
    try:
        while True:
            user_input = input("\n> ")

            if len(user_input.strip()) == 0:
                continue

            try:
                text = run_exchange(client, tools, user_input)
            except KeyboardInterrupt:
                client.abort_exchange()
                print("\n[Interrupted; this exchange was discarded.]")
                continue
            except HarnessError as e:
                print(f"\n[Error: {e}]")
                continue

            print("\nharness:", text)

    except KeyboardInterrupt, EOFError:
        print("\nClosing harness")
