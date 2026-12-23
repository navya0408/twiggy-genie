"""Group orders: friends add to the host's cart from a shared link.

Every item goes through the host's safety rules, because the host pays and orders."""
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import JSON, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app import services
from app.auth import current_user
from app.db import Base, SessionLocal
from app.models import Order, User, now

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


def open_link(db, code):
    link = db.get(GroupLink, code)
    if link:
        start = services._utc(link.created_at)
        ordered = db.query(Order).filter(Order.user_id == link.user_id, Order.placed_at > link.created_at).first()
        if now() - start < timedelta(hours=2) and not ordered:
            return link, db.get(User, link.user_id)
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
def view(code: str):
    with SessionLocal() as db:
        link, host = open_link(db, code)
    menu = services.get_menu(host, link.restaurant_id)
    return {"restaurant": menu["name"], "log": link.log,  # nothing personal about the host
            "dishes": [{k: d[k] for k in ("id", "name", "price", "allergens")}
                       for d in menu["dishes"] if d["safe_for_you"]]}


@router.post("/{code}/items")
def add(code: str, body: Add):
    with SessionLocal() as db:
        link, host = open_link(db, code)
        if body.dish_id not in {d["id"] for d in services.get_menu(host, link.restaurant_id)["dishes"]}:
            raise services.ShopError("That dish is from another restaurant")
        cart = services.add_to_cart(host, body.dish_id, 1)
        name = next(i["name"] for i in cart["items"] if i["dish_id"] == body.dish_id)
        link.log = [*link.log, f"{body.friend} added {name}"][-50:]
        db.commit()
    return {"ok": True}
