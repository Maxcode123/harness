from functools import partial
from pathlib import Path

from harness.const import MAX_RESULT
from harness.tools.const import MAX_LIST_ENTRIES, SKIPPED_DIRS
from harness.tools.tool import Tool


def file_tools(root: Path) -> list[Tool]:
    """Tools to read and write text files. Paths are confined to root."""
    root = root.resolve()
    return [
        Tool(
            name="read_file",
            description=(
                "Read a UTF-8 text file and return its contents. "
                "Paths are relative to the working directory; files longer than "
                f"{MAX_RESULT:,} characters are cut short, with a note saying so."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path of the file to read.",
                    }
                },
                "required": ["path"],
            },
            run=partial(read_file, root),
        ),
        Tool(
            name="write_file",
            description=(
                "Write text to a file, creating it and any missing parent directories, "
                "or replacing its contents if it exists. Paths are relative to the working directory."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path of the file to write.",
                    },
                    "content": {
                        "type": "string",
                        "description": "The file's full new contents.",
                    },
                },
                "required": ["path", "content"],
            },
            run=partial(write_file, root),
        ),
        Tool(
            name="edit_file",
            description=(
                "Edit an existing text file by replacing old_text with new_text. old_text must match "
                "the file exactly, whitespace included, and occur exactly once unless replace_all is "
                "set; include enough surrounding lines to make it unique. Paths are relative to the "
                "working directory."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path of the file to edit.",
                    },
                    "old_text": {
                        "type": "string",
                        "description": "The exact text to replace.",
                    },
                    "new_text": {
                        "type": "string",
                        "description": "The text to put in its place; empty deletes old_text.",
                    },
                    "replace_all": {
                        "type": "boolean",
                        "description": "Replace every occurrence. Defaults to false.",
                    },
                },
                "required": ["path", "old_text", "new_text"],
            },
            run=partial(edit_file, root),
        ),
        Tool(
            name="list_files",
            description=(
                "List the files and directories in a directory, one path per line; directories end "
                "with '/'. Paths are relative to the working directory. With recursive, lists the "
                f"whole tree, without descending into {', '.join(sorted(SKIPPED_DIRS))}. "
                f"Output stops after {MAX_LIST_ENTRIES} entries."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Directory to list. Defaults to the working directory.",
                    },
                    "recursive": {
                        "type": "boolean",
                        "description": "List subdirectories too. Defaults to false.",
                    },
                },
                "required": [],
            },
            run=partial(list_files, root),
        ),
    ]


def read_file(root: Path, path: str) -> str:
    with _resolve(root, path).open(encoding="utf-8") as f:
        text = f.read(MAX_RESULT + 1)

    if len(text) > MAX_RESULT:
        # The note counts toward the limit, so the result fits in the context whole.
        return text[: MAX_RESULT - len(_TRUNCATED_NOTE)] + _TRUNCATED_NOTE
    return text


_TRUNCATED_NOTE = (
    f"\n[Truncated: the file is longer than {MAX_RESULT:,} characters. "
    "Read the rest in parts with bash, e.g. sed -n '400,600p' or grep -n.]"
)


def write_file(root: Path, path: str, content: str) -> str:
    target = _resolve(root, path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Wrote {len(content)} characters to {target.relative_to(root)}"


def edit_file(
    root: Path, path: str, old_text: str, new_text: str, replace_all: bool = False
) -> str:
    if not old_text:
        raise ValueError("old_text must not be empty")

    target = _resolve(root, path)
    # newline="" keeps \r\n as is; the model sees \n (as read_file shows it), so match on
    # \n and restore \r\n when writing back.
    with target.open(encoding="utf-8", newline="") as f:
        original = f.read()
    crlf = "\r\n" in original
    text = original.replace("\r\n", "\n") if crlf else original

    count = text.count(old_text)
    if count == 0:
        raise ValueError(f"old_text was not found in {path}")
    if count > 1 and not replace_all:
        raise ValueError(
            f"old_text occurs {count} times in {path}; include more surrounding text "
            "to make it unique, or set replace_all"
        )

    updated = text.replace(old_text, new_text)
    if crlf:
        updated = updated.replace("\n", "\r\n")
    with target.open("w", encoding="utf-8", newline="") as f:
        f.write(updated)

    return f"Replaced {count} occurrence{'s' if count > 1 else ''} in {target.relative_to(root)}"


def list_files(root: Path, path: str = ".", recursive: bool = False) -> str:
    directory = _resolve(root, path)
    if not directory.is_dir():
        raise NotADirectoryError(f"{path} is not a directory")

    entries: list[str] = []
    if recursive:
        # Path.walk does not follow symlinked directories; it lists them with the files.
        for dirpath, dirnames, filenames in directory.walk():
            entries += [_display(root, dirpath / d, is_dir=True) for d in dirnames]
            entries += [
                _display(root, p, is_dir=p.is_dir())
                for p in (dirpath / f for f in filenames)
            ]
            dirnames[:] = [d for d in dirnames if d not in SKIPPED_DIRS]
            if len(entries) > MAX_LIST_ENTRIES:
                break
    else:
        entries = [_display(root, p, is_dir=p.is_dir()) for p in directory.iterdir()]

    if not entries:
        return "(empty directory)"

    entries.sort()
    if len(entries) > MAX_LIST_ENTRIES:
        return (
            "\n".join(entries[:MAX_LIST_ENTRIES])
            + f"\n[Truncated after {MAX_LIST_ENTRIES} entries.]"
        )
    return "\n".join(entries)


def _display(root: Path, path: Path, is_dir: bool) -> str:
    return path.relative_to(root).as_posix() + ("/" if is_dir else "")


def _resolve(root: Path, path: str) -> Path:
    # resolve() follows symlinks and "..", so a link pointing out of root is caught too.
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"{path} is outside the working directory")
    return resolved
