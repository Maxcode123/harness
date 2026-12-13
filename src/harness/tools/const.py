# File tools
MAX_READ_CHARS = 100_000
MAX_LIST_ENTRIES = 1_000
SKIPPED_DIRS = frozenset({".git", ".venv", "__pycache__", "node_modules"})

# Shell tools
MAX_OUTPUT_CHARS = 30_000
DEFAULT_TIMEOUT_SECONDS = 120
MAX_TIMEOUT_SECONDS = 600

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
