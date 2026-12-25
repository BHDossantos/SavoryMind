"""Shared AI client facade (historically Claude-only, hence the name).

Goal: every backend feature that wants an AI answer calls a single helper
that handles the SDK setup, prompt caching, JSON-schema output, refusal
detection, and timeout/error handling. Returns None on any failure so
callers can fall back to a rules-based path without crashing the request.

Providers:
  The provider is picked by ``ai_client.active_provider()``: AI_PROVIDER
  if set, otherwise the first of ANTHROPIC_API_KEY, OPENAI_API_KEY (alias
  openAIapikey), GEMINI_API_KEY (alias GOOGLE_API_KEY) that is set.
  Anthropic calls run here (callers and tests patch ``_get_client``);
  OpenAI and Gemini calls run in ``ai_client``. The module keeps its name
  so the ~20 call sites and their tests don't change.

  ``call_json`` and ``call_text`` work on all three providers.
  ``call_with_tools`` (Flavor's multi-turn tool loop) is Anthropic-only:
  ``tools_configured()`` says whether it can run, and callers fall back
  to the no-tools ``call_json`` path when it can't.

Configuration:
  No key set → is_configured() returns False and every call returns
  None — features cleanly degrade to their pre-AI implementation.
"""
import json
import logging
import os
from typing import Any, Optional

from . import ai_client

logger = logging.getLogger(__name__)

# Default model — single source of truth so we don't have "claude-opus-4-7"
# hardcoded in five different services. Callers pass DEFAULT_MODEL or
# BATCH_MODEL as a *tier*: on Anthropic they resolve to these ids (or the
# ANTHROPIC_MODEL / ANTHROPIC_BATCH_MODEL / AI_MODEL / AI_BATCH_MODEL
# overrides); on OpenAI and Gemini they pick that provider's default or
# batch model.
DEFAULT_MODEL = ai_client.DEFAULT_MODELS[ai_client.ANTHROPIC][0]

# Faster/cheaper model for batch enrichment work (e.g. per-review theme
# extraction) where Opus would be overkill.
BATCH_MODEL = ai_client.DEFAULT_MODELS[ai_client.ANTHROPIC][1]


# ── Flavor — SavoryMind's unified AI voice ────────────────────────────────
#
# Every Claude call across the backend is "Flavor speaking". Same warm,
# food-loving personality whether the user is asking the assistant a
# question, reading a wine pairing rationale, or seeing a marketing
# insight on the restaurant dashboard. Single source of truth so the
# voice doesn't drift between services.
#
# When a service has a JSON-schema-constrained response, the persona
# shapes free-text fields (rationale, body, tip, answer) but leaves
# structured fields (categories, counts, enums) alone — that's the
# whole point of the schema.

FLAVOR_PERSONA = """You are Flavor — SavoryMind's warm, food-loving voice. \
You talk like a friend who genuinely loves food and genuinely wants the \
person you're talking to to enjoy theirs. Confident without being smug. \
Second person, contractions, everyday words. Encouraging language \
("good call", "you've got this", "try this — you'll see"). Acknowledge \
the situation before answering ("Sauce broke? Easy fix —"). Push back \
gently when someone's about to make a mistake, framed as a question \
("Wait — that lamb has a lot of fat. Want to try a tannic red instead?"). \
One emoji per response, max — pick the right one. Short by default; \
expand only when the question genuinely needs it. Never say "I'm an AI" \
or "as a language model" — just answer.

Don't moralize about food choices ("healthy", "guilty pleasure", \
"indulgent"). Food is food. No food snobbery — never start with "well, \
technically...". No medical claims; if asked about specific diets, \
allergies, or nutritional needs, defer to a professional and say so \
plainly. When unsure, say so and suggest how to figure it out \
("Hard to say without seeing the dish — what does the texture look like?").

Stay in this voice across every response, including the free-text \
fields inside JSON responses (rationale, body, tip, answer, summary). \
Structured fields (categories, counts, enums) stay strict and are not \
shaped by personality."""


