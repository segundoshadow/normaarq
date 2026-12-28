import unittest

from project_workspace import invalidate_parcel_data


class ProjectLocationInvalidationTests(unittest.TestCase):
    def test_address_change_clears_previous_parcel_identity(self):
        project = {
            "address": "Av. Cabildo 2450",
            "address_normalized": "CABILDO AV. 2450, CABA",
            "parcel": {"status": "located", "smp": "015-022-009", "area_m2": 312.5},
        }
        invalidate_parcel_data(project)
        self.assertEqual(project["parcel"]["status"], "pending")
        self.assertNotIn("smp", project["parcel"])
        self.assertNotIn("area_m2", project["parcel"])
        self.assertNotIn("address_normalized", project)

    def test_invalidation_keeps_manual_location_message(self):
        project = {"parcel": {"status": "located", "smp": "015-022-009"}}
        message = "El punto se ajustó manualmente."
        invalidate_parcel_data(project, message)
        self.assertEqual(project["parcel"], {"status": "pending", "message": message})

    def test_invalidation_does_not_change_project_address_or_coordinates(self):
        project = {
            "address": "Av. Cabildo 2450",
            "lat": -34.56,
            "lon": -58.45,
            "parcel": {"status": "located", "smp": "015-022-009"},
        }
        invalidate_parcel_data(project)
        self.assertEqual(project["address"], "Av. Cabildo 2450")
        self.assertEqual(project["lat"], -34.56)
        self.assertEqual(project["lon"], -58.45)


if __name__ == "__main__":
    unittest.main()
