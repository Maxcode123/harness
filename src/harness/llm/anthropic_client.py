import os
from collections.abc import Sequence

import anthropic
from anthropic import omit
from anthropic.types.beta import (
    BetaMessage,
    BetaMessageParam,
    BetaTextBlockParam,
    BetaToolParam,
    BetaToolResultBlockParam,
)

from harness.llm.client import LLMClientConfig, LLMResponse, LLMStopReason, LLMUsage
from harness.llm.const import DEFAULT_ANTHROPIC_MODEL
from harness.llm.errors import LLMRequestError, UnconfiguredLLMCredentialsError
from harness.tools import Tool, ToolCall, ToolResult

_STOP_REASONS = {
    "end_turn": LLMStopReason.END_TURN,
    "tool_use": LLMStopReason.TOOL_USE,
    "max_tokens": LLMStopReason.MAX_TOKENS,
    "refusal": LLMStopReason.REFUSAL,
}

_SUMMARY_INTRO = (
    "The conversation was compacted to save context: this summary, which you wrote, "
    "stands in for the messages that came before.\n\n"
)


class AnthropicClient:
    """LLMClient backed by the Anthropic Messages API.

    Keeps the conversation history so each call to send_message continues the
    same chat. An exchange is a user message plus any tool rounds that follow it;
    if one fails part-way, the whole exchange is dropped so the history never ends
    on a tool_use without its tool_result.

    compact() swaps the history for a summary, sent after the system prompt from then on.
    An exchange aborted after it compacted keeps that summary, which covers the
    exchange's work up to the compaction.
    """

    def __init__(self, config: LLMClientConfig, tools: Sequence[Tool]) -> None:
        self.config = config
        self.tools = list(tools)
        self._tool_params: list[BetaToolParam] = [
            {
                "name": t.name,
                "description": t.description,
                "input_schema": t.input_schema,
            }
            for t in self.tools
        ]
        self._model = config.model or DEFAULT_ANTHROPIC_MODEL
        self._client = None
        self._messages: list[BetaMessageParam] = []
        self._exchange_start: int | None = (
            None  # history length before the open exchange's user message
        )
        self._summary: str | None = None  # of the history compact() dropped
        self._context_tokens = 0

    @property
    def context_tokens(self) -> int:
        return self._context_tokens

    def send_message(self, message: str | list[ToolResult]) -> LLMResponse:
        if isinstance(message, str):
            self._exchange_start = len(self._messages)
            self._messages.append({"role": "user", "content": message})
        else:
            if not message or self._exchange_start is None:
                raise ValueError(
                    "tool results must answer the tool calls of the exchange in progress"
                )
            results: list[BetaToolResultBlockParam] = [
                {
                    "type": "tool_result",
                    "tool_use_id": r.tool_call_id,
                    "content": r.content,
                    "is_error": r.is_error,
                }
                for r in message
            ]
            self._messages.append({"role": "user", "content": results})

        response = self._create(self._messages)
        usage = _usage(response)

        if response.stop_reason == "refusal":
            self.abort_exchange()
            return LLMResponse(
                text="[Claude declined to respond to this request.]",
                stop_reason=LLMStopReason.REFUSAL,
                usage=usage,
            )

        content = response.content
        if response.stop_reason == "max_tokens" and any(
            b.type == "tool_use" for b in content
        ):
            # A tool call cut off mid-input can't be answered; keep only what came before it.
            content = [b for b in content if b.type != "tool_use"]
            if not any(b.type == "text" and b.text for b in content):
                self.abort_exchange()
                return LLMResponse(
                    text="[Response truncated mid tool call: max_tokens reached.]",
                    stop_reason=LLMStopReason.MAX_TOKENS,
                    usage=usage,
                )

        # Append the full content (thinking blocks included), not just the text,
        # so the history stays append-only.
        self._messages.append({"role": "assistant", "content": content})
        self._context_tokens = usage.total_tokens

        stop_reason = _STOP_REASONS.get(response.stop_reason or "", LLMStopReason.OTHER)
        if stop_reason != LLMStopReason.TOOL_USE:
            self._exchange_start = None

        text = "".join(b.text for b in content if b.type == "text")
        if stop_reason == LLMStopReason.MAX_TOKENS:
            text += "\n[Response truncated: max_tokens reached.]"
        tool_calls = [
            ToolCall(id=b.id, name=b.name, input=b.input)
            for b in content
            if b.type == "tool_use"
        ]
        return LLMResponse(
            text=text, stop_reason=stop_reason, tool_calls=tool_calls, usage=usage
        )

    def compact(self, instructions: str) -> LLMUsage:
        if self._exchange_start is None:
            to_summarize, kept = self._messages, []
        else:
            # The history ends on the pending tool calls, which can't be sent without
            # their results: summarize up to them, and keep them for the results to answer.
            to_summarize = self._messages[:-1]
            kept = [self._messages[self._exchange_start], self._messages[-1]]
        if not to_summarize:
            return LLMUsage()

        # Same request as the conversation's, plus the instructions, so the history is
        # read from the cache. tool_choice stays unset for that reason (changing it
        # invalidates the messages cache); any tool calls the model makes are ignored.
        response = self._create(_with_user_text(to_summarize, instructions))
        summary = "".join(b.text for b in response.content if b.type == "text")
        if response.stop_reason == "refusal" or not summary.strip():
            self.abort_exchange()
            raise LLMRequestError(
                "the model gave no summary to compact the context with"
            )
        if response.stop_reason == "max_tokens":
            summary += "\n[Summary truncated: max_tokens reached.]"

        self._summary = summary
        self._messages = kept
        if self._exchange_start is not None:
            self._exchange_start = 0
        # Unknown until the next call reports it; the summary is the bulk of it.
        self._context_tokens = response.usage.output_tokens
        return _usage(response)

    def abort_exchange(self) -> None:
        if self._exchange_start is not None:
            del self._messages[self._exchange_start :]
            self._exchange_start = None

    def _create(self, messages: list[BetaMessageParam]) -> BetaMessage:
        """One Messages API call on messages. On failure, aborts the open exchange."""
        try:
            return self._get_client().beta.messages.create(
                model=self._model,
                max_tokens=self.config.max_tokens,
                system=self._system() or omit,
                messages=messages,
                tools=self._tool_params or omit,
                # Caches the request up to its last block, so the next call, which repeats
                # it and adds to the end, reads that part from the cache (5-minute TTL).
                cache_control={"type": "ephemeral"},
            )
        except anthropic.APIError as e:
            self.abort_exchange()
            raise LLMRequestError(str(e)) from e
        except UnconfiguredLLMCredentialsError:
            self.abort_exchange()
            raise

    def _system(self) -> list[BetaTextBlockParam]:
        """The system prompt, then the summary of the compacted history if there is one.
        The prompt goes first so every request starts with it unchanged, and it stays cached."""
        blocks: list[BetaTextBlockParam] = []
        if self.config.system_prompt:
            blocks.append({"type": "text", "text": self.config.system_prompt})
        if self._summary:
            blocks.append({"type": "text", "text": _SUMMARY_INTRO + self._summary})
        return blocks

    def _get_client(self) -> anthropic.Anthropic:
        if self._client is None:
            self._client = self._build_client()

        return self._client

    def _build_client(self) -> anthropic.Anthropic:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if api_key is None:
            raise UnconfiguredLLMCredentialsError(
                "could not create Anthropic LLM client; ANTHROPIC_API_KEY environment variable is not set."
            )

        client = anthropic.Anthropic(api_key=api_key)
        return client


def _usage(response: BetaMessage) -> LLMUsage:
    u = response.usage
    return LLMUsage(
        input_tokens=u.input_tokens
        + (u.cache_creation_input_tokens or 0)
        + (u.cache_read_input_tokens or 0),
        cached_input_tokens=u.cache_read_input_tokens or 0,
        output_tokens=u.output_tokens,
    )


def _with_user_text(
    messages: list[BetaMessageParam], text: str
) -> list[BetaMessageParam]:
    """messages with text added as the last user turn, merged into it if the history
    already ends on one (the API wants user and assistant turns to alternate)."""
    if not messages or messages[-1]["role"] != "user":
        return [*messages, {"role": "user", "content": text}]

    content = messages[-1]["content"]
    blocks = (
        [BetaTextBlockParam(type="text", text=content)]
        if isinstance(content, str)
        else list(content)
    )
    blocks.append(BetaTextBlockParam(type="text", text=text))
    return [*messages[:-1], {"role": "user", "content": blocks}]
