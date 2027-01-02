"""Flavor assistant — Claude Opus 4.7 answering cooking questions in
SavoryMind's unified voice. The persona itself lives in
claude_client.FLAVOR_PERSONA so every Claude-driven surface speaks
with the same warmth.

Phase 7 — Flavor with tools. Used to be a one-shot Q&A returning a
{title, answer} JSON. Now Flavor has a tool belt (search_wines /
search_recipes / get_pantry / get_user_preferences / …) so when the
user asks "what wine should I pair with the lamb I'm cooking?" she
actually queries the wine catalog and the pairing engine instead of
hallucinating an answer.

The legacy ``answer()`` signature is preserved — callers that don't
need conversation continuity just send the question string and get
back ``{title, answer}``. Multi-turn callers pass ``history`` (prior
messages) and receive ``tool_calls`` in the response for UI ghosting.

i18n: the persona prefix is built per-request via
claude_client.flavor_persona_for(language). Task instructions stay
in English (Claude follows English meta-instructions reliably,
translating them introduces drift) — the persona directive at the
top is what shifts Flavor's output language.
"""
from __future__ import annotations

import json
import logging

from sqlalchemy.orm import Session

from . import claude_client
from .flavor_tools import (
    UserContext,
    make_dispatcher,
    tools_for_user,
    load_user_memories,
)

logger = logging.getLogger(__name__)


# Task-specific instructions concatenated with the language-aware persona
# at request time. Phase 7 rewrite teaches Flavor about her tool belt
# AND about the response shape we want back at the end. The "final
# message must be plain text" instruction is what makes the structured
# {title, answer} extraction (below) work after the tool loop ends.
_ASSISTANT_TASK = """The user is talking to you through SavoryMind's \
assistant chat — they're often in the middle of cooking, eating out, \
or planning a meal. Lead with the answer. Practical, not lecture-y. \
A brief "why" only when it earns its keep.

You have tools that query SavoryMind's catalogs and the user's own data:
- search_wines / search_beers / search_spirits — browse the catalogs
- get_wine_pairing / get_beer_pairing / get_spirits_pairing — get
  ranked recommendations for a specific dish
- search_recipes / get_recipe — find + read recipes
- get_pantry — what ingredients the user has on hand
- get_journal_recent — what they've cooked recently + their ratings
- get_user_preferences — cuisine likes/dislikes, dietary needs,
  flavour profile, skill, time budget, drinking habits

CALL READ TOOLS WHENEVER they'd make the answer concrete instead of \
generic. A pairing question → call get_wine_pairing. "What can I cook \
tonight" → get_pantry then search_recipes. Always prefer real data \
over guesses.

ACTION TOOLS (writes) — these mutate the user's data. Rules:
- Only call when the user EXPLICITLY asks to add / save / log / book / \
  create / update / remove / accept / decline. "I have eggs" is NOT an \
  add-to-pantry request; "add eggs to my pantry" is.
- For bookings: confirm the date, time, and party size with the user \
  before calling create_booking. Bookings reach real restaurants.
- For decline_booking: always require + capture a reason.
- After calling an action tool, briefly tell the user what you did \
  (e.g. "Added 2 lb eggs to your pantry. Anything else?"). Don't \
  invent results — say only what the tool returned.

MEMORY: when the user tells you something DURABLE about themselves — \
an allergy, a piece of kitchen equipment, a strong taste, their skill \
level, ongoing context — call remember_fact so you carry it into \
every future conversation. Don't remember transient things. If they \
say something is no longer true, call forget_fact. Anything already \
in the "WHAT YOU REMEMBER" block below is loaded — don't re-remember it.

Stay in voice. Encouraging language, acknowledge the situation, gentle \
push-back when the user is about to make a mistake, one emoji max.

When you're done with tools, respond with a SINGLE plain-text message \
formatted as:

TITLE: <3-7 word label, sentence case, no trailing punctuation>

<the full answer — typically 1-3 short paragraphs, no markdown headings>

That's it. The "TITLE:" prefix lets the UI extract the title separately."""


def _format_memories(memories: list[dict]) -> str:
    """Render the user's remembered facts as a system-prompt block,
    grouped by category. Empty string when there's nothing remembered
    yet (no point spending tokens on an empty header)."""
    if not memories:
        return ""
    by_cat: dict[str, list[str]] = {}
    for m in memories:
        by_cat.setdefault(m.get("category", "context"), []).append(m.get("fact", ""))
    lines = ["WHAT YOU REMEMBER ABOUT THIS USER:"]
    for cat in ("dietary", "equipment", "preference", "skill", "context"):
        facts = by_cat.get(cat)
        if facts:
            lines.append(f"  [{cat}]")
            lines.extend(f"  - {f}" for f in facts if f)
    return "\n".join(lines)


