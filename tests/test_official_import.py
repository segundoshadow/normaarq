import unittest
from unittest.mock import Mock

from official_import import OfficialDownloadError, download_official_pdf


class OfficialPdfDownloadTests(unittest.TestCase):
    def response(self, *, status=200, headers=None, chunks=None):
        result = Mock()
        result.status_code = status
        result.headers = headers or {"Content-Type": "application/pdf"}
        result.iter_content.return_value = chunks or [b"%PDF-1.7 test"]
        return result

    def test_downloads_pdf_from_allowed_caba_host(self):
        session = Mock()
        session.get.return_value = self.response()
        payload, final_url = download_official_pdf(
            "https://cdn2.buenosaires.gob.ar/codigo.pdf", "CABA", session=session
        )
        self.assertTrue(payload.startswith(b"%PDF-"))
        self.assertEqual(final_url, "https://cdn2.buenosaires.gob.ar/codigo.pdf")
        session.get.assert_called_once()

    def test_rejects_non_official_host_without_network_call(self):
        session = Mock()
        with self.assertRaises(OfficialDownloadError):
            download_official_pdf("https://evil.test/codigo.pdf", "CABA", session=session)
        session.get.assert_not_called()

    def test_rejects_redirect_outside_official_domains(self):
        session = Mock()
        redirect = self.response(status=302, headers={"Location": "https://evil.test/file.pdf"})
        session.get.return_value = redirect
        with self.assertRaises(OfficialDownloadError):
            download_official_pdf("https://cdn2.buenosaires.gob.ar/file.pdf", "CABA", session=session)
        self.assertEqual(session.get.call_count, 1)

    def test_rejects_html_response(self):
        session = Mock()
        session.get.return_value = self.response(
            headers={"Content-Type": "text/html"},
            chunks=[b"<html>not a pdf</html>"],
        )
        with self.assertRaises(OfficialDownloadError):
            download_official_pdf("https://normas.gba.gob.ar/documentos/5B3DztjV.html",
                                  "Provincia de Buenos Aires", session=session)

    def test_rejects_oversized_download(self):
        session = Mock()
        session.get.return_value = self.response(chunks=[b"x" * 20])
        with self.assertRaises(OfficialDownloadError):
            download_official_pdf("https://cdn2.buenosaires.gob.ar/file.pdf", "CABA",
                                  session=session, max_bytes=10)


if __name__ == "__main__":
    unittest.main()
