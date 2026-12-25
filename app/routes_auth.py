import secrets

from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError

from app.auth import current_user, hasher, make_token
from app.db import SessionLocal
from app.models import AvoidWord, User, UserName
from app.schemas import CITIES, Login, Profile, ProfileEdit, Signup

router = APIRouter(prefix="/api")


def fill_location(data: dict) -> dict:
    if data["lat"] is None or data["lng"] is None:
        data["lat"], data["lng"] = CITIES[data["city"]]
    return data


def create_user(email: str, password: str, profile: Profile) -> User:
    fields = fill_location(profile.model_dump(include=set(Profile.model_fields)))
    user = User(email=email.lower(), password_hash=hasher.hash(password), **fields)
    with SessionLocal() as db:
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            raise HTTPException(409, "Email already registered")
    return user


def save_extras(user_id: int, name: str | None, other: str | None):
    with SessionLocal() as db:
        if name is not None:
            db.merge(UserName(user_id=user_id, name=name.strip()))
        if other is not None:  # replace the whole list
            db.query(AvoidWord).filter_by(user_id=user_id).delete()
            words = {w.strip().lower().removesuffix("s") for w in other.split(",")}
            db.add_all(AvoidWord(user_id=user_id, word=w) for w in words if len(w) >= 3)
        db.commit()


def profile_view(user_id: int) -> dict:
    """What is saved, without the temporary restrictions from chat."""
    with SessionLocal() as db:
        row = db.get(User, user_id)
        name = db.get(UserName, user_id)
        words = db.query(AvoidWord).filter_by(user_id=user_id).all()
        return {**public(row), "name": name.name if name else "",
                "other_allergies": ", ".join(w.word for w in words)}


def public(user: User) -> dict:
    keys = ["id", "email", *Profile.model_fields]
    return {k: getattr(user, k) for k in keys}  # never the password hash


@router.post("/auth/signup")
def signup(body: Signup):
    user = create_user(body.email, body.password, body)
    save_extras(user.id, body.name, body.other_allergies)
    return {"token": make_token(user.id)}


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
    return profile_view(user.id)


@router.put("/profile")
def update_profile(body: ProfileEdit, user: User = Depends(current_user)):
    fields = fill_location(body.model_dump(include=set(Profile.model_fields)))
    with SessionLocal() as db:
        row = db.get(User, user.id)
        for key, value in fields.items():
            setattr(row, key, value)
        db.commit()
    save_extras(user.id, body.name, body.other_allergies)
    return profile_view(user.id)
