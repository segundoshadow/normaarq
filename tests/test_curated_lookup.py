"""Consultas profesionales sin referencias normativas."""
import unittest
from unittest.mock import patch
from online_normative import _query_variants, search_official_sources

class NeedsTests(unittest.TestCase):
    def test_edificabilidad(self):
        self.assertIn("edificabilidad", _query_variants("¿Cuánto puedo construir en mi terreno?"))

    def test_subdivision(self):
        self.assertIn("subdivision parcelaria", _query_variants("¿Puedo subdividir este lote?"))

    def test_search_uses_official_domains(self):
        with patch("online_normative._search_domain", return_value=([], [])) as search:
            search_official_sources("¿Cuánto puedo construir en mi terreno?", "Provincia de Buenos Aires")
        self.assertTrue(search.called)

if __name__ == "__main__":
    unittest.main()
