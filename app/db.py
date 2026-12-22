import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

# Neon gives "postgresql://..."; SQLAlchemy needs to be told to use psycopg 3.
url = (os.getenv("DATABASE_URL") or "sqlite:///local.db").replace(
    "postgresql://", "postgresql+psycopg://", 1
)
# pool_pre_ping reconnects after Neon has gone to sleep.
engine = create_engine(url, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass
