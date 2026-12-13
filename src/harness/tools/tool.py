from collections.abc import Callable
from typing import Any

from pydantic import BaseModel


class Tool(BaseModel):
    name: str
    description: str
    input_schema: dict[str, Any]  # JSON Schema for the tool's input object
    run: Callable[..., str]  # called with the model's input as keyword arguments


class ToolCall(BaseModel):
    id: str
    name: str
    input: dict[str, Any]


class ToolResult(BaseModel):
    tool_call_id: str
    content: str
    is_error: bool = False
