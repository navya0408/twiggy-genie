"""Uses a fake LLM, so it costs nothing and always behaves the same."""
import json

from openai.types.chat import ChatCompletion

import httpx2

from app import agent
from app.db import SessionLocal
from app.models import Dish, Restaurant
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


def test_cuisine_shows_options_and_number_adds(monkeypatch, server_url):
    seed()
    token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]

    async def no_llm(messages, tools):
        raise AssertionError("browsing a cuisine must not need the LLM")

    monkeypatch.setattr(agent, "llm", no_llm)
    say = lambda m: httpx2.post(f"{server_url}/api/chat", json={"message": m},
                                headers=auth(token), timeout=30).json()
    first = say("indiaan")  # typo on purpose
    assert "options" in first["reply"] and not first["awaiting_confirmation"]
    assert "add_to_cart" not in [t["tool"] for t in first["trace"]]
    assert say("1")["awaiting_confirmation"]


def test_only_bare_categories_are_browsing():
    assert agent.cuisine_only("South Indian tiffins") == "South Indian"
    assert agent.cuisine_only("show me some sweets") == "Desserts"
    for specific in ["chicken biryani for two", "a dessert under 150",
                     "chinese food, I am allergic to soy", "egg fried rice please"]:
        assert agent.cuisine_only(specific) is None


def test_picking_several_numbers():
    assert agent.picked_numbers("add item 1 and 5", 5) == [1, 5]
    assert agent.picked_numbers("2", 5) == [2]
    assert agent.picked_numbers("1, 3 please", 5) == [1, 3]
    assert agent.picked_numbers("10 paneer biryanis", 5) == []


def test_order_history_and_dish_search(server_url):
    seed()
    token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]
    h = auth(token)
    client.post("/api/cart", json={"dish_id": "T-A", "quantity": 1}, headers=h)
    cid = client.post("/api/orders/preview", headers=h).json()["confirmation_id"]
    client.post("/api/orders", json={"confirmation_id": cid}, headers=h)
    reply = httpx2.post(f"{server_url}/api/chat", json={"message": "can you tell me my past orders"},
                        headers=h, timeout=30).json()["reply"]
    assert "T-A" in reply and "placed" in reply
    search = lambda word: client.get(f"/api/restaurants?dish={word}", headers=h).json()
    assert search("T-A") and not search("milkshake")


def test_explains_why_a_dish_is_blocked(monkeypatch, server_url):
    seed()
    profile = {"diet": "veg", "allergens": ["peanut"], "city": "Pune"}
    token = client.post("/api/eval/token", json=profile).json()["token"]
    script = [fake("search_restaurants", {"dish": "T-B"}), fake(text="No idea.")]

    async def fake_llm(messages, tools):
        return script.pop(0)

    monkeypatch.setattr(agent, "llm", fake_llm)
    reply = httpx2.post(f"{server_url}/api/chat", json={"message": "T-B"},
                        headers=auth(token), timeout=30).json()["reply"]
    assert "allergen: peanut" in reply and "The dishes are: T-B" in reply
    assert "Safe for you: T-A" in reply


def test_offers_swaps_and_number_swaps(monkeypatch, server_url):
    seed()
    with SessionLocal() as db:
        if not db.get(Dish, "T-C"):
            db.add(Dish(id="T-C", restaurant_id="T1", name="T-C", veg_type="veg", jain_friendly=False,
                        spice_level=1, allergens=[], price=200, prep_minutes=10, rating=4))
            db.commit()
    profile = {"diet": "veg", "allergens": ["peanut"], "city": "Pune"}
    token = client.post("/api/eval/token", json=profile).json()["token"]
    script = [fake("search_restaurants", {}), fake("add_to_cart", {"dish_id": "T-A"}), fake(text="ok")]

    async def fake_llm(messages, tools):
        return script.pop(0)

    monkeypatch.setattr(agent, "llm", fake_llm)
    say = lambda m: httpx2.post(f"{server_url}/api/chat", json={"message": m},
                                headers=auth(token), timeout=30).json()
    assert "1. T-C" in say("a veg dinner under 350")["reply"]
    swapped = say("1")
    assert "T-C" in swapped["reply"] and "T-A" not in swapped["reply"]
    assert swapped["awaiting_confirmation"]


