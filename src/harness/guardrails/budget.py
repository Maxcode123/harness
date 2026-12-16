from harness.guardrails.const import MAX_STEPS, MAX_TOKENS
from harness.llm.client import LLMUsage


class TaskBudget:
    """Counts the model calls and tokens one task uses, against MAX_STEPS and MAX_TOKENS."""

    def __init__(
        self, max_steps: int = MAX_STEPS, max_tokens: int = MAX_TOKENS
    ) -> None:
        self.max_steps = max_steps
        self.max_tokens = max_tokens
        self.steps = 0  # model calls the task made itself
        self.phase_steps = 0  # model calls made by the phases it ran
        self.usage = LLMUsage()  # the phases' included

    @property
    def tokens(self) -> int:
        return self.usage.total_tokens

    def record(self, usage: LLMUsage) -> None:
        """Count one model call and the tokens it used."""
        self.steps += 1
        self.usage += usage

    def add_phase(self, phase: "TaskBudget") -> None:
        """Count a phase this task ran. Its tokens count against this task's limit; its
        model calls don't, as the phase had a limit of its own."""
        self.phase_steps += phase.steps
        self.usage += phase.usage

    def exhausted(self) -> str | None:
        """Why the task may not make another model call, or None if it may."""
        if self.steps >= self.max_steps:
            return f"{self.steps} model calls (limit {self.max_steps})"
        if self.tokens >= self.max_tokens:
            return f"{self.tokens:,} tokens (limit {self.max_tokens:,})"
        return None
