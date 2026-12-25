from app import agent, allergies, suggest
from tests.test_auth import auth, client
from tests.test_shop import seed


def test_hinglish_rules():
    assert agent.in_english("isko do kar do") == "make it two"
    assert agent.YES.fullmatch("haan kar do") and agent.NO.fullmatch("nahi")
    assert allergies.find("kuch spicy, mungfali nahi") == {"peanut": True}
    assert agent.is_vague("kuch accha khana chahiye")


def test_friends_follow_their_own_rules_not_the_hosts():
    seed()
    host = auth(client.post("/api/eval/token", json={"diet": "veg", "city": "Pune",
                                                     "allergens": ["peanut"]}).json()["token"])
    client.post("/api/cart", json={"dish_id": "T-A"}, headers=host)
    code = client.post("/api/group", headers=host).json()["code"]
    add = lambda dish, **own: client.post(f"/api/group/{code}/items",
                                          json={"friend": "Ravi", "dish_id": dish, **own})
    assert add("T-B", allergens=["peanut"]).status_code == 400  # the friend's own allergy
    assert add("T-B").status_code == 200  # friend has none, though the host does
    preview = client.post("/api/orders/preview", headers=host)
    assert preview.status_code == 200
    assert any("Ravi" in i.get("note", "") for i in preview.json()["items"])
    # The host still cannot take an unsafe portion for themselves.
    assert client.post("/api/cart", json={"dish_id": "T-B"}, headers=host).status_code == 400


def test_voice_transcripts():
    assert agent.in_english("one") == "1" and agent.in_english("the second one") == "2"
    assert agent.in_english("Kuchh Tika khana hai") == "something spicy"
    assert agent.in_english("paneer tikka") == "paneer tikka"
    assert agent.NO.fullmatch("Nahin")


def test_more_spoken_forms():
    assert agent.in_english("pahla wala") == "1" and agent.in_english("doosra") == "2"
    assert agent.ONLY_SPICY.fullmatch(agent.in_english("Kuchh Tika khana hai"))
    assert not agent.ONLY_SPICY.fullmatch("spicy paneer under 300")


def test_cart_commands():
    for text in ("check out", "Checkout.", "review my cart", "place the order"):
        assert agent.CHECKOUT.fullmatch(text), text
    assert agent.CLEAR.fullmatch("clear my cart") and not agent.CLEAR.fullmatch("clear soup")


def test_spoken_yes():
    for text in ("yes", "yes order", "Yes, place the order.", "okay confirm", "haan kar do", "order it now"):
        assert agent.YES.fullmatch(text), text
    for text in ("yes but add rice", "ok no", "don't order", "order paneer", "no"):
        assert not agent.YES.fullmatch(text), text


def test_busy_model_keeps_the_pending_order(monkeypatch, server_url):
    import httpx2
    seed()
    token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]
    h = auth(token)

    async def down(messages, tools):
        raise agent.LLMBusy

    monkeypatch.setattr(agent, "llm", down)
    say = lambda m: httpx2.post(f"{server_url}/api/chat", json={"message": m}, headers=h, timeout=30).json()
    client.post("/api/cart", json={"dish_id": "T-A"}, headers=h)
    assert say("yes")["awaiting_confirmation"]  # preview first, not an order
    assert "still waiting" in say("yes order but also add rice")["reply"]
    assert "placed" in say("yes order")["reply"]
    assert agent.CHECKOUT.fullmatch("order up to what is in cart")


def test_meal_by_hour():
    meals = {hour: suggest.meal_for(hour)[0] for hour in (0, 4, 5, 10, 12, 17, 22)}
    assert meals[0] == meals[4] == "a late-night bite"
    assert meals[5] == meals[10] == "breakfast" and meals[12] == "lunch"
    assert meals[17] == "an evening snack" and meals[22] == "dinner"


