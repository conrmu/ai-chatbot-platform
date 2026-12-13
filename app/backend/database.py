import os

import psycopg

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://chatbot:local-dev-only@127.0.0.1:5432/chatbot",
)


def initialize_database() -> None:
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id BIGSERIAL PRIMARY KEY,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )


def save_exchange(user_message: str, assistant_message: str) -> None:
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute(
            "INSERT INTO messages (role, content) VALUES (%s, %s)",
            ("user", user_message),
        )
        connection.execute(
            "INSERT INTO messages (role, content) VALUES (%s, %s)",
            ("assistant", assistant_message),
        )


def get_history() -> list[dict[str, object]]:
    with psycopg.connect(DATABASE_URL) as connection:
        rows = connection.execute(
            "SELECT id, role, content, created_at FROM messages ORDER BY created_at, id"
        ).fetchall()

    return [
        {
            "id": message_id,
            "role": role,
            "content": content,
            "created_at": created_at,
        }
        for message_id, role, content, created_at in rows
    ]
