import httpx2

from app import agent, allergies
from app.db import SessionLocal
from app.models import Dish, Restaurant
from tests.test_agent import fake
from tests.test_auth import auth, client
from tests.test_shop import seed


def user(**profile):
    return auth(client.post("/api/eval/token", json={"diet": "veg", "city": "Pune", **profile}).json()["token"])


def test_more_allergy_words():
    assert allergies.find("I am allergic to groundnuts") == {"peanut": False}
    assert allergies.find("I am allergic to seafood") == {"shellfish": False}
    assert allergies.find("I am allergic to curd") == {"dairy": False}
    h = {"email": "w@b.com", "password": "password123", "diet": "veg", "city": "Pune", "other_allergies": "groundnut"}
    seed()
    token = client.post("/api/auth/signup", json=h).json()["token"]
    assert client.post("/api/cart", json={"dish_id": "T-B"}, headers=auth(token)).status_code == 400


def test_no_orders_from_another_city():
    seed()
    r = client.post("/api/cart", json={"dish_id": "T-A"}, headers=user(city="Delhi"))
    assert r.status_code == 400 and "deliver" in r.json()["detail"]


def test_cancel_my_order_cancels(server_url):
    seed()
    h = user()
    client.post("/api/cart", json={"dish_id": "T-A"}, headers=h)
    cid = client.post("/api/orders/preview", headers=h).json()["confirmation_id"]
    client.post("/api/orders", json={"confirmation_id": cid}, headers=h)
    r = httpx2.post(f"{server_url}/api/chat", json={"message": "cancel my order"}, headers=h, timeout=30).json()
    assert "cancelled" in r["reply"]
    assert client.get("/api/orders", headers=h).json()[0]["status"] == "CANCELLED"


def test_one_off_veg_and_other_peoples_diet():
    assert allergies.find_diet("My friend is veg but I am not") is None
    assert allergies.wants_meat("actually chicken biryani")
    assert not allergies.wants_meat("veg biryani, no egg")


def test_price_limit_is_checked_on_the_cart(monkeypatch, server_url):
    assert agent.limits("spicy under ₹300, arrives in 30 minutes") == {"max_price": 300, "max_eta": 30}
    seed()
    h = user()
    script = [fake("add_to_cart", {"dish_id": "T-A", "quantity": 2}), fake(text="ok")]

    async def fake_llm(messages, tools):
        return script.pop(0)

    monkeypatch.setattr(agent, "llm", fake_llm)
    r = httpx2.post(f"{server_url}/api/chat", json={"message": "order a veg meal under 300"},
                    headers=h, timeout=30).json()
    assert "over your ₹300" in r["reply"] and not r["awaiting_confirmation"]
    assert client.get("/api/cart", headers=h).json()["items"] == []


def test_talking_about_a_friend_adds_nothing():
    assert "stay as they are" in agent.about_me(None, "My friend is veg but I am not")
    assert agent.about_me(None, "order veg food for my friend") is None


def test_more_phrases_and_own_diet():
    assert set(allergies.find("I have a peanut butter allergy")) == {"peanut", "dairy"}
    assert "peanut" in allergies.find("mujhe mungfali se allergy hai")
    assert "peanut" in allergies.find("peanuts make me sick")
    assert allergies.find_diet("I am jain like my mother")[0] == "jain"
    assert allergies.find_diet("My friend is veg but I am not") is None


def test_cancel_with_a_waiting_cart_keeps_the_placed_order(server_url):
    seed()
    h = user()
    client.post("/api/cart", json={"dish_id": "T-A"}, headers=h)
    cid = client.post("/api/orders/preview", headers=h).json()["confirmation_id"]
    client.post("/api/orders", json={"confirmation_id": cid}, headers=h)
    say = lambda m: httpx2.post(f"{server_url}/api/chat", json={"message": m}, headers=h, timeout=30).json()
    client.post("/api/cart", json={"dish_id": "T-A"}, headers=h)
    say("checkout")
    r = say("cancel my order")
    assert not r["awaiting_confirmation"] and "not ordered" in r["reply"]
    assert client.get("/api/orders", headers=h).json()[0]["status"] == "PLACED"


def test_price_limit_ignores_what_was_already_in_the_cart(monkeypatch, server_url):
    seed()
    h = user()
    client.post("/api/cart", json={"dish_id": "T-A"}, headers=h)  # 300 already
    script = [fake("add_to_cart", {"dish_id": "T-A"}), fake(text="ok")]

    async def fake_llm(messages, tools):
        return script.pop(0)

    monkeypatch.setattr(agent, "llm", fake_llm)
    r = httpx2.post(f"{server_url}/api/chat", json={"message": "add one more under 350"},
                    headers=h, timeout=30).json()
    assert r["awaiting_confirmation"]
