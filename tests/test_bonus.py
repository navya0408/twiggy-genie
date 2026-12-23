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
