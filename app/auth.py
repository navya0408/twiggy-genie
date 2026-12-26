"""Passwords, tokens and 'who is calling?'. MCP will reuse user_from_token."""
import os
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import SessionLocal
from app.models import AvoidWord, ChatAllergen, ChatDiet, User

SECRET = os.getenv("JWT_SECRET", "")
if len(SECRET) < 32:
    raise RuntimeError("Set JWT_SECRET (32+ characters) in .env")

hasher = PasswordHasher()  # Argon2: slow on purpose, salted automatically
bearer = HTTPBearer(auto_error=False)


def make_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(days=60)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET, algorithm="HS256")


def user_from_token(token: str) -> User | None:
    try:
        data = jwt.decode(token, SECRET, algorithms=["HS256"])
    except jwt.InvalidTokenError:  # forged, broken or expired
        return None
    return load_user(int(data["sub"]))


def load_user(user_id: int) -> User | None:
    """A user with every restriction attached: profile, chat and other allergies."""
    with SessionLocal() as db:
        user = db.get(User, user_id)
        if user:
            extra = db.query(ChatAllergen).filter_by(user_id=user.id).all()
            avoid = db.query(AvoidWord).filter_by(user_id=user.id).all()
            db.expunge(user)
            user.allergens = sorted(set(user.allergens) | {a.allergen for a in extra})
            user.avoid = [a.word for a in avoid]
            from app.allergies import WORDS  # here to avoid a circular import
            for word in user.avoid:  # "curd" under Other allergies also means dairy
                user.allergens = sorted(set(user.allergens) | set(WORDS.get(word, [])))
            said = db.get(ChatDiet, user.id)
            strictness = ["nonveg", "eggetarian", "veg", "jain"]
            if said and strictness.index(said.diet) > strictness.index(user.diet):
                user.diet = said.diet
        return user


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> User:
    user = user_from_token(creds.credentials) if creds else None
    if not user:
        raise HTTPException(401, "Missing or invalid token")
    return user
