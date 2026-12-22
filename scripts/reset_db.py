"""Deletes ALL data and reloads the dataset. Run: python -m scripts.reset_db"""
from app import models  # noqa: F401  (registers the tables)
from app.db import Base, engine
from scripts.seed import main

if input("Delete ALL users, carts and orders? Type RESET: ") == "RESET":
    Base.metadata.drop_all(engine)
    main()
else:
    print("Nothing changed.")
