import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from document_models import SourceRef
from parsers import ParserRegistry, TextParser, ParseError


class ParserTests(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addClassCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

        self.source = SourceRef(
            "tenant-a",
            "D01",
            "policies/D01/txt",
        )

        self.registry = ParserRegistry({".txt": TextParser()})

    def write_file(self, name, content):
        path: Path = self.root / name
        path.write_bytes(content)
        return path

    def test_metadata_and_text(self):
        path = self.write_file("leave.TXT", b"Annual Leave\n21 days")
        doc = self.registry.parse(path, self.source)

        self.assertEqual(doc.source, self.source)

        self.assertEqual(doc.media_type, "text/plain")
        self.assertIsNone(doc.sections[0].page_number)
        self.assertEqual(len(doc.content_hash), 64)

    def test_content_hash(self):
        path = self.write_file("leave.txt", b"21 days")

        first = self.registry.parse(path, self.source)

        self.assertEqual(
            first.content_hash, self.registry.parse(path, self.source).content_hash
        )

        path.write_bytes(b"22 days")

        self.assertNotEqual(
            first.content_hash, self.registry.parse(path, self.source).content_hash
        )

    def test_unsupported_formal(self):
        path = self.write_file("leave.pdf", b"dummy")

        with self.assertRaises(ParseError):
            self.registry.parse(path, self.source)

    def test_empty_document(self):
        path = self.write_file("empty.txt", b" \n")

        with self.assertRaises(ParseError):
            self.registry.parse(path, self.source)

    def test_invalid_encoding(self):
        path = self.write_file("broken.txt", b"\xff\xfe")

        with self.assertRaises(ParseError):
            self.registry.parse(path, self.source)

    def test_size_limit(self):
        parser = TextParser()

        parser.max_bytes = 4

        registry = ParserRegistry({".txt": parser})

        path = self.write_file("leave.txt", b"12345")

        with self.assertRaises(ParseError):
            registry.parse(path, self.source)

    def test_missing_source_metadata(self):
        path = self.write_file("leave.txt", b"21 days")

        with self.assertRaises(ParseError):
            self.registry.parse(path, SourceRef("", "D01", "D01.txt"))


if __name__ == "__main__":
    unittest.main()