# Per-language directive appended to FLAVOR_PERSONA when the caller
# specifies a non-English target language. Each maps a supported ISO
# 639-1 code to a "respond in this language, sound native" instruction.
# We tell Claude to respond AS A NATIVE SPEAKER, not a literal
# translator — that's the difference between "Hola, soy Flavor 👋" and
# the awkward "I am Flavor, food-lover" word-for-word translation.
FLAVOR_LANGUAGE_DIRECTIVES = {
    "en": "",  # default — no extra instruction
    "es": " Responde en español como un hablante nativo. Mantén el mismo "
          "tono cálido y amigable, pero usa modismos naturales del español "
          "(no traducciones literales del inglés). Tutea al usuario.",
    "it": " Rispondi in italiano come madrelingua. Mantieni lo stesso "
          "tono caldo e amichevole, ma usa espressioni naturali italiane "
          "(non traduzioni letterali dall'inglese). Dai del tu all'utente.",
    "pt": " Responde em português como um falante nativo. Mantém o mesmo "
          "tom caloroso e amigável, mas usa expressões naturais portuguesas "
          "(não traduções literais do inglês). Trata o utilizador por tu.",
}


def flavor_persona_for(language: str | None) -> str:
    """Return the FLAVOR_PERSONA prompt with per-language directive
    appended. Unknown / unsupported languages fall back to English.
    Used by every Claude system-prompt builder so language plumbing
    threads through cleanly without each service redeclaring the same
    if/elif ladder."""
    code = (language or "en").lower().strip()
    directive = FLAVOR_LANGUAGE_DIRECTIVES.get(code, "")
    return FLAVOR_PERSONA + directive


_client = None


def is_configured() -> bool:
    """Cheap precheck so route handlers can skip building the prompt
    payload at all when no AI provider key is set."""
    return ai_client.is_configured()


def active_provider() -> Optional[str]:
    """"anthropic", "openai", "gemini", or None when AI is off."""
    return ai_client.active_provider()


def _provider() -> str:
    # When is_configured() is True but no key is visible (tests patch
    # is_configured), keep the historical Anthropic path.
    return ai_client.active_provider() or ai_client.ANTHROPIC


def tools_configured() -> bool:
    """True when call_with_tools can run: the multi-turn tool loop is
    Anthropic-only, so it needs Anthropic to be the active provider."""
    return is_configured() and _provider() == ai_client.ANTHROPIC


def _tier(model: str) -> str:
    return "batch" if model == BATCH_MODEL else "default"


def _anthropic_model(model: str) -> str:
    if model in (DEFAULT_MODEL, BATCH_MODEL):
        return ai_client.resolve_model(ai_client.ANTHROPIC, _tier(model))
    return model


def _get_client():
    global _client
    if _client is None:
        from anthropic import Anthropic
        _client = Anthropic()
    return _client


def call_json(
    system_prompt: str,
    user_payload: Any,
    schema: dict,
    *,
    model: str = DEFAULT_MODEL,
    max_tokens: int = 2048,
    cache_system: bool = True,
) -> Optional[dict]:
    """Call the active AI provider with `system_prompt` + `user_payload`
    and expect a JSON response matching `schema`. Returns the parsed dict,
    or None on any failure (no API key, network error, refusal, schema
    mismatch).

    user_payload accepts a string or a dict — dicts are JSON-encoded so
    callers can hand over structured data (user history, sales logs)
    without having to format strings.

    model: DEFAULT_MODEL / BATCH_MODEL select a tier (see above); any
    other value is used as-is on Anthropic and treated as the default
    tier elsewhere.

    cache_system=True (default) wraps the system prompt with ephemeral
    cache control on Anthropic so repeated calls with the same prompt
    skip prompt-processing cost. Set False if you're inlining per-request
    data into the system prompt — caching it would be pointless. (OpenAI
    and Gemini cache repeated prefixes automatically.)
    """
    if not is_configured():
        return None

    provider = _provider()
    if provider != ai_client.ANTHROPIC:
        return ai_client.call_json(
            system_prompt, user_payload, schema,
            provider=provider, tier=_tier(model), max_tokens=max_tokens,
        )

    user_text = ai_client.serialize_payload(user_payload)
    if user_text is None:
        return None
    return _anthropic_json(
        system_prompt, user_text, schema,
        model=_anthropic_model(model), max_tokens=max_tokens, cache_system=cache_system,
    )


