from typing import Protocol

from pydantic import BaseModel


class LLMResponse(BaseModel):
    text: str


type LLMModel = str


class LLMClientConfig(BaseModel):
    model: LLMModel | None = None  # None -> the provider's own default
    max_tokens: int


class LLMClient(Protocol):
    def send_message(self, message: str) -> LLMResponse: ...
