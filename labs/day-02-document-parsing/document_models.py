from dataclasses import dataclass


@dataclass(frozen=True)
class SourceRef:
    tenant_id: str
    document_id: str
    source_uri: str


@dataclass(frozen=True)
class DocumentSection:
    ordinal: int
    text: str
    page_number: int | None = None
    heading: str | None = None

    has_images: bool | None = None
    extraction_method: str = "native"
    ocr_profile: str | None = None


@dataclass(frozen=True)
class ParsedDocument:
    source: SourceRef
    media_type: str
    content_hash: str
    parser_version: str
    sections: tuple[DocumentSection, ...]

    warnings: tuple[str, ...] = ()
