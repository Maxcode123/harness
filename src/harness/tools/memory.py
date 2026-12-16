from functools import partial
from pathlib import Path

from harness.tools.const import MAX_FACT, MAX_MEMORY, MEMORY_FILE
from harness.tools.tool import Tool

_EMPTY = "(No memories saved yet.)"


def memory_tools(directory: Path) -> list[Tool]:
    """Tools to read and add to the memory kept in directory, which lasts across sessions."""
    path = directory / MEMORY_FILE
    return [
        Tool(
            name="load_memory",
            description=(
                "Read your memory: lasting facts about the user, such as their preferences "
                "and how they like you to work, saved with save_memory in earlier sessions "
                "in any project. Returns one fact per line."
            ),
            input_schema={"type": "object", "properties": {}, "required": []},
            run=partial(load_memory, path),
        ),
        Tool(
            name="save_memory",
            description=(
                "Save a lasting fact about the user to your memory, for every future "
                "session in any project: a preference, a correction to how you work, or "
                "something they asked you to remember. Write it as one sentence that makes "
                "sense without this conversation, with the reason if the user gave one. "
                "Don't save what only matters to the current task, what the project's code "
                f"or history records, or secrets. A fact may be up to {MAX_FACT} "
                f"characters, and the memory holds up to {MAX_MEMORY:,}."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "fact": {
                        "type": "string",
                        "description": "The fact to remember, as one sentence.",
                    }
                },
                "required": ["fact"],
            },
            run=partial(save_memory, path),
        ),
    ]


def load_memory(path: Path) -> str:
    """The memory kept in path, or a note saying it is empty."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return _EMPTY
    return text if text.strip() else _EMPTY


def save_memory(path: Path, fact: str) -> str:
    """Add fact to the memory kept in path, as one line, unless it is there already."""
    # One line per fact, so the file reads as a list and duplicates are easy to spot.
    fact = " ".join(fact.split())
    if not fact:
        raise ValueError("fact must not be empty")
    if len(fact) > MAX_FACT:
        raise ValueError(f"fact is {len(fact)} characters; the limit is {MAX_FACT}")

    try:
        existing = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        existing = ""

    entry = f"- {fact}"
    if entry in existing.splitlines():
        return f"Already in memory: {fact}"
    if len(existing) + len(entry) + 1 > MAX_MEMORY:
        raise ValueError(
            f"the memory is full ({len(existing):,} of {MAX_MEMORY:,} characters); ask "
            f"the user to remove facts that no longer hold from {path}"
        )

    # The user may have edited the file by hand and left off the last newline.
    if existing and not existing.endswith("\n"):
        entry = "\n" + entry
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(entry + "\n")
    return f"Saved to memory: {fact}"
