from harness.context.const import COMPACT_AT, COMPACT_PROMPT
from harness.display import print_compacted, print_compacting
from harness.guardrails import TaskBudget
from harness.llm.client import LLMClient


def compact_if_needed(
    client: LLMClient, budget: TaskBudget, threshold: int = COMPACT_AT
) -> None:
    """Have the model summarize the conversation in place of its history once the
    context holds threshold tokens. The summarizing call counts against budget."""
    if client.context_tokens < threshold:
        return
    print_compacting(client.context_tokens)
    usage = client.compact(COMPACT_PROMPT)
    budget.record(usage)
    print_compacted(usage.output_tokens)
