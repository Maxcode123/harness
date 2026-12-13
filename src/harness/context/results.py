from harness.const import MAX_RESULT
from harness.tools import ToolResult


def clip_result(result: ToolResult, limit: int = MAX_RESULT) -> ToolResult:
    """Cut a tool result down to limit characters, note included, keeping its start and end."""
    content = result.content
    if len(content) <= limit:
        return result

    # The note's length depends on how much is omitted, which depends on the note's length.
    # A second pass settles it: it omits no more than the first, so its note is no longer.
    note = _note(len(content))
    keep = max(limit - len(note), 0)
    note = _note(len(content) - keep)
    head = keep // 2
    tail = keep - head
    clipped = content[:head] + note + (content[-tail:] if tail else "")
    return result.model_copy(update={"content": clipped})


def _note(omitted: int) -> str:
    return (
        f"\n[{omitted:,} characters omitted: tool results are cut to {MAX_RESULT:,} "
        "characters. To see the omitted part, ask for less at a time, such as a range "
        "of lines or a search.]\n"
    )
