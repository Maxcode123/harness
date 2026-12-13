from collections.abc import Sequence

from harness.const import DEFAULT_MAX_TOKENS, MAX_TOOL_ROUNDS
from harness.errors import HarnessError
from harness.llm.anthropic_client import AnthropicClient
from harness.llm.client import LLMClient, LLMClientConfig, LLMStopReason
from harness.tools import Tool, run_tool


def load_tools() -> list[Tool]:
    return []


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

        results = [run_tool(tools, call) for call in response.tool_calls]
        response = client.send_message(results)

    return response.text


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
