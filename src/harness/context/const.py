COMPACT_AT = 90_000  # tokens in the context at which it is compacted

COMPACT_PROMPT = (
    "The context is filling up, so the conversation so far will be replaced by a summary "
    "that you write now. Write it for yourself: you will continue the work from it with no "
    "other record of what came before. Include what the user asked for and any preferences "
    "or constraints they gave; what has been done and found, with exact file paths, names, "
    "commands and their outcomes; decisions made and why; errors met and how they were "
    "resolved; and what is in progress, with the next steps. If the conversation began from "
    "an earlier summary, fold it in. Do not call any tools: reply with the summary only."
)
