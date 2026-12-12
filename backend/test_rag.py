
import asyncio
from rag import retrieve


async def main():

    question = input("Enter an IT issue: ")

    results = await retrieve(question)

    print("\nRetrieved documents:\n")

    if not results:
        print("No relevant documents found.")

    for result in results:

        print(f"Document: {result['title']}")
        print(f"Similarity: {result['score']:.4f}")
        print("-" * 50)


asyncio.run(main())
