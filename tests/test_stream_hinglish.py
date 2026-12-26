import asyncio
import json

from openai.types.chat import ChatCompletionChunk

from app import hinglish
from app.llm_stream import stream_completion


def chunk(delta):
    return ChatCompletionChunk.model_validate({"id": "x", "object": "chat.completion.chunk", "created": 0,
                                               "model": "fake", "choices": [{"index": 0, "delta": delta}]})


class FakeClient:
    def __init__(self, deltas):
        self.deltas = deltas
        self.chat = self.completions = self

    async def create(self, **request):
        async def chunks():
            for delta in self.deltas:
                yield chunk(delta)
        return chunks()


def test_stream_rebuilds_text_and_tool_calls():
    words = []
    client = FakeClient([
        {"content": "Looking "}, {"content": "now."},
        {"tool_calls": [{"index": 0, "id": "a", "function": {"name": "add_to_cart", "arguments": '{"dish'},
                         "extra_content": {"google": {"thought_signature": "s"}}}]},
        {"tool_calls": [{"index": 0, "function": {"arguments": '_id": "D1"}'}}]}])
    reply = asyncio.run(stream_completion(client, words.append, model="m", messages=[], tools=[]))
    message = reply.choices[0].message
    assert "".join(words) == message.content == "Looking now."
    assert json.loads(message.tool_calls[0].function.arguments) == {"dish_id": "D1"}
    assert message.model_dump()["tool_calls"][0]["extra_content"]["google"]["thought_signature"] == "s"


def test_hinglish_replies():
    assert hinglish.is_hinglish("kuch teekha chahiye", False)
    assert hinglish.is_hinglish("1", True) and not hinglish.is_hinglish("spicy food", True)
    reply = hinglish.translate("Order #7 placed, total ₹228.")
    assert reply.startswith("Order #7 placed") and "ho gaya" in reply
    assert "Order kar doon?" in hinglish.translate("Shall I place the order? (yes/no)")
