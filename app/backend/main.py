import json
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from google.genai._interactions_errors import APIError as GeminiAPIError
from pydantic import BaseModel, Field
from prometheus_client import Counter, make_asgi_app
from psycopg import Error as PostgresError
from starlette.responses import StreamingResponse

from database import get_history, initialize_database, save_exchange
from gemini_provider import generate_reply_stream

logger = logging.getLogger(__name__)
CHAT_EXCHANGES = Counter(
    "chat_exchanges",
    "Number of successfully completed chat exchanges",
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    initialize_database()
    yield


app = FastAPI(title="AI Chatbot API", lifespan=lifespan)
app.mount("/metrics", make_asgi_app())


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/chat")
def chat(request: ChatRequest) -> StreamingResponse:
    user_message = request.message.strip()
    if not user_message:
        raise HTTPException(status_code=422, detail="Message cannot be blank.")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY is not configured.",
        )

    model = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen")
    try:
        reply_chunks = generate_reply_stream(api_key, model, user_message)
    except GeminiAPIError as error:
        logger.warning("Gemini API request failed with status %s.", error.status_code)
        raise HTTPException(
            status_code=502,
            detail=_gemini_error_detail(error),
        ) from error

    async def stream_reply():
        response_parts = []

        try:
            async for chunk in reply_chunks:
                if chunk:
                    response_parts.append(chunk)
                    yield _server_sent_event("token", {"text": chunk})
        except GeminiAPIError as error:
            logger.warning("Gemini API stream failed with status %s.", error.status_code)
            yield _server_sent_event(
                "error",
                {"detail": _gemini_error_detail(error)},
            )
            return

        assistant_message = "".join(response_parts).strip()
        if not assistant_message:
            yield _server_sent_event(
                "error",
                {"detail": "Gemini returned no text response."},
            )
            return

        try:
            save_exchange(user_message, assistant_message)
        except PostgresError:
            logger.exception("Could not save the completed chat exchange.")
            yield _server_sent_event(
                "error",
                {"detail": "Gemini replied, but the conversation could not be saved."},
            )
            return

        CHAT_EXCHANGES.inc()
        yield _server_sent_event("done", {})

    return StreamingResponse(
        stream_reply(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


def _server_sent_event(event_name: str, data: dict[str, str]) -> str:
    return f"event: {event_name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _gemini_error_detail(error: GeminiAPIError) -> str:
    if error.status_code is None:
        return "Could not connect to Gemini. Check your internet connection and try again."
    return (
        f"Gemini API request failed (status {error.status_code}); "
        "check the key, model, and free-tier quota."
    )


@app.get("/api/history")
def chat_history() -> list[dict[str, object]]:
    return get_history()