def test_both_models_down_says_busy(monkeypatch, server_url):
    token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]

    async def down(messages, tools):
        raise agent.LLMBusy

    monkeypatch.setattr(agent, "llm", down)
    r = httpx2.post(f"{server_url}/api/chat", json={"message": "spicy paneer"},
                    headers=auth(token), timeout=30)
    assert r.status_code == 200 and "busy" in r.json()["reply"]


def test_does_not_ask_when_diet_is_given(monkeypatch, server_url):
    seed()
    token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]
    script = [fake(text="What would you like?"), fake("add_to_cart", {"dish_id": "T-A"}),
              fake(text="ok")]

    async def fake_llm(messages, tools):
        return script.pop(0)

    monkeypatch.setattr(agent, "llm", fake_llm)
    r = httpx2.post(f"{server_url}/api/chat", json={"message": "veg food, gluten free"},
                    headers=auth(token), timeout=30).json()
    assert r["awaiting_confirmation"]


def test_make_it_two_and_swap_need_no_llm(monkeypatch, server_url):
    seed()
    with SessionLocal() as db:
        if not db.get(Restaurant, "T2"):
            db.add(Restaurant(id="T2", name="Spice", city="Pune", cuisine="Indian", description="x",
                              lat=18.52, lng=73.85, rating=4, open_hours="10:00-23:00",
                              is_open=True, price_band=1))
            db.flush()
            for dish_id, name, spice in [("S-1", "Hot Paneer", 4), ("S-2", "Mild Rice", 1)]:
                db.add(Dish(id=dish_id, restaurant_id="T2", name=name, veg_type="veg",
                            jain_friendly=False, spice_level=spice, allergens=[], price=200,
                            prep_minutes=10, rating=4))
            db.commit()
    token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]

    async def no_llm(messages, tools):
        raise AssertionError("these follow-ups are handled by code")

    monkeypatch.setattr(agent, "llm", no_llm)
    say = lambda m: httpx2.post(f"{server_url}/api/chat", json={"message": m},
                                headers=auth(token), timeout=30).json()
    assert "empty" in say("make it two")["reply"]
    client.post("/api/cart", json={"dish_id": "S-1", "quantity": 1}, headers=auth(token))
    assert "2 x Hot Paneer" in say("make it two")["reply"]
    swapped = say("swap the paneer for something less spicy")
    assert "2 x Mild Rice" in swapped["reply"] and swapped["awaiting_confirmation"]
    assert "placed" in say("yes")["reply"]


def test_offers_the_usual_and_still_needs_yes(monkeypatch, server_url):
    seed()
    token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]
    h = auth(token)

    async def no_llm(messages, tools):
        raise AssertionError("the usual needs no LLM")

    monkeypatch.setattr(agent, "llm", no_llm)
    say = lambda m: httpx2.post(f"{server_url}/api/chat", json={"message": m}, headers=h, timeout=30).json()
    client.post("/api/cart", json={"dish_id": "T-A", "quantity": 2}, headers=h)
    say_id = client.post("/api/orders/preview", headers=h).json()["confirmation_id"]
    client.post("/api/orders", json={"confirmation_id": say_id}, headers=h)
    assert "Your usual from Test: 2 x T-A" in say("hi")["reply"]
    assert say("order")["awaiting_confirmation"] and len(client.get("/api/orders", headers=h).json()) == 1
    assert "placed" not in say("that one")["reply"]
    assert "placed" in say("yes")["reply"]
    assert "usual from Test" in say("my usual from Test's")["reply"]
    stream = httpx2.post(f"{server_url}/api/chat/stream", json={"message": "no"}, headers=h, timeout=30).text
    assert "event: token" in stream and "event: reply" in stream


def test_only_a_clear_yes_places_an_order(monkeypatch, server_url):
    seed()
    token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]
    h = auth(token)

    async def no_llm(messages, tools):
        raise AssertionError("not needed")

    monkeypatch.setattr(agent, "llm", no_llm)
    say = lambda m: httpx2.post(f"{server_url}/api/chat", json={"message": m}, headers=h, timeout=30).json()
    client.post("/api/cart", json={"dish_id": "T-A"}, headers=h)
    say("checkout")
    for message in ("that one", "add it"):
        assert say(message)["awaiting_confirmation"]
        assert client.get("/api/orders", headers=h).json() == []
    client.post("/api/cart", json={"dish_id": "T-A", "quantity": -1}, headers=h)  # cart cleared
    r = say("show me some sweets")  # nothing is left to confirm
    assert not r["awaiting_confirmation"] and "still waiting" not in r["reply"]
