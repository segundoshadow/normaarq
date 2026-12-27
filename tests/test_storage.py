import unittest
from unittest.mock import Mock, patch

import storage


class BackupTests(unittest.TestCase):
    @patch.object(storage, "get_client")
    def test_backup_includes_articles_and_version_metadata(self, get_client):
        import io
        import json
        import zipfile
        client = Mock()
        get_client.return_value = client
        data = {"document_articles": [{"id": 1, "article_number": "52 bis"}],
                "normative_families": [{"id": "family"}],
                "normative_versions": [{"id": 2}],
                "workspace_state": [{"id": 1, "payload": {"projects": [{"name": "Casa"}]}}]}
        def table(name):
            q = Mock()
            q.select.return_value.order.return_value.range.return_value.execute.return_value.data = data.get(name, [])
            return q
        client.table.side_effect = table
        raw, manifest = storage.create_backup_archive()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertEqual(json.loads(z.read("document_articles.json"))[0]["article_number"], "52 bis")
            self.assertEqual(len(json.loads(z.read("normative_versions.json"))), 1)
            self.assertEqual(json.loads(z.read("workspace_state.json"))[0]["payload"]["projects"][0]["name"], "Casa")
        self.assertEqual(manifest["articles"], 1)
        self.assertEqual(manifest["workspace_records"], 1)
        self.assertEqual(manifest["format_version"], 3)

    def test_backup_paginates_without_losing_rows(self):
        client = Mock()
        q = client.table.return_value.select.return_value.order.return_value
        q.range.return_value.execute.return_value.data = [{"id": 1}, {"id": 2}]
        q.range.side_effect = [q.range.return_value, q.range.return_value]
        # Usar respuestas distintas por rango.
        first = Mock(); first.execute.return_value.data = [{"id": 1}, {"id": 2}]
        last = Mock(); last.execute.return_value.data = [{"id": 3}]
        q.range.side_effect = [first, last]
        self.assertEqual([r["id"] for r in storage._backup_rows(client, "document_articles", "id", 2)], [1, 2, 3])
        self.assertEqual(q.range.call_args_list[1].args, (2, 3))


class SearchPagesTests(unittest.TestCase):
    @patch.object(storage, "get_client")
    def test_search_calls_postgres_rpc_with_bounded_limit(self, get_client):
        response = Mock()
        response.data = [{"filename": "codigo.pdf", "page_number": 3}]
        rpc = Mock()
        rpc.return_value.execute.return_value = response
        client = Mock()
        client.rpc = rpc
        get_client.return_value = client

        results = storage.search_pages("altura máxima", "CABA", 100)

        self.assertEqual(results, response.data)
        rpc.assert_called_once_with("search_document_pages", {
            "search_query": "altura máxima",
            "filter_jurisdiction": "CABA",
            "max_results": 50,
        })

    @patch.object(storage, "get_client")
    def test_short_query_returns_empty_without_database_call(self, get_client):
        self.assertEqual(storage.search_pages(" ", "Todas", 8), [])
        get_client.assert_not_called()

    @patch.object(storage, "get_client")
    def test_limit_is_at_least_one(self, get_client):
        response = Mock()
        response.data = []
        rpc = Mock()
        rpc.return_value.execute.return_value = response
        client = Mock()
        client.rpc = rpc
        get_client.return_value = client

        storage.search_pages("retiros", "Todas", 0)

        self.assertEqual(rpc.call_args.args[1]["max_results"], 1)


