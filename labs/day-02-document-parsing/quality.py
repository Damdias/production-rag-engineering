from dataclasses import dataclass
from typing import Literal


from document_models import DocumentSection

Route = Literal["pass", "ocr", "review"]
Reason = Literal[
    "IMAGE_ONLY_PAGE",
    "EMPTY_TEXT",
    "DAMAGED_TEXT",
    "TOO_LITTLE_TEXT",
    "TEXT_WITH_UNEXTRACTED_IMAGES",
    "OCR_VERIFICATION_REQUIRED",
    "HEURISTICS_PASSED",
]


@dataclass(frozen=True)
class QualityPolicy:
    min_alnum: int = 20
    max_bad_ratio: float = 0.02
    max_ocr_pages: int = 20
    require_ocr_review: bool = True


@dataclass(frozen=True)
class SectionQuality:
    ordinal: int
    page_number: int | None
    alnum_chars: int
    bad_ratio: float
    route: Route
    reason: str


def assess(
    section: DocumentSection,
    policy: QualityPolicy,
) -> SectionQuality:
    chars = [c for c in section.text if not c.isspace()]

    alnum = sum(c.isalnum() for c in chars)

    bad = sum(c == "\ufffd" or not c.isprintable() for c in chars)

    ratio = bad / len(chars) if chars else 0.0

    if not chars or len(chars) < 20:
        if (
            section.page_number is not None
            and section.has_images is True
            and section.extraction_method == "native"
        ):
            route = "ocr"
            reason = "IMAGE_ONLY_PAGE"
        else:
            route = "review"
            reason = "EMPTY_TEXT"

    elif ratio > policy.max_bad_ratio:
        route = "review"
        reason = "DAMAGED_TEXT"

    elif alnum < policy.min_alnum:
        route = "review"
        reason = "TOO_LITTLE_TEXT"

    elif section.has_images is True and section.extraction_method == "native":
        route = "review"
        reason = "TEXT_WITH_UNEXTRACTED_IMAGES"

    elif section.extraction_method == "ocr" and policy.require_ocr_review:
        route = "review"
        reason = "OCR_VERIFICATION_REQUIRED"

    else:
        route = "pass"
        reason = "HEURISTICS_PASSED"

    return SectionQuality(
        section.ordinal, section.page_number, alnum, ratio, route, reason
    )
