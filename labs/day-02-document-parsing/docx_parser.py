import json
import re

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import docx
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.table import Table
from docx.text.paragraph import Paragraph
from lxml.etree import XMLSyntaxError

from document_models import (
    SourceRef,
    DocumentSection,
    ParsedDocument,
)

from parsers import ParseError


def serialize_table(table: Table) -> str:

    rows = []

    for row in table.rows:

        cells = (
            [None] * row.grid_cols_before
            + [cell.text for cell in row.cells]
            + [None] * row.grid_cols_after
        )

        rows.append(cells)

    if not any(isinstance(cell, str) and cell.strip() for row in rows for cell in row):
        return ""

    return (
        "[TABLE]\n"
        + "\n".join(json.dumps(row, ensure_ascii=False) for row in rows)
        + "\n[/TABLE]"
    )


class DocxParser:

    max_bytes = 10 * 1024 * 1024
    max_uncompressed_bytes = 50 * 1024 * 1024
    max_entries = 1000

    version = f"docx-v1:python-docx-{docx.__version__}"

    def parse(
        self,
        path: Path,
        source: SourceRef,
    ) -> ParsedDocument:

        try:
            with path.open("rb") as file:
                raw = file.read(self.max_bytes + 1)

        except OSError as exc:
            raise ParseError("Unable to read DOCX") from exc

        if len(raw) > self.max_bytes:
            raise ParseError("DOCX exceeds size limit")

        try:

            with ZipFile(BytesIO(raw)) as archive:

                entries = archive.infolist()

                if len(entries) > self.max_entries:
                    raise ParseError("DOCX exceeds package entry limit")

                expanded_size = sum(entry.file_size for entry in entries)

                if expanded_size > self.max_uncompressed_bytes:
                    raise ParseError("DOCX exceeds expanded size limit")

                required = {
                    "[Content_Types].xml",
                    "_rels/.rels",
                    "word/document.xml",
                }
                has_media = any(
                    entry.filename.startswith("word/media") and not entry.is_dir()
                    for entry in entries
                )
                if not required.issubset(archive.namelist()):
                    raise ParseError("Invalid DOCX package")

            document = Document(BytesIO(raw))

            sections = self.extract_sections(document)
            warnings = ("DOCX_EMBEDDED_MEDIA",) if has_media else ()
        except (
            BadZipFile,
            PackageNotFoundError,
            XMLSyntaxError,
            KeyError,
            ValueError,
            RuntimeError,
            NotImplementedError,
        ) as exc:

            raise ParseError("Unable to parse DOCX") from exc

        if not sections:
            raise ParseError("No extractable text")
        if not sections and not warnings:
            raise ParseError("No extractable content")

        return ParsedDocument(
            source=source,
            media_type=(
                "application/vnd.openxmlformats-"
                "officedocument.wordprocessingml.document"
            ),
            content_hash=sha256(raw).hexdigest(),
            parser_version=self.version,
            sections=tuple(sections),
            warnings=warnings,
        )

    @staticmethod
    def extract_sections(
        document,
    ) -> list[DocumentSection]:

        sections = []
        headings = []
        blocks = []

        def flush():

            if not blocks:
                return

            heading = " > ".join(text for _, text in headings) or None

            sections.append(
                DocumentSection(
                    ordinal=len(sections),
                    text="\n\n".join(blocks),
                    page_number=None,
                    heading=heading,
                )
            )

            blocks.clear()

        for block in document.iter_inner_content():

            if isinstance(block, Paragraph):

                text = block.text

                if not text.strip():
                    continue

                style = block.style.name if block.style else ""

                match = re.fullmatch(
                    r"Heading ([1-9])",
                    style,
                )

                if match:

                    flush()

                    level = int(match.group(1))

                    while headings and headings[-1][0] >= level:
                        headings.pop()

                    headings.append((level, text.strip()))

                blocks.append(text)

            elif isinstance(block, Table):

                text = serialize_table(block)

                if text:
                    blocks.append(text)

        flush()

        return sections
