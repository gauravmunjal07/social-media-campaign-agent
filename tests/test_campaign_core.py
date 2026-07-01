import json
import tempfile
import unittest
from pathlib import Path

from agent.memory import BrandMemoryStore, build_prompt_context
from agent.workflow import CampaignRequest, create_campaign_kit, approve_campaign
from agent.publishers import ManualPublisher, InstagramPublisher, EmailPublisher


class CampaignCoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.tmp.name)
        (self.data_dir / "brand_rules.json").write_text(
            json.dumps(
                {
                    "required_hashtags": ["#BrightBites", "#DenverEats"],
                    "fixed_tags": ["@brightbites"],
                    "brand_voice": ["warm", "local", "practical"],
                    "banned_claims": ["guaranteed results"],
                    "colors": ["#0F766E", "#FACC15"],
                    "fonts": ["Inter", "Montserrat"],
                    "design_reference_urls": ["https://www.example.com/design-reference"],
                }
            )
        )
        (self.data_dir / "business_profile.json").write_text(
            json.dumps(
                {
                    "business_name": "Bright Bites Bakery",
                    "audience": "Denver families and office catering buyers",
                    "offers": ["custom cakes", "breakfast catering"],
                    "location": "Denver, CO",
                    "social_handles": {"instagram": "@brightbites"},
                }
            )
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_brand_memory_persists_and_injects_required_rules(self):
        store = BrandMemoryStore(self.data_dir)

        context = build_prompt_context(store.load())

        self.assertIn("#BrightBites", context)
        self.assertIn("@brightbites", context)
        self.assertIn("guaranteed results", context)
        self.assertIn("Bright Bites Bakery", context)

    def test_campaign_generation_includes_brand_rules_and_nebius_review(self):
        store = BrandMemoryStore(self.data_dir)
        request = CampaignRequest(
            campaign_goal="Promote Friday breakfast catering",
            channel="instagram",
            customer_names=["Ava", "Noah"],
            offer="breakfast catering",
        )

        campaign = create_campaign_kit(request, store, live_models=False)

        self.assertEqual(campaign["status"], "needs_review")
        self.assertIn("#BrightBites", campaign["social_post"]["caption"])
        self.assertIn("@brightbites", campaign["social_post"]["caption"])
        self.assertEqual(len(campaign["email_drafts"]), 2)
        self.assertEqual(campaign["review"]["provider"], "nebius-mock")
        self.assertFalse(campaign["approval"]["approved"])
        self.assertEqual(
            {"instagram", "email", "design"},
            {
                run["id"]
                for run in campaign["agent_runs"]
                if run["parallel_group"] == "content"
            },
        )

    def test_publishers_refuse_unapproved_campaigns(self):
        campaign = {
            "id": "camp_test",
            "status": "needs_review",
            "approval": {"approved": False},
        }

        for publisher in (ManualPublisher(), InstagramPublisher(), EmailPublisher()):
            result = publisher.publish(campaign)
            self.assertFalse(result["ok"])
            self.assertIn("Human approval required", result["message"])

    def test_publishers_dry_run_after_approval(self):
        campaign = approve_campaign(
            {
                "id": "camp_test",
                "status": "needs_review",
                "approval": {"approved": False},
            },
            reviewer="Owner",
        )

        self.assertTrue(ManualPublisher().publish(campaign)["ok"])
        self.assertTrue(InstagramPublisher().publish(campaign)["dry_run"])
        self.assertTrue(EmailPublisher().publish(campaign)["dry_run"])


if __name__ == "__main__":
    unittest.main()
