import json

from rag import build_index, retrieve


def generate_extractive(results: list[dict]) -> str:
    if not results:
        return "No evidence was retrieved."

    return "\n\n".join(
        f"[{result['document_id']}] {result["text"]}" for result in results
    )


if __name__ == "__main__":
    store = build_index()

    while True:
        question = input("\nQuestion: ").strip()
        if question.lower() in {"exit": "quit"}:
            break

        if not question:
            continue

        response = retrieve(store, question, k=3)
        answer = generate_extractive(response["results"])

        print("\nRetrieved evidence:")
        print(answer)

        print(f"\nRetrieval latency:" f"{response['latency_ms']:.2f} ms")
