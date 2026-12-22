from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from app.agent import run_turn
from app.auth import bearer, current_user
from app.db import SessionLocal
from app.models import Chat, User

router = APIRouter(prefix="/api/chat")


class Message(BaseModel):
    message: str = Field(min_length=1, max_length=500)


@router.post("")
async def chat(body: Message, request: Request, user: User = Depends(current_user),
               creds: HTTPAuthorizationCredentials = Depends(bearer)):
    return await run_turn(request.app, user, creds.credentials, body.message)


@router.post("/reset")
def reset(user: User = Depends(current_user)):
    with SessionLocal() as db:
        db.query(Chat).filter_by(user_id=user.id).delete()
        db.commit()
    return {"ok": True}
