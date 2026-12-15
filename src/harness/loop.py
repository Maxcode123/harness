from collections.abc import Sequence
from pathlib import Path

from harness.const import DEFAULT_MAX_TOKENS
from harness.context import clip_result, compact_if_needed
from harness.context.const import COMPACT_AT
from harness.display import enable_input_history, print_tool_call, print_usage
from harness.errors import HarnessError
from harness.guardrails import TaskBudget, ask_permission, needs_permission
from harness.llm.anthropic_client import AnthropicClient
from harness.llm.client import LLMClient, LLMClientConfig, LLMStopReason, LLMUsage
from harness.prompt import system_prompt
from harness.tools import Tool, ToolCall, ToolResult, run_tool
from harness.tools.files import file_tools
from harness.tools.shell import shell_tools


def load_tools() -> list[Tool]:
    return file_tools(Path.cwd()) + shell_tools(Path.cwd())


def load_client(tools: Sequence[Tool]) -> LLMClient:
    config = LLMClientConfig(
        max_tokens=DEFAULT_MAX_TOKENS, system_prompt=system_prompt(Path.cwd())
    )
    return AnthropicClient(config, tools)


def run_exchange(
    client: LLMClient, tools: Sequence[Tool], user_input: str, budget: TaskBudget
) -> str:
    """Send the user's message, then run tools until the model gives a final answer."""
    compact_if_needed(client, budget)
    response = client.send_message(user_input)
    budget.record(response.usage)

    while response.stop_reason == LLMStopReason.TOOL_USE and response.tool_calls:
        if reason := budget.exhausted():
            client.abort_exchange()
            return f"[Stopped after {reason}; this exchange was discarded.]"

        results = [
            clip_result(run_guarded_tool(tools, call)) for call in response.tool_calls
        ]
        compact_if_needed(client, budget)
        response = client.send_message(results)
        budget.record(response.usage)

    return response.text


def run_guarded_tool(tools: Sequence[Tool], call: ToolCall) -> ToolResult:
    """Run one tool call, asking the user first if the tool is in ASK_FIRST."""
    if needs_permission(call):
        if not ask_permission(call):
            return ToolResult(
                tool_call_id=call.id,
                content="The user denied permission to run this tool call.",
                is_error=True,
            )
    else:
        print_tool_call(call)
    return run_tool(tools, call)


if __name__ == "__main__":
    enable_input_history()
    tools = load_tools()
    client = load_client(tools)
    session_steps, session_usage = 0, LLMUsage()
    try:
        while True:
            user_input = input("\n> ")

            if len(user_input.strip()) == 0:
                continue

            budget = TaskBudget()
            try:
                text = run_exchange(client, tools, user_input, budget)
            except KeyboardInterrupt:
                client.abort_exchange()
                text = "\n[Interrupted; this exchange was discarded.]"
            except HarnessError as e:
                text = f"\n[Error: {e}]"
            else:
                text = f"\nharness: {text}"

            # Discarded exchanges still used tokens, so they count toward the session.
            session_steps += budget.steps
            session_usage += budget.usage
            print(text)
            print_usage(session_steps, session_usage, client.context_tokens, COMPACT_AT)

    except (KeyboardInterrupt, EOFError):
        print("\nClosing harness")
