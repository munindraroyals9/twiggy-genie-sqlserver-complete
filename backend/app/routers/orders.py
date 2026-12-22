from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from ..database import get_db
from ..models import Dish, Restaurant, Order, OrderStatusHistory
from ..schemas import AddCartIn, PreviewIn, PlaceOrderIn
from ..security import get_current_user
from ..services.commerce import ensure_cart, cart_snapshot, validate_dish_for_user, preview_order, place_order, advance_order, json_list

router = APIRouter(prefix="/api", tags=["cart and orders"])

@router.post("/cart/items")
def add_to_cart(payload: AddCartIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    dish = db.get(Dish, payload.dish_id)
    if not dish: raise HTTPException(404, "Dish not found")
    validate_dish_for_user(dish, user)
    restaurant = db.get(Restaurant, dish.restaurant_id)
    if not restaurant or not restaurant.is_open: raise HTTPException(409, "Restaurant is closed")
    cart = ensure_cart(db, user)
    existing = [x for x in cart.items if x.dish_id == dish.id]
    if cart.items and any(db.get(Dish, x.dish_id).restaurant_id != dish.restaurant_id for x in cart.items):
        raise HTTPException(409, "One cart can contain dishes from one restaurant only")
    if existing: existing[0].quantity += payload.quantity
    else:
        from ..models import CartItem
        from ..models import CartItem
        cart.items.append(CartItem(dish_id=dish.id, quantity=payload.quantity))
    cart.version += 1; db.commit()
    return cart_snapshot(db, user)[0]

@router.get("/cart")
def view_cart(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return cart_snapshot(db, user)[0]

@router.delete("/cart/items/{dish_id}")
def remove_cart_item(dish_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    cart = ensure_cart(db, user)
    found = False
    for item in list(cart.items):
        if item.dish_id == dish_id:
            db.delete(item); found = True
    if not found: raise HTTPException(404, "Cart item not found")
    cart.version += 1; db.commit()
    return cart_snapshot(db, user)[0]

@router.post("/orders/preview")
def order_preview(payload: PreviewIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return preview_order(db, user, payload.delivery_address)

@router.post("/orders")
def create_order(payload: PlaceOrderIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return place_order(db, user, payload.confirmation_id, payload.budget_confirmed)

@router.get("/orders/{order_id}")
def track_order(order_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    order = db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    if not order: raise HTTPException(404, "Order not found")
    return {"order_id": order.id, "status": order.status, "total": float(order.total),
            "eta_minutes": order.eta_minutes, "delivery_address": order.delivery_address}

@router.post("/orders/{order_id}/cancel")
def cancel_order(order_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    order = db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    if not order: raise HTTPException(404, "Order not found")
    if order.status not in ("PLACED", "ACCEPTED"): raise HTTPException(409, "Order can no longer be cancelled")
    order.status = "CANCELLED"
    db.add(OrderStatusHistory(order_id=order.id, status="CANCELLED"))
    db.commit()
    return {"order_id": order.id, "status": order.status}

@router.post("/orders/{order_id}/simulate-next")
def simulate_next(order_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    order = db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    if not order: raise HTTPException(404, "Order not found")
    order = advance_order(db, order)
    return {"order_id": order.id, "status": order.status}
