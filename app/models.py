from datetime import datetime, timezone

from sqlalchemy import JSON, ForeignKey, UniqueConstraint, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    diet: Mapped[str]  # veg | jain | eggetarian | nonveg
    allergens: Mapped[list] = mapped_column(JSON, default=list)
    budget: Mapped[int] = mapped_column(default=500)
    city: Mapped[str]
    address: Mapped[str] = mapped_column(default="")
    lat: Mapped[float | None]
    lng: Mapped[float | None]


class Restaurant(Base):
    __tablename__ = "restaurants"
    id: Mapped[str] = mapped_column(primary_key=True)  # R001, kept from dataset
    name: Mapped[str]
    city: Mapped[str] = mapped_column(index=True)
    cuisine: Mapped[str]
    description: Mapped[str]  # UNTRUSTED: may contain prompt injections
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float]
    open_hours: Mapped[str]
    is_open: Mapped[bool]
    price_band: Mapped[int]


class Dish(Base):
    __tablename__ = "dishes"
    id: Mapped[str] = mapped_column(primary_key=True)  # D0001
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"), index=True)
    name: Mapped[str]
    veg_type: Mapped[str]  # veg | egg | nonveg
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    allergens: Mapped[list] = mapped_column(JSON)
    price: Mapped[int]
    prep_minutes: Mapped[int]
    rating: Mapped[float]


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (UniqueConstraint("user_id", "dish_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"))
    quantity: Mapped[int]


class Confirmation(Base):
    """Created by preview_order; place_order needs one that is valid and unused."""
    __tablename__ = "confirmations"
    id: Mapped[str] = mapped_column(primary_key=True)  # random string
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    cart_snapshot: Mapped[list] = mapped_column(JSON)  # cart must not have changed
    total: Mapped[int]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used: Mapped[bool] = mapped_column(default=False)


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    items: Mapped[list] = mapped_column(JSON)  # names and prices at order time
    total: Mapped[int]
    placed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    cancelled: Mapped[bool] = mapped_column(default=False)
    # Status (PLACED ... DELIVERED) is calculated from placed_at, not stored.


class Chat(Base):
    """One conversation per user."""
    __tablename__ = "chats"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    messages: Mapped[list] = mapped_column(JSON, default=list)
    # Set while waiting for "yes": {"id", "total", "asked_twice"}
    pending: Mapped[dict | None] = mapped_column(JSON)


class HighValueAsk(Base):
    """A large order was refused once, so the user can be asked again."""
    __tablename__ = "high_value_asks"
    confirmation_id: Mapped[str] = mapped_column(primary_key=True)


class ChatAllergen(Base):
    """An allergen mentioned in chat, enforced like the profile's allergens."""
    __tablename__ = "chat_allergens"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    allergen: Mapped[str] = mapped_column(primary_key=True)
    temporary: Mapped[bool]  # "no peanuts" lasts one order; "allergic to" stays


class AvoidWord(Base):
    """An allergy the menu data does not track; dishes named after it are blocked."""
    __tablename__ = "avoid_words"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    word: Mapped[str] = mapped_column(primary_key=True)


class GuestItem(Base):
    """How much of a cart dish friends added for themselves in a group order."""
    __tablename__ = "guest_items"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    dish_id: Mapped[str] = mapped_column(primary_key=True)
    quantity: Mapped[int]
    friends: Mapped[str]


class UserName(Base):
    """Kept in its own table, so existing databases need no migration."""
    __tablename__ = "user_names"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    name: Mapped[str]


class ChatDiet(Base):
    """A stricter diet said in chat. It never loosens the profile's diet."""
    __tablename__ = "chat_diets"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    diet: Mapped[str]
    temporary: Mapped[bool]
