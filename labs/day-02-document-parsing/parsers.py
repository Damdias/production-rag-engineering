from hashlib import sha256
from pathlib import Path
from typing import Protocol

from document_models import SourceRef, DocumentSection, ParsedDocument


class ParseError(Exception):
    pass


class DocumentParser(Protocol):
    def parse(serf, path: Path, source: SourceRef) -> ParsedDocument: ...


class TextParser:
    version = "text-v1"
    max_bytes = 5 * 1024 * 1024

    def parse(self, path: Path, source: SourceRef) -> ParsedDocument:
        try:
            with path.open("rb") as file:
                raw = file.read(self.max_bytes + 1)

        except OSError as exc:
            raise ParseError("Unable to read document") from exc
        if len(raw) > self.max_bytes:
            raise ParseError("Document exceeds size limit")
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ParseError("Invalid UTF-8 text") from exc

        if not text.strip():
            raise ParseError("Document has no text")
        if "\x00" in text:
            raise ParseError("Unexpected NULL character")

        return ParsedDocument(
            source=source,
            media_type="text/plain",
            content_hash=sha256(raw).hexdigest(),
            parser_version=self.version,
            sections=(DocumentSection(ordinal=0, text=text),),
        )


class ParserRegistry:

    def __init__(
        self,
        parsers: dict[str, DocumentParser],
    ):
        self.parsers = dict(parsers)

    def parse(
        self,
        path: Path,
        source: SourceRef,
    ) -> ParsedDocument:

        if not all(
            value.strip()
            for value in (
                source.tenant_id,
                source.document_id,
                source.source_uri,
            )
        ):
            raise ParseError("Missing source metadata")

        parser = self.parsers.get(path.suffix.casefold())

        if parser is None:
            raise ParseError("Unsupported document format")
        return parser.parse(path, source)
