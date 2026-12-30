from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

from document_models import ParsedDocument, SourceRef
from parsers import ParserRegistry
from parsers import ParseError

from quality import (
    QualityPolicy,
    SectionQuality,
    assess,
)

from ocr import OcrEngine, OcrError


@dataclass(frozen=True)
class IngestionResult:

    state: Literal[
        "READY",
        "REVIEW_REQUIRED",
        "PARSE_FAILED",
    ]

    document: ParsedDocument | None

    initial_quality: tuple[SectionQuality, ...] = ()
    final_quality: tuple[SectionQuality, ...] = ()

    ocr_pages: tuple[int, ...] = ()
    reasons: tuple[str, ...] = ()


def ingest(
    path: Path,
    source: SourceRef,
    registry: ParserRegistry,
    ocr: OcrEngine | None = None,
    policy: QualityPolicy = QualityPolicy(),
) -> IngestionResult:

    try:
        document = registry.parse(path, source)

    except ParseError as exc:
        return IngestionResult(
            "PARSE_FAILED",
            None,
            reasons=("PARSE_ERROR", str(exc)),
        )

    initial = []
    final = []
    sections = []
    attempted = []

    for section in document.sections:

        report = assess(section, policy)
        initial.append(report)

        if report.route == "ocr":

            if ocr is None:

                report = replace(
                    report,
                    route="review",
                    reason="OCR_UNAVAILABLE",
                )

            elif len(attempted) >= policy.max_ocr_pages:

                report = replace(
                    report,
                    route="review",
                    reason="OCR_BUDGET_EXCEEDED",
                )

            else:

                page = section.page_number
                assert page is not None

                attempted.append(page)

                try:
                    new_text = ocr.extract(path, page)

                    section = replace(
                        section,
                        text=new_text,
                        extraction_method="ocr",
                        ocr_profile=ocr.profile,
                    )

                    # Reassess after OCR
                    report = assess(section, policy)

                except OcrError:

                    report = replace(
                        report,
                        route="review",
                        reason="OCR_FAILED",
                    )

        sections.append(section)
        final.append(report)

    reasons = list(document.warnings)

    reasons.extend(r.reason for r in final if r.route != "pass")

    if not sections:
        reasons.append("NO_SECTIONS")

    state = "REVIEW_REQUIRED" if reasons else "READY"

    return IngestionResult(
        state=state,
        document=replace(
            document,
            sections=tuple(sections),
        ),
        initial_quality=tuple(initial),
        final_quality=tuple(final),
        ocr_pages=tuple(attempted),
        reasons=tuple(dict.fromkeys(reasons)),
    )
