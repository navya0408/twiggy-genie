import asyncio
import json
import logging
import re

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from app.agent import run_turn
from app.llm_stream import TOKEN_SINK
from app.auth import bearer, current_user
from app.db import SessionLocal
from app.models import Chat, User

router = APIRouter(prefix="/api/chat")


class Message(BaseModel):
    message: str = Field(min_length=1, max_length=500)


@router.post("")
async def chat(body: Message, request: Request, user: User = Depends(current_user),
               creds: HTTPAuthorizationCredentials = Depends(bearer)):
    result = await run_turn(request.app, user, creds.credentials, body.message)
    result["usage"].pop("models", None)
    return result


def event(name, data):
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


class LiveTrace(list):
    """A list that also announces each tool call as it happens."""
    def __init__(self, queue):
        super().__init__()
        self.queue = queue

    def append(self, item):
        super().append(item)
        self.queue.put_nowait(event("tool", item))


@router.post("/stream")
async def stream(body: Message, request: Request, user: User = Depends(current_user),
                 creds: HTTPAuthorizationCredentials = Depends(bearer)):
    queue = asyncio.Queue()

    async def work():
        streamed = []

        def sink(text):  # words from the model, as it writes them
            streamed.append(text)
            queue.put_nowait(event("token", text))

        TOKEN_SINK.set(sink)
        try:
            result = await run_turn(request.app, user, creds.credentials, body.message, LiveTrace(queue))
            result["usage"].pop("models", None)  # a set cannot be sent as JSON
            for part in ([] if streamed else re.findall(r"\S+\s*", result["reply"])):  # replies written by code
                queue.put_nowait(event("token", part))
                await asyncio.sleep(0.02)
            queue.put_nowait(event("reply", result))
        except Exception:
            logging.exception("chat failed")
            queue.put_nowait(event("reply", {"reply": "Something went wrong. Please try again."}))
        finally:
            queue.put_nowait(None)

    async def events():
        task = asyncio.create_task(work())
        while (item := await queue.get()) is not None:
            yield item
        await task

    return StreamingResponse(events(), media_type="text/event-stream")


@router.post("/reset")
def reset(user: User = Depends(current_user)):
    with SessionLocal() as db:
        db.query(Chat).filter_by(user_id=user.id).delete()
        db.commit()
    return {"ok": True}