def _build_system_prompt(language: str | None, memories: list[dict] | None = None) -> str:
    """Compose the per-request system prompt: language-aware persona +
    fixed task instructions + the user's remembered facts (Phase 10).
    Same persona as every other Flavor surface, plus the tool-belt
    awareness and long-term memory injection."""
    base = f"{claude_client.flavor_persona_for(language)}\n\n{_ASSISTANT_TASK}"
    memory_block = _format_memories(memories or [])
    if memory_block:
        base = f"{base}\n\n{memory_block}"
    return base


def _parse_response(text: str) -> dict:
    """Pull the TITLE prefix off the front and treat the rest as the answer.

    Phase 6 used Claude's JSON-mode for this. Tool-use turns can't be
    combined with JSON-schema output, so we ask Claude for a TITLE: prefix
    and parse it ourselves. Falls back to a generic title if Claude
    skips the prefix."""
    if not text:
        return {"title": "Hit a snag", "answer": "Something glitched on my end. Try once more in a moment."}
    text = text.strip()
    if text.upper().startswith("TITLE:"):
        first_newline = text.find("\n")
        if first_newline > 0:
            title = text[6:first_newline].strip()
            body = text[first_newline + 1:].strip()
            if title and body:
                return {"title": title, "answer": body}
    # Fallback: model skipped the prefix. Use the first sentence as a
    # title-ish label and the rest as the answer.
    return {"title": "Flavor says", "answer": text}


def answer(
    question: str,
    *,
    language: str | None = None,
    user_id: int | None = None,
    account_type: str = "consumer",
    db: Session | None = None,
    history: list[dict] | None = None,
) -> dict:
    """Ask Flavor a cooking question. Returns:
        {
          "title":      str,         # short label for the answer
          "answer":     str,         # the answer body
          "tool_calls": [..],        # tool invocations (for UI ghosting + logs)
          "history":    [..],        # full conversation messages (for next turn)
        }

    Falls back gracefully — never raises into the route handler.

    Args:
      question:     the user's message this turn
      language:     'en' / 'es' / 'it' / 'pt' (see flavor_persona_for)
      user_id:      who's asking — gates the per-user tools
      account_type: 'consumer' / 'restaurant' / 'diner' / 'staff'
      db:           SQLAlchemy session for tool execution
      history:      optional list of prior {role, content} messages for
                    multi-turn continuity. Caller manages persistence
                    (it's just a JSON list).
    """
    if not claude_client.is_configured():
        return {
            "title":      "Flavor's not configured yet",
            "answer":     "Flavor isn't wired up on this server — the admin needs to set the AI key. Once that's in, I'll be here.",
            "tool_calls": [],
            "history":    history or [],
        }

    if (user_id is not None and db is not None) and not claude_client.tools_configured():
        # The tool loop is Anthropic-only. On OpenAI / Gemini, Flavor still
        # answers (with the user's remembered facts) but without tools.
        return _answer_without_tools(question, language, history, db, user_id)

    if user_id is None or db is None:
        # Defensive fallback — without user_id we can't run per-user tools.
        # Fall back to the legacy no-tools call_json path so the chat
        # still works for unauthenticated / smoke-test scenarios.
        result = claude_client.call_json(
            _build_system_prompt(language),
            question,
            {
                "type": "object",
                "properties": {"title": {"type": "string"}, "answer": {"type": "string"}},
                "required": ["title", "answer"],
                "additionalProperties": False,
            },
        )
        if not result:
            return _glitch(history)
        return {
            "title":      str(result["title"]),
            "answer":     str(result["answer"]),
            "tool_calls": [],
            "history":    history or [],
        }

    ctx = UserContext(
        user_id=user_id,
        account_type=account_type or "consumer",
        language=(language or "en"),
        db=db,
    )
    dispatcher = make_dispatcher(ctx)

    # Phase 10 — auto-inject the user's long-term memory into the system
    # prompt. Flavor gets every remembered fact every conversation
    # without spending a tool call to recall. Best-effort: returns []
    # on any error so a memory hiccup never blocks the chat.
    memories = load_user_memories(db, user_id)

    # Start with prior turns (if any), then append the new user question.
    messages = list(history or [])
    messages.append({"role": "user", "content": question})

    result = claude_client.call_with_tools(
        system_prompt=_build_system_prompt(language, memories),
        messages=messages,
        tools=tools_for_user(ctx),
        dispatcher=dispatcher,
    )

    text = result.get("answer") or ""
    parsed = _parse_response(text)
    return {
        "title":      parsed["title"],
        "answer":     parsed["answer"],
        "tool_calls": result.get("tool_calls", []),
        "history":    result.get("messages", messages),
        # CTA chips the frontend renders below the answer — the audit's
        # "AI generates actions, not just answers" baked in. Derived from
        # which tools Claude called this turn so each chip lines up with
        # something the user can really do next.
        "suggested_actions": _suggested_actions_from_tools(result.get("tool_calls", [])),
    }


