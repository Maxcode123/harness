from collections.abc import Sequence

from harness.tools.tool import Tool, ToolCall, ToolResult


def run_tool(tools: Sequence[Tool], call: ToolCall) -> ToolResult:
    """Run one tool call. Failures come back as error results so the model can recover."""
    tool = next((t for t in tools if t.name == call.name), None)
    if tool is None:
        return ToolResult(
            tool_call_id=call.id, content=f"Unknown tool: {call.name}", is_error=True
        )

    try:
        output = tool.run(**call.input)
    except Exception as e:  # noqa: BLE001 -- any tool failure goes back to the model
        return ToolResult(
            tool_call_id=call.id, content=f"{type(e).__name__}: {e}", is_error=True
        )

    return ToolResult(tool_call_id=call.id, content=output)
