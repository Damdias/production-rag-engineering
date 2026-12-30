import sys
import json

from dataclasses import asdict
from pathlib import Path
from time import perf_counter

from document_models import SourceRef
from parsers import ParserRegistry, TextParser
from pdf_parser import PdfParser
from docx_parser import DocxParser

from ingestion import ingest
from ocr import TesseractOcr

import cProfile
import pstats

# path = Path(__file__).parent / "./data/sample_scan.pdf"
path = Path(sys.argv[1])


print(path.resolve().as_uri())

registry = ParserRegistry(
    {
        ".txt": TextParser(),
        ".pdf": PdfParser(
            mode="layout",
            allow_empty=True,
        ),
        ".docx": DocxParser(),
    }
)

source = SourceRef(
    tenant_id="tenant-01",
    document_id="experiment-01",
    source_uri=path.resolve().as_uri(),
)

start = perf_counter()

# profiler = cProfile.Profile()
# profiler.enable()

# try:
result = ingest(
    path=path,
    source=source,
    registry=registry,
    ocr=TesseractOcr(),
)

# finally:
#     profiler.disable()

# pstats.Stats(profiler).sort_stats("cumulative").print_stats(20)

latency = (perf_counter() - start) * 1000

print(
    json.dumps(
        {
            "document": path.name,
            "state": result.state,
            "sections": (len(result.document.sections) if result.document else 0),
            "ocr_pages": result.ocr_pages,
            "reasons": result.reasons,
            "initial_quality": [asdict(item) for item in result.initial_quality],
            "final_quality": [asdict(item) for item in result.final_quality],
            "latency_ms": round(latency, 2),
        },
        indent=2,
    )
)
