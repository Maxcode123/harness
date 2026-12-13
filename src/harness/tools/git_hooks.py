import atexit
import os
import shutil
import tempfile
from importlib.resources import files
from pathlib import Path

from harness.tools.const import CO_AUTHOR_TRAILER, GIT_HOOK_NAMES


def git_env() -> dict[str, str]:
    """The environment for the commands harness runs. Git there uses harness's hooks,
    which add harness's co-author trailer to every commit and run the repository's own
    hooks as usual."""
    hooks_dir = _install_hooks()
    env = os.environ.copy()
    # Appended after any GIT_CONFIG_* entries already set, so it must stay the last one:
    # the hook script drops it by decrementing the count.
    index = int(env.get("GIT_CONFIG_COUNT", "0"))
    env |= {
        "GIT_CONFIG_COUNT": str(index + 1),
        f"GIT_CONFIG_KEY_{index}": "core.hooksPath",
        f"GIT_CONFIG_VALUE_{index}": str(hooks_dir),
        "HARNESS_CO_AUTHOR": CO_AUTHOR_TRAILER,
    }
    return env


def _install_hooks() -> Path:
    """Make a hooks directory, removed at exit, linking every hook name to the hook script."""
    hooks_dir = Path(tempfile.mkdtemp(prefix="harness-git-hooks-"))
    atexit.register(shutil.rmtree, hooks_dir, ignore_errors=True)

    script = hooks_dir / "git_hook.sh"
    script.write_text(files("harness.tools").joinpath("git_hook.sh").read_text())
    script.chmod(0o755)
    for name in GIT_HOOK_NAMES:
        (hooks_dir / name).symlink_to(script.name)
    return hooks_dir
