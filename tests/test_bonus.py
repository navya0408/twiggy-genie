from app import agent, allergies, suggest
from tests.test_auth import auth, client
from tests.test_shop import seed


def test_hinglish_rules():
    assert agent.in_english("isko do kar do") == "make it two"
    assert agent.YES.fullmatch("haan kar do") and agent.NO.fullmatch("nahi")
    assert allergies.find("kuch spicy, mungfali nahi") == {"peanut": True}
    assert agent.is_vague("kuch accha khana chahiye")


def test_friend_adds_safe_items_to_host_cart():
    seed()
    host = auth(client.post("/api/eval/token", json={"diet": "veg", "city": "Pune",
                                                     "allergens": ["peanut"]}).json()["token"])
    client.post("/api/cart", json={"dish_id": "T-A"}, headers=host)
    code = client.post("/api/group", headers=host).json()["code"]
    assert "T-B" not in [d["id"] for d in client.get(f"/api/group/{code}").json()["dishes"]]
    add = lambda dish: client.post(f"/api/group/{code}/items", json={"friend": "Ravi", "dish_id": dish})
    assert add("T-B").status_code == 400  # host is allergic to peanut
    assert add("T-A").status_code == 200
    assert client.get("/api/cart", headers=host).json()["items"][0]["quantity"] == 2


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
