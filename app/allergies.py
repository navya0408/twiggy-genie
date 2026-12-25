"""Finds allergies mentioned in chat, so code can enforce them."""
import re

from app.db import SessionLocal
from app.models import AvoidWord, ChatAllergen, ChatDiet

WORDS = {"tree nut": ["tree_nut"], "peanut": ["peanut"], "nut": ["peanut", "tree_nut"],
         "dairy": ["dairy"], "milk": ["dairy"], "gluten": ["gluten"], "soya": ["soy"], "soy": ["soy"],
         "egg": ["egg"], "shellfish": ["shellfish"],
         "mungfali": ["peanut"], "doodh": ["dairy"], "anda": ["egg"],  # Hinglish
         "lactose": ["dairy"], "cheese": ["dairy"], "wheat": ["gluten"], "prawn": ["shellfish"],
         "shrimp": ["shellfish"], "crab": ["shellfish"], "cashew": ["tree_nut"], "almond": ["tree_nut"]}
TERM = rf"(?:{'|'.join(WORDS)})s?\b"
TERMS = rf"{TERM}(?:(?:\s*,\s*|\s+(?:and|or|&)\s+){TERM})*"
LASTING = re.compile(rf"(?:allerg(?:ic|y) to|intolerant to|(?:can'?t|cannot|can not|don'?t|do not) (?:eat|have|drink))"
                     rf"\s+(?:any\s+)?({TERMS})|({TERMS})\s+(?:allerg|intoleran)", re.I)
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


# Allergies the menu data does not track are blocked by dish name.
OTHER = re.compile(r"allerg(?:ic|y) to\s+([a-z]{3,})", re.I)
DIET = r"(jain|vegetarian|vegan|eggetarian|veg)"
OWN_DIET = re.compile(rf"\b(?:i am|i'm|im)\s+(?:a\s+)?(?:pure\s+|strictly\s+)?{DIET}\b", re.I)
ANY_DIET = re.compile(rf"(?<!non )(?<!non-)(?<!not )\b{DIET}\b", re.I)
AS_DIET = {"veg": "veg", "vegetarian": "veg", "vegan": "veg", "jain": "jain", "eggetarian": "eggetarian"}


def find_other(message: str) -> set[str]:
    words = {w.lower().removesuffix("s") for w in OTHER.findall(message)}
    return {w for w in words if w not in WORDS and w not in ("the", "all", "any", "these", "this")}


def find_diet(message: str):
    """(diet, temporary, extra allergens) or None."""
    own = OWN_DIET.search(message)
    match = own or ANY_DIET.search(message)
    if not match:
        return None
    word = match[1].lower()
    return AS_DIET[word], not own, {"dairy", "egg"} if word == "vegan" else set()


def remember_diet(user_id: int, diet: str, temporary: bool):
    with SessionLocal() as db:
        db.merge(ChatDiet(user_id=user_id, diet=diet, temporary=temporary))
        db.commit()


def remember_other(user_id: int, words: set[str]):
    with SessionLocal() as db:
        for word in words:
            db.merge(AvoidWord(user_id=user_id, word=word))
        db.commit()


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
        db.query(ChatDiet).filter_by(user_id=user_id, temporary=True).delete()
        db.commit()
