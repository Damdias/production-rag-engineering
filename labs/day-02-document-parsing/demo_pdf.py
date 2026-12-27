from pathlib import Path

from document_models import SourceRef
from parsers import ParseError, ParserRegistry, TextParser
from pdf_parser import PdfParser

file_name = input("Enter file name: ")
path = (
    Path(__file__).parent / "data" / ("hr_handbook.pdf" if not file_name else file_name)
)

source = SourceRef(
    tenant_id="tenant-a", document_id="D06", source_uri="policies/hr_handbook.pdf"
)

for mode in ("plain", "layout"):
    registry = ParserRegistry({".txt": TextParser(), ".pdf": PdfParser(mode)})

    document = registry.parse(path, source)

    print(f"\nMode: {mode}")
    print(f"Hash: {document.content_hash}")
    print(f"Parser: {document.parser_version}")

    for section in document.sections:
        print(f"\nPage: {section.page_number}")
        print(f"Ordinal: {section.ordinal}")
        print(section.text)
