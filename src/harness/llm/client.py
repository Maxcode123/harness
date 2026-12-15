from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel

from harness.tools import ToolCall, ToolResult


class LLMStopReason(StrEnum):
    END_TURN = "end_turn"
    TOOL_USE = "tool_use"
    MAX_TOKENS = "max_tokens"
    REFUSAL = "refusal"
    OTHER = "other"


class LLMUsage(BaseModel):
    input_tokens: int = 0  # cached input included
    cached_input_tokens: int = 0  # the part of input_tokens read from the cache
    output_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def __add__(self, other: "LLMUsage") -> "LLMUsage":
        return LLMUsage(
            input_tokens=self.input_tokens + other.input_tokens,
            cached_input_tokens=self.cached_input_tokens + other.cached_input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
        )


class LLMResponse(BaseModel):
    text: str
    stop_reason: LLMStopReason
    tool_calls: list[ToolCall] = []
    usage: LLMUsage = LLMUsage()


type LLMModel = str


class LLMClientConfig(BaseModel):
    model: LLMModel | None = None  # None -> the provider's own default
    max_tokens: int
    system_prompt: str | None = None


class LLMClient(Protocol):
    @property
    def context_tokens(self) -> int:
        """Tokens the conversation held after the last model call, its reply included."""
        ...

    def send_message(self, message: str | list[ToolResult]) -> LLMResponse:
        """Send a user message, or the results of the tool calls from the previous response."""
        ...

    def abort_exchange(self) -> None:
        """Drop the exchange in progress (the last user message and any tool rounds after it)."""
        ...

    def compact(self, instructions: str) -> LLMUsage:
        """Replace the history with a summary the model writes following instructions.

        Mid-exchange, the exchange's user message and the pending tool calls are kept,
        so the tool results can still be sent. Returns the tokens the summary used.
        """
        ...
