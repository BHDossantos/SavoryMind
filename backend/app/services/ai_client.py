"""Provider-neutral AI client: Anthropic, OpenAI or Google Gemini.

Every AI feature in the backend goes through ``claude_client`` (the name
is kept so the ~20 callers and their tests don't change). That module
asks this one which provider to use and, for OpenAI and Gemini, hands
the call over to the functions here.

Which provider runs
-------------------
``AI_PROVIDER`` picks one explicitly: ``anthropic`` (alias ``claude``),
``openai`` or ``gemini`` (alias ``google``). When it is set but that
provider has no key, AI stays off (we don't silently switch to another
vendor the operator didn't choose). When it is unset, the first provider
with a key wins, in this order:

  1. Anthropic — ``ANTHROPIC_API_KEY``
  2. OpenAI    — ``OPENAI_API_KEY`` (``openAIapikey`` is accepted as an alias)
  3. Gemini    — ``GEMINI_API_KEY`` (``GOOGLE_API_KEY`` is accepted as an alias)

No key at all → ``active_provider()`` is None, every call returns None and
features fall back to their rules-based / sample answers exactly as before.

Models
------
Each provider has a "default" tier (quality) and a "batch" tier (cheap,
used for bulk enrichment). Overrides, most specific first:

  default tier: ``<PROVIDER>_MODEL`` → ``AI_MODEL`` → built-in default
  batch tier:   ``<PROVIDER>_BATCH_MODEL`` → ``AI_BATCH_MODEL`` → built-in default

where ``<PROVIDER>`` is ``ANTHROPIC``, ``OPENAI`` or ``GEMINI``.

Failure contract
----------------
``call_json`` returns the parsed dict or None; ``call_text`` returns the
text or None. Any SDK/network error, timeout, refusal, truncated output
or unparseable JSON → None, so callers keep their fallback path. Keys are
never logged; errors are logged by exception type (and HTTP status) only.
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any, Mapping, Optional

import httpx

logger = logging.getLogger(__name__)

ANTHROPIC = "anthropic"
OPENAI = "openai"
GEMINI = "gemini"

# Auto-selection order when AI_PROVIDER is not set.
PROVIDERS: tuple[str, ...] = (ANTHROPIC, OPENAI, GEMINI)

# Env var names read for each provider's key, first match wins.
KEY_ENV_VARS: dict[str, tuple[str, ...]] = {
    ANTHROPIC: ("ANTHROPIC_API_KEY",),
    OPENAI: ("OPENAI_API_KEY", "openAIapikey"),
    GEMINI: ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
}

_PROVIDER_ALIASES = {
    "anthropic": ANTHROPIC,
    "claude": ANTHROPIC,
    "openai": OPENAI,
    "gemini": GEMINI,
    "google": GEMINI,
}

# (default tier, batch tier). Anthropic values match what the backend has
# used since the first Claude feature; OpenAI/Gemini are non-reasoning
# models so the max_tokens budgets the callers pass are spent on output.
DEFAULT_MODELS: dict[str, tuple[str, str]] = {
    ANTHROPIC: ("claude-opus-4-7", "claude-haiku-4-5-20251001"),
    OPENAI: ("gpt-4.1", "gpt-4.1-mini"),
    GEMINI: ("gemini-2.5-flash", "gemini-2.5-flash-lite"),
}

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"

# Seconds. One request should never hold a worker for longer than this.
REQUEST_TIMEOUT = 60.0

# Extra output budget for models that think before answering (OpenAI
# gpt-5 / o-series, Gemini models whose thinking can't be switched off).
# Thinking tokens count against the output cap, so without headroom the
# JSON would be cut off.
_REASONING_HEADROOM = 4096


def _env(env: Optional[Mapping[str, str]]) -> Mapping[str, str]:
    return os.environ if env is None else env


def normalize_provider(name: Optional[str]) -> Optional[str]:
    """Map a user-written provider name to one of PROVIDERS, or None."""
    if not name:
        return None
    return _PROVIDER_ALIASES.get(name.strip().lower())


def api_key_for(provider: str, env: Optional[Mapping[str, str]] = None) -> Optional[str]:
    """The key for `provider` from the environment, or None."""
    e = _env(env)
    for var in KEY_ENV_VARS.get(provider, ()):
        value = (e.get(var) or "").strip()
        if value:
            return value
    return None


_warned: set[str] = set()


def _warn_once(key: str, msg: str, *args: Any) -> None:
    if key not in _warned:
        _warned.add(key)
        logger.warning(msg, *args)


def active_provider(env: Optional[Mapping[str, str]] = None) -> Optional[str]:
    """The provider AI calls go to, or None when AI is off."""
    e = _env(env)
    raw = (e.get("AI_PROVIDER") or "").strip()
    if raw:
        chosen = normalize_provider(raw)
        if chosen is None:
            _warn_once(f"bad:{raw}", "ai_client: AI_PROVIDER=%r is not one of anthropic, openai, gemini; "
                       "picking the first provider with a key instead", raw)
        elif api_key_for(chosen, e):
            return chosen
        else:
            _warn_once(f"nokey:{chosen}", "ai_client: AI_PROVIDER=%s but no key for it is set; AI features are off",
                       chosen)
            return None
    for provider in PROVIDERS:
        if api_key_for(provider, e):
            return provider
    return None


def is_configured(env: Optional[Mapping[str, str]] = None) -> bool:
    return active_provider(env) is not None


def resolve_model(provider: str, tier: str = "default", env: Optional[Mapping[str, str]] = None) -> str:
    """Model id for `provider` at `tier` ("default" or "batch"), honouring env overrides."""
    e = _env(env)
    prefix = provider.upper()
    default_model, batch_model = DEFAULT_MODELS[provider]
    if tier == "batch":
        candidates = (e.get(f"{prefix}_BATCH_MODEL"), e.get("AI_BATCH_MODEL"), batch_model)
    else:
        candidates = (e.get(f"{prefix}_MODEL"), e.get("AI_MODEL"), default_model)
    return next(c.strip() for c in candidates if c and c.strip())


# ── helpers shared by every provider ──────────────────────────────────────


def serialize_payload(user_payload: Any) -> Optional[str]:
    """Strings pass through; anything else is JSON-encoded. None on failure."""
    if isinstance(user_payload, str):
        return user_payload
    try:
        return json.dumps(user_payload, default=str, ensure_ascii=False)
    except Exception:
        logger.warning("ai_client: failed to serialize user_payload")
        return None


def parse_json_object(text: Optional[str]) -> Optional[dict]:
    """Parse a JSON object out of model text (tolerates ``` fences). None if it isn't one."""
    if not text:
        return None
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.rsplit("```", 1)[0]
    try:
        parsed = json.loads(cleaned.strip())
    except (ValueError, TypeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _log_failure(provider: str, exc: BaseException) -> None:
    status = getattr(exc, "status_code", None)
    if status is None:
        status = getattr(getattr(exc, "response", None), "status_code", None)
    if status is not None:
        logger.warning("ai_client: %s call failed: %s (HTTP %s)", provider, type(exc).__name__, status)
    else:
        logger.warning("ai_client: %s call failed: %s", provider, type(exc).__name__)


def _is_reasoning_openai_model(model: str) -> bool:
    m = model.lower()
    return m.startswith(("gpt-5", "o1", "o3", "o4"))


# ── OpenAI ────────────────────────────────────────────────────────────────

_openai_clients: dict[str, Any] = {}


def _get_openai_client(api_key: str):
    client = _openai_clients.get(api_key)
    if client is None:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, timeout=REQUEST_TIMEOUT, max_retries=1)
        _openai_clients[api_key] = client
    return client


def _openai_user_content(text: str, image: Optional[dict]):
    if not image:
        return text
    return [
        {"type": "text", "text": text},
        {"type": "image_url",
         "image_url": {"url": f"data:{image['media_type']};base64,{image['data']}"}},
    ]


def _openai_complete(
    *, api_key: str, model: str, system_prompt: str, user_text: str,
    max_tokens: int, response_format: Optional[dict], image: Optional[dict],
) -> Optional[str]:
    budget = max_tokens + (_REASONING_HEADROOM if _is_reasoning_openai_model(model) else 0)
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": _openai_user_content(user_text, image)},
        ],
        "max_completion_tokens": budget,
    }
    if response_format is not None:
        kwargs["response_format"] = response_format
    response = _get_openai_client(api_key).chat.completions.create(**kwargs)
    choice = response.choices[0]
    message = choice.message
    if getattr(message, "refusal", None):
        logger.warning("ai_client: openai model refused the request")
        return None
    if getattr(choice, "finish_reason", None) == "length":
        logger.warning("ai_client: openai output hit the token limit")
        return None
    return message.content or None


