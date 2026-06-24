from dataclasses import dataclass, field
from typing import Any
import json


@dataclass
class VLLMConfig:
    model: str
    base_url: str
    max_model_len: int = 8192
    dtype: str = "auto"
    seed: int = 42
    extra_args: dict = field(default_factory=dict)


def parse_vllm_response(response: dict[str, Any]) -> tuple[str, int, int]:
    choice = response["choices"][0]
    content = choice["message"]["content"]
    usage = response.get("usage", {})
    prompt_tokens = usage.get("prompt_tokens", 0)
    completion_tokens = usage.get("completion_tokens", 0)
    return content, prompt_tokens, completion_tokens


def parse_vllm_stream_chunk(chunk: str) -> tuple[str, bool]:
    data = json.loads(chunk)
    choices = data.get("choices", [])
    if not choices:
        return "", True
    delta = choices[0].get("delta", {})
    content = delta.get("content", "")
    finish_reason = choices[0].get("finish_reason")
    return content, finish_reason is not None
