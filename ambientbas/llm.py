"""Minimal OpenAI-compatible chat client with tool calling (llama.cpp server, Ollama, vLLM ...)."""
from __future__ import annotations

import json
import os
import time

import httpx

ENDPOINTS = {
    "glm-5.3-flash": {"base": os.environ.get("GLM_BASE", "http://127.0.0.1:8002/v1"), "model": "glm-5.3-flash",
                      "extra": {"chat_template_kwargs": {"reasoning_effort": "low"}}},
    "glm-5.3-flash-high": {"base": os.environ.get("GLM_BASE", "http://127.0.0.1:8002/v1"), "model": "glm-5.3-flash",
                           "extra": {"chat_template_kwargs": {"reasoning_effort": "high"}}},
    "qwen3.6-27b": {"base": os.environ.get("OLLAMA_BASE", "http://127.0.0.1:11434/v1"), "model": "qwen3.6:27b",
                    "extra": {"reasoning_effort": "none"}},
    "gemma4-31b": {"base": os.environ.get("OLLAMA_BASE", "http://127.0.0.1:11434/v1"), "model": "gemma4:31b", "extra": {}},
}


class LLM:
    def __init__(self, name: str, temperature: float = 0.2, max_tokens: int = 3000, timeout: float = 600.0):
        cfg = ENDPOINTS[name]
        self.name = name
        self.base, self.model, self.extra = cfg["base"], cfg["model"], cfg["extra"]
        self.temperature, self.max_tokens = temperature, max_tokens
        self.client = httpx.Client(timeout=timeout)
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.wall_s = 0.0
        self.errors = 0

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        body = {"model": self.model, "messages": messages, "temperature": self.temperature,
                "max_tokens": self.max_tokens, **self.extra}
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto"
        for attempt in range(4):
            t0 = time.time()
            try:
                r = self.client.post(f"{self.base}/chat/completions", json=body)
                r.raise_for_status()
                d = r.json()
                self.wall_s += time.time() - t0
                self.calls += 1
                u = d.get("usage") or {}
                self.prompt_tokens += int(u.get("prompt_tokens", 0) or 0)
                self.completion_tokens += int(u.get("completion_tokens", 0) or 0)
                return d["choices"][0]["message"]
            except Exception as e:  # noqa: BLE001
                self.errors += 1
                self.wall_s += time.time() - t0
                if attempt == 3:
                    return {"role": "assistant", "content": f"[LLM error: {e!r}]"}
                time.sleep(5 * (attempt + 1))
        return {"role": "assistant", "content": ""}

    def stats(self) -> dict:
        return {"llm": self.name, "calls": self.calls, "prompt_tokens": self.prompt_tokens,
                "completion_tokens": self.completion_tokens, "llm_wall_s": round(self.wall_s, 1), "errors": self.errors}


def parse_args(tc: dict) -> dict:
    a = tc.get("function", {}).get("arguments", "{}")
    if isinstance(a, dict):
        return a
    try:
        return json.loads(a or "{}")
    except json.JSONDecodeError:
        try:
            return json.loads(a.strip().rstrip("`").split("```")[-1])
        except Exception:  # noqa: BLE001
            return {"_raw": a}
