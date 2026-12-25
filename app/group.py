"""Group orders: friends add to the host's cart from a shared link.

Each friend's item is checked against that friend's own diet and allergies."""
import secrets
from datetime import timedelta
from types import SimpleNamespace
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import JSON, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app import services
from app.auth import current_user, load_user
from app.db import Base, SessionLocal
from app.models import Order, User, now
from app.schemas import ALLERGENS

router = APIRouter(prefix="/api/group")


class GroupLink(Base):
    __tablename__ = "group_links"
    code: Mapped[str] = mapped_column(primary_key=True)  # random, hard to guess
    user_id: Mapped[int]
    restaurant_id: Mapped[str]
    log: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), default=now)


class Add(BaseModel):
    friend: str = Field(min_length=1, max_length=30)
    dish_id: str
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] = "nonveg"
    allergens: list[str] = []


def friend_profile(host, diet, allergens):
    """The friend's own rules, delivered to the host's location."""
    return SimpleNamespace(diet=diet, allergens=[a for a in allergens if a in ALLERGENS],
                           lat=host.lat, lng=host.lng, budget=host.budget)


def open_link(db, code):
    link = db.get(GroupLink, code)
    if link:
        start = services._utc(link.created_at)
        ordered = db.query(Order).filter(Order.user_id == link.user_id, Order.placed_at > link.created_at).first()
        if now() - start < timedelta(hours=2) and not ordered:
            return link, load_user(link.user_id)
    raise services.ShopError("This group order is closed")


@router.post("")
def create(user: User = Depends(current_user)):
    cart = services.view_cart(user)
    if not cart["restaurant_id"]:
        raise services.ShopError("Add one dish first, to choose the restaurant")
    code = secrets.token_urlsafe(12)
    with SessionLocal() as db:
        db.add(GroupLink(code=code, user_id=user.id, restaurant_id=cart["restaurant_id"]))
        db.commit()
    return {"code": code}


@router.get("/{code}")
def view(code: str, diet: Literal["veg", "jain", "eggetarian", "nonveg"] = "nonveg", allergens: str = ""):
    with SessionLocal() as db:
        link, host = open_link(db, code)
    menu = services.get_menu(friend_profile(host, diet, allergens.split(",")), link.restaurant_id)
    return {"restaurant": menu["name"], "log": link.log,  # nothing personal about the host
            "dishes": [{k: d[k] for k in ("id", "name", "price", "allergens")}
                       for d in menu["dishes"] if d["safe_for_you"]]}


@router.post("/{code}/items")
def add(code: str, body: Add):
    with SessionLocal() as db:
        link, host = open_link(db, code)
        guest = friend_profile(host, body.diet, body.allergens)
        name = services.add_guest_item(host, guest, body.friend, body.dish_id)
        link.log = [*link.log, f"{body.friend} added {name}"][-50:]
        db.commit()
    return {"ok": True}
