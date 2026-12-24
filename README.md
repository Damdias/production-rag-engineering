# Production RAG Engineering

Hands-on labs for building and evaluating retrieval-augmented generation (RAG) systems.

## Labs

| Lab | Folder | Topic |
| --- | --- | --- |
| Day 01 | `labs/day-01-baseline-rag/` | Baseline RAG: retrieval + answer quality evaluation |

## Setup

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

If you use the LLM generation path (`generate.py`), set the model name in a `.env` file at the repo root:

```
RAG_MODEL=<model-name>
```

## Day 01 – Using the workbook

The workbook is [labs/day-01-baseline-rag/workbook.ipynb](labs/day-01-baseline-rag/workbook.ipynb). It builds an in-memory vector index over the policy documents and measures retrieval quality at different `K` values (the number of chunks retrieved per question).

### Running it

1. Open `workbook.ipynb` in VS Code (or Jupyter) and select the `.venv` created by `uv sync` as the kernel.
2. Run the cells top to bottom. The notebook imports from `evaluate.py` and `rag.py` in the same folder, so keep the notebook's working directory at `labs/day-01-baseline-rag/`.

### What each cell does

| Cell | Purpose |
| --- | --- |
| 1. Imports | Loads `evaluate`, `benchmark_latency`, `BASE_DIR` and `build_index`. |
| 2. Data and index | Reads the golden question set from `data/golden.json` and builds the vector store from `data/policy.json` (embeddings come from the MiniLM sentence-transformers model, so the first run downloads it). |
| 3. `print_table` | Helper that prints recall@K, MRR@K and average context tokens for one `K`. |
| 4. Benchmark loop | Evaluates `K = 1, 3, 5`, prints a summary for each, and writes all reports to `benchmark.json`. |

The loop also contains a commented-out `benchmark_latency(...)` call. Uncomment it to measure retrieval latency (100 repeats, 5 warmup runs) instead of the quality metrics.

### Reading the results

| Metric | Meaning |
| --- | --- |
| `recall_at_k` | Share of the needed evidence found in the top K chunks. Higher is better. |
| `mrr_at_k` | Mean reciprocal rank: how near the top the first correct chunk appears. |
| `avg_context_tokens` | Average size of the retrieved context. This is the cost of raising K. |

The golden set has 25 questions: 20 answerable and 5 unanswerable. Results are saved to `labs/day-01-baseline-rag/benchmark.json`, so re-running the workbook overwrites that file and shows up in `git diff`.

Current baseline: K=1 gives recall of about 0.82, and K=3 reaches 1.0 recall with about 3x the context tokens. K=3 is the sweet spot on this dataset.

> **Caveat:** With 25 questions I'd check whether K=3 still holds once an answer needs evidence spread across two documents.

Add multi-document questions to `data/golden.json` and re-run before treating K=3 as settled.

### Running the tests

```bash
uv run pytest labs/day-01-baseline-rag/tests
```