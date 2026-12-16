from collections.abc import Sequence

from harness.context import clip_result, compact_if_needed
from harness.display import print_tool_call
from harness.guardrails import TaskBudget, ask_permission, needs_permission
from harness.llm.client import LLMClient, LLMStopReason
from harness.tools import Tool, ToolCall, ToolResult, run_tool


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
