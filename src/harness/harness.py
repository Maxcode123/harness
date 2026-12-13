from harness.const import DEFAULT_MAX_TOKENS
from harness.llm.anthropic_client import AnthropicClient
from harness.llm.client import LLMClient, LLMClientConfig


def load_client() -> LLMClient:
    config = LLMClientConfig(max_tokens=DEFAULT_MAX_TOKENS)
    return AnthropicClient(config)


if __name__ == "__main__":
    try:
        client = load_client()
        while True:
            user_input = input("\n> ")

            if len(user_input.strip()) == 0:
                continue

            response = client.send_message(user_input)
            print("\nharness:", response.text)
    except KeyboardInterrupt, EOFError:
        print("\nClosing harness")
