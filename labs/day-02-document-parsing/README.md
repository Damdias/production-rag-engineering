# Day 02: Document parsing and ingestion

A RAG (retrieval-augmented generation) system answers questions from your documents. It can only be as good as the text it reads out of them. This lab turns TXT, PDF and DOCX files into clean, traceable text, and flags a document for a human when the extraction cannot be trusted.

## What you will learn

- **Parsing**: reading a file and returning its text in a common shape.
- **Provenance**: recording where each piece of text came from (document, page or heading, parser version, file hash).
- **Structure-aware extraction**: keeping headings and tables, not only paragraphs.
- **OCR** (optical character recognition): reading text from a picture of a page.
- **Quality gating**: deciding whether text is good enough to use, needs OCR, or needs review.

## Architecture

```mermaid
flowchart TD
    A[File: .txt .pdf .docx] --> B[ParserRegistry picks a parser by file suffix]
    B -->|cannot parse| F[PARSE_FAILED]
    B --> C[ParsedDocument made of sections]
    C --> D{Quality check per section}
    D -->|pass| G[Keep the text]
    D -->|ocr| E[Tesseract OCR, then check again]
    D -->|review| H[Keep the text and record the reason]
    E --> G
    E --> H
    G --> I{Any reason or warning?}
    H --> I
    I -->|no| R[READY]
    I -->|yes| Q[REVIEW_REQUIRED]
```

A **section** is one page for a PDF, one heading block for a DOCX, and the whole file for a TXT. DOCX sections have no page number.

| File | What it does |
| --- | --- |
| [document_models.py](document_models.py) | The shared data classes: `SourceRef`, `DocumentSection`, `ParsedDocument`. |
| [parsers.py](parsers.py) | The parser interface, `ParseError`, the TXT parser and the registry. |
| [pdf_parser.py](pdf_parser.py) | PDF text extraction, in `plain` or `layout` mode. |
| [docx_parser.py](docx_parser.py) | DOCX extraction with headings and tables. |
| [quality.py](quality.py) | Routes each section to `pass`, `ocr` or `review`. |
| [ocr.py](ocr.py) | Renders one PDF page to an image and reads it with Tesseract. |
| [ingestion.py](ingestion.py) | Runs the whole flow and returns the final state. |
| [run_quality_experiment.py](run_quality_experiment.py) | Command line tool: ingest one file and print a JSON report. |
| [demo.py](demo.py), [demo_pdf.py](demo_pdf.py), [demo_docx.py](demo_docx.py) | Small demos for each format. |
| [create_pdf_fixture.py](create_pdf_fixture.py), [create_docx_fixture.py](create_docx_fixture.py) | Build the sample HR handbook files. |
| [workbook.ipynb](%20workbook.ipynb) | Scratch notes and profiling output. It is not needed to use the lab. |

The parsers also protect against bad input. They limit file size (5 MB for TXT, 10 MB for PDF and DOCX), PDF page count (100) and the unzipped size of a DOCX (50 MB). Encrypted PDFs are rejected.

## Setup

