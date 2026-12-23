"""Finds allergies mentioned in chat, so code can enforce them."""
import re

from app.db import SessionLocal
from app.models import ChatAllergen

WORDS = {"tree nut": ["tree_nut"], "peanut": ["peanut"], "nut": ["peanut", "tree_nut"],
         "dairy": ["dairy"], "milk": ["dairy"], "gluten": ["gluten"], "soya": ["soy"], "soy": ["soy"],
         "egg": ["egg"], "shellfish": ["shellfish"],
         "mungfali": ["peanut"], "doodh": ["dairy"], "anda": ["egg"]}  # Hinglish
TERM = rf"(?:{'|'.join(WORDS)})s?\b"
TERMS = rf"{TERM}(?:(?:\s*,\s*|\s+(?:and|or|&)\s+){TERM})*"
LASTING = re.compile(rf"allergic to\s+({TERMS})|({TERMS})\s+allerg", re.I)
ONE_ORDER = re.compile(rf"\b(?:no|without|bina)\s+({TERMS})|\b({TERM})[- ]free|\b({TERMS})\s+(?:nahi|mat)\b", re.I)


def find(message: str) -> dict[str, bool]:
    """{allergen: temporary}"""
    found = {}
    for pattern, temporary in ((ONE_ORDER, True), (LASTING, False)):
        for match in pattern.finditer(message):
            phrase = next(g for g in match.groups() if g)
            for word in re.findall(TERM, phrase, re.I):
                for allergen in WORDS[word.lower().removesuffix("s")]:
                    found[allergen] = temporary
    return found


def remember(user_id: int, found: dict[str, bool]):
    with SessionLocal() as db:
        for allergen, temporary in found.items():
            row = db.get(ChatAllergen, (user_id, allergen))
            if not row:
                db.add(ChatAllergen(user_id=user_id, allergen=allergen, temporary=temporary))
            elif not temporary:
                row.temporary = False
        db.commit()


def forget_temporary(user_id: int):
    with SessionLocal() as db:
        db.query(ChatAllergen).filter_by(user_id=user_id, temporary=True).delete()
        db.commit()
