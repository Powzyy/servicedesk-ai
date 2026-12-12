
import re
import psycopg

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

DB_DSN = "dbname=servicedesk_ai"

FOLLOW_UP_PATTERN = re.compile(
    r"^(what if it|what if that|it still|"
    r"that didn't|that did not|"
    r"what next|what should i do next)\b",
    re.IGNORECASE
)


def is_follow_up(message):
    return bool(FOLLOW_UP_PATTERN.search(message.strip()))


async def get_last_turn(conversation_id):

    async with await psycopg.AsyncConnection.connect(
        DB_DSN,
        row_factory=dict_row
    ) as conn:

        async with conn.cursor() as cursor:

            await cursor.execute(
                """
                SELECT user_message,
                       assistant_message,
                       topic_query
                FROM conversation_turns
                WHERE conversation_id = %s
                ORDER BY id DESC
                LIMIT 1
                """,
                (conversation_id,)
            )

            return await cursor.fetchone()


async def save_turn(
    conversation_id,
    user_message,
    assistant_message,
    topic_query,
    sources
):

    async with await psycopg.AsyncConnection.connect(
        DB_DSN
    ) as conn:

        await conn.execute(
            """
            INSERT INTO conversation_turns (
                conversation_id,
                user_message,
                assistant_message,
                topic_query,
                sources
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                conversation_id,
                user_message,
                assistant_message,
                topic_query,
                Jsonb(sources)
            )
        )
