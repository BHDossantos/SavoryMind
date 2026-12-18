"""Provider selection and the OpenAI / Gemini / Anthropic call paths.

No network: the OpenAI client and the Gemini HTTP POST are replaced with
fakes, and the Anthropic client is the same kind of fake test_ai.py uses.
"""
import json
import types
from unittest.mock import patch

import pytest

from app.services import ai_client, claude_client


AI_VARS = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "openAIapikey", "GEMINI_API_KEY", "GOOGLE_API_KEY",
           "AI_PROVIDER", "AI_MODEL", "AI_BATCH_MODEL", "ANTHROPIC_MODEL", "OPENAI_MODEL", "GEMINI_MODEL",
           "ANTHROPIC_BATCH_MODEL", "OPENAI_BATCH_MODEL", "GEMINI_BATCH_MODEL")


@pytest.fixture(autouse=True)
def _clean_ai_env(monkeypatch):
    for var in AI_VARS:
        monkeypatch.delenv(var, raising=False)
    ai_client._openai_clients.clear()
    claude_client._client = None
    # Alembic's fileConfig() disables loggers that already exist when a
    # test app runs migrations; re-enable ours so caplog sees the warnings.
    monkeypatch.setattr(ai_client.logger, "disabled", False)
    yield
    ai_client._openai_clients.clear()
    claude_client._client = None


# ── fakes ─────────────────────────────────────────────────────────────────

class _FakeOpenAICompletions:
    def __init__(self, content=None, *, finish_reason="stop", refusal=None, raises=None):
        self.content = content
        self.finish_reason = finish_reason
        self.refusal = refusal
        self.raises = raises
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.raises:
            raise self.raises
        message = types.SimpleNamespace(content=self.content, refusal=self.refusal)
        choice = types.SimpleNamespace(message=message, finish_reason=self.finish_reason)
        return types.SimpleNamespace(choices=[choice])


def _fake_openai(content=None, **kw):
    completions = _FakeOpenAICompletions(content, **kw)
    client = types.SimpleNamespace(chat=types.SimpleNamespace(completions=completions))
    return client, completions


