
import psycopg

from psycopg.rows import dict_row
from pgvector import Vector
from pgvector.psycopg import register_vector_async

from rag import embed, EMBED_MODEL, MIN_SIMILARITY

DB_DSN = "dbname=servicedesk_ai"


async def retrieve(query, top_k=1):

    query_vector = await embed(
        query,
        "search_query"
    )

    async with await psycopg.AsyncConnection.connect(
        DB_DSN,
        row_factory=dict_row
    ) as conn:

        await register_vector_async(conn)

        async with conn.cursor() as cursor:

            await cursor.execute(
                """
                SELECT
                    id,
                    title,
                    content,
                    1 - (embedding <=> %s) AS score
                FROM knowledge_documents
                WHERE embedding_model = %s
                ORDER BY score DESC
                LIMIT %s
                """,
                (
                    Vector(query_vector),
                    EMBED_MODEL,
                    top_k
                )
            )

            rows = await cursor.fetchall()

    return [
        {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "score": round(float(row["score"]), 4)
        }
        for row in rows
        if row["score"] >= MIN_SIMILARITY
    ]
