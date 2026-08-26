"""Town/region assignment tests — run:  python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from towns import assign_place, nearest_town, town_by_name  # noqa: E402


class TestAssignment(unittest.TestCase):
    def test_launceston_centre(self):
        town, region = assign_place(-41.436, 147.139)
        self.assertEqual(town, "Launceston")
        self.assertEqual(region, "Launceston & North")

    def test_devonport(self):
        town, region = assign_place(-41.178, 146.354)
        self.assertEqual(town, "Devonport")
        self.assertEqual(region, "North West")

    def test_tagged_name_wins_over_distance(self):
        # coordinate near Launceston but tagged George Town -> trust the tag
        town, region = assign_place(-41.30, 146.95, tagged_city="George Town")
        self.assertEqual(town, "George Town")

    def test_remote_coordinate_is_rural(self):
        # deep south-west wilderness, far from any town
        town, region = assign_place(-43.2, 146.0)
        self.assertTrue(town.startswith("Rural "))
        self.assertEqual(region, town.replace("Rural ", ""))

    def test_island_lookup_by_partial_name(self):
        self.assertIsNotNone(town_by_name("king island"))
        self.assertIsNone(town_by_name("melbourne"))

    def test_nearest_town_returns_distance(self):
        town, region, dist = nearest_town(-41.434, 147.138)
        self.assertEqual(town, "Launceston")
        self.assertLess(dist, 1.0)


if __name__ == "__main__":
    unittest.main()
