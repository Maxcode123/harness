MAX_STEPS = 20  # model calls per task
MAX_TOKENS = 500_000  # input plus output tokens per task
# Need permission to run. save_memory is here because a saved fact shapes every later
# session, so the user should see what goes in.
ASK_FIRST = frozenset({"bash", "write_file", "edit_file", "save_memory"})
