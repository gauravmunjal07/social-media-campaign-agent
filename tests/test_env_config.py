import os
import tempfile
import unittest
from pathlib import Path

from backend.env_config import EnvConfigStore


class EnvConfigStoreTests(unittest.TestCase):
    def test_loads_example_keys_and_masks_saved_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env.example").write_text("OPENAI_API_KEY=\nLANGSMITH_TRACING=false\n")
            store = EnvConfigStore(root)

            initial = store.status()
            self.assertEqual([item["key"] for item in initial["items"]], ["OPENAI_API_KEY", "LANGSMITH_TRACING"])
            self.assertFalse(initial["items"][0]["configured"])

            saved = store.save({"OPENAI_API_KEY": "sk-test-123456", "LANGSMITH_TRACING": "true"})

            self.assertTrue((root / ".env").exists())
            self.assertIn("OPENAI_API_KEY=sk-test-123456", (root / ".env").read_text())
            self.assertEqual(os.environ["OPENAI_API_KEY"], "sk-test-123456")
            openai_item = next(item for item in saved["items"] if item["key"] == "OPENAI_API_KEY")
            self.assertTrue(openai_item["configured"])
            self.assertEqual(openai_item["value"], "**********3456")


if __name__ == "__main__":
    unittest.main()
