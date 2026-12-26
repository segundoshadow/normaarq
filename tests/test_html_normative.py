import unittest
from unittest.mock import Mock

from html_normative import (
    OfficialHtmlImportError, download_official_html, parse_article_units, validate_article_sequence,
)


class ParseArticleUnitsTests(unittest.TestCase):
    def test_extracts_articles_in_order_without_page_numbers(self):
        html = """
        <html><body>
        <h1>DECRETO-LEY 8912/77</h1>
        <h2>TÍTULO I</h2>
        <p>ARTÍCULO 1°.- La presente Ley rige el ordenamiento del territorio.</p>
        <p>ARTÍCULO 2°.- Son objetivos fundamentales:</p>
        <p>a) Preservar el ambiente.</p>
        <p>ARTÍCULO 3°.- Establécense principios.</p>
        </body></html>
        """
        result = parse_article_units(html)
        self.assertEqual([item["article_number"] for item in result], ["1", "2", "3"])
        self.assertIn("Preservar el ambiente", result[1]["content"])
        self.assertEqual(result[0]["source_locator"], "Artículo 1")
        self.assertNotIn("page_start", result[0])

    def test_supports_bis_articles(self):
        result = parse_article_units("<p>ARTÍCULO 7 bis.- Texto agregado.</p><p>ARTÍCULO 8.- Siguiente.</p>")
        self.assertEqual([item["article_number"] for item in result], ["7 bis", "8"])

    def test_sequence_preserves_bis_and_rejects_missing_or_duplicate(self):
        units = [{"article_number": n} for n in ("1", "2", "2 bis", "3")]
        validate_article_sequence(units, 3, required=("2 bis",))
        for invalid in (units[:2], units + [units[-1]]):
            with self.assertRaises(OfficialHtmlImportError):
                validate_article_sequence(invalid, 3, required=("2 bis",))

    def test_rejects_suffixes_out_of_order(self):
        for numbers in (("1", "1 ter", "1 bis"), ("1", "1 quater", "1 ter")):
            with self.assertRaises(OfficialHtmlImportError):
                validate_article_sequence([{"article_number": n} for n in numbers], 1)

    def test_accepts_ordered_suffixes(self):
        validate_article_sequence([{"article_number": n} for n in ("1", "1 bis", "1 ter", "2")], 2)

    def test_ignores_non_article_text(self):
        self.assertEqual(parse_article_units("<h1>Norma</h1><p>Texto general</p>"), [])


class OfficialHtmlDownloadTests(unittest.TestCase):
    def test_rejects_non_official_host_before_request(self):
        session = Mock()
        with self.assertRaises(OfficialHtmlImportError):
            download_official_html("https://example.com/norma.html", "Provincia de Buenos Aires", session)
        session.get.assert_not_called()

    def test_download_recovers_misdeclared_utf8(self):
        response = Mock()
        response.is_redirect = response.is_permanent_redirect = False
        response.headers = {"Content-Type": "text/html"}
        response.encoding = "ISO-8859-1"
        response.content = "<html><p>ARTÍCULO 1°.- Ordenamiento.</p><p>ARTÍCULO 2°.- Uso del suelo.</p></html>".encode("utf-8")
        response.raise_for_status.return_value = None
        session = Mock()
        session.get.return_value = response
        html, _ = download_official_html("https://normas.gba.gob.ar/documentos/5B3DztjV.html", "Provincia de Buenos Aires", session)
        self.assertEqual([x["article_number"] for x in parse_article_units(html)], ["1", "2"])
        self.assertIn("ARTÍCULO", html)

    def test_downloads_html_from_official_host(self):
        response = Mock()
        response.is_redirect = False
        response.is_permanent_redirect = False
        response.headers = {"Content-Type": "text/html; charset=utf-8"}
        response.content = b"<html><p>Texto</p></html>"
        response.encoding = "utf-8"
        response.raise_for_status.return_value = None
        session = Mock()
        session.get.return_value = response
        html, final_url = download_official_html(
            "https://normas.gba.gob.ar/documentos/5B3DztjV.html",
            "Provincia de Buenos Aires", session
        )
        self.assertIn("Texto", html)
        self.assertEqual(final_url, "https://normas.gba.gob.ar/documentos/5B3DztjV.html")


if __name__ == "__main__":
    unittest.main()
