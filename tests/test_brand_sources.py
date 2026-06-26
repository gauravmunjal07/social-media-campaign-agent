import tempfile
import unittest
from pathlib import Path

from backend.storage import BrandSourceStore


class BrandSourceStoreTests(unittest.TestCase):
    def test_saves_pasted_text_as_source_and_rag_doc(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = BrandSourceStore(Path(tmp))

            record = store.save_text("Brand Guide", "Use a warm voice. Always include #Local.")

            source = Path(tmp) / record["source_path"]
            doc = Path(tmp) / record["normalized_doc"]
            self.assertTrue(source.exists())
            self.assertTrue(doc.exists())
            self.assertEqual(record["status"], "ready_for_rag")
            self.assertIn("# Brand Guide", doc.read_text())
            self.assertIn("#Local", doc.read_text())

    def test_saves_pdf_and_marks_extraction_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = BrandSourceStore(Path(tmp))

            record = store.save_file("guidelines.pdf", "application/pdf", b"%PDF sample")

            source = Path(tmp) / record["source_path"]
            doc = Path(tmp) / record["normalized_doc"]
            self.assertTrue(source.exists())
            self.assertTrue(doc.exists())
            self.assertEqual(record["kind"], "pdf")
            self.assertEqual(record["status"], "pdf_saved_extraction_pending")
            self.assertIn("Extraction is intentionally pending", doc.read_text())

    def test_rejects_unsupported_file_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = BrandSourceStore(Path(tmp))

            with self.assertRaises(ValueError):
                store.save_file("brand.png", "image/png", b"data")


if __name__ == "__main__":
    unittest.main()
