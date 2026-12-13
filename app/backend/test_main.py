import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import main


def make_gemini_error(status_code=None):
    error = main.GeminiAPIError("Gemini request failed.", None, body={})
    error.status_code = status_code
    return error


class ChatRouteTests(unittest.TestCase):
    def test_chat_streams_reply_and_saves_completed_exchange(self):
        async def reply_stream():
            yield "Hello"
            yield " there"

        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch(
                "main.generate_reply_stream",
                return_value=reply_stream(),
            ),
            patch("main.save_exchange") as save_exchange,
        ):
            response = TestClient(main.app).post(
                "/api/chat",
                json={"message": "  Hi  "},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "text/event-stream; charset=utf-8")
        self.assertIn('event: token\ndata: {"text": "Hello"}', response.text)
        self.assertIn('event: token\ndata: {"text": " there"}', response.text)
        self.assertTrue(response.text.endswith("event: done\ndata: {}\n\n"))
        save_exchange.assert_called_once_with("Hi", "Hello there")

    def test_chat_reports_provider_error_before_stream_starts(self):
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch(
                "main.generate_reply_stream",
                side_effect=make_gemini_error(429),
            ),
        ):
            response = TestClient(main.app).post(
                "/api/chat",
                json={"message": "Hi"},
            )

        self.assertEqual(response.status_code, 502)
        self.assertIn("status 429", response.json()["detail"])

    def test_chat_reports_connection_error_without_saving_exchange(self):
        async def broken_reply_stream():
            yield "Partial"
            raise make_gemini_error()

        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch(
                "main.generate_reply_stream",
                return_value=broken_reply_stream(),
            ),
            patch("main.save_exchange") as save_exchange,
        ):
            response = TestClient(main.app).post(
                "/api/chat",
                json={"message": "Hi"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn('event: token\ndata: {"text": "Partial"}', response.text)
        self.assertIn("event: error", response.text)
        self.assertIn("Could not connect to Gemini.", response.text)
        save_exchange.assert_not_called()


if __name__ == "__main__":
    unittest.main()