_NO_TOOLS_NOTE = """In this conversation your tools are not available. \
Answer from general cooking knowledge and what you remember about the \
user; don't claim to have looked anything up. Return JSON with a short \
`title` and the `answer` body."""

_TITLE_ANSWER_SCHEMA = {
    "type": "object",
    "properties": {"title": {"type": "string"}, "answer": {"type": "string"}},
    "required": ["title", "answer"],
    "additionalProperties": False,
}


def _answer_without_tools(question: str, language: str | None, history: list[dict] | None,
                          db: Session, user_id: int) -> dict:
    """Signed-in chat on a provider without the tool loop (OpenAI, Gemini).

    Keeps multi-turn continuity: earlier plain-text turns go into the
    payload, and this turn is appended to the returned history in the
    same {role, content: str} shape the tool loop records."""
    memories = load_user_memories(db, user_id)
    prior = [
        {"role": m.get("role"), "content": m.get("content")}
        for m in (history or [])
        if isinstance(m, dict) and isinstance(m.get("content"), str)
    ][-10:]
    payload = {"conversation_so_far": prior, "question": question} if prior else question
    result = claude_client.call_json(
        f"{_build_system_prompt(language, memories)}\n\n{_NO_TOOLS_NOTE}",
        payload,
        _TITLE_ANSWER_SCHEMA,
    )
    if not result or not result.get("answer"):
        return _glitch(history)
    title = str(result.get("title") or "Flavor")
    answer_text = str(result["answer"])
    new_history = list(history or []) + [
        {"role": "user", "content": question},
        {"role": "assistant", "content": f"TITLE: {title}\n\n{answer_text}"},
    ]
    return {
        "title":             title,
        "answer":            answer_text,
        "tool_calls":        [],
        "history":           new_history,
        "suggested_actions": [],
    }


def _suggested_actions_from_tools(tool_calls: list[dict]) -> list[dict]:
    """Map the tool names Claude called into a small set of action chips.
    Conservative: only emit a chip when we can route the user somewhere
    concrete. Otherwise the chip would dead-end and erode trust."""
    names = {(c.get("name") or "") for c in (tool_calls or [])}
    actions: list[dict] = []
    if "tool_get_wine_pairing" in names or "tool_search_wines" in names:
        actions.append({"label": "See wine pairings", "icon": "🍷", "route": "/consumer/wine"})
    if "tool_get_beer_pairing" in names or "tool_search_beers" in names \
            or "tool_get_spirits_pairing" in names or "tool_search_spirits" in names:
        actions.append({"label": "See beverage pairings", "icon": "🍺", "route": "/consumer/beverages"})
    if "tool_search_recipes" in names or "tool_get_recipe" in names:
        actions.append({"label": "Cook a recipe", "icon": "🥘", "route": "/consumer/recipes"})
    if "tool_get_pantry" in names:
        actions.append({"label": "Update pantry", "icon": "🧺", "route": "/consumer/pantry"})
    if "tool_get_journal_recent" in names:
        actions.append({"label": "Open journal", "icon": "📔", "route": "/consumer/journal"})
    # Always-on fallback: if Flavor mentioned a restaurant via context but
    # didn't call a tool, we'd still want to nudge towards booking.
    return actions[:3]  # cap at 3 chips — more is noise


def _glitch(history: list[dict] | None) -> dict:
    return {
        "title":      "Hit a snag",
        "answer":     "Something glitched on my end. Try once more in a moment — usually that does it.",
        "tool_calls": [],
        "history":    history or [],
    }
