MAX_STEPS = 20  # model calls per task
MAX_TOKENS = 500_000  # input plus output tokens per task
ASK_FIRST = frozenset({"bash", "write_file", "edit_file"})  # need permission to run