class DocumentRelationsTests(unittest.TestCase):
    @patch.object(storage, "get_client")
    def test_relation_rejects_same_document(self, get_client):
        with self.assertRaises(ValueError):
            storage.save_document_relation("same", "same", "modifica")
        get_client.assert_not_called()

    @patch.object(storage, "get_client")
    def test_relation_insert_persists_evidence(self, get_client):
        client = Mock()
        table = Mock()
        response = Mock()
        response.data = [{"id": 12}]
        table.insert.return_value.execute.return_value = response
        client.table.return_value = table
        get_client.return_value = client

        result = storage.save_document_relation(
            "doc-a", "doc-b", "modifica", None, "https://oficial.gob.ar/norma", "nota"
        )

        self.assertEqual(result, response.data)
        table.insert.assert_called_once_with({
            "document_id": "doc-a",
            "related_document_id": "doc-b",
            "relation_type": "modifica",
            "relation_date": None,
            "evidence_url": "https://oficial.gob.ar/norma",
            "notes": "nota",
        })


class NormativeVersionTests(unittest.TestCase):
    @patch.object(storage, "get_client")
    def test_version_rejects_invalid_date_range_without_database_call(self, get_client):
        from datetime import date
        with self.assertRaises(ValueError):
            storage.save_normative_version(
                "family", "document", "original",
                valid_from=date(2026, 2, 1), valid_to=date(2026, 1, 1)
            )
        get_client.assert_not_called()

    @patch.object(storage, "get_client")
    def test_version_insert_keeps_evidence_and_verification_status(self, get_client):
        from datetime import date
        client = Mock()
        table = Mock()
        response = Mock()
        response.data = [{"id": 1}]
        table.insert.return_value.execute.return_value = response
        client.table.return_value = table
        get_client.return_value = client

        result = storage.save_normative_version(
            "family", "document", "texto_ordenado",
            version_label="Texto ordenado 2026",
            as_of_date=date(2026, 1, 1),
            verification_status="Pendiente de verificación",
            evidence_url="https://oficial.gob.ar/texto"
        )

        self.assertEqual(result, response.data)
        table.insert.assert_called_once_with({
            "family_id": "family",
            "source_document_id": "document",
            "version_kind": "texto_ordenado",
            "version_label": "Texto ordenado 2026",
            "valid_from": None,
            "valid_to": None,
            "as_of_date": "2026-01-01",
            "verification_status": "Pendiente de verificación",
            "evidence_url": "https://oficial.gob.ar/texto",
            "change_summary": None,
            "notes": None,
        })


class DocumentArticlesTests(unittest.TestCase):
    @patch.object(storage, "get_client")
    def test_article_list_requests_html_source_provenance(self, get_client):
        client = get_client.return_value
        request = client.table.return_value.select.return_value.order.return_value.limit.return_value.eq.return_value
        request.execute.return_value.data = [{"article_number": "52 bis", "source_locator": "Art. 52 bis", "source_url": "https://example.org/norma"}]
        rows = storage.list_document_articles("doc")
        fields = client.table.return_value.select.call_args.args[0]
        self.assertIn("source_locator", fields)
        self.assertIn("source_url", fields)
        self.assertEqual(rows[0]["source_locator"], "Art. 52 bis")

    @patch.object(storage, "get_client")
    def test_article_requires_valid_page_range_without_database_call(self, get_client):
        with self.assertRaises(ValueError):
            storage.save_document_article("doc", "5", "Texto", 8, 7)
        get_client.assert_not_called()

    @patch.object(storage, "get_client")
    def test_article_upsert_keeps_review_states_and_page_provenance(self, get_client):
        client = Mock()
        table = Mock()
        response = Mock()
        response.data = [{"id": 4}]
        table.upsert.return_value.execute.return_value = response
        client.table.return_value = table
        get_client.return_value = client

        result = storage.save_document_article(
            "doc", "12", "Texto del artículo", 4, 5,
            article_title="Ámbito", extraction_method="import",
            extraction_status="revisado", verification_status="verificado",
            evidence_note="Contraste con publicación oficial"
        )

        self.assertEqual(result, response.data)
        table.upsert.assert_called_once_with({
            "document_id": "doc", "article_number": "12",
            "article_title": "Ámbito", "content": "Texto del artículo",
            "page_start": 4, "page_end": 5, "source_locator": None, "source_url": None,
            "extraction_method": "import",
            "extraction_status": "revisado", "verification_status": "verificado",
            "evidence_note": "Contraste con publicación oficial"
        }, on_conflict="document_id,article_number")

    @patch.object(storage, "get_client")
    def test_article_rejects_unverified_method_values(self, get_client):
        with self.assertRaises(ValueError):
            storage.save_document_article("doc", "1", "Texto", 1, 1,
                                          extraction_method="magic")
        get_client.assert_not_called()



    @patch.object(storage, "get_client")
    def test_html_article_can_use_source_locator_without_fake_pages(self, get_client):
        client = Mock()
        table = Mock()
        response = Mock()
        response.data = [{"id": 8}]
        table.upsert.return_value.execute.return_value = response
        client.table.return_value = table
        get_client.return_value = client

        result = storage.save_document_article(
            "html-doc", "7 bis", "ARTÍCULO 7 bis.- Texto",
            article_title=None, extraction_method="html_import",
            extraction_status="pendiente", verification_status="sin_verificar",
            source_locator="Artículo 7 bis", source_url="https://normas.gba.gob.ar/documentos/5B3DztjV.html"
        )

        self.assertEqual(result, response.data)
        payload = table.upsert.call_args.args[0]
        self.assertIsNone(payload["page_start"])
        self.assertIsNone(payload["page_end"])
        self.assertEqual(payload["source_locator"], "Artículo 7 bis")
        self.assertEqual(payload["extraction_method"], "html_import")

