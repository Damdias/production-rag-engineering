import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document

from create_docx_fixture import create_fixture
from document_models import SourceRef
from docx_parser import DocxParser
from parsers import ParserRegistry, ParseError


class DocxParserTests(unittest.TestCase):

    def setUp(self):

        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.path = Path(self.tmp.name) / "handbook.docx"

        create_fixture(self.path)

        self.source = SourceRef(
            "tenant-a",
            "D07",
            "policies/hr_handbook.docx",
        )

        self.registry = ParserRegistry(
            {
                ".docx": DocxParser(),
            }
        )

    def parse(self):

        return self.registry.parse(self.path, self.source)

    def test_provenance(self):

        doc = self.parse()

        self.assertEqual(doc.source, self.source)

        self.assertEqual(len(doc.content_hash), 64)

        self.assertTrue(doc.media_type.endswith("wordprocessingml.document"))

        self.assertEqual(
            [s.ordinal for s in doc.sections],
            list(range(5)),
        )

        self.assertTrue(all(s.page_number is None for s in doc.sections))

    def test_heading_hierarchy(self):

        self.assertEqual(
            [s.heading for s in self.parse().sections],
            [
                None,
                "Employment",
                "Employment > Annual Leave",
                "Employment > Expenses",
                "Working Arrangements",
            ],
        )

    def test_table_and_order(self):

        expense = self.parse().sections[3].text

        self.assertIn(
            '["Submission deadline", "30 days from purchase"]',
            expense,
        )

        self.assertIn(
            '["Finance approval", "Above USD 500"]',
            expense,
        )

        self.assertLess(
            expense.index("following rules"),
            expense.index("[TABLE]"),
        )

        self.assertLess(
            expense.index("[/TABLE]"),
            expense.index("Original receipts"),
        )

    def test_table_only_docx(self):

        doc = Document()

        doc.add_table(rows=1, cols=1).cell(0, 0).text = "Table-only fact"

        doc.save(self.path)

        self.assertIn(
            "Table-only fact",
            self.parse().sections[0].text,
        )

    def test_hash_stability(self):

        self.assertEqual(
            self.parse().content_hash,
            self.parse().content_hash,
        )

    def test_empty_document(self):

        Document().save(self.path)

        with self.assertRaisesRegex(ParseError, "No extractable text"):
            self.parse()

    def test_corrupt_file(self):

        self.path.write_bytes(b"not a zip")

        with self.assertRaisesRegex(ParseError, "Unable to parse DOCX"):
            self.parse()

    def test_invalid_package(self):

        with ZipFile(self.path, "w") as archive:

            archive.writestr("unrelated.txt", "hello")

        with self.assertRaisesRegex(ParseError, "Invalid DOCX package"):
            self.parse()

    def test_size_limit(self):

        parser = DocxParser()
        parser.max_bytes = 10

        with self.assertRaisesRegex(ParseError, "DOCX exceeds size limit"):
            parser.parse(self.path, self.source)

    def test_expanded_size_limit(self):

        parser = DocxParser()
        parser.max_uncompressed_bytes = 10

        with self.assertRaisesRegex(ParseError, "DOCX exceeds expanded size limit"):
            parser.parse(self.path, self.source)


if __name__ == "__main__":
    unittest.main()
