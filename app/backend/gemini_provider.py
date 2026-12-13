from collections.abc import AsyncIterator
from typing import Any

from google import genai


async def generate_reply_stream(
    api_key: str,
    model: str,
    message: str,
) -> AsyncIterator[str]:
    client = genai.Client(api_key=api_key)
    try:
        async with client.aio as async_client:
            events = await async_client.interactions.create(
                model=model,
                input=message,
                store=False,
                stream=True,
            )
            async for event in events:
                if event.event_type == "step.delta" and event.delta.type == "text":
                    yield event.delta.text
    finally:
        client.close()


