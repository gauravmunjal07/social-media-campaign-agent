import unittest

from agent.design import VisualDesignAdapter


class DesignAdapterTests(unittest.TestCase):
    def test_visual_design_adapter_returns_handoff(self):
        adapter = VisualDesignAdapter()
        result = adapter.create_design_handoff(
            {
                "visual_brief": {
                    "design_goal": "Instagram square",
                    "design_direction": "Use brand colors and product-led layout",
                    "image_prompt": "Product photo prompt",
                    "reference_urls": ["https://example.com/reference"],
                }
            }
        )

        self.assertTrue(result["ok"])
        self.assertFalse(result["dry_run"])
        self.assertEqual(result["provider"], "visual-design")
        self.assertIn("Visual design handoff", result["message"])


if __name__ == "__main__":
    unittest.main()
