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
    output_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def __add__(self, other: LLMUsage) -> LLMUsage:
        return LLMUsage(
            input_tokens=self.input_tokens + other.input_tokens,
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


class LLMClient(Protocol):
    def send_message(self, message: str | list[ToolResult]) -> LLMResponse:
        """Send a user message, or the results of the tool calls from the previous response."""
        ...

    def abort_exchange(self) -> None:
        """Drop the exchange in progress (the last user message and any tool rounds after it)."""
        ...
