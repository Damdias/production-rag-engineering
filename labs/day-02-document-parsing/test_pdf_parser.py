import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from pypdf import PdfWriter

from document_models import SourceRef
from parsers import ParserRegistry, ParseError
from pdf_parser import PdfParser
from create_pdf_fixture import create_fixture


class PdfParserTests(unittest.TestCase):

    def setUp(self):

        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.path = self.root / "handbook.pdf"

        create_fixture(self.path)

        self.source = SourceRef(
            "tenant-a",
            "D06",
            "policies/hr_handbook.pdf",
        )

        self.registry = ParserRegistry(
            {
                ".pdf": PdfParser(),
            }
        )

    def test_page_provenance(self):

        doc = self.registry.parse(self.path, self.source)

        self.assertEqual(doc.source, self.source)

        self.assertEqual(
            doc.media_type,
            "application/pdf",
        )

        self.assertEqual(
            [s.page_number for s in doc.sections],
            [1, 2, 3],
        )

        self.assertEqual(
            [s.ordinal for s in doc.sections],
            [0, 1, 2],
        )

        self.assertIn(
            "21 paid leave days",
            doc.sections[0].text,
        )

        self.assertIn(
            "Above USD 500",
            doc.sections[1].text,
        )

        self.assertIn(
            "3 remote working days",
            doc.sections[2].text,
        )

        self.assertEqual(len(doc.content_hash), 64)

    def test_layout_version(self):

        plain = PdfParser().parse(self.path, self.source)

        layout = PdfParser("layout").parse(self.path, self.source)

        self.assertEqual(
            plain.content_hash,
            layout.content_hash,
        )

        self.assertNotEqual(
            plain.parser_version,
            layout.parser_version,
        )

        self.assertIn(
            "Above USD 500",
            layout.sections[1].text,
        )

        self.assertEqual(layout.sections[1].page_number, 2)

    def test_fake_pdf(self):

        self.path.write_bytes(b"not a PDF")

        with self.assertRaisesRegex(ParseError, "Invalid PDF header"):
            self.registry.parse(self.path, self.source)

    def test_corrupt_pdf(self):

        self.path.write_bytes(b"%PDF-1.7\nbroken")

        with self.assertRaisesRegex(ParseError, "Unable to parse PDF"):
            self.registry.parse(self.path, self.source)

    def test_empty_text(self):

        writer = PdfWriter()

        writer.add_blank_page(
            width=595,
            height=842,
        )

        writer.write(self.path)

        with self.assertRaisesRegex(ParseError, "No extractable text"):
            self.registry.parse(self.path, self.source)

    def test_mixed_blank_page(self):

        original = self.root / "original.pdf"

        self.path.rename(original)

        writer = PdfWriter()

        writer.add_blank_page(
            width=595,
            height=842,
        )

        writer.append(original)
        writer.write(self.path)

        doc = self.registry.parse(self.path, self.source)

        self.assertEqual(len(doc.sections), 4)

        self.assertFalse(doc.sections[0].text.strip())

        self.assertEqual(doc.sections[1].page_number, 2)

        self.assertIn(
            "21 paid leave days",
            doc.sections[1].text,
        )

    def test_encrypted_pdf(self):

        writer = PdfWriter()

        writer.add_blank_page(
            width=595,
            height=842,
        )

        writer.encrypt("test-password")
        writer.write(self.path)

        with self.assertRaisesRegex(ParseError, "Encrypted PDF"):
            self.registry.parse(self.path, self.source)

    def test_page_limit(self):

        parser = PdfParser()
        parser.max_pages = 2

        with self.assertRaisesRegex(ParseError, "PDF exceeds page limit"):
            parser.parse(self.path, self.source)

    def test_size_limit(self):

        parser = PdfParser()
        parser.max_bytes = 10

        with self.assertRaisesRegex(ParseError, "PDF exceeds size limit"):
            parser.parse(self.path, self.source)


if __name__ == "__main__":
    unittest.main()
