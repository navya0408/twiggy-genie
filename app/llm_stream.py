"""Streams a model reply word by word, then rebuilds the normal response object."""
from contextvars import ContextVar

from openai.types.chat import ChatCompletion

# Set by the web chat to receive text as the model writes it.
TOKEN_SINK: ContextVar = ContextVar("token_sink", default=None)


async def stream_completion(client, sink, **request):
    stream = await client.chat.completions.create(
        **request, stream=True, stream_options={"include_usage": True})
    text, calls, usage, model = "", {}, None, request["model"]
    async for chunk in stream:
        usage, model = chunk.usage or usage, chunk.model or model
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta
        if delta.content:
            text += delta.content
            sink(delta.content)
        # A tool call arrives in pieces: join them by position.
        for part in delta.tool_calls or []:
            key = part.index if part.index is not None else (part.id or len(calls))
            call = calls.setdefault(key, {"id": "", "type": "function",
                                          "function": {"name": "", "arguments": ""}})
            call["id"] = part.id or call["id"]
            if part.function:
                call["function"]["name"] = part.function.name or call["function"]["name"]
                call["function"]["arguments"] += part.function.arguments or ""
            if extra := (part.model_extra or {}).get("extra_content"):
                call["extra_content"] = extra  # Gemini needs this sent back
    message = {"role": "assistant", "content": text or None}
    if calls:
        message["tool_calls"] = list(calls.values())
    if not text and not calls:
        raise ValueError("empty stream")
    return ChatCompletion.model_validate({
        "id": "stream", "object": "chat.completion", "created": 0, "model": model,
        "usage": usage.model_dump() if usage else None,
        "choices": [{"index": 0, "finish_reason": "stop", "message": message}]})
