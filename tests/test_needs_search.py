import unittest
from needs_search import terms, queries, local_search

class SearchTests(unittest.TestCase):
    def test_needs(self):
        for question, expected in [
            ("¿Cuánto puedo construir en mi terreno?", "edificabilidad"),
            ("¿PUEDO SUBDIVIDIR este lote?", "parcela minima"),
            ("Qué retiros debo dejar", "linea de edificacion"),
            ("Cuántos pisos puedo hacer", "altura maxima"),
            ("Necesito cocheras?", "estacionamiento"),
        ]:
            with self.subTest(question=question):
                self.assertIn(expected, terms(question))
    def test_unknown(self):
        self.assertEqual(terms(""), [])
        self.assertEqual(terms("clima"), [])
    def test_queries_unique(self):
        self.assertEqual(queries("retiros"), ["retiros", "retiros obligatorios", "linea de edificacion"])
    def test_ranking_and_deduplication(self):
        def search(q,j,l):
            return ([dict(document_id=1, article_number="1", source_locator="x")] if q != "altura maxima" else [dict(document_id=2, article_number="2", source_locator="x")])
        result=local_search("altura", "CABA", 8, search)
        self.assertEqual([x["document_id"] for x in result], [1,2])

if __name__ == "__main__":
    unittest.main()
