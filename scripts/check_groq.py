"""Tests the backup model on its own: python -m scripts.check_groq"""
import asyncio
import os

from dotenv import load_dotenv

from app.llm import llm

load_dotenv()
os.environ.pop("GEMINI_API_KEY", None)  # for this test only, so Groq must answer
TOOL = {"type": "function", "function": {"name": "noop", "description": "Does nothing",
        "parameters": {"type": "object", "properties": {}}}}

reply = asyncio.run(llm([{"role": "user", "content": "Say OK"}], [TOOL]))
print("Groq works:", reply.model)