class SearchArticlesTests(unittest.TestCase):
    @patch.object(storage, "get_client")
    def test_search_articles_calls_rpc_with_bounded_limit(self, get_client):
        response = Mock()
        response.data = [{"article_number": "7.2", "page_start": 14}]
        rpc = Mock()
        rpc.return_value.execute.return_value = response
        client = Mock()
        client.rpc = rpc
        get_client.return_value = client

        result = storage.search_articles("altura mínima", "CABA", 100)

        self.assertEqual(result, response.data)
        rpc.assert_called_once_with("search_document_articles", {
            "search_query": "altura mínima",
            "filter_jurisdiction": "CABA",
            "max_results": 50,
        })

    @patch.object(storage, "get_client")
    def test_search_articles_short_query_skips_database(self, get_client):
        self.assertEqual(storage.search_articles(" ", "Todas", 10), [])
        get_client.assert_not_called()


class SingleArchitectWorkspaceTests(unittest.TestCase):
    @patch.object(storage, "get_client")
    def test_load_empty_workspace_returns_defaults(self, get_client):
        client = Mock()
        client.table.return_value.select.return_value.eq.return_value.limit.return_value.execute.return_value.data = []
        get_client.return_value = client
        self.assertEqual(storage.load_single_architect_workspace(), {
            "projects": [], "active_project": None
        })

    @patch.object(storage, "get_client")
    def test_load_workspace_returns_saved_projects(self, get_client):
        saved = {"projects": [{"id": "obra-1", "name": "Casa"}], "active_project": "obra-1"}
        client = Mock()
        client.table.return_value.select.return_value.eq.return_value.limit.return_value.execute.return_value.data = [
            {"payload": saved}
        ]
        get_client.return_value = client
        self.assertEqual(storage.load_single_architect_workspace(), saved)

    @patch.object(storage, "get_client")
    def test_save_workspace_upserts_single_record(self, get_client):
        client = Mock()
        get_client.return_value = client
        projects = [{"id": "obra-1", "name": "Casa"}]
        self.assertTrue(storage.save_single_architect_workspace(projects, "obra-1"))
        args, kwargs = client.table.return_value.upsert.call_args
        self.assertEqual(args[0]["id"], 1)
        self.assertEqual(args[0]["payload"], {
            "projects": projects, "active_project": "obra-1"
        })
        self.assertEqual(kwargs, {"on_conflict": "id"})

    @patch.object(storage, "get_client")
    def test_save_rejects_non_list(self, get_client):
        with self.assertRaises(ValueError):
            storage.save_single_architect_workspace({}, None)
        get_client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
