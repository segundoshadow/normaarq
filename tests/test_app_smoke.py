import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

class AppSmokeTests(unittest.TestCase):
    def test_home_and_search(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=20)
        app.secrets["security"] = {}
        app.run()
        self.assertFalse(app.exception)
        app.radio[0].set_value("Consulta normativa en línea").run()
        self.assertFalse(app.exception)
        app.text_area[0].input("¿Cuánto puedo construir en mi terreno?")
        with patch("storage.search_articles", return_value=[]), patch("online_normative.search_official_sources", return_value={"searched_at":"test","domains":[],"diagnostics":[],"errors":[],"results":[],"search_failed":False}):
            app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("No se encontraron" in w.value for w in app.warning))

if __name__ == "__main__":
    unittest.main()
