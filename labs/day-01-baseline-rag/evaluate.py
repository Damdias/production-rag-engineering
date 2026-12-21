import json
from statistics import mean
import tiktoken

from rag import BASE_DIR, build_index, retrieve


def recall_at_k(
    relevant: list[str],
    retrieved: list[str],
) -> float | None:
    if not relevant:
        return None

    relevant_set = set(relevant)
    retrieved_set = set(retrieved)

    return len(relevant_set & retrieved_set) / len(relevant_set)


def reciprocal_rank(
    relevant: list[str],
    retrieved: list[str],
) -> float | None:
    if not relevant:
        return None

    relevant_set = set(relevant)
    for rank, document_id in enumerate(retrieved, start=1):
        if document_id in relevant_set:
            return 1.0 / rank

    return 0.0


def evaluate(store, dataset: list[dict], k: int) -> dict:
    recalls = []
    reciprocal_ranks = []
    latencies = []
    context_tokens = []

    tokenizer = tiktoken.get_encoding("cl100k_base")

    for item in dataset:
        response = retrieve(store, item["question"], k=k)

        results = response["results"]
        retrieved_ids = [result["document_id"] for result in results]

        recall = recall_at_k(item["relevant_ids"], retrieved_ids)

        rr = reciprocal_rank(item["relevant_ids"], retrieved_ids)

        if recall is not None:
            recalls.append(recall)

        if rr is not None:
            reciprocal_ranks.append(rr)

        latencies.append(response["latency_ms"])

        context = "\n\n".join(result["text"] for result in results)

        tokens = len(tokenizer.encode(context))
        context_tokens.append(tokens)

        return {
            "k": k,
            "recall_at_k": round(mean(recalls), 4),
            "mrr_at_k": round(mean(reciprocal_ranks), 4),
            "avg_retrieval_latency_ms": round(mean(latencies), 2),
            "avg_context_tokens": round(mean(context_tokens), 2),
            "answerable_questions": len(recalls),
            "total_questions": len(dataset),
        }


if __name__ == "__main__":
    dataset = json.loads(
        (BASE_DIR / "data" / "golden.json").read_text(encoding="utf-8")
    )

    store = build_index()

    retrieve(store, "Warm-up question", k=1)

    reports = []

    for k in [1, 2, 3]:
        print(f"\nEvaluating k={k}")

        report = evaluate(store, dataset, k)
        reports.append(report)
        print(json.dumps(reports, indent=2))

        output_path = BASE_DIR / "benchmark.json"

        output_path.write_text(json.dumps(reports, indent=2), encoding="utf-8")
