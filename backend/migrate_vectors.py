
import json

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector

from rag import INDEX_FILE, EMBED_MODEL

DB_DSN = "dbname=servicedesk_ai"


def migrate():

    index = json.loads(
        INDEX_FILE.read_text(encoding="utf-8")
    )

    if index["model"] != EMBED_MODEL:
        raise ValueError("Embedding model mismatch")

    with psycopg.connect(DB_DSN) as conn:

        register_vector(conn)

        with conn.cursor() as cursor:

            for document in index["documents"]:

                cursor.execute(
                    """
                    INSERT INTO knowledge_documents
                    (
                        id,
                        title,
                        content,
                        embedding_model,
                        embedding
                    )
                    VALUES (%s, %s, %s, %s, %s)

                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        content = EXCLUDED.content,
                        embedding_model =
                            EXCLUDED.embedding_model,
                        embedding = EXCLUDED.embedding,
                        updated_at = NOW()
                    """,
                    (
                        document["id"],
                        document["title"],
                        document["content"],
                        EMBED_MODEL,
                        Vector(document["embedding"])
                    )
                )

                print(f"Migrated: {document['id']}")

    print("Migration completed successfully.")


if __name__ == "__main__":
    migrate()
