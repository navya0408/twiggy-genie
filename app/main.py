import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from mcp.server.transport_security import TransportSecuritySettings

from app.auth import user_from_token
from app.db import Base, engine
from app.group import router as group_router
from app.mcp_server import mcp
from app.routes_auth import router as auth_router
from app.routes_chat import router as chat_router
from app.routes_shop import router as shop_router
from app.services import ShopError

# Keep the terminal readable.
for name in ("httpx", "httpx2", "mcp", "openai"):
    logging.getLogger(name).setLevel(logging.WARNING)

mcp_app = mcp.streamable_http_app(
    stateless_http=True, json_response=True,
    # The default only allows localhost. Every request needs a bearer token instead.
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():
        yield


Base.metadata.create_all(engine)  # only creates missing tables
app = FastAPI(title="Twiggy Genie", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(shop_router)
app.include_router(chat_router)
app.include_router(group_router)
app.router.routes.extend(mcp_app.routes)  # adds /mcp


class McpAuth:
    """Answer 401 before MCP sees a request without a valid token."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"].rstrip("/") == "/mcp":
            header = dict(scope["headers"]).get(b"authorization", b"").decode("latin-1")
            if not user_from_token(header.removeprefix("Bearer ")):
                response = JSONResponse({"detail": "Missing or invalid token"}, 401,
                                        {"WWW-Authenticate": "Bearer"})
                return await response(scope, receive, send)
        await self.app(scope, receive, send)


app.add_middleware(McpAuth)


@app.exception_handler(ShopError)
def shop_error(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=400)


@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    # Deliberately no database query, so Neon can sleep.
    return {"status": "ok"}


# Must stay last: serves the built React app for every other path.
if Path("static").is_dir():
    app.mount("/", StaticFiles(directory="static", html=True))
