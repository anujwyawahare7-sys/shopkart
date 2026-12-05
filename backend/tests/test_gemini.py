"""Kira's optional Gemini layer – the HTTP call is mocked, nothing leaves the machine."""

import io
import json
import urllib.error

import pytest

from app import gemini
from app.config import settings
from conftest import signup
from test_advanced import place_order


def text_response(text):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": text}]}}]}


def call_response(name, args=None, call_id=None):
    call = {"name": name, "args": args or {}}
    if call_id:
        call["id"] = call_id
    return {"candidates": [{"content": {"role": "model", "parts": [{"functionCall": call}]}}]}


@pytest.fixture
def fake_gemini(monkeypatch):
    """Enables the AI layer with a scripted model. Append responses (or exceptions) to `script`."""
    payloads, script = [], []

    def fake_post(payload, timeout):
        payloads.append(json.loads(json.dumps(payload)))  # snapshot (the contents list keeps growing)
        item = script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(gemini, "_cooldown_until", 0.0)
    monkeypatch.setattr(gemini, "_post", fake_post)
    return payloads, script


def chat(client, message, headers=None, history=None):
    body = {"message": message}
    if history is not None:
        body["history"] = history
    res = client.post("/api/chat", json=body, headers=headers or {})
    assert res.status_code == 200, res.text
    return res.json()


def tool_names(payload):
    return {t["name"] for t in payload["tools"][0]["functionDeclarations"]}


def function_responses(payload):
    return [p["functionResponse"] for c in payload["contents"] for p in c["parts"] if "functionResponse" in p]


def test_disabled_without_key(client, monkeypatch):
    monkeypatch.setattr(gemini, "_post", lambda *a: pytest.fail("Gemini must not be called without a key"))
    assert not gemini.enabled()
    assert chat(client, "zzqx")["intent"] in ("fallback", "product_search")


def test_clear_intents_stay_rule_based(client, product, fake_gemini):
    payloads, _ = fake_gemini
    assert chat(client, "what payment methods do you accept?")["intent"] == "payments"
    assert chat(client, "phones under 5k")["intent"] == "product_search"
    assert payloads == []


def test_ai_answer_uses_tools_and_db_cards(client, product, fake_gemini):
    payloads, script = fake_gemini
    script += [
        call_response("search_products", {"keywords": "phone", "max_price": 5000, "sort": "price_asc"}, "c1"),
        text_response("## Best pick\n* The **Test Phone** fits your budget. [Buy](https://evil.example)"),
    ]
    res = chat(client, "accha sa gift batao didi ke liye")
    assert res["intent"] == "assistant"
    assert res["reply"] == "Best pick\n• The **Test Phone** fits your budget. Buy"
    assert [p["id"] for p in res["products"]] == [product["id"]]
    assert {"label": "Log in", "to": "/login"} in res["actions"]

    first, second = payloads
    assert "test-key" not in json.dumps(first)
    assert "Kira" in first["systemInstruction"]["parts"][0]["text"]
    assert "get_seller_dashboard" not in tool_names(first)
    (response,) = function_responses(second)
    assert response["id"] == "c1" and response["name"] == "search_products"
    assert response["response"]["products"][0]["name"] == "Test Phone"
    assert response["response"]["products"][0]["price_inr"] == 2500.5


def test_ai_order_tool_is_scoped_to_the_user(client, product, fake_gemini):
    _, script = fake_gemini
    owner_headers, _ = signup(client, "owner@test.com")
    order = place_order(client, owner_headers, product["id"]).json()
    other_headers, _ = signup(client, "other@test.com")

    script += [call_response("get_my_orders", {"order_id": order["id"]}), text_response("I couldn't find it.")]
    res = chat(client, "mera saman kab aayega", other_headers)
    assert res["intent"] == "assistant" and res["orders"] == []

    script += [call_response("get_my_orders", {"order_id": order["id"]}), text_response("It's on the way!")]
    mine = chat(client, "mera saman kab aayega", owner_headers)
    assert [o["id"] for o in mine["orders"]] == [order["id"]]


def test_seller_tools_only_for_sellers(client, seller, fake_gemini):
    payloads, script = fake_gemini
    script += [call_response("get_seller_dashboard", {"focus": "summary"}), text_response("Sorry.")]
    chat(client, "qwzx dukaan ka haal")
    assert "error" in function_responses(payloads[1])[0]["response"]

    s_headers, _ = seller
    script += [call_response("get_seller_dashboard", {"focus": "summary"}), text_response("Looking good!")]
    res = chat(client, "qwzx dukaan ka haal", s_headers)
    assert "get_seller_dashboard" in tool_names(payloads[2])
    assert "Revenue" in function_responses(payloads[3])[0]["response"]["result"]
    assert res["reply"] == "Looking good!"


def test_errors_fall_back_to_rules(client, fake_gemini):
    _, script = fake_gemini
    script.append(urllib.error.URLError("offline"))
    assert chat(client, "qwzx")["intent"] in ("fallback", "product_search")

    script.append(text_response(""))  # empty / blocked answer
    assert chat(client, "qwzx")["intent"] in ("fallback", "product_search")

    script += [call_response("get_trending_products")] * gemini.MAX_ROUNDS  # never finishes
    assert chat(client, "qwzx")["intent"] in ("fallback", "product_search")


def test_quota_error_pauses_ai(client, fake_gemini):
    payloads, script = fake_gemini
    body = io.BytesIO(b'{"error": {"message": "Quota exceeded"}}')
    script.append(urllib.error.HTTPError("https://x", 429, "Too Many Requests", None, body))
    assert chat(client, "qwzx")["intent"] in ("fallback", "product_search")
    assert not gemini.enabled()
    chat(client, "qwzx")
    assert len(payloads) == 1  # not retried while cooling down


def test_follow_up_uses_history(client, product, fake_gemini):
    payloads, script = fake_gemini
    script.append(text_response("Here are cheaper ones."))
    history = [
        {"role": "bot", "text": "Hi! I'm Kira."},
        {"role": "user", "text": "show phones"},
        {"role": "bot", "text": "I found 1 product for **phone**:"},
    ]
    res = chat(client, "show me cheaper ones", history=history)
    assert res["intent"] == "assistant"
    contents = payloads[0]["contents"]
    assert [c["role"] for c in contents] == ["user", "model", "user"]
    assert contents[0]["parts"][0]["text"] == "show phones"
    assert contents[-1]["parts"][0]["text"] == "show me cheaper ones"

    # Without history the same message is a plain rule-based search.
    assert chat(client, "show me cheaper ones")["intent"] == "product_search"
    assert len(payloads) == 1


def test_history_validation(client):
    turn = {"role": "user", "text": "hi"}
    assert client.post("/api/chat", json={"message": "hi", "history": [turn] * 11}).status_code == 422
    assert client.post("/api/chat", json={"message": "hi", "history": [{"role": "system", "text": "x"}]}).status_code == 422
    assert client.post("/api/chat", json={"message": "hi", "history": [{"role": "user", "text": "x" * 2001}]}).status_code == 422
