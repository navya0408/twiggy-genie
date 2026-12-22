"""Create the tables and load the dataset. Run: python -m scripts.seed"""
import json
from pathlib import Path

from app.db import Base, SessionLocal, engine
from app.models import Dish, Restaurant

DATA = Path(__file__).resolve().parent.parent / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def main():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.query(Restaurant).first():
            print("Already seeded, nothing to do.")
            return
        db.add_all(Restaurant(**r) for r in load("restaurants.json"))
        db.flush()  # restaurants must exist before dishes point to them
        db.add_all(Dish(**d) for d in load("dishes.json"))
        db.commit()
        print(f"Loaded {db.query(Restaurant).count()} restaurants, {db.query(Dish).count()} dishes.")


if __name__ == "__main__":
    main()
