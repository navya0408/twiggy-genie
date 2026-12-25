"""Suggestions from the time of day and the weather (Open-Meteo, free, no key)."""
from datetime import datetime

import httpx2

from app.schemas import CITIES
from app.services import IST

BY_TIME = [(5, "a late-night bite", ["noodles", "rice", "biryani"]), (11, "breakfast", ["idli", "dosa", "vada"]), (16, "lunch", ["biryani", "lemon rice", "jeera rice", "fried rice", "paneer", "bhature"]),
           (19, "an evening snack", ["puri", "vada pav", "dabeli"]), (24, "dinner", ["paneer", "biryani", "noodles", "fried rice", "manchurian", "bhature"])]


async def weather(city):
    """(temperature, is_raining), or None if the service cannot be reached."""
    lat, lng = CITIES[city]
    try:
        async with httpx2.AsyncClient(timeout=4) as client:
            r = await client.get("https://api.open-meteo.com/v1/forecast", params={
                "latitude": lat, "longitude": lng, "current": "temperature_2m,precipitation"})
            now = r.json()["current"]
        return now["temperature_2m"], now["precipitation"] > 0
    except Exception:  # weather is optional: fall back to time only
        return None


def meal_for(hour):
    return next((meal, words) for end, meal, words in BY_TIME if hour < end)


async def plan(city):
    """A sentence explaining the choice, and dish words to search for."""
    hour = datetime.now(IST).hour
    meal, words = meal_for(hour)
    why, sky = f"It's time for {meal}", await weather(city)
    if sky:
        temp, raining = sky
        why += f" and {temp:.0f}°C in {city}"
        if raining:
            why, words = why + " with rain", ["vada", "bhature", "manchurian"] + words
        elif temp >= 32:
            why, words = why + ", quite hot", ["lemon rice", "bhel"] + words
    return why + ".", words
