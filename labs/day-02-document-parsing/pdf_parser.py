from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Literal


import pypdf
from pypdf import PdfReader
from pypdf.errors import PdfReadError


from document_models import SourceRef, DocumentSection, ParsedDocument
from parsers import ParseError


class PdfParser:
    max_bytes = 10 * 1024 * 1024
    max_pages = 100
    allow_empty: bool = False

    def __init__(
        self, mode: Literal["plain", "layout"] = "plain", allow_empty: bool = False
    ):

        if mode not in ("plain", "layout"):
            raise ValueError("Unsupported extraction mode")

        self.mode = mode
        self.version = f"pdf-v1:pypdf-{pypdf.__version__}:{mode}"
        self.allow_empty = allow_empty

    def parse(self, path: Path, source: SourceRef) -> ParsedDocument:
        try:
            with path.open("rb") as file:
                raw = file.read(self.max_bytes + 1)
        except OSError as exc:
            raise ParseError("Unable to  read PDF") from exc

        if len(raw) > self.max_bytes:
            raise ParseError("PDF exceeds size limit")

        if not raw.startswith(b"%PDF-"):
            raise ParseError("Invalid PDF header")

        try:
            reader = PdfReader(BytesIO(raw), strict=False)

            if reader.is_encrypted:
                raise ParseError("Encrypted PDF not supported")

            if len(reader.pages) > self.max_pages:
                raise ParseError("PDF exceeds page limit")
            sections = tuple(
                DocumentSection(
                    ordinal=index,
                    page_number=index + 1,
                    text=page.extract_text(extraction_mode=self.mode) or "",
                    has_images=bool(len(page.images)),
                )
                for index, page in enumerate(reader.pages)
            )
        except PdfReadError as exc:
            raise ParseError("Unable to parse PDF") from exc

        if not any(section.text.strip() for section in sections):
            if not self.allow_empty:
                raise ParseError("No extractable text: OCR may be required")

        return ParsedDocument(
            source=source,
            media_type="application/pdf",
            content_hash=sha256(raw).hexdigest(),
            parser_version=self.version,
            sections=sections,
        )
