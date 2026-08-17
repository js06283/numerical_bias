"""Thin adapters for hosted and local models; no study logic belongs here."""
from __future__ import annotations

import json
import os


def _json_from_text(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)


class OpenAIChat:
    def __init__(self, model, api_key_env="OPENAI_API_KEY", base_url=None, json_mode=True):
        from openai import AsyncOpenAI
        kwargs = {"api_key": os.environ.get(api_key_env, "not-required")}
        if base_url: kwargs["base_url"] = base_url
        self.client = AsyncOpenAI(**kwargs); self.model = model; self.json_mode = json_mode

    async def complete(self, system, prompt, temperature):
        kwargs = dict(
            model=self.model, temperature=temperature,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}])
        if self.json_mode: kwargs["response_format"] = {"type": "json_object"}
        response = await self.client.chat.completions.create(**kwargs)
        text = response.choices[0].message.content
        usage = response.usage
        return {"parsed": _json_from_text(text), "raw": text, "model_version": response.model,
                "input_tokens": getattr(usage, "prompt_tokens", None),
                "output_tokens": getattr(usage, "completion_tokens", None)}


class AnthropicMessages:
    def __init__(self, model, api_key_env="ANTHROPIC_API_KEY"):
        from anthropic import AsyncAnthropic
        self.client = AsyncAnthropic(api_key=os.environ[api_key_env]); self.model = model

    async def complete(self, system, prompt, temperature):
        response = await self.client.messages.create(model=self.model, max_tokens=1200,
            temperature=temperature, system=system, messages=[{"role": "user", "content": prompt}])
        text = "".join(x.text for x in response.content if x.type == "text")
        return {"parsed": _json_from_text(text), "raw": text, "model_version": response.model,
                "input_tokens": response.usage.input_tokens, "output_tokens": response.usage.output_tokens}


def make_provider(name, model, base_url=None):
    if name == "openai": return OpenAIChat(model)
    if name == "anthropic": return AnthropicMessages(model)
    if name == "openai_compatible":
        url = base_url or os.environ.get("LOCAL_MODEL_BASE_URL", "http://localhost:8000/v1")
        return OpenAIChat(model, "LOCAL_MODEL_API_KEY", url, json_mode=False)
    raise ValueError(f"Unknown provider: {name}")
