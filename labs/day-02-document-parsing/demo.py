import json

from pathlib import Path
from dataclasses import asdict

from document_models import SourceRef
from parsers import TextParser, ParserRegistry

registry = ParserRegistry(
    {
        ".txt": TextParser(),
    }
)

source = SourceRef(
    tenant_id="tenant-a",
    document_id="D01",
    source_uri="policies/D01.txt",
)

path = Path(__file__).parent / "data" / "annual_leave.txt"

document = registry.parse(path, source)

print(
    json.dumps(
        asdict(document),
        indent=2,
        ensure_ascii=False,
    )
)