def _gemini_body(text, finish="STOP"):
    return {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": finish}]}


class _FakeAnthropic:
    def __init__(self, text):
        self.calls = []
        outer = self

        class _Messages:
            def create(self, **kwargs):
                outer.calls.append(kwargs)
                block = types.SimpleNamespace(type="text", text=text)
                return types.SimpleNamespace(stop_reason="end_turn", content=[block])

        self.messages = _Messages()


SCHEMA = {"type": "object", "properties": {"dish": {"type": "string"}}, "required": ["dish"]}


# ── provider selection ────────────────────────────────────────────────────

def test_no_key_means_ai_off():
    assert ai_client.active_provider() is None
    assert claude_client.is_configured() is False
    assert claude_client.call_json("sys", "hi", SCHEMA) is None
    assert claude_client.call_text("sys", "hi") is None


@pytest.mark.parametrize("var,expected", [
    ("ANTHROPIC_API_KEY", "anthropic"),
    ("OPENAI_API_KEY", "openai"),
    ("openAIapikey", "openai"),
    ("GEMINI_API_KEY", "gemini"),
    ("GOOGLE_API_KEY", "gemini"),
])
def test_each_key_alone_selects_its_provider(monkeypatch, var, expected):
    monkeypatch.setenv(var, "k")
    assert ai_client.active_provider() == expected
    assert claude_client.is_configured() is True


def test_auto_order_is_anthropic_then_openai_then_gemini():
    assert ai_client.active_provider({"OPENAI_API_KEY": "o", "GEMINI_API_KEY": "g"}) == "openai"
    assert ai_client.active_provider({"ANTHROPIC_API_KEY": "a", "OPENAI_API_KEY": "o",
                                      "GEMINI_API_KEY": "g"}) == "anthropic"


def test_explicit_ai_provider_wins():
    env = {"ANTHROPIC_API_KEY": "a", "OPENAI_API_KEY": "o", "GEMINI_API_KEY": "g"}
    assert ai_client.active_provider({**env, "AI_PROVIDER": "gemini"}) == "gemini"
    assert ai_client.active_provider({**env, "AI_PROVIDER": "OpenAI"}) == "openai"
    assert ai_client.active_provider({**env, "AI_PROVIDER": "claude"}) == "anthropic"


def test_explicit_provider_without_key_keeps_ai_off():
    assert ai_client.active_provider({"AI_PROVIDER": "gemini", "OPENAI_API_KEY": "o"}) is None


def test_unknown_ai_provider_falls_back_to_auto_order():
    assert ai_client.active_provider({"AI_PROVIDER": "mistral", "OPENAI_API_KEY": "o"}) == "openai"


def test_openai_alias_and_blank_values():
    assert ai_client.api_key_for("openai", {"openAIapikey": "alias"}) == "alias"
    assert ai_client.api_key_for("openai", {"OPENAI_API_KEY": "main", "openAIapikey": "alias"}) == "main"
    assert ai_client.active_provider({"OPENAI_API_KEY": "   "}) is None


def test_model_overrides():
    assert ai_client.resolve_model("openai") == "gpt-4.1"
    assert ai_client.resolve_model("openai", "batch") == "gpt-4.1-mini"
    assert ai_client.resolve_model("openai", env={"AI_MODEL": "x"}) == "x"
    assert ai_client.resolve_model("openai", env={"AI_MODEL": "x", "OPENAI_MODEL": "y"}) == "y"
    assert ai_client.resolve_model("gemini", "batch", env={"AI_BATCH_MODEL": "b"}) == "b"
    assert ai_client.resolve_model("anthropic", env={}) == claude_client.DEFAULT_MODEL


# ── OpenAI ────────────────────────────────────────────────────────────────

def test_openai_json_call_parses_and_sends_schema(monkeypatch):
    monkeypatch.setenv("openAIapikey", "sk-test")
    client, completions = _fake_openai('{"dish": "Cacio e pepe"}')
    with patch.object(ai_client, "_get_openai_client", return_value=client) as getter:
        out = claude_client.call_json("sys", {"mood": "cozy"}, SCHEMA, max_tokens=600)
    assert out == {"dish": "Cacio e pepe"}
    getter.assert_called_once_with("sk-test")
    call = completions.calls[0]
    assert call["model"] == "gpt-4.1"
    assert call["max_completion_tokens"] == 600
    assert call["response_format"]["json_schema"]["schema"] == SCHEMA
    assert call["messages"][0] == {"role": "system", "content": "sys"}
    assert json.loads(call["messages"][1]["content"]) == {"mood": "cozy"}


def test_openai_batch_tier_uses_batch_model(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    client, completions = _fake_openai('{"dish": "x"}')
    with patch.object(ai_client, "_get_openai_client", return_value=client):
        claude_client.call_json("sys", "u", SCHEMA, model=claude_client.BATCH_MODEL)
    assert completions.calls[0]["model"] == "gpt-4.1-mini"


@pytest.mark.parametrize("kwargs", [
    {"content": "not json"},
    {"content": "[1, 2]"},
    {"content": None},
    {"content": '{"dish": "x"', "finish_reason": "length"},
    {"content": None, "refusal": "no"},
    {"raises": TimeoutError("slow")},
])
def test_openai_failures_return_none(monkeypatch, kwargs):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    client, _ = _fake_openai(**kwargs)
    with patch.object(ai_client, "_get_openai_client", return_value=client):
        assert claude_client.call_json("sys", "u", SCHEMA) is None


def test_openai_failure_log_does_not_contain_key(monkeypatch, caplog):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret-123")
    client, _ = _fake_openai(raises=RuntimeError("boom"))
    with patch.object(ai_client, "_get_openai_client", return_value=client):
        assert claude_client.call_json("sys", "u", SCHEMA) is None
    assert "sk-secret-123" not in caplog.text


def test_openai_text_call(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    client, completions = _fake_openai("Rest it five minutes.")
    with patch.object(ai_client, "_get_openai_client", return_value=client):
        assert claude_client.call_text("sys", "how long?") == "Rest it five minutes."
    assert "response_format" not in completions.calls[0]


def test_openai_json_strips_code_fences(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    client, _ = _fake_openai('```json\n{"dish": "x"}\n```')
    with patch.object(ai_client, "_get_openai_client", return_value=client):
        assert claude_client.call_json("sys", "u", SCHEMA) == {"dish": "x"}


# ── Gemini ────────────────────────────────────────────────────────────────

def test_gemini_json_call_uses_header_key_and_schema(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "g-secret")
    captured = {}

    def fake_post(url, headers, body):
        captured.update(url=url, headers=headers, body=body)
        return _gemini_body('{"dish": "Tagliata"}')

    with patch.object(ai_client, "_gemini_post", side_effect=fake_post):
        out = claude_client.call_json("sys", {"a": 1}, SCHEMA, max_tokens=500)
    assert out == {"dish": "Tagliata"}
    assert captured["url"].endswith("/models/gemini-2.5-flash:generateContent")
    assert "g-secret" not in captured["url"]
    assert captured["headers"]["x-goog-api-key"] == "g-secret"
    gen = captured["body"]["generationConfig"]
    assert gen["responseMimeType"] == "application/json"
    assert gen["responseJsonSchema"] == SCHEMA
    assert gen["maxOutputTokens"] == 500
    assert captured["body"]["systemInstruction"]["parts"][0]["text"] == "sys"


@pytest.mark.parametrize("body", [
    _gemini_body("nope"),
    _gemini_body('{"dish": "x"', finish="MAX_TOKENS"),
    {"candidates": []},
    {"promptFeedback": {"blockReason": "SAFETY"}},
])
def test_gemini_bad_answers_return_none(monkeypatch, body):
    monkeypatch.setenv("GOOGLE_API_KEY", "g")
    with patch.object(ai_client, "_gemini_post", return_value=body):
        assert claude_client.call_json("sys", "u", SCHEMA) is None


def test_gemini_http_error_returns_none_without_leaking_key(monkeypatch, caplog):
    import httpx
    monkeypatch.setenv("GEMINI_API_KEY", "g-secret-456")
    request = httpx.Request("POST", "https://generativelanguage.googleapis.com/v1beta/models/m:generateContent")
    error = httpx.HTTPStatusError("bad", request=request, response=httpx.Response(429, request=request))
    with patch.object(ai_client, "_gemini_post", side_effect=error):
        assert claude_client.call_json("sys", "u", SCHEMA) is None
    assert "g-secret-456" not in caplog.text
    assert "429" in caplog.text


def test_gemini_text_call(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    with patch.object(ai_client, "_gemini_post", return_value=_gemini_body("Sear it hot.")) as post:
        assert claude_client.call_text("sys", "steak?") == "Sear it hot."
    assert "responseMimeType" not in post.call_args.args[2]["generationConfig"]


# ── Anthropic through the same facade ─────────────────────────────────────

def test_anthropic_json_and_model_override(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a")
    monkeypatch.setenv("ANTHROPIC_MODEL", "claude-custom")
    fake = _FakeAnthropic('{"dish": "x"}')
    claude_client._client = fake
    assert claude_client.call_json("sys", "u", SCHEMA) == {"dish": "x"}
    assert fake.calls[0]["model"] == "claude-custom"
    assert fake.calls[0]["output_config"]["format"]["schema"] == SCHEMA


def test_anthropic_bad_json_returns_none(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a")
    claude_client._client = _FakeAnthropic("not json")
    assert claude_client.call_json("sys", "u", SCHEMA) is None


def test_anthropic_text(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a")
    claude_client._client = _FakeAnthropic("hello")
    assert claude_client.call_text("sys", "u") == "hello"


def test_ai_provider_forces_openai_over_anthropic(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a")
    monkeypatch.setenv("OPENAI_API_KEY", "o")
    monkeypatch.setenv("AI_PROVIDER", "openai")
    claude_client._client = _FakeAnthropic('{"dish": "from claude"}')
    client, _ = _fake_openai('{"dish": "from openai"}')
    with patch.object(ai_client, "_get_openai_client", return_value=client):
        assert claude_client.call_json("sys", "u", SCHEMA) == {"dish": "from openai"}
    assert claude_client.tools_configured() is False


# ── tool loop and the features around it ──────────────────────────────────

def test_tool_loop_is_off_on_openai(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "o")
    out = claude_client.call_with_tools("sys", [{"role": "user", "content": "hi"}], [], lambda n, a: {})
    assert out["answer"] is None


def test_mood_to_meal_route_returns_ai_with_openai(client, monkeypatch):
    monkeypatch.setenv("openAIapikey", "sk-test")
    rec = {
        "dish": "Cacio e pepe", "dish_desc": "Roman classic.", "drink": "Frascati",
        "drink_desc": "Bright white.", "music_vibe": "jazz", "dessert": "Maritozzo",
        "share_title": "Tonight you are: cacio e pepe", "share_subtitle": "Cozy", "cuisine": "Italian",
    }
    fake, completions = _fake_openai(json.dumps(rec))
    with patch.object(ai_client, "_get_openai_client", return_value=fake):
        res = client.post("/api/discover/mood-to-meal", json={
            "mood": "cozy", "experience": "indulgent", "budget": "medium", "at_home": True,
        })
    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "ai"
    assert body["recommendation"]["dish"] == "Cacio e pepe"
    assert completions.calls, "the OpenAI client was called"


def test_mood_to_meal_route_stub_when_openai_fails(client, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    fake, _ = _fake_openai(raises=RuntimeError("down"))
    with patch.object(ai_client, "_get_openai_client", return_value=fake):
        res = client.post("/api/discover/mood-to-meal", json={
            "mood": "cozy", "experience": "indulgent", "budget": "medium", "at_home": True,
        })
    assert res.status_code == 200
    assert res.json()["source"] == "stub"


def test_assistant_answers_without_tools_on_openai(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "o")
    from app.services import assistant_service
    monkeypatch.setattr(assistant_service, "load_user_memories", lambda db, uid: [])
    captured = {}

    def fake_call_json(system, payload, schema, **kw):
        captured["payload"] = payload
        return {"title": "Resting", "answer": "Five minutes."}

    monkeypatch.setattr(claude_client, "call_json", fake_call_json)
    history = [{"role": "user", "content": "earlier"}, {"role": "assistant", "content": "TITLE: x\n\ny"}]
    out = assistant_service.answer("how long?", user_id=1, db=object(), history=history)
    assert out["title"] == "Resting"
    assert out["answer"] == "Five minutes."
    assert out["tool_calls"] == []
    assert out["history"][-2] == {"role": "user", "content": "how long?"}
    assert out["history"][-1]["content"].startswith("TITLE: Resting")
    assert captured["payload"]["question"] == "how long?"
    assert len(captured["payload"]["conversation_so_far"]) == 2


def test_menu_snap_uses_openai_vision(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "o")
    from app.services import menu_snap_service
    pick = {"dish": "Tagliata", "why": "Best value.", "alternatives": [], "warnings": [],
            "share_title": "Tonight: Tagliata"}
    fake, completions = _fake_openai(json.dumps(pick))
    with patch.object(ai_client, "_get_openai_client", return_value=fake):
        out = menu_snap_service.recommend_from_image(image_bytes=b"\x89PNG....", media_type="image/png")
    assert out == pick
    content = completions.calls[0]["messages"][1]["content"]
    assert content[1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_menu_snap_uses_gemini_vision(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    from app.services import menu_snap_service
    with patch.object(ai_client, "_gemini_post", return_value=_gemini_body('{"dish": "only dish"}')):
        # Missing required keys → None so the route serves its stub.
        assert menu_snap_service.recommend_from_image(image_bytes=b"jpg", media_type="image/jpeg") is None


# ── business agent ────────────────────────────────────────────────────────

def test_business_agent_runs_on_openai():
    from app.business_agent.provider import agent_off_reason, provider_from_env
    env = {"BUSINESS_AGENT_ENABLED": "true", "openAIapikey": "o"}
    assert agent_off_reason(env) is None
    fake, completions = _fake_openai('{"status": "completed"}')
    with patch.object(ai_client, "_get_openai_client", return_value=fake):
        model = provider_from_env(env)
        out = model({"system": "s", "input": "i", "json_schema": {"name": "n", "schema": SCHEMA},
                     "max_output_tokens": 4000})
    assert json.loads(out) == {"status": "completed"}
    assert completions.calls[0]["max_completion_tokens"] == 4000


def test_business_agent_failure_raises_on_gemini():
    from app.business_agent.provider import provider_from_env
    env = {"BUSINESS_AGENT_ENABLED": "true", "GEMINI_API_KEY": "g"}
    with patch.object(ai_client, "_gemini_post", side_effect=RuntimeError("down")):
        model = provider_from_env(env)
        with pytest.raises(RuntimeError):
            model({"system": "s", "input": "i", "json_schema": {"name": "n", "schema": SCHEMA},
                   "max_output_tokens": 100})


def test_business_agent_off_reason_names_all_providers():
    from app.business_agent.provider import agent_off_reason
    reason = agent_off_reason({"BUSINESS_AGENT_ENABLED": "true"})
    for name in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY"):
        assert name in reason
    assert "AI_PROVIDER" in agent_off_reason({"BUSINESS_AGENT_ENABLED": "true", "AI_PROVIDER": "gemini",
                                              "OPENAI_API_KEY": "o"})


# ── real SDK / HTTP shapes (no network: mock transports) ──────────────────

def test_openai_request_through_the_real_sdk(monkeypatch):
    """Runs where the openai package is installed (CI): the real SDK builds
    the request, a mock transport answers it."""
    openai = pytest.importorskip("openai")
    import httpx
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    seen = {}

    def handler(request):
        seen["path"] = request.url.path
        seen["auth"] = request.headers.get("authorization")
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={
            "id": "c1", "object": "chat.completion", "created": 0, "model": "gpt-4.1",
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": '{"dish": "Gricia"}', "refusal": None}}],
        })

    real = openai.OpenAI(api_key="sk-test", http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    with patch.object(ai_client, "_get_openai_client", return_value=real):
        assert claude_client.call_json("sys", "u", SCHEMA, max_tokens=300) == {"dish": "Gricia"}
    assert seen["path"].endswith("/chat/completions")
    assert seen["auth"] == "Bearer sk-test"
    assert seen["body"]["max_completion_tokens"] == 300
    assert seen["body"]["response_format"]["type"] == "json_schema"


def test_gemini_post_uses_httpx(monkeypatch):
    import httpx
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["key"] = request.headers.get("x-goog-api-key")
        return httpx.Response(200, json=_gemini_body('{"dish": "x"}'))

    transport = httpx.MockTransport(handler)

    def fake_post(url, headers, json, timeout):
        with httpx.Client(transport=transport) as c:
            return c.post(url, headers=headers, json=json, timeout=timeout)

    monkeypatch.setattr(ai_client.httpx, "post", fake_post)
    monkeypatch.setenv("GEMINI_API_KEY", "g-key")
    assert claude_client.call_json("sys", "u", SCHEMA) == {"dish": "x"}
    assert seen["key"] == "g-key"
    assert "g-key" not in seen["url"]
    assert seen["url"].startswith("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash")
