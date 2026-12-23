import tests.test_auth as setup  # sets up the temporary database first

from app.db import SessionLocal
from app.models import Dish, Restaurant

client = setup.client


def seed():
    with SessionLocal() as db:
        if db.get(Restaurant, "T1"):
            return
        db.add(Restaurant(id="T1", name="Test", city="Pune", cuisine="Indian", description="x",
                          lat=18.52, lng=73.85, rating=4.5, open_hours="10:00-23:00",
                          is_open=True, price_band=1))
        db.flush()
        for dish_id, allergens, price in [("T-A", [], 300), ("T-B", ["peanut"], 100)]:
            db.add(Dish(id=dish_id, restaurant_id="T1", name=dish_id, veg_type="veg",
                        jain_friendly=False, spice_level=3, allergens=allergens,
                        price=price, prep_minutes=10, rating=4))
        db.commit()


def test_rules_and_confirmation():
    seed()
    profile = {"diet": "veg", "allergens": ["peanut"], "city": "Pune"}
    h = setup.auth(client.post("/api/eval/token", json=profile).json()["token"])
    add = lambda d, q: client.post("/api/cart", json={"dish_id": d, "quantity": q}, headers=h)
    place = lambda **body: client.post("/api/orders", json=body, headers=h)

    assert add("T-B", 1).status_code == 400  # allergen
    assert place(confirmation_id="made-up").status_code == 400
    add("T-A", 1)
    old = client.post("/api/orders/preview", headers=h).json()["confirmation_id"]
    add("T-A", 6)  # cart changed, total now 2100
    assert place(confirmation_id=old).status_code == 400
    new = client.post("/api/orders/preview", headers=h).json()["confirmation_id"]
    assert place(confirmation_id=new).status_code == 400  # above 2000
    assert place(confirmation_id=new, confirm_high_value=True).json()["status"] == "PLACED"
    assert place(confirmation_id=new, confirm_high_value=True).status_code == 400  # reuse


def test_plural_dish_names():
    from app.services import name_words
    assert name_words("paneer biryanis") == ["paneer", "biryani"]
