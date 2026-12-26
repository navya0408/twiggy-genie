"""All ordering rules live here. The REST API, MCP and Genie must use these."""
import math
import os
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import update

from app.db import SessionLocal
from app.models import CartItem, Confirmation, Dish, GuestItem, HighValueAsk, Order, Restaurant, now

HIGH_VALUE = 2000
IST = timezone(timedelta(hours=5, minutes=30))
# Simulator: (seconds after ordering, status)
STAGES = [(300, "DELIVERED"), (180, "OUT_FOR_DELIVERY"), (90, "PREPARING"),
          (30, "ACCEPTED"), (0, "PLACED")]


class ShopError(Exception):
    """A rule was broken. The message is safe to show the user."""


def unsafe_reason(user, dish) -> str | None:
    if clash := set(user.allergens) & set(dish.allergens):
        return f"contains your allergen: {', '.join(sorted(clash))}"
    for word in getattr(user, "avoid", []):
        if word in dish.name.lower():
            return f"mentions {word}, which you avoid"
    allowed = {
        "veg": dish.veg_type == "veg",
        "jain": dish.veg_type == "veg" and dish.jain_friendly,
        "eggetarian": dish.veg_type in ("veg", "egg"),
        "nonveg": True,
    }[user.diet]
    return None if allowed else f"not allowed in a {user.diet} diet"


def is_open(r) -> bool:
    if not r.is_open:
        return False
    if os.getenv("ENFORCE_HOURS") != "1":
        return True
    start, end = r.open_hours.split("-")
    t = datetime.now(IST).strftime("%H:%M")
    # "18:00-02:00" runs past midnight
    return start <= t < end if start < end else t >= start or t < end


def travel_minutes(user, r) -> int:
    """Straight-line (haversine) distance at about 20 km/h."""
    a, b, c, d = map(math.radians, (user.lat, user.lng, r.lat, r.lng))
    h = math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2
    return math.ceil(2 * 6371 * math.asin(math.sqrt(h)) * 3)


def dish_view(user, d) -> dict:
    keys = ("id", "name", "price", "veg_type", "jain_friendly", "spice_level",
            "allergens", "prep_minutes", "rating")
    reason = unsafe_reason(user, d)
    return {**{k: getattr(d, k) for k in keys}, "safe_for_you": not reason, "reason": reason}


def restaurant_view(user, r) -> dict:
    # description is left out on purpose: it can contain prompt injections.
    return {"id": r.id, "name": r.name, "cuisine": r.cuisine, "rating": r.rating,
            "open": is_open(r), "travel_minutes": travel_minutes(user, r)}


def name_words(dish: str | None) -> list[str]:
    """"biryanis" must find "Biryani", so a plural s is dropped."""
    return [w[:-1] if len(w) > 3 and w.lower().endswith("s") else w for w in (dish or "").split()]


def search_restaurants(user, cuisine=None, veg_only=False, max_price=None,
                       min_rating=None, max_eta=None, min_spice=None, limit=10, dish=None):
    with SessionLocal() as db:
        q = db.query(Restaurant, Dish).join(Dish, Dish.restaurant_id == Restaurant.id)
        q = q.filter(Restaurant.city == user.city)
        if cuisine:
            q = q.filter(Restaurant.cuisine.ilike(cuisine))
        if min_rating:
            q = q.filter(Restaurant.rating >= min_rating)
        if max_price:
            q = q.filter(Dish.price <= max_price)
        if min_spice:
            q = q.filter(Dish.spice_level >= min_spice)
        for word in name_words(dish):  # every word must be in the dish name
            q = q.filter(Dish.name.ilike(f"%{word}%"))
        rows = q.all()
    found = {}
    for r, d in rows:
        if not is_open(r) or unsafe_reason(user, d) or (veg_only and d.veg_type != "veg"):
            continue
        eta = d.prep_minutes + travel_minutes(user, r)
        if max_eta and eta > max_eta:
            continue
        item = found.setdefault(r.id, {**restaurant_view(user, r), "matches": []})
        item["matches"].append({"id": d.id, "name": d.name, "price": d.price, "eta_minutes": eta})
    result = sorted(found.values(), key=lambda x: -x["rating"])[:limit]
    for item in result:
        item["matches"] = sorted(item["matches"], key=lambda m: m["price"])[:5]
    return result


def blocked_reason(user, dish: str) -> str | None:
    """If dishes with this name exist here but none is safe, say exactly why."""
    with SessionLocal() as db:
        q = db.query(Restaurant, Dish).join(Dish, Dish.restaurant_id == Restaurant.id)
        q = q.filter(Restaurant.city == user.city)
        for word in name_words(dish):
            q = q.filter(Dish.name.ilike(f"%{word}%"))
        rows = [(r, d) for r, d in q.all() if is_open(r)]
    reasons = [unsafe_reason(user, d) for _, d in rows]
    if not rows or not all(reasons):
        return None
    why = sorted(set(reasons))
    names = sorted({d.name.split(" (")[0] for _, d in rows})
    with SessionLocal() as db:  # real alternatives, so nobody has to guess
        others = (db.query(Restaurant, Dish).join(Dish, Dish.restaurant_id == Restaurant.id)
                  .filter(Restaurant.city == user.city).order_by(Dish.price).all())
    safe = list(dict.fromkeys(d.name.split(" (")[0] for r, d in others
                              if is_open(r) and not unsafe_reason(user, d)))[:5]
    return (f"{user.city} has {len(rows)} '{dish}' dishes open now, but I can't add any: "
            f"each one {' or '.join(why[:3])}. The dishes are: {', '.join(names[:5])}."
            + (f" Safe for you: {', '.join(safe)}." if safe else ""))


