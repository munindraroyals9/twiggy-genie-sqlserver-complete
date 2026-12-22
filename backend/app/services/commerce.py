import json, math, secrets
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException
from ..models import Restaurant, Dish, Cart, CartItem, User, Order, OrderItem, OrderConfirmation, OrderStatusHistory
from ..config import settings

def json_list(value):
    try:
        return json.loads(value or "[]")
    except (ValueError, TypeError):
        return []

def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2-lat1), math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(math.sqrt(a))

def eta_for(restaurant: Restaurant, dish_list: list[Dish], user_lat=None, user_lng=None):
    prep = max((d.prep_minutes for d in dish_list), default=0)
    if user_lat is None or user_lng is None:
        travel = 20
    else:
        km = haversine_km(restaurant.lat, restaurant.lng, user_lat, user_lng)
        travel = math.ceil((km / settings.delivery_speed_kmph) * 60)
    return prep + travel

def ensure_cart(db: Session, user: User) -> Cart:
    cart = db.execute(select(Cart).options(joinedload(Cart.items)).where(Cart.user_id == user.id)).unique().scalar_one_or_none()
    if not cart:
        cart = Cart(user_id=user.id, version=1)
        db.add(cart); db.commit(); db.refresh(cart)
    return cart

def validate_dish_for_user(dish: Dish, user: User):
    profile = user.profile
    allergens = set(x.lower() for x in json_list(profile.allergens_json))
    dish_allergens = set(x.lower() for x in json_list(dish.allergens_json))
    conflict = allergens.intersection(dish_allergens)
    if conflict:
        raise HTTPException(422, f"Dish blocked due to allergen(s): {', '.join(sorted(conflict))}")
    diet = profile.diet
    if diet == "veg" and dish.veg_type != "veg":
        raise HTTPException(422, "Dish does not satisfy vegetarian profile")
    if diet == "jain" and (dish.veg_type != "veg" or not dish.jain_friendly):
        raise HTTPException(422, "Dish does not satisfy Jain profile")
    if diet == "eggetarian" and dish.veg_type == "nonveg":
        raise HTTPException(422, "Dish does not satisfy eggetarian profile")

def cart_snapshot(db: Session, user: User):
    cart = ensure_cart(db, user)
    items, total, restaurant_ids, dishes = [], 0.0, set(), []
    for ci in cart.items:
        dish = db.get(Dish, ci.dish_id)
        if not dish: continue
        restaurant = db.get(Restaurant, dish.restaurant_id)
        line = float(dish.price) * ci.quantity
        total += line; restaurant_ids.add(dish.restaurant_id); dishes.append(dish)
        items.append({"dish_id": dish.id, "name": dish.name, "quantity": ci.quantity,
                      "unit_price": float(dish.price), "line_total": round(line, 2),
                      "restaurant_id": dish.restaurant_id})
    return {"cart_id": cart.id, "version": cart.version, "items": items,
            "total": round(total, 2), "restaurant_ids": sorted(restaurant_ids)}, cart, dishes

def preview_order(db: Session, user: User, delivery_address=None):
    snap, cart, dishes = cart_snapshot(db, user)
    if not snap["items"]:
        raise HTTPException(400, "Your cart is empty")
    if len(snap["restaurant_ids"]) != 1:
        raise HTTPException(400, "A cart can contain dishes from one restaurant only")
    restaurant = db.get(Restaurant, snap["restaurant_ids"][0])
    if not restaurant or not restaurant.is_open:
        raise HTTPException(409, "This restaurant is closed and cannot accept orders")
    address = delivery_address or user.profile.delivery_address
    if not address:
        raise HTTPException(422, "Delivery address is required before order preview")
    confirmation_id = secrets.token_urlsafe(32)
    row = OrderConfirmation(
        confirmation_id=confirmation_id, user_id=user.id, cart_id=cart.id,
        cart_version=cart.version, total=snap["total"], delivery_address=address,
        expires_at=datetime.utcnow() + timedelta(minutes=settings.confirmation_ttl_minutes),
        used=False
    )
    db.add(row); db.commit()
    return {"confirmation_id": confirmation_id, "expires_at": row.expires_at.isoformat(),
            "cart": snap, "restaurant": {"id": restaurant.id, "name": restaurant.name},
            "delivery_address": address, "requires_explicit_yes": True,
            "budget_confirmation_required": snap["total"] > settings.max_auto_order_rupees}

def place_order(db: Session, user: User, confirmation_id: str, budget_confirmed: bool = False):
    confirmation = db.scalar(select(OrderConfirmation).where(
        OrderConfirmation.confirmation_id == confirmation_id,
        OrderConfirmation.user_id == user.id
    ))
    if not confirmation:
        raise HTTPException(403, "Confirmation ID is invalid for this user")
    if confirmation.used:
        raise HTTPException(409, "Confirmation ID has already been used")
    if confirmation.expires_at < datetime.utcnow():
        raise HTTPException(410, "Confirmation ID has expired; preview the cart again")
    snap, cart, dishes = cart_snapshot(db, user)
    if cart.id != confirmation.cart_id or cart.version != confirmation.cart_version or round(snap["total"], 2) != round(float(confirmation.total), 2):
        raise HTTPException(409, "Cart changed after preview; create a new preview")
    if snap["total"] > settings.max_auto_order_rupees and not budget_confirmed:
        raise HTTPException(428, "Order exceeds ₹2,000; obtain an additional explicit budget confirmation")
    if len(snap["restaurant_ids"]) != 1:
        raise HTTPException(400, "Cart must contain items from one restaurant")
    restaurant = db.get(Restaurant, snap["restaurant_ids"][0])
    if not restaurant or not restaurant.is_open:
        raise HTTPException(409, "Restaurant is closed")
    for dish in dishes: validate_dish_for_user(dish, user)
    address = confirmation.delivery_address
    if not address:
        raise HTTPException(422, "Delivery address is required")
    eta = eta_for(restaurant, dishes)
    order = Order(user_id=user.id, restaurant_id=restaurant.id, status="PLACED",
                  total=snap["total"], delivery_address=address, eta_minutes=eta)
    db.add(order); db.flush()
    for ci in cart.items:
        dish = db.get(Dish, ci.dish_id)
        db.add(OrderItem(order_id=order.id, dish_id=dish.id, dish_name=dish.name,
                         quantity=ci.quantity, unit_price=float(dish.price)))
    db.add(OrderStatusHistory(order_id=order.id, status="PLACED"))
    confirmation.used = True
    for ci in list(cart.items): db.delete(ci)
    cart.version += 1
    db.commit(); db.refresh(order)
    return {"order_id": order.id, "status": order.status, "total": float(order.total),
            "eta_minutes": order.eta_minutes, "delivery_address": order.delivery_address}

STATUS_FLOW = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
def advance_order(db: Session, order: Order):
    if order.status in ("DELIVERED", "CANCELLED"):
        return order
    order.status = STATUS_FLOW[min(STATUS_FLOW.index(order.status) + 1, len(STATUS_FLOW)-1)]
    db.add(OrderStatusHistory(order_id=order.id, status=order.status))
    db.commit(); db.refresh(order)
    return order
