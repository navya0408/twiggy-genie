"""Gemini first, Groq as backup. Both speak the OpenAI API."""
import os

from openai import APIError, AsyncOpenAI

from app.llm_stream import TOKEN_SINK, stream_completion

PROVIDERS = [
    ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai/",
     os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")),
    ("GROQ_API_KEY", "https://api.groq.com/openai/v1",
     os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")),
]


class LLMBusy(Exception):
    pass


async def llm(messages, tools):
    errors = []
    for key, url, model in PROVIDERS:
        if not os.getenv(key):
            continue
        # Only Gemini understands its own "extra_content" field.
        sent = messages if key.startswith("GEMINI") else [
            {**m, "tool_calls": [{k: v for k, v in c.items() if k != "extra_content"}
                                 for c in m["tool_calls"]]} if m.get("tool_calls") else m
            for m in messages]
        try:
            async with AsyncOpenAI(api_key=os.environ[key], base_url=url, timeout=30) as client:
                sink = TOKEN_SINK.get()
                if sink and os.getenv("STREAM_LLM", "1") == "1":
                    try:
                        return await stream_completion(client, sink, model=model, messages=sent, tools=tools)
                    except APIError:
                        raise  # limit or outage: move to the next provider
                    except Exception as e:  # unexpected stream shape: ask again without streaming
                        print("stream failed, retrying without it:", type(e).__name__)
                return await client.chat.completions.create(model=model, messages=sent, tools=tools)
        except APIError as e:
            errors.append(f"{model}: {e}")
    print("LLM failed:", errors or "no API key set")
    raise LLMBusy