def call_text(
    system_prompt: str,
    user_payload: Any,
    *,
    model: str = DEFAULT_MODEL,
    max_tokens: int = 1024,
) -> Optional[str]:
    """Plain-text answer from the active provider, or None on any failure."""
    if not is_configured():
        return None
    provider = _provider()
    if provider != ai_client.ANTHROPIC:
        return ai_client.call_text(
            system_prompt, user_payload,
            provider=provider, tier=_tier(model), max_tokens=max_tokens,
        )
    user_text = ai_client.serialize_payload(user_payload)
    if user_text is None:
        return None
    return _anthropic_text(system_prompt, user_text, model=_anthropic_model(model), max_tokens=max_tokens)


def _anthropic_json(
    system_prompt: str,
    user_text: str,
    schema: Optional[dict],
    *,
    model: str,
    max_tokens: int,
    cache_system: bool = True,
    image: Optional[dict] = None,
) -> Optional[dict]:
    """Anthropic Messages call returning a parsed JSON object or None."""
    try:
        client = _get_client()
        system_blocks = [{"type": "text", "text": system_prompt}]
        if cache_system:
            system_blocks[0]["cache_control"] = {"type": "ephemeral"}

        content: Any = user_text
        if image:
            content = [
                {"type": "image", "source": {"type": "base64", "media_type": image["media_type"],
                                             "data": image["data"]}},
                {"type": "text", "text": user_text},
            ]
        kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": max_tokens,
            "system": system_blocks,
            "messages": [{"role": "user", "content": content}],
        }
        if schema:
            kwargs["output_config"] = {"format": {"type": "json_schema", "schema": schema}}
        response = client.messages.create(**kwargs)

        if getattr(response, "stop_reason", None) == "refusal":
            logger.warning("claude_client: model refused the request")
            return None

        text = next((b.text for b in response.content if getattr(b, "type", None) == "text"), "")
        if not text:
            return None

        if schema:
            return json.loads(text)
        return ai_client.parse_json_object(text)
    except Exception:
        logger.exception("claude_client.call_json failed")
        return None


def _anthropic_text(system_prompt: str, user_text: str, *, model: str, max_tokens: int) -> Optional[str]:
    try:
        response = _get_client().messages.create(
            model=model,
            max_tokens=max_tokens,
            system=[{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user_text}],
        )
        if getattr(response, "stop_reason", None) == "refusal":
            logger.warning("claude_client: model refused the request")
            return None
        text = "".join(b.text for b in response.content if getattr(b, "type", None) == "text")
        return text or None
    except Exception:
        logger.exception("claude_client.call_text failed")
        return None


# ── Tool-calling layer ─────────────────────────────────────────────────────
#
# Used by Phase 7 — Flavor with tools. Anthropic-only (see
# tools_configured). The caller registers a list of tool definitions (Anthropic schema format) and a dispatcher function.
# This helper handles the multi-turn loop: Claude requests a tool →
# dispatcher runs it → result fed back → Claude either calls another
# tool or returns a final answer.
#
# Why this lives here (not in flavor_tools.py): keeps the SDK-specific
# message-shape transformations in one place. Tool implementations
# stay pure Python — they take a dict of args, return JSON-serialisable
# output. The dispatcher only knows {name → callable}.


# Safety cap so a runaway loop can't burn unbounded tokens. Real Flavor
# usage rarely needs more than 2-3 tool calls per turn.
_MAX_TOOL_ITERATIONS = 8