# ── Gemini (REST via httpx) ───────────────────────────────────────────────


def _gemini_post(url: str, headers: dict, body: dict) -> dict:
    """POST to the Gemini API and return the JSON body. Raises on HTTP errors."""
    response = httpx.post(url, headers=headers, json=body, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json()


def _gemini_complete(
    *, api_key: str, model: str, system_prompt: str, user_text: str,
    max_tokens: int, want_json: bool, schema: Optional[dict], image: Optional[dict],
) -> Optional[str]:
    model_id = model[len("models/"):] if model.startswith("models/") else model
    parts: list[dict] = [{"text": user_text}]
    if image:
        parts.append({"inlineData": {"mimeType": image["media_type"], "data": image["data"]}})

    generation: dict[str, Any] = {"maxOutputTokens": max_tokens}
    if model_id.startswith("gemini-2.5-flash"):
        # Flash models can skip thinking; the callers' budgets assume no thinking.
        generation["thinkingConfig"] = {"thinkingBudget": 0}
    else:
        generation["maxOutputTokens"] = max_tokens + _REASONING_HEADROOM
    if want_json:
        generation["responseMimeType"] = "application/json"
        if schema:
            generation["responseJsonSchema"] = schema

    body = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": generation,
    }
    # Key goes in a header, never the URL, so it can't end up in an
    # exception message or an access log.
    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
    data = _gemini_post(f"{GEMINI_API_BASE}/models/{model_id}:generateContent", headers, body)

    candidates = data.get("candidates") or []
    if not candidates:
        logger.warning("ai_client: gemini returned no candidates (blocked or empty)")
        return None
    candidate = candidates[0]
    finish = candidate.get("finishReason")
    if finish not in (None, "STOP"):
        logger.warning("ai_client: gemini finished with %s", finish)
        return None
    text = "".join(
        p.get("text", "")
        for p in (candidate.get("content") or {}).get("parts") or []
        if not p.get("thought")
    )
    return text or None


