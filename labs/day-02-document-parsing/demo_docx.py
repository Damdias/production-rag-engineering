from pathlib import Path

from docx import Document

from document_models import SourceRef
from parsers import ParserRegistry, TextParser
from pdf_parser import PdfParser
from docx_parser import DocxParser

file_name = input("Enter file name: ")

path = (
    Path(__file__).parent
    / "data"
    / ("hr_handbook.docx" if not file_name else file_name)
)

source = SourceRef(
    tenant_id="tenant-a",
    document_id="D07",
    source_uri="policies/hr_handbook.docx",
)

registry = ParserRegistry(
    {
        ".txt": TextParser(),
        ".pdf": PdfParser("layout"),
        ".docx": DocxParser(),
    }
)

# Baseline: paragraph-only extraction.

baseline = "\n".join(paragraph.text for paragraph in Document(path).paragraphs)

# Improved: structure-aware extraction.

document = registry.parse(path, source)

improved = "\n".join(section.text for section in document.sections)

expected_facts = [
    "30 days from purchase",
    "Above USD 500",
]

for name, text in [
    ("paragraph-only", baseline),
    ("structure-aware", improved),
]:

    found = sum(fact in text for fact in expected_facts)

    print(f"{name}: {found}/{len(expected_facts)}")


for section in document.sections:

    print(f"\nSection: {section.ordinal}")
    print(f"Heading: {section.heading}")
    print(f"Page: {section.page_number}")
    print(section.text)
