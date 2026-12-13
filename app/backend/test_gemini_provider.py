import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock, patch

from gemini_provider import generate_reply_stream


class FakeAsyncStream:
    def __init__(self, events):
        self.events = iter(events)

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self.events)
        except StopIteration:
            raise StopAsyncIteration


class GenerateReplyStreamTests(unittest.IsolatedAsyncioTestCase):
    async def test_streams_text_deltas_and_ignores_non_text_events(self):
        events = [
            SimpleNamespace(
                event_type="step.delta",
                delta=SimpleNamespace(type="text", text="Hello"),
            ),
            SimpleNamespace(
                event_type="step.delta",
                delta=SimpleNamespace(type="thought_summary", text="hidden"),
            ),
            SimpleNamespace(
                event_type="step.start",
                delta=SimpleNamespace(type="text", text="ignored"),
            ),
            SimpleNamespace(
                event_type="step.delta",
                delta=SimpleNamespace(type="text", text=" there"),
            ),
        ]
        client = Mock()
        async_client = MagicMock()
        async_client.__aenter__ = AsyncMock(return_value=async_client)
        async_client.__aexit__ = AsyncMock(return_value=False)
        async_client.interactions.create = AsyncMock(
            return_value=FakeAsyncStream(events)
        )
        client.aio = async_client

        with patch("gemini_provider.genai.Client", return_value=client):
            chunks = [
                chunk
                async for chunk in generate_reply_stream(
                    "test-key",
                    "test-model",
                    "Hi",
                )
            ]

        self.assertEqual(chunks, ["Hello", " there"])
        async_client.interactions.create.assert_awaited_once_with(
            model="test-model",
            input="Hi",
            store=False,
            stream=True,
        )
        async_client.__aexit__.assert_awaited_once()
        client.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
