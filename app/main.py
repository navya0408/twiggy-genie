from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.db import Base, engine
from app.routes_auth import router as auth_router
from app.routes_shop import router as shop_router
from app.services import ShopError

Base.metadata.create_all(engine)  # only creates missing tables
app = FastAPI(title="Twiggy Genie")
app.include_router(auth_router)
app.include_router(shop_router)


@app.exception_handler(ShopError)
def shop_error(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=400)


@app.get("/health")
def health():
    # Deliberately no database query, so Neon can sleep.
    return {"status": "ok"}
