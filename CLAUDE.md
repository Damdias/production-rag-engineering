# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Hands-on labs for building and evaluating RAG systems. Each lab in `labs/day-NN-*/` is self-contained. The other top-level directories (`capstone/`, `evaluation/`, `infrastructure/`, etc.) are empty placeholders. Lab work happens on per-lab branches (`lab_01`, `lab_02`); `lab_01` is the main branch.

## Commands

Python 3.13+, managed with `uv`. No linter or formatter is configured.

```bash
uv sync

# Day 02 tests (pyproject.toml puts the Day 02 folder on the import path)
uv run pytest labs/day-02-document-parsing/tests

# Day 01 tests need their folder added to the path
PYTHONPATH=labs/day-01-baseline-rag uv run pytest labs/day-01-baseline-rag/tests

# Single test
uv run pytest labs/day-02-document-parsing/tests/test_quality_ingestion.py -k <name>

# Run the parse -> quality -> OCR pipeline on one file, printing a JSON report
uv run python labs/day-02-document-parsing/run_quality_experiment.py <path>
```

A bare `uv run pytest` fails at collection because of the Day 01 import path.

OCR needs the system binaries `pdftoppm` (Poppler) and `tesseract`. LLM generation needs `OPENAI_API_KEY` and `RAG_MODEL` in a root `.env` (see `.env.example`).

## Architecture

Modules use flat, same-folder imports (`from parsers import ...`), not packages. The hyphenated lab directories cannot be imported as packages.

### Day 01: baseline retrieval and evaluation

`rag.py` (chunk `data/policy.json`, embed with local MiniLM into an in-memory store, retrieve) -> `generate.py` (OpenAI answer from retrieved chunks) -> `evaluate.py` (recall@K, MRR@K, context tokens, latency against `data/golden.json`).

- The golden set's `relevant_ids` are document IDs, not chunk IDs, so the metrics are document-level.
- `workbook.ipynb` must run with its own folder as the working directory, and it overwrites the committed `benchmark.json`.
- The `__main__` block of `evaluate.py` is an edit-in-place scratch area: experiments are toggled by commenting code in and out. As it stands, it calls the LLM for one question and appends to `Q18_answer_after.json`.

### Day 02: document ingestion

The pipeline is `ParserRegistry` -> parser -> `ingest()` -> quality gate -> optional OCR.

- `document_models.py` holds the frozen dataclasses shared by every stage (`SourceRef`, `DocumentSection`, `ParsedDocument`). Stages derive new values with `dataclasses.replace`.
- `parsers.py` defines the `DocumentParser` protocol, `ParseError`, `TextParser` and the registry, which dispatches on file suffix. `pdf_parser.py` and `docx_parser.py` are the other parsers. A section is a page for PDF and a heading-delimited block for DOCX (no page number; tables serialized as `[TABLE]` JSON rows).
- Parsers treat input as untrusted: size, page and zip-expansion limits, with library exceptions converted to `ParseError`.
- `quality.py` routes each section to `pass`, `ocr` or `review` from text heuristics. Only native-text PDF pages that have images and almost no text go to `ocr`.
- `ingestion.py` returns `READY`, `REVIEW_REQUIRED` or `PARSE_FAILED` instead of raising on parse errors. Any document warning or non-`pass` section forces review, and by default OCR output also requires review (`QualityPolicy.require_ocr_review`). OCR is injected through the `OcrEngine` protocol, so tests use fakes.
- `PdfParser` rejects documents with no extractable text unless `allow_empty=True`; the ingestion pipeline needs that flag for scanned PDFs to reach OCR.
- Each parser carries a `version` string (and OCR a `profile`) recorded in the output for provenance. Bump it when extraction behavior changes.

Test fixtures are generated at run time by `create_pdf_fixture.py` and `create_docx_fixture.py`.
