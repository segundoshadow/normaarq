import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")

class AppSmokeTests(unittest.TestCase):
    def test_workspace_and_library(self):
        app = AppTest.from_file(APP, default_timeout=20)
        app.secrets["security"] = {}
        app.secrets["llm"] = {}
        with patch("project_workspace.load_single_architect_workspace", return_value={"projects": [], "active_project": None}), patch("storage.metrics", return_value=(0, 0, 0, 0)):
            app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.radio[0].options, ["Espacio de trabajo", "Biblioteca normativa", "Fuentes y criterios"])
        self.assertTrue(any("Consulta general" in h.value for h in app.get("heading")) or bool(app.get("chat_input")))
        with patch("storage.list_documents", return_value=([], {})), patch("storage.metrics", return_value=(0, 0, 0, 0)):
            app.radio[0].set_value("Biblioteca normativa").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("No hay documentos" in i.value for i in app.info))
        with patch("storage.metrics", return_value=(0, 0, 0, 0)):
            app.radio[0].set_value("Fuentes y criterios").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Alcance y criterios" in m.value for m in app.markdown))
        self.assertTrue(any("modelo de IA" in m.value for m in app.markdown))

    def test_existing_project_renders(self):
        project = {"id": "test-project", "name": "Obra de prueba", "jurisdiction": "CABA", "address": "", "width": 10.0, "depth": 20.0, "lat": None, "lon": None, "chat": []}
        app = AppTest.from_file(APP, default_timeout=20)
        app.secrets["security"] = {}
        app.secrets["llm"] = {}
        with patch("project_workspace.load_single_architect_workspace", return_value={"projects": [project], "active_project": project["id"]}), patch("project_workspace.st_folium", return_value={}), patch("storage.metrics", return_value=(0, 0, 0, 0)):
            app.run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Obra de prueba" in m.value for m in app.markdown))
        self.assertTrue(any("200.00" in m.value for m in app.get("metric")) or bool(app.get("metric")))

if __name__ == "__main__":
    unittest.main()
