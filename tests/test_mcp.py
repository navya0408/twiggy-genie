"""Starts a real server and talks to it with the official MCP client."""
import asyncio

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from tests.test_auth import client
from tests.test_shop import seed


def test_mcp_over_http(server_url):
    seed()
    token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]
    url = f"{server_url}/mcp"

    async def check():
        headers = {"Authorization": f"Bearer {token}"}
        async with httpx2.AsyncClient(headers=headers) as http:
            async with Client(streamable_http_client(url, http_client=http)) as mcp:
                tools = (await mcp.list_tools()).tools
                assert len(tools) == 8 and all(t.output_schema for t in tools)
                found = await mcp.call_tool("search_restaurants", {})
                assert not found.is_error
                assert not (await mcp.call_tool("add_to_cart", {"dish_id": "T-A"})).is_error
                assert not (await mcp.call_tool("preview_order", {})).is_error
                bad = await mcp.call_tool("place_order", {"confirmation_id": "made-up"})
                assert bad.is_error and "confirmation" in bad.content[0].text

    asyncio.run(check())
    assert httpx2.post(url, json={}).status_code == 401
