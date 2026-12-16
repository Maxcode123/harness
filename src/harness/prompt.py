import platform
import subprocess
from datetime import date
from pathlib import Path

from harness.const import SYSTEM_PROMPT
from harness.guardrails.const import ASK_FIRST, MAX_STEPS, MAX_TOKENS


def system_prompt(root: Path, role: str | None = None) -> str:
    """The system prompt for a session working in root, ending with role if given.

    Built once per session: it opens every request, so any change to it (the date,
    say) would invalidate the prompt cache for everything after it.
    """
    prompt = SYSTEM_PROMPT.format(
        ask_first=", ".join(sorted(ASK_FIRST)),
        max_steps=MAX_STEPS,
        max_tokens=MAX_TOKENS,
        cwd=root.resolve(),
        platform=f"{platform.system()} {platform.release()}",
        date=date.today().isoformat(),
        git="yes" if _is_git_repo(root) else "no",
    )
    return f"{prompt}\n# Your role\n{role}\n" if role else prompt


def _is_git_repo(root: Path) -> bool:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and result.stdout.strip() == "true"
