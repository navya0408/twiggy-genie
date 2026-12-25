"""What the API accepts. Bad input is rejected before it reaches the database."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

ALLERGENS = {"dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"}
# Approximate city centres, used when a user gives no exact location.
CITIES = {
    "Bengaluru": (12.9716, 77.5946), "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090), "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707), "Pune": (18.5204, 73.8567),
}


class Profile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = []
    city: str
    budget: int = Field(500, gt=0)
    address: str = ""
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)

    @field_validator("city")
    @classmethod
    def known_city(cls, v):
        name = v.strip().title().replace("Bangalore", "Bengaluru")
        if name not in CITIES:
            raise ValueError(f"city must be one of {list(CITIES)}")
        return name

    @field_validator("allergens")
    @classmethod
    def known_allergens(cls, values):
        result = set()
        for v in values:
            a = v.strip().lower().replace(" ", "_").replace("-", "_").removesuffix("s")
            found = {"peanut", "tree_nut"} if a == "nut" else {a}
            # Never silently drop an allergy we don't understand.
            if not found <= ALLERGENS:
                raise ValueError(f"unknown allergen '{v}', use {sorted(ALLERGENS)}")
            result |= found
        return sorted(result)


class Login(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)


class Signup(Login, Profile):
    name: str = Field("", max_length=50)
    other_allergies: str = Field("", max_length=200)  # comma separated


class ProfileEdit(Profile):
    name: str | None = Field(None, max_length=50)  # None means "leave as it is"
    other_allergies: str | None = Field(None, max_length=200)
