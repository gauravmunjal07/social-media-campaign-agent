import tempfile
import unittest
from pathlib import Path

from backend.storage import CampaignStore


class CampaignStoreTests(unittest.TestCase):
    def test_saves_and_loads_campaigns(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = CampaignStore(Path(tmp))
            campaign = {"id": "camp_123", "status": "needs_review"}

            store.save_campaign(campaign)

            self.assertEqual(store.list_campaigns()[0]["id"], "camp_123")
            self.assertEqual(store.get_campaign("camp_123")["status"], "needs_review")


if __name__ == "__main__":
    unittest.main()