# ── public calls ──────────────────────────────────────────────────────────


def call_json(
    system_prompt: str,
    user_payload: Any,
    schema: Optional[dict] = None,
    *,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    tier: str = "default",
    max_tokens: int = 2048,
    image: Optional[dict] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[dict]:
    """System prompt + user content → parsed JSON object, or None on any failure.

    schema:   JSON Schema the answer should follow. None asks for "a JSON
              object" without a schema (the caller validates keys itself).
    provider: force a provider; default is active_provider(env).
    model:    exact model id; default is resolve_model(provider, tier, env).
    image:    optional {"media_type": "image/png", "data": <base64 str>}.
    """
    provider = provider or active_provider(env)
    if provider is None:
        return None
    api_key = api_key_for(provider, env)
    if not api_key:
        return None
    user_text = serialize_payload(user_payload)
    if user_text is None:
        return None
    model = model or resolve_model(provider, tier, env)

    if provider == ANTHROPIC:
        from . import claude_client
        return claude_client._anthropic_json(
            system_prompt, user_text, schema, model=model, max_tokens=max_tokens,
            cache_system=True, image=image,
        )

    try:
        if provider == OPENAI:
            if schema:
                # strict=False: our schemas were written for Claude and don't
                # all meet OpenAI's strict-mode rules (every property required,
                # additionalProperties false). Non-strict still guides output;
                # callers validate the keys they rely on.
                response_format = {"type": "json_schema",
                                   "json_schema": {"name": "response", "schema": schema, "strict": False}}
                system = system_prompt
            else:
                response_format = {"type": "json_object"}
                system = f"{system_prompt}\n\nRespond with a single JSON object."
            text = _openai_complete(
                api_key=api_key, model=model, system_prompt=system, user_text=user_text,
                max_tokens=max_tokens, response_format=response_format, image=image,
            )
        elif provider == GEMINI:
            text = _gemini_complete(
                api_key=api_key, model=model, system_prompt=system_prompt, user_text=user_text,
                max_tokens=max_tokens, want_json=True, schema=schema, image=image,
            )
        else:
            return None
    except Exception as exc:
        _log_failure(provider, exc)
        return None

    parsed = parse_json_object(text)
    if parsed is None and text:
        logger.warning("ai_client: %s returned text that is not a JSON object", provider)
    return parsed


def call_text(
    system_prompt: str,
    user_payload: Any,
    *,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    tier: str = "default",
    max_tokens: int = 1024,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[str]:
    """System prompt + user content → plain text answer, or None on any failure."""
    provider = provider or active_provider(env)
    if provider is None:
        return None
    api_key = api_key_for(provider, env)
    if not api_key:
        return None
    user_text = serialize_payload(user_payload)
    if user_text is None:
        return None
    model = model or resolve_model(provider, tier, env)

    if provider == ANTHROPIC:
        from . import claude_client
        return claude_client._anthropic_text(system_prompt, user_text, model=model, max_tokens=max_tokens)

    try:
        if provider == OPENAI:
            return _openai_complete(
                api_key=api_key, model=model, system_prompt=system_prompt, user_text=user_text,
                max_tokens=max_tokens, response_format=None, image=None,
            )
        if provider == GEMINI:
            return _gemini_complete(
                api_key=api_key, model=model, system_prompt=system_prompt, user_text=user_text,
                max_tokens=max_tokens, want_json=False, schema=None, image=None,
            )
    except Exception as exc:
        _log_failure(provider, exc)
    return None
