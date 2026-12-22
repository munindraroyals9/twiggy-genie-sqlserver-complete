from pydantic import BaseModel, EmailStr, Field
from typing import Literal

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]

class ProfileIn(BaseModel):
    diet: Diet = "nonveg"
    allergens: list[str] = []
    city: str = "Bengaluru"
    budget: float = Field(default=500, ge=0)
    delivery_address: str = ""

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = ""
    profile: ProfileIn = ProfileIn()

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class EvalTokenIn(ProfileIn):
    pass

class AddCartIn(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=50)

class PreviewIn(BaseModel):
    delivery_address: str | None = None

class PlaceOrderIn(BaseModel):
    confirmation_id: str
    budget_confirmed: bool = False

class RestaurantSearchIn(BaseModel):
    city: str | None = None
    cuisine: str | None = None
    veg_only: bool = False
    max_price: float | None = None
    min_rating: float = 0
    max_eta_minutes: int | None = None