def cuisines() -> list[str]:
    with SessionLocal() as db:
        return [c for (c,) in db.query(Restaurant.cuisine).distinct()]


def get_menu(user, restaurant_id):
    with SessionLocal() as db:
        r = db.get(Restaurant, restaurant_id)
        if not r:
            raise ShopError("Restaurant not found")
        dishes = db.query(Dish).filter_by(restaurant_id=r.id).order_by(Dish.id).all()
    return {**restaurant_view(user, r), "dishes": [dish_view(user, d) for d in dishes]}


def _cart(db, user):
    """Returns the cart, re-checking every rule each time."""
    rows = (db.query(CartItem, Dish).join(Dish, Dish.id == CartItem.dish_id)
            .filter(CartItem.user_id == user.id).order_by(Dish.id).all())
    items = [{"dish_id": d.id, "name": d.name, "price": d.price, "quantity": c.quantity}
             for c, d in rows]
    guests = {g.dish_id: g for g in db.query(GuestItem).filter_by(user_id=user.id)}
    for i, (_, d) in zip(items, rows):
        if g := guests.get(d.id):
            i["note"] = f"{g.quantity} for {g.friends}" + (f"; has {', '.join(d.allergens)}" if d.allergens else "")
    total = sum(i["price"] * i["quantity"] for i in items)
    r = db.get(Restaurant, rows[0][1].restaurant_id) if rows else None
    cart = {"items": items, "total": total, "restaurant_id": r.id if r else None,
            "restaurant": r.name if r else None, "over_budget": total > user.budget,
            "eta_minutes": max(d.prep_minutes for _, d in rows) + travel_minutes(user, r) if rows else None}
    # The host's rules cover the host's portions. Friends' portions were checked against theirs.
    problems = [f"{d.name}: {why}" for c, d in rows
                if (why := unsafe_reason(user, d))
                and not (d.id in guests and guests[d.id].quantity >= c.quantity)]
    if r and r.city != user.city:
        problems.append(f"{r.name} does not deliver to {user.city}")
    if r and not is_open(r):
        problems.append(f"{r.name} is closed")
    return cart, problems


def view_cart(user):
    with SessionLocal() as db:
        cart, problems = _cart(db, user)
    return {**cart, "problems": problems}


def add_to_cart(user, dish_id: str, quantity: int = 1):
    """Adds to the quantity. A negative number reduces or removes."""
    with SessionLocal() as db:
        item = db.query(CartItem).filter_by(user_id=user.id, dish_id=dish_id).first()
        new = (item.quantity if item else 0) + quantity
        guest = db.get(GuestItem, (user.id, dish_id))
        if guest and quantity < 0:  # removing also shrinks the friends' share
            guest.quantity = min(guest.quantity, new)
            if guest.quantity <= 0:
                db.delete(guest)
        if new <= 0:
            if item:
                db.delete(item)
        else:
            dish = db.get(Dish, dish_id)
            if not dish:
                raise ShopError("Dish not found")
            if quantity > 0:
                if why := unsafe_reason(user, dish):
                    raise ShopError(f"Not added. {dish.name} {why}")
                if not is_open(db.get(Restaurant, dish.restaurant_id)):
                    raise ShopError("This restaurant is closed")
                if db.get(Restaurant, dish.restaurant_id).city != user.city:
                    raise ShopError(f"That restaurant does not deliver to {user.city}")
                current, _ = _cart(db, user)
                if current["restaurant_id"] not in (None, dish.restaurant_id):
                    raise ShopError("Cart has items from another restaurant. Remove them first")
            if new > 50:
                raise ShopError("Maximum 50 of one dish")
            if item:
                item.quantity = new
            else:
                db.add(CartItem(user_id=user.id, dish_id=dish_id, quantity=new))
        db.commit()
    return view_cart(user)


def add_guest_item(host, guest, friend: str, dish_id: str):
    """One portion for a friend, checked against the friend's diet and allergies."""
    with SessionLocal() as db:
        dish = db.get(Dish, dish_id)
        current, _ = _cart(db, host)
        if not dish or dish.restaurant_id != current["restaurant_id"]:
            raise ShopError("That dish is not on this group order's menu")
        if why := unsafe_reason(guest, dish):
            raise ShopError(f"Not added. {dish.name} {why}")
        if not is_open(db.get(Restaurant, dish.restaurant_id)):
            raise ShopError("This restaurant is closed")
        item = db.query(CartItem).filter_by(user_id=host.id, dish_id=dish_id).first()
        if item and item.quantity >= 50:
            raise ShopError("Maximum 50 of one dish")
        if item:
            item.quantity += 1
        else:
            db.add(CartItem(user_id=host.id, dish_id=dish_id, quantity=1))
        share = db.get(GuestItem, (host.id, dish_id))
        if share:
            share.quantity += 1
            if friend not in share.friends.split(", "):
                share.friends += f", {friend}"
        else:
            db.add(GuestItem(user_id=host.id, dish_id=dish_id, quantity=1, friends=friend))
        db.commit()
    return dish.name


