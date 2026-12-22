import json
from statistics import mean, median
import tiktoken
import random
import math
from collections import defaultdict

from rag import BASE_DIR, build_index, retrieve

from time import perf_counter
from generate import build_context, generate_llm


def evaluate_answers(
    store,
    dataset: list[dict],
    k: int,
    generate_answer,
) -> list[dict]:

    evaluations = []

    for item in dataset:

        start = perf_counter()

        response = retrieve(
            store,
            item["question"],
            k=k,
        )

        results = response["results"]

        context = build_context(results)

        answer = generate_answer(
            question=item["question"],
            results=results,
        )

        elapsed_ms = (perf_counter() - start) * 1000

        evaluations.append(
            {
                "id": item["id"],
                "category": item["category"],
                "k": k,
                "question": item["question"],
                "expected_answer": item["expected_answer"],
                "generated_answer": answer,
                "relevant_ids": item["relevant_ids"],
                "retrieved_ids": [result["document_id"] for result in results],
                "context": context,
                "end_to_end_latency_ms": round(elapsed_ms, 2),
                "correctness": None,
                "completeness": None,
                "faithfulness": None,
                "abstention": None,
            }
        )

    return evaluations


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

    if k < 1:
        raise ValueError("k must be positive")

    if not dataset:
        raise ValueError("Evaluation dataset is empty")

    recalls = []
    reciprocal_ranks = []
    latencies = []
    context_tokens = []

    tokenizer = tiktoken.get_encoding("cl100k_base")

    for item in dataset:

        response = retrieve(
            store,
            item["question"],
            k=k,
        )

        results = response["results"]

        retrieved_ids = [result["document_id"] for result in results]

        recall = recall_at_k(
            item["relevant_ids"],
            retrieved_ids,
        )

        rr = reciprocal_rank(
            item["relevant_ids"],
            retrieved_ids,
        )

        if recall is not None:
            assert 0.0 <= recall <= 1.0
            recalls.append(recall)

        if rr is not None:
            assert 0.0 <= rr <= 1.0
            reciprocal_ranks.append(rr)

        latencies.append(response["latency_ms"])

        context = "\n\n".join(result["text"] for result in results)

        tokens = len(tokenizer.encode(context))

        context_tokens.append(tokens)

    # Aggregate AFTER processing all questions.

    return {
        "k": k,
        "recall_at_k": (round(mean(recalls), 4) if recalls else None),
        "mrr_at_k": (round(mean(reciprocal_ranks), 4) if reciprocal_ranks else None),
        "avg_retrieval_latency_ms": round(mean(latencies), 2),
        "avg_context_tokens": round(mean(context_tokens), 2),
        "answerable_questions": len(recalls),
        "unanswerable_questions": (len(dataset) - len(recalls)),
        "processed_questions": len(latencies),
        "total_questions": len(dataset),
    }


def percentile(
    values: list[float],
    p: float,
) -> float:

    if not values:
        raise ValueError("Empty measurements")

    if not 0 < p <= 1:
        raise ValueError("Invalid percentile")

    ordered = sorted(values)

    index = math.ceil(len(ordered) * p) - 1

    return ordered[index]


def benchmark_latency(
    store,
    dataset: list[dict],
    k_values: tuple[int, ...] = (1, 3, 5),
    repeats: int = 100,
    warmup: int = 5,
) -> list[dict]:

    if not dataset or not k_values:
        raise ValueError("Empty benchmark configuration")

    if repeats < 1 or warmup < 0:
        raise ValueError("Invalid iteration count")

    if any(k < 1 for k in k_values):
        raise ValueError("Invalid K")

    rng = random.Random(42)

    latencies = {k: [] for k in k_values}

    # 1. Warm up the retrieval pipeline.
    for _ in range(warmup):
        for item in dataset:
            for k in k_values:
                retrieve(
                    store,
                    item["question"],
                    k=k,
                )

    # 2. Build the benchmark workload.
    workload = [(item["question"], k) for item in dataset for k in k_values]

    # 3. Execute in randomized order.
    for _ in range(repeats):

        rng.shuffle(workload)

        for question, k in workload:

            response = retrieve(
                store,
                question,
                k=k,
            )

            latencies[k].append(response["latency_ms"])

    # 4. Calculate latency statistics.
    return [
        {
            "k": k,
            "samples": len(values),
            "mean_ms": round(mean(values), 3),
            "p50_ms": round(median(values), 3),
            "p95_ms": round(percentile(values, 0.95), 3),
            "p99_ms": round(percentile(values, 0.99), 3),
            "min_ms": round(min(values), 3),
            "max_ms": round(max(values), 3),
        }
        for k, values in latencies.items()
    ]


def evaluate_by_category(store, dataset: list[dict], k: int) -> dict:
    groups = defaultdict(list)
    for item in dataset:
        groups[item["category"]].append(item)

    return {category: evaluate(store, items, k) for category, items in groups.items()}


def maximum_recall_at_k(
    dataset: list[dict],
    k: int,
) -> float | None:

    scores = []

    for item in dataset:

        relevant_count = len(set(item["relevant_ids"]))

        if relevant_count == 0:
            continue

        scores.append(min(k, relevant_count) / relevant_count)

    return mean(scores) if scores else None


if __name__ == "__main__":
    dataset = json.loads(
        (BASE_DIR / "data" / "golden.json").read_text(encoding="utf-8")
    )

    store = build_index()

    # retrieve(store, "Warm-up question", k=1)

    # reports = []

    # for k in [1, 3, 5]:
    #     print(f"\nEvaluating k={k}")

    #     report = evaluate(store, dataset, k)
    #     reports.append(report)
    #     print(json.dumps(reports, indent=2))

    #     output_path = BASE_DIR / "benchmark.json"

    #     output_path.write_text(json.dumps(reports, indent=2), encoding="utf-8")

    # report = benchmark_latency(
    #     store, dataset, k_values=(1, 3, 5), repeats=100, warmup=5
    # )
    # print(json.dumps(report, indent=2))

    # for k in (1, 2, 3, 4, 5):
    #     report = evaluate_by_category(
    #         store,
    #         dataset,
    #         k,
    #     )
    #     print(json.dumps(report, indent=2))

    # for k in (2, 3):

    #     report = evaluate_answers(
    #         store,
    #         dataset,
    #         k,
    #         generate_llm,
    #     )

    #     with open(
    #         f"answer_report_k{k}.json",
    #         "w",
    #         encoding="utf-8",
    #     ) as file:

    #         json.dump(
    #             report,
    #             file,
    #             indent=2,
    #             ensure_ascii=False,
    #         )

    for _ in range(1):
        data = [item for item in dataset if item["id"] == "Q18"]
        report = evaluate_answers(
            store,
            data,
            3,
            generate_llm,
        )
        with open(
            f"Q18_answer_after.json",
            "a",
            encoding="utf-8",
        ) as file:

            json.dump(
                report,
                file,
                indent=2,
                ensure_ascii=False,
            )
