import unittest
from pathlib import Path


class ArticleSearchMigrationTests(unittest.TestCase):
    def test_migration_supports_exact_article_numbers_and_suffixes(self):
        sql = (Path(__file__).parents[1] / "supabase" / "migrations" /
               "007_article_number_lookup.sql").read_text(encoding="utf-8")
        self.assertIn("regexp_replace(lower(btrim(a.article_number))", sql)
        self.assertIn("q.article_key", sql)
        self.assertIn("or a.search_vector @@ q.ts_query", sql)
        self.assertIn("source_locator", sql)
        self.assertIn("source_url", sql)


if __name__ == "__main__":
    unittest.main()
