# Production RAG Engineering

Hands-on labs for building and evaluating retrieval-augmented generation (RAG) systems.

## Labs

| Day | Lab | What you build | Needed beyond `uv sync` |
| --- | --- | --- | --- |
| 01 | [Baseline RAG](labs/day-01-baseline-rag/README.md) | Retrieval over HR policies, with quality evaluation | OpenAI API key, only for LLM answers |
| 02 | [Document parsing and ingestion](labs/day-02-document-parsing/README.md) | TXT, PDF and DOCX parsing, OCR and quality checks | Poppler and Tesseract, for OCR |

Start with each lab's README.

## Getting started

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

The LLM generation path in Day 01 (`generate.py`) also needs these in a `.env` file at the repo root (see [.env.example](.env.example)):

```
OPENAI_API_KEY=<your-key>
RAG_MODEL=<model-name>
```

## Running tests

```bash
# Day 01
PYTHONPATH=labs/day-01-baseline-rag uv run pytest labs/day-01-baseline-rag/tests

# Day 02
uv run pytest labs/day-02-document-parsing/tests
```
