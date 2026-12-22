"""Uses a fake LLM, so it costs nothing and always behaves the same."""
import json

from openai.types.chat import ChatCompletion

import httpx2

from app import agent
from tests.test_auth import auth, client
from tests.test_shop import seed


def fake(name=None, args=None, text=None):
    message = {"role": "assistant", "content": text}
    if name:
        message["tool_calls"] = [{"id": "1", "type": "function",
                                  "function": {"name": name, "arguments": json.dumps(args)}}]
    return ChatCompletion.model_validate({"id": "x", "object": "chat.completion", "created": 0,
        "model": "fake", "choices": [{"index": 0, "finish_reason": "stop", "message": message}]})


def test_order_needs_yes(monkeypatch, server_url):
    seed()
    token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]
    script = [fake("add_to_cart", {"dish_id": "T-A", "quantity": 7}),
              fake("place_order", {"confirmation_id": "x"}), fake(text="done")]

    async def fake_llm(messages, tools):
        assert "place_order" not in [t["function"]["name"] for t in tools]
        return script.pop(0)

    monkeypatch.setattr(agent, "llm", fake_llm)
    say = lambda m: httpx2.post(f"{server_url}/api/chat", json={"message": m},
                                 headers=auth(token), timeout=30).json()
    first = say("7 of T-A please")
    assert first["awaiting_confirmation"] and "2100" in first["reply"]
    assert "place_order" not in [t["tool"] for t in first["trace"]]
    assert "large order" in say("yes")["reply"]
    assert "placed" in say("yes")["reply"]


def test_vague_requests_ask_a_question():
    assert agent.is_vague("something nice") and agent.is_vague("I am hungry")
    assert not agent.is_vague("something spicy")
    assert not agent.is_vague("food under 300")


def test_side_question_keeps_order_pending(monkeypatch, server_url):
    seed()
    token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]
    script = [fake("add_to_cart", {"dish_id": "T-A", "quantity": 1}), fake(text="done"),
              fake(text="Yes, it is available. Shall I place the order?")]

    async def fake_llm(messages, tools):
        return script.pop(0)

    monkeypatch.setattr(agent, "llm", fake_llm)
    say = lambda m: httpx2.post(f"{server_url}/api/chat", json={"message": m},
                                headers=auth(token), timeout=30).json()
    say("add T-A")
    assert say("is chaat available")["awaiting_confirmation"]
    assert "placed" in say("yes")["reply"]
