from pathlib import Path
import subprocess

from tempfile import TemporaryDirectory
from typing import Protocol


class OcrError(Exception):
    pass


class OcrEngine(Protocol):

    profile: str

    def extract(
        self,
        path: Path,
        page_number: int,
    ) -> str: ...


class TesseractOcr:

    profile = "poppler-tesseract-eng-2500px-v1"

    def extract(
        self,
        path: Path,
        page_number: int,
    ) -> str:

        if page_number < 1:
            raise OcrError("Page numbers must be positive")

        try:
            with TemporaryDirectory() as directory:

                prefix = Path(directory) / "page"

                # Render only the requested page
                subprocess.run(
                    [
                        "pdftoppm",
                        "-f",
                        str(page_number),
                        "-l",
                        str(page_number),
                        "-scale-to",
                        "2500",
                        "-png",
                        "-singlefile",
                        str(path.resolve()),
                        str(prefix),
                    ],
                    check=True,
                    capture_output=True,
                    timeout=30,
                )

                image_path = prefix.with_suffix(".png")

                # Extract text from the page image
                result = subprocess.run(
                    [
                        "tesseract",
                        str(image_path),
                        "stdout",
                        "-l",
                        "eng",
                        "--psm",
                        "3",
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=60,
                )

                return result.stdout.strip()

        except (
            OSError,
            subprocess.SubprocessError,
            UnicodeError,
        ) as exc:

            raise OcrError("OCR execution failed") from exc
