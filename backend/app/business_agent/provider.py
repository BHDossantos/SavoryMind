"""Wiring for the business agent.

It stays off until the server has both an AI key (Anthropic, OpenAI or
Gemini, picked the same way as every other AI feature) and
BUSINESS_AGENT_ENABLED=true, and only admins can run it. The agent only
proposes: nothing here sends, posts, pays or writes.
"""
from __future__ import annotations

import json
import os
from typing import Any, Callable, Dict, Mapping, Optional

from ..services import ai_client
from .core import ModelProvider

DEFAULT_MODEL = "claude-sonnet-5-5"

_KEY_HINT = "ANTHROPIC_API_KEY, OPENAI_API_KEY or GEMINI_API_KEY"


def agent_off_reason(env: Optional[Mapping[str, str]] = None) -> Optional[str]:
    """Why the agent is off, or None when it can run."""
    env = os.environ if env is None else env
    if env.get("BUSINESS_AGENT_ENABLED") != "true":
        return "Set BUSINESS_AGENT_ENABLED=true on the server to turn the business agent on."
    if ai_client.active_provider(env) is None:
        if (env.get("AI_PROVIDER") or "").strip():
            return (f"AI_PROVIDER is set to {env.get('AI_PROVIDER')!r} but that provider has no key; "
                    f"add its key ({_KEY_HINT}) on the server to turn the business agent on.")
        return f"Add an AI key ({_KEY_HINT}) on the server to turn the business agent on."
    return None


def anthropic_provider(client: Any, model: Optional[str] = None) -> ModelProvider:
    """A ModelProvider on the Claude Messages API.

    The schema is passed as the only tool and the model is made to call it,
    so the reply is the JSON the schema asks for.
    """

    def complete(req: Dict[str, Any]) -> str:
        name = req["json_schema"]["name"][:64]
        res = client.messages.create(
            model=model or DEFAULT_MODEL,
            max_tokens=req["max_output_tokens"],
            system=req["system"],
            messages=[{"role": "user", "content": req["input"]}],
            tools=[{"name": name, "description": "Return the shift result.", "input_schema": req["json_schema"]["schema"]}],
            tool_choice={"type": "tool", "name": name},
        )
        for block in getattr(res, "content", None) or []:
            if getattr(block, "type", None) == "tool_use":
                return json.dumps(getattr(block, "input", None))
        raise RuntimeError("model returned no result")

    return complete


def json_provider(provider: str, env: Optional[Mapping[str, str]] = None,
                  model: Optional[str] = None) -> ModelProvider:
    """A ModelProvider on OpenAI or Gemini structured JSON output.

    Same contract as anthropic_provider: returns the JSON text for the
    schema in the request, or raises so run_business_task reports a
    failed call (without the key: ai_client never puts it in errors).
    """

    def complete(req: Dict[str, Any]) -> str:
        result = ai_client.call_json(
            req["system"],
            req["input"],
            req["json_schema"]["schema"],
            provider=provider,
            model=model,
            max_tokens=req["max_output_tokens"],
            env=env,
        )
        if result is None:
            raise RuntimeError("model returned no result")
        return json.dumps(result)

    return complete


def provider_from_env(
    env: Optional[Mapping[str, str]] = None,
    client_factory: Optional[Callable[[str], Any]] = None,
) -> Optional[ModelProvider]:
    """The provider when the agent is on, otherwise None (run_business_task then returns blocked)."""
    env = os.environ if env is None else env
    if agent_off_reason(env):
        return None
    provider = ai_client.active_provider(env)
    if provider != ai_client.ANTHROPIC:
        # BUSINESS_AGENT_MODEL defaults to a Claude id, so it only applies on
        # Anthropic; elsewhere OPENAI_MODEL / GEMINI_MODEL / AI_MODEL pick it.
        return json_provider(provider, env)
    if client_factory is None:
        from anthropic import Anthropic

        def client_factory(key: str) -> Any:
            return Anthropic(api_key=key)

    return anthropic_provider(client_factory(env["ANTHROPIC_API_KEY"]), env.get("BUSINESS_AGENT_MODEL"))
