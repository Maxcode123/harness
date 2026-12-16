from collections.abc import Sequence
from pathlib import Path

from harness.const import DEFAULT_MAX_TOKENS
from harness.context.const import COMPACT_AT
from harness.display import enable_input_history, print_usage
from harness.errors import HarnessError
from harness.exchange import run_exchange
from harness.guardrails import TaskBudget
from harness.llm.anthropic_client import AnthropicClient
from harness.llm.client import LLMClient, LLMClientConfig, LLMUsage
from harness.phases import PhaseRunner
from harness.phases.const import LEAD
from harness.prompt import system_prompt
from harness.tools import Tool
from harness.tools.const import MEMORY_DIR
from harness.tools.files import file_tools
from harness.tools.memory import memory_tools
from harness.tools.shell import shell_tools


def load_tools() -> list[Tool]:
    return file_tools(Path.cwd()) + shell_tools(Path.cwd()) + memory_tools(MEMORY_DIR)


def load_client(tools: Sequence[Tool]) -> LLMClient:
    config = LLMClientConfig(
        max_tokens=DEFAULT_MAX_TOKENS, system_prompt=system_prompt(Path.cwd(), LEAD)
    )
    return AnthropicClient(config, tools)


if __name__ == "__main__":
    enable_input_history()
    phases = PhaseRunner(Path.cwd(), load_tools())
    tools = [*phases.tools, phases.tool()]
    client = load_client(tools)
    session_steps, session_usage = 0, LLMUsage()
    try:
        while True:
            user_input = input("\n> ")

            if len(user_input.strip()) == 0:
                continue

            budget = TaskBudget()
            phases.start_task(budget)
            try:
                text = run_exchange(client, tools, user_input, budget)
            except KeyboardInterrupt:
                client.abort_exchange()
                text = "\n[Interrupted; this exchange was discarded.]"
            except HarnessError as e:
                text = f"\n[Error: {e}]"
            else:
                text = f"\nharness: {text}"

            # Discarded exchanges still used tokens, so they count toward the session.
            session_steps += budget.steps + budget.phase_steps
            session_usage += budget.usage
            print(text)
            print_usage(session_steps, session_usage, client.context_tokens, COMPACT_AT)

    except (KeyboardInterrupt, EOFError):
        print("\nClosing harness")
