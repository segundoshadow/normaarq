import unittest
from unittest.mock import Mock, patch
from urllib.parse import quote

import online_normative as web


class OfficialUrlTests(unittest.TestCase):
    def test_accepts_official_host_and_subdomain(self):
        self.assertTrue(web._is_official("https://normas.gba.gob.ar/ar-b/ley/1", ["normas.gba.gob.ar"]))
        self.assertTrue(web._is_official("https://docs.normas.gba.gob.ar/a", ["normas.gba.gob.ar"]))

    def test_rejects_http_and_lookalike_domains(self):
        allowed = ["normas.gba.gob.ar"]
        self.assertFalse(web._is_official("http://normas.gba.gob.ar/a", allowed))
        self.assertFalse(web._is_official("https://normas.gba.gob.ar.evil.test/a", allowed))
        self.assertFalse(web._is_official("https://evilnormas.gba.gob.ar/a", allowed))

    def test_caba_digesto_domain_is_allowed(self):
        self.assertTrue(web._is_official("https://digesto.buenosaires.gob.ar/norma", web.OFFICIAL_DOMAINS["CABA"]))

    def test_rejects_cross_jurisdiction_redirect(self):
        self.assertFalse(web._is_official("https://normas.gba.gob.ar/norma", web.OFFICIAL_DOMAINS["CABA"]))

    def test_unwraps_duckduckgo_redirect_once(self):
        target = "https://normas.gba.gob.ar/documento/123"
        wrapped = "https://duckduckgo.com/l/?uddg=" + quote(target, safe="")
        self.assertEqual(web._unwrap_ddg(wrapped), target)


class ProviderParserTests(unittest.TestCase):
    def test_bing_rss_extracts_only_allowed_results(self):
        xml = b"""<?xml version="1.0"?><rss><channel>
        <item><title>Norma oficial</title><link>https://normas.gba.gob.ar/a</link><description>Texto</description></item>
        <item><title>Falso</title><link>https://normas-gba.evil.test/a</link></item>
        </channel></rss>"""
        session = Mock()
        response = Mock()
        response.content = xml
        session.get.return_value = response
        result = web._bing_rss_search("ley", "normas.gba.gob.ar", session)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Norma oficial")

    def test_duckduckgo_parser_extracts_official_anchor(self):
        session = Mock()
        response = Mock()
        response.text = '<div class="result"><a class="result__a" href="https://normas.gba.gob.ar/a">Ley 8912</a><a class="result__snippet">Texto oficial</a></div>'
        session.get.return_value = response
        result = web._ddg_html_search("8912", "normas.gba.gob.ar", session)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["url"], "https://normas.gba.gob.ar/a")


class SearchOutcomeTests(unittest.TestCase):
    @patch.object(web, "_extract_source")
    @patch.object(web, "_search_domain")
    def test_zero_matches_is_not_reported_as_provider_failure(self, search_domain, extract):
        search_domain.return_value = ([], ["normas.gba.gob.ar · Bing RSS: 0 resultado(s)"])
        outcome = web.search_official_sources("ley 8912", "Provincia de Buenos Aires")
        self.assertFalse(outcome["search_failed"])
        self.assertEqual(outcome["results"], [])
        self.assertIn("No se encontraron coincidencias", outcome["errors"][0])

    @patch.object(web, "_extract_source")
    @patch.object(web, "_search_domain")
    def test_all_provider_errors_are_reported_as_failed_search(self, search_domain, extract):
        search_domain.return_value = ([], ["normas.gba.gob.ar · Bing RSS: error de conexión (Timeout)", "normas.gba.gob.ar · DuckDuckGo: error de conexión (ConnectionError)"])
        outcome = web.search_official_sources("ley 8912", "Provincia de Buenos Aires")
        self.assertTrue(outcome["search_failed"])
        self.assertIn("no pudo completarse", outcome["errors"][0])


if __name__ == "__main__":
    unittest.main()
