"""Passwords, tokens and 'who is calling?'. MCP will reuse user_from_token."""
import os
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import SessionLocal
from app.models import ChatAllergen, User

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
    with SessionLocal() as db:
        user = db.get(User, int(data["sub"]))
        if user:  # allergens mentioned in chat apply to the API and MCP too
            extra = db.query(ChatAllergen).filter_by(user_id=user.id).all()
            db.expunge(user)
            user.allergens = sorted(set(user.allergens) | {a.allergen for a in extra})
        return user


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> User:
    user = user_from_token(creds.credentials) if creds else None
    if not user:
        raise HTTPException(401, "Missing or invalid token")
    return user
