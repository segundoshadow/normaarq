import unittest
from unittest.mock import patch, Mock

from parcel_data import _address_parts, _find_numeric_field, fetch_epok_parcel_data, lookup_caba_parcel, locate_project


class ParcelProviderTests(unittest.TestCase):
    def test_epok_host_matches_city_3d_public_frontend_configuration(self):
        from parcel_data import EPOK_BASE
        self.assertEqual(EPOK_BASE, "https://epok-qa.gcba.gob.ar")

    @patch("parcel_data._json_get")
    def test_epok_requests_all_city3d_endpoints_and_reports_complete(self, get):
        get.return_value = {"ok": True}
        result = fetch_epok_parcel_data("015-022-009")
        self.assertEqual(result["status"], "complete")
        self.assertEqual(len(result["records"]), 11)
        self.assertEqual(get.call_count, 11)
        self.assertEqual(result["source"], "Ciudad 3D / API EPOK")

    @patch("parcel_data._json_get")
    def test_epok_keeps_endpoint_specific_errors(self, get):
        from requests import Timeout
        get.side_effect = [Timeout("timeout")] + [{"ok": True}] * 10
        result = fetch_epok_parcel_data("015-022-009")
        self.assertEqual(result["status"], "partial")
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("Timeout", result["errors"].values())

    def test_address_parser_requires_street_and_number(self):
        self.assertEqual(_address_parts("Av. Cabildo 2450"), ("Av. Cabildo", 2450))
        self.assertIsNone(_address_parts("Villa Ortúzar"))

    def test_extracts_surface_only_from_explicit_official_field(self):
        self.assertEqual(_find_numeric_field({"data": {"superficie_parcela": 312.5}}, {"superficie_parcela"}), 312.5)
        self.assertIsNone(_find_numeric_field({"surface_guess": 312.5}, {"superficie_parcela"}))
        self.assertIsNone(_find_numeric_field({"superficie": 312.5}, {"superficie_parcela"}))

    @patch("parcel_data.fetch_epok_parcel_data", return_value={"status": "partial"})
    @patch("parcel_data._json_get")
    def test_caba_lookup_returns_source_and_smp_without_fabricating_dimensions(self, get, epok):
        get.side_effect = [
            {"Normalizacion": {"DireccionesCalleAltura": {"direcciones": [
                {"CodigoCalle": "123", "Calle": "CABILDO AV.", "Altura": 2450}
            ]}}, "GeoCodificacion": {"x": "100", "y": "200"}},
            {"resultado": {"x": "-58.45", "y": "-34.56"}},
            {"resultado": {"smp": "015-022-009"}},
        ]
        result = lookup_caba_parcel("Cabildo 2450")
        self.assertEqual(result["status"], "located")
        self.assertEqual(result["smp"], "015-022-009")
        self.assertEqual(result["lat"], -34.56)
        self.assertNotIn("width", result)
        self.assertNotIn("depth", result)


if __name__ == "__main__":
    unittest.main()
