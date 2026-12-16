from collections.abc import Sequence
from pathlib import Path

from harness.const import DEFAULT_MAX_TOKENS
from harness.display import indented, print_phase_end, print_phase_start
from harness.exchange import run_exchange
from harness.guardrails import TaskBudget
from harness.guardrails.const import MAX_STEPS
from harness.llm.anthropic_client import AnthropicClient
from harness.llm.client import LLMClientConfig
from harness.phases.const import PHASE
from harness.prompt import system_prompt
from harness.tools import Tool


class PhaseRunner:
    """Runs the phases the lead hands to run_phase. Each phase is a fresh conversation
    with the given tools, which leave out run_phase so a phase can't start phases of its
    own, and sees only the task the lead wrote for it.

    A phase gets its own limit on model calls, but its tokens count against the budget of
    the lead's task, so start_task must be given that budget before the task runs.
    """

    def __init__(self, root: Path, tools: Sequence[Tool]) -> None:
        self.tools = list(tools)
        self._config = LLMClientConfig(
            max_tokens=DEFAULT_MAX_TOKENS, system_prompt=system_prompt(root, PHASE)
        )
        self._lead_budget: TaskBudget | None = None

    def start_task(self, budget: TaskBudget) -> None:
        """Charge the phases run from now on to budget, the lead task's."""
        self._lead_budget = budget

    def tool(self) -> Tool:
        return Tool(
            name="run_phase",
            description=(
                "Hand one phase of the job to a helper that does it in a fresh "
                "conversation, with your tools except run_phase, and returns its closing "
                "note: what it did, what it found, what is left. The helper sees nothing of "
                "this conversation, only the task you write, so put in everything it needs: "
                "the goal, the paths and names involved, what earlier phases found, the "
                "constraints, and what done looks like. Its changes on disk stay. It may "
                f"make up to {MAX_STEPS} model calls of its own; its tokens count toward "
                "this task's limit. Phases run one at a time."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": "The phase's full instructions.",
                    }
                },
                "required": ["task"],
            },
            run=self.run_phase,
        )

    def run_phase(self, task: str) -> str:
        if self._lead_budget is None:
            raise RuntimeError("run_phase was called outside a task")
        lead = self._lead_budget
        tokens_left = lead.max_tokens - lead.tokens
        if tokens_left <= 0:
            raise RuntimeError(
                f"this task has used its {lead.max_tokens:,} tokens; no phase can run"
            )

        budget = TaskBudget(max_tokens=tokens_left)
        client = AnthropicClient(self._config, self.tools)
        print_phase_start()
        try:
            with indented():
                note = run_exchange(client, self.tools, task, budget)
        finally:
            # An interrupted or failed phase still used its tokens.
            lead.add_phase(budget)
            print_phase_end(budget.steps, budget.tokens)
        return note or "[The phase ended without a note.]"
