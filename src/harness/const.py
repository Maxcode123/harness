from pathlib import Path

DEFAULT_MAX_TOKENS = 16000
HISTORY_FILE = Path.home() / ".harness_history"
HISTORY_LENGTH = 1_000
MAX_RESULT = 12_000  # characters a tool result may put into the context
