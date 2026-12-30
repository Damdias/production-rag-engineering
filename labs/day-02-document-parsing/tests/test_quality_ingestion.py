from pathlib import Path

from document_models import (
    SourceRef,
    DocumentSection,
    ParsedDocument,
)

from ingestion import ingest
from quality import QualityPolicy, assess
from ocr import OcrError

SOURCE = SourceRef(
    tenant_id="tenant-01",
    document_id="D08",
    source_uri="file:test.pdf",
)

PATH = Path("test.pdf")

GOOD_TEXT = "Employees must submit expense claims " "within thirty days of purchase."


def page(number, text="", has_images=True):

    return DocumentSection(
        ordinal=number - 1,
        text=text,
        page_number=number,
        has_images=has_images,
    )


class FakeRegistry:

    def __init__(self, sections, warnings=()):

        self.document = ParsedDocument(
            source=SOURCE,
            media_type="application/pdf",
            content_hash="test-hash",
            parser_version="test-v1",
            sections=tuple(sections),
            warnings=warnings,
        )

    def parse(self, path, source):
        return self.document


class FakeOcr:

    profile = "fake-v1"

    def __init__(self, text=GOOD_TEXT):
        self.pages = []
        self.text = text

    def extract(self, path, page_number):
        self.pages.append(page_number)
        return self.text


class BrokenOcr(FakeOcr):

    def extract(self, path, page_number):
        raise OcrError("OCR failed")


def test_native_pdf_skips_ocr():

    ocr = FakeOcr()

    registry = FakeRegistry(
        [
            page(1, GOOD_TEXT, False),
        ]
    )

    result = ingest(PATH, SOURCE, registry, ocr)

    assert result.state == "READY"
    assert ocr.pages == []


def test_selective_ocr():

    ocr = FakeOcr()

    registry = FakeRegistry(
        [
            page(1, GOOD_TEXT, False),
            page(2),
            page(3, GOOD_TEXT, False),
        ]
    )

    result = ingest(PATH, SOURCE, registry, ocr)

    assert ocr.pages == [2]
    assert result.ocr_pages == (2,)
    assert result.state == "REVIEW_REQUIRED"

    assert result.document.sections[1].extraction_method == "ocr"


def test_ocr_auto_pass_when_policy_allows():

    result = ingest(
        PATH,
        SOURCE,
        FakeRegistry([page(1)]),
        FakeOcr(),
        QualityPolicy(require_ocr_review=False),
    )

    assert result.state == "READY"


def test_ocr_failure():

    result = ingest(
        PATH,
        SOURCE,
        FakeRegistry([page(1)]),
        BrokenOcr(),
    )

    assert result.state == "REVIEW_REQUIRED"
    assert "OCR_FAILED" in result.reasons


def test_empty_ocr_output():

    result = ingest(
        PATH,
        SOURCE,
        FakeRegistry([page(1)]),
        FakeOcr(""),
    )

    assert result.state == "REVIEW_REQUIRED"
    assert "EMPTY_TEXT" in result.reasons


def test_ocr_budget():

    result = ingest(
        PATH,
        SOURCE,
        FakeRegistry([page(1), page(2)]),
        FakeOcr(),
        QualityPolicy(max_ocr_pages=1),
    )

    assert result.ocr_pages == (1,)
    assert "OCR_BUDGET_EXCEEDED" in result.reasons


def test_mixed_visual_content():

    result = ingest(
        PATH,
        SOURCE,
        FakeRegistry([page(1, GOOD_TEXT, True)]),
        FakeOcr(),
    )

    assert result.state == "REVIEW_REQUIRED"
    assert result.ocr_pages == ()


def test_docx_warning_blocks_indexing():

    result = ingest(
        PATH,
        SOURCE,
        FakeRegistry(
            [page(1, GOOD_TEXT, False)],
            warnings=("DOCX_EMBEDDED_MEDIA",),
        ),
    )

    assert result.state == "REVIEW_REQUIRED"


def test_ocr_unavailable():

    result = ingest(
        PATH,
        SOURCE,
        FakeRegistry([page(1)]),
    )

    assert "OCR_UNAVAILABLE" in result.reasons


def test_blank_page():

    result = ingest(
        PATH,
        SOURCE,
        FakeRegistry([page(1, "", False)]),
    )

    assert "EMPTY_TEXT" in result.reasons


def test_damaged_text():

    report = assess(
        page(1, "\ufffd" * 20 + GOOD_TEXT, False),
        QualityPolicy(),
    )

    assert report.reason == "DAMAGED_TEXT"


def test_no_sections():

    result = ingest(
        PATH,
        SOURCE,
        FakeRegistry([]),
    )

    assert result.state == "REVIEW_REQUIRED"
