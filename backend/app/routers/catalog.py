from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Restaurant, Dish
from ..security import get_current_user
from ..services.commerce import json_list

router = APIRouter(prefix="/api", tags=["catalog"])

@router.get("/restaurants")
def search_restaurants(city: str | None = None, cuisine: str | None = None,
                       min_rating: float = 0, include_closed: bool = False,
                       db: Session = Depends(get_db), user=Depends(get_current_user)):
    stmt = select(Restaurant)
    if city: stmt = stmt.where(Restaurant.city.ilike(city))
    if cuisine: stmt = stmt.where(Restaurant.cuisine.ilike(cuisine))
    if min_rating: stmt = stmt.where(Restaurant.rating >= min_rating)
    if not include_closed: stmt = stmt.where(Restaurant.is_open.is_(True))
    rows = db.scalars(stmt.order_by(Restaurant.rating.desc())).all()
    return [{"id": r.id, "name": r.name, "city": r.city, "cuisine": r.cuisine,
             "description": r.description, "rating": r.rating, "is_open": r.is_open,
             "price_band": r.price_band} for r in rows]

@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    restaurant = db.get(Restaurant, restaurant_id)
    if not restaurant: return {"error": "Restaurant not found"}
    dishes = db.scalars(select(Dish).where(Dish.restaurant_id == restaurant_id).order_by(Dish.name)).all()
    return {"restaurant_id": restaurant.id, "restaurant_name": restaurant.name,
            "is_open": restaurant.is_open, "dishes": [
                {"id": d.id, "name": d.name, "veg_type": d.veg_type,
                 "jain_friendly": d.jain_friendly, "spice_level": d.spice_level,
                 "allergens": json_list(d.allergens_json), "price": float(d.price),
                 "prep_minutes": d.prep_minutes, "rating": d.rating} for d in dishes]}
