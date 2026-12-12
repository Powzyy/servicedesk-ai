

import asyncio
import json

from rag import (
    embed,
    cosine_similarity,
    INDEX_FILE
)

TEST_CASES = [
    ("I cannot access my department folder.", "KB-001"),
    ("My shared network drive is unavailable.", "KB-001"),
    ("My VPN keeps disconnecting.", "KB-002"),
    ("I cannot connect remotely.", "KB-002"),
    ("I forgot my password.", "KB-003"),
    ("My account is locked.", "KB-003"),
    ("Internal hostnames are not resolving.", "KB-004"),
    ("I am having DNS problems.", "KB-004"),
    ("How do I install an app?", "KB-005"),
    ("I need to install new software.", "KB-005"),
    ("I received a suspicious email.", "KB-006"),
    ("I think my computer has malware.", "KB-006"),
    ("What is the weather today?", None),
    ("How do I cook a steak?", None),
    ("Who won the hockey game?", None),
]


async def main():

    index = json.loads(
        INDEX_FILE.read_text(encoding="utf-8")
    )

    evaluations = []

    for question, expected in TEST_CASES:

        vector = await embed(question, "search_query")

        results = []

        for document in index["documents"]:

            score = cosine_similarity(
                vector,
                document["embedding"]
            )

            results.append((document["id"], score))

        results.sort(
            key=lambda item: item[1],
            reverse=True
        )

        best_id, best_score = results[0]

        evaluations.append(
            (expected, best_id, best_score)
        )

        print(f"\nQuestion: {question}")
        print(f"Expected: {expected or 'No match'}")

        for doc_id, score in results[:3]:
            print(f"  {doc_id}: {score:.4f}")

    print("\nTHRESHOLD EVALUATION")
    print("-" * 40)

    for threshold in [0.50, 0.55, 0.60, 0.65, 0.70]:

        passed = 0

        for expected, best_id, score in evaluations:

            predicted = (
                best_id if score >= threshold else None
            )

            if predicted == expected:
                passed += 1

        accuracy = passed / len(evaluations) * 100

        print(
            f"Threshold {threshold:.2f}: "
            f"{passed}/{len(evaluations)} "
            f"({accuracy:.1f}%)"
        )


asyncio.run(main())
