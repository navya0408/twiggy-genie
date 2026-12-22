"""Chat with Genie in the terminal: python -m scripts.chat"""
import asyncio

from app.agent import run_turn
from app.auth import make_token
from app.main import app, lifespan
from app.routes_auth import create_user
from app.schemas import Profile


async def main():
    profile = Profile(diet="veg", allergens=["peanut"], city="Pune")
    import secrets
    user = create_user(f"cli-{secrets.token_hex(4)}@test.local", secrets.token_urlsafe(16), profile)
    token = make_token(user.id)
    async with lifespan(app):
        while (text := input("\nYou: ").strip()) not in ("", "exit"):
            result = await run_turn(app, user, token, text)
            print("  tools:", [t["tool"] for t in result["trace"]])
            print("Genie:", result["reply"])


asyncio.run(main())
