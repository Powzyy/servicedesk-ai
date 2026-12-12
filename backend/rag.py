
import json
import math
from pathlib import Path

import httpx

BASE_DIR = Path(__file__).resolve().parent

KB_DIR = BASE_DIR.parent / "knowledge-base"
INDEX_FILE = BASE_DIR / "vector_index.json"

EMBED_MODEL = "nomic-embed-text:v1.5"
EMBED_URL = "http://127.0.0.1:11434/api/embed"

MIN_SIMILARITY = 0.65


async def embed(text, prefix):

    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(
            EMBED_URL,
            json={
                "model": EMBED_MODEL,
                "input": f"{prefix}: {text}",
                "truncate": False
            }
        )

        response.raise_for_status()

        return response.json()["embeddings"][0]


def cosine_similarity(a, b):

    if len(a) != len(b):
        raise ValueError("Embedding dimensions do not match")

    dot = sum(x * y for x, y in zip(a, b))

    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))

    if not norm_a or not norm_b:
        return 0.0

    return dot / (norm_a * norm_b)


async def ingest_documents():

    documents = []

    for file in sorted(KB_DIR.glob("*.md")):

        content = file.read_text(encoding="utf-8").strip()

        if not content:
            continue

        vector = await embed(content, "search_document")

        documents.append({
            "id": file.stem,
            "title": content.splitlines()[0].lstrip("# "),
            "content": content,
            "embedding": vector
        })

        print(f"Indexed: {file.name}")

    if not documents:
        raise ValueError("No documents found")

    index = {
        "model": EMBED_MODEL,
        "documents": documents
    }

    temporary_file = INDEX_FILE.with_suffix(".tmp")

    temporary_file.write_text(
        json.dumps(index, indent=2),
        encoding="utf-8"
    )

    temporary_file.replace(INDEX_FILE)

    print(f"\nIndexed {len(documents)} documents successfully.")


async def retrieve(query, top_k=3):

    index = json.loads(
        INDEX_FILE.read_text(encoding="utf-8")
    )

    if index["model"] != EMBED_MODEL:
        raise ValueError("Rebuild the embedding index")

    query_vector = await embed(query, "search_query")

    results = []

    for document in index["documents"]:

        score = cosine_similarity(
            query_vector,
            document["embedding"]
        )

        if score >= MIN_SIMILARITY:
            results.append({
                "id": document["id"],
                "title": document["title"],
                "content": document["content"],
                "score": round(score, 4)
            })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_k]


if __name__ == "__main__":

    import asyncio

    asyncio.run(ingest_documents())