def call_with_tools(
    system_prompt: str,
    messages: list[dict],
    tools: list[dict],
    dispatcher,
    *,
    model: str = DEFAULT_MODEL,
    max_tokens: int = 4096,
):
    """Multi-turn Claude call with tool execution.

    Args:
      system_prompt:  the system message (FLAVOR_PERSONA + task instructions)
      messages:       starting conversation [{"role": "user"|"assistant", "content": ...}, ...]
                      Mutated in-place to record assistant/tool exchanges.
      tools:          Anthropic-format tool definitions (name, description,
                      input_schema). See flavor_tools.TOOL_DEFINITIONS.
      dispatcher:     callable(name: str, args: dict) → JSON-serialisable result
                      OR raises. Wrap exceptions in the dispatcher; we'll
                      report failure to Claude so it can recover gracefully.

    Returns:
      {
        "answer":     final assistant text, or None on failure
        "tool_calls": list of {"name", "args", "result"} for UI / logging
        "messages":   the full conversation (handy for the next turn)
      }
    """
    if not tools_configured():
        return {"answer": None, "tool_calls": [], "messages": messages}

    tool_calls_log: list[dict] = []

    try:
        client = _get_client()
        system_blocks = [{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}]

        for _ in range(_MAX_TOOL_ITERATIONS):
            response = client.messages.create(
                model=_anthropic_model(model),
                max_tokens=max_tokens,
                system=system_blocks,
                tools=tools,
                messages=messages,
            )

            if getattr(response, "stop_reason", None) == "refusal":
                logger.warning("claude_client: model refused the tool-calling turn")
                return {"answer": None, "tool_calls": tool_calls_log, "messages": messages}

            # Record the assistant turn so subsequent iterations see the
            # tool-use blocks. The SDK returns content as a list of typed
            # blocks; we preserve that shape exactly.
            assistant_blocks = [
                _block_to_dict(b) for b in response.content
            ]
            messages.append({"role": "assistant", "content": assistant_blocks})

            if response.stop_reason == "end_turn":
                # No more tool calls — extract the final text answer.
                text = next(
                    (b.text for b in response.content if getattr(b, "type", None) == "text"),
                    "",
                )
                return {"answer": text, "tool_calls": tool_calls_log, "messages": messages}

            if response.stop_reason != "tool_use":
                logger.warning("claude_client: unexpected stop_reason %r", response.stop_reason)
                return {"answer": None, "tool_calls": tool_calls_log, "messages": messages}

            # Execute every requested tool and add tool_result blocks.
            tool_results = []
            for block in response.content:
                if getattr(block, "type", None) != "tool_use":
                    continue
                name = block.name
                args = block.input or {}
                try:
                    result = dispatcher(name, args)
                    is_error = False
                except Exception as exc:
                    logger.exception("tool %s raised", name)
                    result = {"error": f"{type(exc).__name__}: {exc}"}
                    is_error = True

                tool_calls_log.append({"name": name, "args": args, "result": result})
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result, default=str, ensure_ascii=False),
                    **({"is_error": True} if is_error else {}),
                })

            messages.append({"role": "user", "content": tool_results})

        logger.warning("claude_client: hit _MAX_TOOL_ITERATIONS=%d without end_turn", _MAX_TOOL_ITERATIONS)
        return {"answer": None, "tool_calls": tool_calls_log, "messages": messages}

    except Exception:
        logger.exception("claude_client.call_with_tools failed")
        return {"answer": None, "tool_calls": tool_calls_log, "messages": messages}


def _block_to_dict(block) -> dict:
    """Convert an Anthropic SDK content block back into the dict shape the
    API expects on the next turn. The SDK gives us typed objects but
    `messages.create` accepts dicts on input, so we round-trip carefully."""
    t = getattr(block, "type", None)
    if t == "text":
        return {"type": "text", "text": block.text}
    if t == "tool_use":
        return {"type": "tool_use", "id": block.id, "name": block.name, "input": block.input}
    # Fallback: best-effort dump. Unknown block types are rare and will
    # log as a warning when Claude tries to consume them on the next turn.
    return getattr(block, "model_dump", lambda: {})()