def test_other_allergy_blocks_dishes_by_name():
    seed()
    body = {"email": "av@b.com", "password": "password123", "diet": "veg", "city": "Pune",
            "other_allergies": "T-As"}
    token = client.post("/api/auth/signup", json=body).json()["token"]
    r = client.post("/api/cart", json={"dish_id": "T-A"}, headers=auth(token))
    assert r.status_code == 400 and "avoid" in r.json()["detail"]


def test_checkout_sees_food_friends_added_without_the_llm(monkeypatch, server_url):
    import httpx2
    seed()
    host = auth(client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"])

    async def down(messages, tools):
        raise agent.LLMBusy

    monkeypatch.setattr(agent, "llm", down)
    say = lambda m: httpx2.post(f"{server_url}/api/chat", json={"message": m}, headers=host, timeout=30).json()
    client.post("/api/cart", json={"dish_id": "T-A"}, headers=host)
    say("checkout")
    code = client.post("/api/group", headers=host).json()["code"]
    client.post(f"/api/group/{code}/items", json={"friend": "Ravi", "dish_id": "T-A"})
    changed = say("yes")
    assert "cart changed" in changed["reply"] and "Ravi" in changed["reply"]
    assert "2 x T-A" in say("checkout")["reply"]
    assert "placed" in say("yes")["reply"]


def test_order_history_page_data():
    seed()
    h = auth(client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"])
    client.post("/api/cart", json={"dish_id": "T-A"}, headers=h)
    cid = client.post("/api/orders/preview", headers=h).json()["confirmation_id"]
    client.post("/api/orders", json={"confirmation_id": cid}, headers=h)
    order = client.get("/api/orders", headers=h).json()[0]
    assert order["restaurant"] == "Test" and order["placed_at"] and order["status"] == "PLACED"


def test_profile_saves_name_and_other_allergies():
    h = auth(client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"])
    body = {"diet": "veg", "city": "Pune", "name": "Asha", "other_allergies": "Mushrooms, mango"}
    saved = client.put("/api/profile", json=body, headers=h).json()
    assert saved["name"] == "Asha" and "mushroom" in saved["other_allergies"]
    kept = client.put("/api/profile", json={"diet": "veg", "city": "Pune"}, headers=h).json()
    assert kept["name"] == "Asha" and "mango" in kept["other_allergies"]


def test_quick_cards_browse_without_adding(monkeypatch, server_url):
    import httpx2
    seed()
    h = auth(client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"])

    async def no_llm(messages, tools):
        raise AssertionError("cards need no LLM")

    monkeypatch.setattr(agent, "llm", no_llm)
    for message in ("Spicy food under 300", "Food that arrives in 90 minutes"):
        httpx2.post(f"{server_url}/api/chat", json={"message": message}, headers=h, timeout=30)
        assert client.get("/api/cart", headers=h).json()["items"] == []
    assert not agent.ONLY_SPICY.fullmatch("order something spicy under 300")


def test_suggest_respects_the_taste_asked_for():
    seed()
    assert agent.cuisine_only("suggest something sweet") == "Desserts"
    assert agent.ONLY_SPICY.fullmatch("suggest something spicy")
    assert agent.cuisine_only("suggest something") is None


def test_statements_and_budget_replies_add_nothing(monkeypatch, server_url):
    import httpx2
    seed()
    h = auth(client.post("/api/eval/token", json={"diet": "veg", "city": "Pune", "budget": 50}).json()["token"])

    async def no_llm(messages, tools):
        raise AssertionError("handled by code")

    monkeypatch.setattr(agent, "llm", no_llm)
    say = lambda m: httpx2.post(f"{server_url}/api/chat", json={"message": m}, headers=h, timeout=30).json()
    assert "Profile page" in say("I'm non-vegetarian")["reply"]
    assert "peanut" in say("by the way i have peanut allergy")["reply"]
    assert "out of budget" in say("indian")["reply"]
    assert "1. " in say("out of budget ok")["reply"]
    assert client.get("/api/cart", headers=h).json()["items"] == []
    assert agent.CLEAR.fullmatch("clear") and agent.about_me(None, "i am hungry") is None
