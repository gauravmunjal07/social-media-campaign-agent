import unittest

from agent.image_generation import build_image_prompt


class ImageGenerationTests(unittest.TestCase):
    def test_build_image_prompt_includes_campaign_context_and_constraints(self):
        prompt = build_image_prompt(
            {
                "request": {"campaign_goal": "Launch summer menu", "offer": "summer smoothies"},
                "visual_brief": {
                    "design_direction": "Bright, fresh, product-led layout",
                    "image_prompt": "Colorful smoothies on a counter",
                },
                "social_post": {"alt_text": "Smoothie campaign visual"},
            }
        )

        self.assertIn("summer smoothies", prompt)
        self.assertIn("Bright, fresh", prompt)
        self.assertIn("Do not include readable text", prompt)
        self.assertIn("negative space", prompt)


if __name__ == "__main__":
    unittest.main()