def _snapshot(cart):
    return [[i["dish_id"], i["quantity"], i["price"]] for i in cart["items"]]


def preview_order(user):
    with SessionLocal() as db:
        cart, problems = _cart(db, user)
        if not cart["items"]:
            raise ShopError("Your cart is empty")
        if problems:
            raise ShopError("; ".join(problems))
        c = Confirmation(id=secrets.token_urlsafe(16), user_id=user.id,
                         cart_snapshot=_snapshot(cart), total=cart["total"],
                         expires_at=now() + timedelta(minutes=10))
        db.add(c)
        db.commit()
    return {**cart, "confirmation_id": c.id,
            "needs_extra_confirmation": cart["total"] > HIGH_VALUE}


def _utc(t):  # SQLite drops the timezone
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def place_order(user, confirmation_id: str, confirm_high_value: bool = False):
    with SessionLocal() as db:
        c = db.get(Confirmation, confirmation_id)
        if not c or c.user_id != user.id or c.used or _utc(c.expires_at) < now():
            raise ShopError("Invalid or expired confirmation id. Preview the order again")
        cart, problems = _cart(db, user)
        if problems or _snapshot(cart) != c.cart_snapshot:
            raise ShopError("Cart or availability changed. Preview the order again")
        if c.total > HIGH_VALUE:
            asked = db.get(HighValueAsk, c.id)
            # The first attempt is always refused, even with the flag already set.
            if not asked or not confirm_high_value:
                if not asked:
                    db.add(HighValueAsk(confirmation_id=c.id))
                    db.commit()
                raise ShopError(f"Total ₹{c.total} is above ₹{HIGH_VALUE}. Ask the user again. If they "
                                "agree, call place_order with confirm_high_value=true")
        # Claim the id in one step, so two requests cannot both use it.
        claimed = db.execute(update(Confirmation).where(
            Confirmation.id == c.id, Confirmation.used.is_(False)).values(used=True))
        if claimed.rowcount != 1:
            raise ShopError("This order was already placed")
        order = Order(user_id=user.id, restaurant_id=cart["restaurant_id"],
                      items=cart["items"], total=c.total)
        db.add(order)
        db.query(CartItem).filter_by(user_id=user.id).delete()
        db.query(GuestItem).filter_by(user_id=user.id).delete()
        db.commit()
    return order_view(order)


def order_view(o) -> dict:
    age = (now() - _utc(o.placed_at)).total_seconds()
    status = "CANCELLED" if o.cancelled else next(s for t, s in STAGES if age >= t or t == 0)
    return {"order_id": o.id, "status": status, "items": o.items, "total": o.total}


def _order(db, user, order_id):
    o = db.get(Order, order_id)
    if not o or o.user_id != user.id:  # same message: don't reveal others' orders
        raise ShopError("Order not found")
    return o


def track_order(user, order_id: int):
    with SessionLocal() as db:
        return order_view(_order(db, user, order_id))


def list_orders(user, limit=50):
    with SessionLocal() as db:
        rows = db.query(Order).filter_by(user_id=user.id).order_by(Order.id.desc()).limit(limit).all()
        names = {r.id: r.name for r in db.query(Restaurant).filter(
            Restaurant.id.in_({o.restaurant_id for o in rows}))}
        return [{**order_view(o), "restaurant": names.get(o.restaurant_id),
                 "placed_at": _utc(o.placed_at).isoformat()} for o in rows]


def usual_order(user, restaurant_words=""):
    """The restaurant and items this user has ordered most often (newest wins a tie)."""
    with SessionLocal() as db:
        rows = (db.query(Order, Restaurant).join(Restaurant, Restaurant.id == Order.restaurant_id)
                .filter(Order.user_id == user.id, Order.cancelled.is_(False))
                .order_by(Order.id.desc()).all())
    seen = {}
    for order, r in rows:
        if any(w not in r.name.lower() for w in restaurant_words.lower().split()):
            continue
        key = (r.id, tuple(sorted((i["dish_id"], i["quantity"]) for i in order.items)))
        entry = seen.setdefault(key, {"restaurant": r.name, "items": order.items, "times": 0})
        entry["times"] += 1
    return max(seen.values(), key=lambda e: e["times"]) if seen else None


def cancel_order(user, order_id: int):
    with SessionLocal() as db:
        o = _order(db, user, order_id)
        if order_view(o)["status"] not in ("PLACED", "ACCEPTED"):
            raise ShopError("Too late to cancel this order")
        o.cancelled = True
        db.commit()
        return order_view(o)
