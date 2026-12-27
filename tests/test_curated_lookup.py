"""Regression tests for official lookup of the Buenos Aires land-use decree."""
import unittest
from unittest.mock import patch
from online_normative import _curated_matches, search_official_sources


class CuratedLookupTests(unittest.TestCase):
    def test_8912_variants(self):
        for query in ("8912", "8912/77", "Decreto-Ley 8912/77",
                      "decreto ley 8912/1977", "ordenamiento territorial",
                      "uso del suelo"):
            with self.subTest(query=query):
                result = _curated_matches(query, ["Provincia de Buenos Aires"])
                self.assertTrue(result)
                self.assertEqual(
                    result[0][1]["url"],
                    "https://normas.gba.gob.ar/ar-b/decreto-ley/1977/8912/1102",
                )

    def test_wrong_jurisdiction_does_not_match(self):
        self.assertFalse(_curated_matches("8912", ["CABA"]))

    def test_search_returns_direct_result_without_external_index(self):
        with patch("online_normative._search_domain") as external:
            with patch("online_normative._extract_source", return_value=("HTML", "Texto")):
                result = search_official_sources("8912/77", "Todas")
        external.assert_not_called()
        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(result["results"][0]["provider"], "Registro oficial curado")


if __name__ == "__main__":
    unittest.main()
