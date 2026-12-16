from pathlib import Path

# File tools
MAX_LIST_ENTRIES = 1_000
SKIPPED_DIRS = frozenset({".git", ".venv", "__pycache__", "node_modules"})

# Shell tools
DEFAULT_TIMEOUT_SECONDS = 120
MAX_TIMEOUT_SECONDS = 600

# Memory tools
# Kept in the home directory, as it is about the user and lasts across projects.
MEMORY_DIR = Path.home() / ".harness"
MEMORY_FILE = "memory.md"
MAX_FACT = 500  # characters in one saved fact
# Characters in the whole memory. Below MAX_RESULT, so load_memory is never cut short.
MAX_MEMORY = 10_000

# Git
CO_AUTHOR_TRAILER = "Co-Authored-By: Harness (https://github.com/Maxcode123/harness)"
# Hooks harness's hook script stands in for, running the repository's own one. Left out:
# push-to-checkout and proc-receive, whose mere presence changes what git does, and
# fsmonitor-watchman, which git does not look up by name in the hooks directory.
GIT_HOOK_NAMES = frozenset(
    {
        "applypatch-msg",
        "pre-applypatch",
        "post-applypatch",
        "pre-commit",
        "pre-merge-commit",
        "prepare-commit-msg",
        "commit-msg",
        "post-commit",
        "pre-rebase",
        "post-checkout",
        "post-merge",
        "pre-push",
        "pre-receive",
        "update",
        "post-receive",
        "post-update",
        "reference-transaction",
        "pre-auto-gc",
        "post-rewrite",
        "sendemail-validate",
        "post-index-change",
        "p4-changelist",
        "p4-prepare-changelist",
        "p4-post-changelist",
        "p4-pre-submit",
    }
)
