import asyncio
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app import services
from app.auth import current_user
from app.models import User

router = APIRouter(prefix="/api")


class CartChange(BaseModel):
    dish_id: str
    quantity: int = Field(1, ge=-50, le=50)


class PlaceOrder(BaseModel):
    confirmation_id: str
    confirm_high_value: bool = False


@router.get("/restaurants")
def search(cuisine: str | None = None, veg_only: bool = False, max_price: int | None = None,
           min_rating: float | None = None, max_eta: int | None = None,
           min_spice: int | None = None, dish: str | None = None, user: User = Depends(current_user)):
    return services.search_restaurants(user, cuisine, veg_only, max_price,
                                       min_rating, max_eta, min_spice, 10, dish)


@router.get("/restaurants/{restaurant_id}/menu")
def menu(restaurant_id: str, user: User = Depends(current_user)):
    return services.get_menu(user, restaurant_id)


@router.get("/cart")
def cart(user: User = Depends(current_user)):
    return services.view_cart(user)


@router.post("/cart")
def change_cart(body: CartChange, user: User = Depends(current_user)):
    return services.add_to_cart(user, body.dish_id, body.quantity)


@router.post("/orders/preview")
def preview(user: User = Depends(current_user)):
    return services.preview_order(user)


@router.post("/orders")
def place(body: PlaceOrder, user: User = Depends(current_user)):
    return services.place_order(user, body.confirmation_id, body.confirm_high_value)


@router.get("/orders")
def orders(user: User = Depends(current_user)):
    return services.list_orders(user)


@router.get("/orders/{order_id}")
def track(order_id: int, user: User = Depends(current_user)):
    return services.track_order(user, order_id)


@router.get("/orders/{order_id}/stream")
async def live_status(order_id: int, user: User = Depends(current_user)):
    services.track_order(user, order_id)  # fail early if it is not this user's order

    async def events():
        last = None
        while last not in ("DELIVERED", "CANCELLED"):
            order = await asyncio.to_thread(services.track_order, user, order_id)
            if order["status"] != last:
                last = order["status"]
                yield f"event: status\ndata: {json.dumps(order)}\n\n"
            await asyncio.sleep(10)

    return StreamingResponse(events(), media_type="text/event-stream")


@router.post("/orders/{order_id}/cancel")
def cancel(order_id: int, user: User = Depends(current_user)):
    return services.cancel_order(user, order_id)
