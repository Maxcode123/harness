from harness.display import indent, input_without_history, log, yellow
from harness.guardrails.const import ASK_FIRST
from harness.tools import ToolCall


def ask_permission(call: ToolCall) -> bool:
    """Ask the user whether call may run, showing its full input. Anything but yes is a no."""
    log(yellow(f"[permission] {call.name} wants to run with:"))
    for name, value in call.input.items():
        log(f"  {name}: {value}")
    try:
        # No colour here: the line editor would show the escape codes as text.
        answer = input_without_history(f"{indent()}Allow? [y/N] ")
    except EOFError:
        return False
    return answer.strip().lower() in {"y", "yes"}


def needs_permission(call: ToolCall) -> bool:
    return call.name in ASK_FIRST