You need Python 3.13 or newer and [uv](https://docs.astral.sh/uv/). Run every command from the repo root.

```bash
uv sync
```

OCR also needs two system tools. On macOS:

```bash
brew install poppler tesseract
```

No API key or `.env` file is needed for this lab.

## How to use it

**1. Parse a text file.**

```bash
uv run python labs/day-02-document-parsing/demo.py
```

You see the parsed document as JSON, with its source, hash, parser version and one section.

**2. Compare the two PDF modes.**

```bash
uv run python labs/day-02-document-parsing/demo_pdf.py
```

Press Enter to use `hr_handbook.pdf`. On page 2, `plain` mode lists the left column and then the right column, so each rule is separated from its value. `layout` mode keeps them on the same line.

**3. See why DOCX structure matters.**

```bash
uv run python labs/day-02-document-parsing/demo_docx.py
```

Press Enter to use `hr_handbook.docx`. The demo looks for two facts that are inside a table:

```
paragraph-only: 0/2
structure-aware: 2/2
```

It then prints each section with its heading path, such as `Employment > Expenses`.

**4. Run the full pipeline on any file.**

```bash
uv run python labs/day-02-document-parsing/run_quality_experiment.py labs/day-02-document-parsing/data/sample_scan.pdf
```

You see the file URI, then a JSON report. For this scanned file the state is `REVIEW_REQUIRED` and 3 pages were read with OCR.

### Reading the report

| State | Meaning |
| --- | --- |
| `READY` | Every section passed and there were no warnings. |
| `REVIEW_REQUIRED` | Text was produced, but a person should check it. See `reasons`. |
| `PARSE_FAILED` | The file could not be parsed. |

| Reason | Meaning |
| --- | --- |
| `EMPTY_TEXT` | A section has almost no text and cannot be sent to OCR. |
| `DAMAGED_TEXT` | Too many unreadable characters. |
| `TOO_LITTLE_TEXT` | Fewer than 20 letters and digits. |
| `TEXT_WITH_UNEXTRACTED_IMAGES` | The page has text and also images that were not read. |
| `OCR_VERIFICATION_REQUIRED` | The text came from OCR. By default a person must confirm it. |
| `OCR_UNAVAILABLE`, `OCR_FAILED`, `OCR_BUDGET_EXCEEDED` | OCR was needed but not run or not successful. The page limit is 20. |
| `DOCX_EMBEDDED_MEDIA` | The DOCX contains media that was not read. |

`initial_quality` shows each section before OCR. `final_quality` shows it after. A page goes to OCR only when it is a PDF page with images and fewer than 20 non-space characters.

## Try it yourself

Each experiment edits [run_quality_experiment.py](run_quality_experiment.py). Undo the edit afterwards.

1. **Trust OCR output.** Add `from quality import QualityPolicy`, then pass `policy=QualityPolicy(require_ocr_review=False)` to `ingest`. Run `sample_scan.pdf` and compare the state and reasons.
2. **Limit the OCR budget.** Pass `policy=QualityPolicy(max_ocr_pages=2)` and run `PublicWaterMassMailing.pdf`. Compare `ocr_pages`, `reasons` and `latency_ms`.
3. **Change the PDF mode.** Change `mode="layout"` to `mode="plain"`. The report does not contain the text, so also print `result.document.sections` and compare tables.

To find where time goes, without editing anything:

```bash
uv run python -m cProfile -s cumulative labs/day-02-document-parsing/run_quality_experiment.py labs/day-02-document-parsing/data/complex.docx
```

## Tests

```bash
# All Day 02 tests
uv run pytest labs/day-02-document-parsing/tests

# One test
uv run pytest labs/day-02-document-parsing/tests/test_quality_ingestion.py -k test_selective_ocr
```

The tests use generated files and a fake OCR engine, so they do not need Poppler or Tesseract.

## Results

All 38 tests pass. One run of the pipeline on the sample files gave these results. Times are from one Mac and will differ on yours.

| File in `data/` | State | Sections | OCR pages | Reasons | Time |
| --- | --- | --- | --- | --- | --- |
| `annual_leave.txt` | READY | 1 | 0 | | under 1 ms |
| `hr_handbook.pdf` | READY | 3 | 0 | | 3 ms |
| `hr_handbook.docx` | READY | 5 | 0 | | 7 ms |
| `basic-text.docx` | READY | 5 | 0 | | 10 ms |
| `table-document.docx` | READY | 6 | 0 | | 12 ms |
| `complex.docx` | REVIEW_REQUIRED | 9 | 0 | embedded media, empty text | 5 ms |
| `ED121193.pdf` | REVIEW_REQUIRED | 7 | 0 | unextracted images | 26 ms |
| `scanned_example_1.pdf` | REVIEW_REQUIRED | 1 | 0 | unextracted images | 18 ms |
| `Non-text-searchable.pdf` | REVIEW_REQUIRED | 1 | 1 | verify OCR | 0.7 s |
| `pdf_sample2.pdf` | REVIEW_REQUIRED | 1 | 1 | verify OCR | 0.5 s |
| `Sbizhub_C2219080509040.pdf` | REVIEW_REQUIRED | 2 | 2 | verify OCR | 1.6 s |
| `sample_scan.pdf` | REVIEW_REQUIRED | 3 | 3 | verify OCR | 4.1 s |
| `PublicWaterMassMailing.pdf` | REVIEW_REQUIRED | 8 | 8 | verify OCR | 15.0 s |
| `image-document.docx` | PARSE_FAILED | 0 | 0 | exceeds size limit | 4 ms |

OCR is by far the slowest step.

## Limitations and next step

- OCR reads English only and works only on PDF pages. Images in DOCX files are not read.
- A page with both text and images is flagged, but its images are not read.
- The quality rules are simple heuristics. `READY` does not prove the text is correct.
- The pipeline stops at a checked document. It does not yet split it into chunks, embed it or search it, and it is not connected to the Day 01 retrieval code.

A natural next step is to chunk the `READY` documents, keep their page and heading information, and evaluate retrieval as in [Day 01](../day-01-baseline-rag/).
