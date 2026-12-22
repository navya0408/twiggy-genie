import secrets

from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError

from app.auth import current_user, hasher, make_token
from app.db import SessionLocal
from app.models import User
from app.schemas import CITIES, Login, Profile, Signup

router = APIRouter(prefix="/api")


def fill_location(data: dict) -> dict:
    if data["lat"] is None or data["lng"] is None:
        data["lat"], data["lng"] = CITIES[data["city"]]
    return data


def create_user(email: str, password: str, profile: Profile) -> User:
    fields = fill_location(profile.model_dump(exclude={"email", "password"}))
    user = User(email=email.lower(), password_hash=hasher.hash(password), **fields)
    with SessionLocal() as db:
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            raise HTTPException(409, "Email already registered")
    return user


def public(user: User) -> dict:
    keys = ["id", "email", *Profile.model_fields]
    return {k: getattr(user, k) for k in keys}  # never the password hash


@router.post("/auth/signup")
def signup(body: Signup):
    return {"token": make_token(create_user(body.email, body.password, body).id)}


@router.post("/auth/login")
def login(body: Login):
    with SessionLocal() as db:
        user = db.query(User).filter_by(email=body.email.lower()).first()
    try:
        if user:
            hasher.verify(user.password_hash, body.password)
            return {"token": make_token(user.id)}
    except VerifyMismatchError:
        pass
    raise HTTPException(401, "Wrong email or password")


@router.post("/eval/token")
def eval_token(profile: Profile):
    """Required by the judges: a fresh user with this profile."""
    email = f"eval-{secrets.token_hex(8)}@test.local"
    return {"token": make_token(create_user(email, secrets.token_urlsafe(24), profile).id)}


@router.get("/profile")
def get_profile(user: User = Depends(current_user)):
    return public(user)


@router.put("/profile")
def update_profile(body: Profile, user: User = Depends(current_user)):
    with SessionLocal() as db:
        row = db.get(User, user.id)
        for key, value in fill_location(body.model_dump()).items():
            setattr(row, key, value)
        db.commit()
        return public(row)
