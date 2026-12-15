from enum import StrEnum


class AnthropicLLMModel(StrEnum):
    OPUS_5_5 = "claude-opus-5-5"
    SONNET_5_5 = "claude-sonnet-5-5"
    HAIKU_5_5 = "claude-haiku-5-5"


DEFAULT_ANTHROPIC_MODEL = AnthropicLLMModel.HAIKU_5_5
