import os
import signal
import subprocess
from functools import partial
from pathlib import Path

from harness.tools.const import (
    DEFAULT_TIMEOUT_SECONDS,
    MAX_OUTPUT_CHARS,
    MAX_TIMEOUT_SECONDS,
)
from harness.tools.git_hooks import git_env
from harness.tools.tool import Tool


def shell_tools(root: Path) -> list[Tool]:
    """A tool to run bash commands, starting in root. Commands are not confined to root."""
    root = root.resolve()
    env = git_env()
    return [
        Tool(
            name="bash",
            description=(
                "Run a command with bash and return its combined stdout and stderr, followed by "
                "its exit code if non-zero. Each call starts a fresh shell in the working "
                "directory, so cd and environment variables do not carry over between calls. "
                "The command gets no stdin, so interactive programs will not work. "
                f"It is killed after timeout seconds (default {DEFAULT_TIMEOUT_SECONDS}, "
                f"at most {MAX_TIMEOUT_SECONDS}). Output longer than {MAX_OUTPUT_CHARS} "
                "characters is cut down to its start and end. Git adds a Co-Authored-By "
                "trailer for harness to every commit made this way."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The command to run.",
                    },
                    "timeout": {
                        "type": "integer",
                        "description": f"Seconds to allow. Defaults to {DEFAULT_TIMEOUT_SECONDS}.",
                    },
                },
                "required": ["command"],
            },
            run=partial(bash, root, env),
        )
    ]


def bash(
    root: Path,
    env: dict[str, str],
    command: str,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> str:
    if not 1 <= timeout <= MAX_TIMEOUT_SECONDS:
        raise ValueError(f"timeout must be between 1 and {MAX_TIMEOUT_SECONDS} seconds")

    # A new session puts the command and anything it starts in one process group, so a
    # timeout or Ctrl+C can kill them all rather than leave children running.
    process = subprocess.Popen(
        ["bash", "-c", command],
        cwd=root,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        start_new_session=True,
    )
    try:
        output, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_group(process)
        output, _ = process.communicate()
        return _with_note(_truncate(output), f"[Killed after {timeout} seconds.]")
    except BaseException:  # Ctrl+C included: don't leave the command running.
        _kill_group(process)
        process.wait()
        raise

    output = _truncate(output)
    if process.returncode != 0:
        return _with_note(output, f"[Exit code: {process.returncode}]")
    return output or "(no output)"


def _with_note(output: str, note: str) -> str:
    return f"{output.rstrip('\n')}\n{note}" if output else note


def _kill_group(process: subprocess.Popen[str]) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _truncate(output: str) -> str:
    if len(output) <= MAX_OUTPUT_CHARS:
        return output
    half = MAX_OUTPUT_CHARS // 2
    omitted = len(output) - 2 * half
    return f"{output[:half]}\n[{omitted} characters omitted.]\n{output[-half:]}"
