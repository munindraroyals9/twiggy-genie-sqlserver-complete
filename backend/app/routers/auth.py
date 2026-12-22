import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from ..database import get_db
from ..models import User, UserProfile, Cart
from ..schemas import RegisterIn, LoginIn, EvalTokenIn
from ..security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/api", tags=["authentication"])

def create_user(db, email, password, full_name, profile):
    if db.scalar(select(User).where(User.email == email.lower())):
        raise HTTPException(409, "Email is already registered")
    user = User(email=email.lower(), full_name=full_name, password_hash=hash_password(password))
    db.add(user); db.flush()
    db.add(UserProfile(user_id=user.id, diet=profile.diet,
        allergens_json=json.dumps(profile.allergens), city=profile.city,
        budget=profile.budget, delivery_address=profile.delivery_address))
    db.add(Cart(user_id=user.id, version=1))
    db.commit(); db.refresh(user)
    return user

@router.post("/auth/register")
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    user = create_user(db, payload.email, payload.password, payload.full_name, payload.profile)
    return {"access_token": create_access_token(user.id), "token_type": "bearer", "user_id": user.id}

@router.post("/auth/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"access_token": create_access_token(user.id), "token_type": "bearer", "user_id": user.id}

@router.post("/eval/token")
def eval_token(payload: EvalTokenIn, db: Session = Depends(get_db)):
    # Competition contract: create a fresh isolated user on every call.
    email = f"eval-{__import__('secrets').token_hex(12)}@twiggy.local"
    user = create_user(db, email, __import__('secrets').token_urlsafe(24), "Evaluation User", payload)
    return {"token": create_access_token(user.id)}
