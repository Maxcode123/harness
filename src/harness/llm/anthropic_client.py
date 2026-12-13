import os
from enum import StrEnum

import anthropic
from anthropic.types.beta import BetaMessageParam

from harness.llm.client import LLMClientConfig, LLMResponse
from harness.llm.errors import UnconfiguredLLMCredentialsError


class AnthropicLLMModel(StrEnum):
    OPUS_5_5 = "claude-opus-5-5"
    SONNET_5_5 = "claude-sonnet-5-5"
    HAIKU_5_5 = "claude-haiku-5-5"


DEFAULT_MODEL = AnthropicLLMModel.HAIKU_5_5


class AnthropicClient:
    """LLMClient backed by the Anthropic Messages API.

    Keeps the conversation history so each call to send_message continues the
    same chat.
    """

    def __init__(self, config: LLMClientConfig) -> None:
        self.config = config
        self._model = config.model or DEFAULT_MODEL
        self._client = None
        self._messages: list[BetaMessageParam] = []

    def send_message(self, message: str) -> LLMResponse:
        self._messages.append({"role": "user", "content": message})

        try:
            response = self._get_client().beta.messages.create(
                model=self._model,
                max_tokens=self.config.max_tokens,
                messages=self._messages,
            )
        except anthropic.APIError, UnconfiguredLLMCredentialsError:
            # Drop the unanswered user turn so the history stays valid for the next call.
            self._messages.pop()
            raise

        if response.stop_reason == "refusal":
            self._messages.pop()
            return LLMResponse(text="[Claude declined to respond to this request.]")

        # Append the full content (thinking blocks included), not just the text,
        # so the history stays append-only.
        self._messages.append({"role": "assistant", "content": response.content})

        text = "".join(block.text for block in response.content if block.type == "text")
        if response.stop_reason == "max_tokens":
            text += "\n[Response truncated: max_tokens reached.]"
        return LLMResponse(text=text)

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
