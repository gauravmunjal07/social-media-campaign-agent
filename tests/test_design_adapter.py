import unittest

from agent.design import CanvaDesignAdapter


class DesignAdapterTests(unittest.TestCase):
    def test_canva_adapter_returns_manual_handoff_without_token(self):
        adapter = CanvaDesignAdapter(access_token="")
        result = adapter.create_design({"visual_brief": {"design_goal": "Instagram square"}})

        self.assertTrue(result["ok"])
        self.assertTrue(result["dry_run"])
        self.assertIn("Canva-ready brief", result["message"])


if __name__ == "__main__":
    unittest.main()
