import unittest
from unittest.mock import patch, Mock
from normative_assistant import consult, interpret, retrieve, complete, AssistantError

class AssistantTests(unittest.TestCase):
    @patch("normative_assistant.requests.post")
    def test_gemini_transport(self, post):
        response = Mock(ok=True, status_code=200)
        response.json.return_value = {"choices":[{"message":{"content":"{}"}}]}
        post.return_value = response
        self.assertEqual(complete([{"role":"user","content":"test"}], "fake-key", json_mode=True), "{}")
        args, kwargs = post.call_args
        self.assertIn("generativelanguage.googleapis.com", args[0])
        self.assertEqual(kwargs["json"]["model"], "gemini-3.5-flash-lite")
        self.assertEqual(kwargs["json"]["response_format"], {"type":"json_object"})
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer fake-key")

    def test_missing_jurisdiction_does_not_search(self):
        def llm(*args):
            return '{"jurisdiction":null,"searches":["altura"],"clarification":"¿En qué jurisdicción?"}'
        result = consult("¿Qué altura puedo construir?", [], "key", lambda *args: self.fail("no debe buscar"), llm=llm)
        self.assertEqual(result["sources"], [])
        self.assertIn("jurisdicción", result["answer"])

    def test_parcel_context_is_separate_from_normative_evidence(self):
        from normative_assistant import answer
        captured = {}
        def llm(messages, *args):
            captured["system"] = messages[0]["content"]
            captured["user"] = messages[-1]["content"]
            return "La altura requiere verificar la unidad aplicable [1]."
        result = answer(
            "¿Qué altura puedo construir?",
            [],
            {"jurisdiction": "CABA", "searches": ["altura"], "clarification": None},
            [{"article_number": "6.2", "content": "Unidades de edificabilidad", "source_url": "https://buenosaires.gob.ar/codigo"}],
            "key",
            llm=llm,
            parcel_context={
                "status": "located", "smp": "015-022-009",
                "urbanism": {"status": "partial", "records": {"buildability": {"unidad": "USAA"}}},
            },
        )
        self.assertIn("015-022-009", captured["user"])
        self.assertIn("ambiente QA", captured["user"])
        self.assertIn("no reemplazan la norma", captured["system"])
        self.assertIn("[1]", result)

    def test_retrieval_deduplicates(self):
        plan = {"searches":["altura","edificabilidad"],"jurisdiction":"CABA"}
        rows = retrieve(plan, lambda *args: [{"id":"a"},{"id":"b"}])
        self.assertEqual(len(rows), 2)


    def test_official_search_is_used_when_local_library_has_no_match(self):
        from normative_assistant import consult
        calls = []
        def online(query, jurisdiction, limit):
            calls.append((query, jurisdiction, limit))
            return {"results": [{
                "title": "Código Urbanístico",
                "url": "https://buenosaires.gob.ar/codigo",
                "jurisdiction": "CABA",
                "content_type": "HTML",
                "excerpt": "Texto oficial sobre altura máxima."
            }]}
        def llm(messages, *args):
            if "Evidencia normativa:" in messages[-1]["content"]:
                return "La norma establece el criterio [1]."
            return '{"jurisdiction":"CABA","searches":["altura máxima edificable"],"clarification":null}'
        result = consult("altura en CABA", [], "key", lambda *args: [], llm=llm, online_search=online)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["sources"][0]["source_kind"], "online")
        self.assertEqual(result["sources"][0]["source_url"], "https://buenosaires.gob.ar/codigo")
        self.assertIn("[1]", result["answer"])

    def test_caba_height_uses_direct_official_fallback_when_search_fails(self):
        calls = []
        def llm(messages, *args):
            calls.append(messages)
            if len(calls) == 1:
                return '{"jurisdiction":"CABA","searches":["altura máxima edificable"],"clarification":null}'
            return "Las alturas dependen de la unidad [1]."
        result = consult("qué altura puedo construir acá", [], "key", lambda *args: [], llm=llm, online_search=lambda *args: {"results": []})
        self.assertEqual(result["sources"][0]["article_number"], "6.2")
        self.assertIn("buenosaires.gob.ar", result["sources"][0]["source_url"])
        self.assertIn("verificar", calls[1][0]["content"])

    def test_caba_height_has_curated_fallback_when_search_engines_fail(self):
        calls = []
        def llm(messages, *args):
            calls.append(messages)
            if "Evidencia normativa:" in messages[-1]["content"]:
                return "Las alturas dependen de la unidad [1]."
            return '{"jurisdiction":"CABA","searches":["altura"],"clarification":null}'
        result = consult("altura en CABA", [], "key", lambda *args: [], llm=llm, online_search=lambda *args: {"results": []})
        self.assertEqual(len(calls), 2)
        self.assertEqual(result["sources"][0]["article_number"], "6.2")
        self.assertIn("[1]", result["answer"])

    def test_evidence_is_passed_to_model(self):
        calls = []
        def llm(messages, *args):
            calls.append(messages)
            if len(calls) == 1:
                return '{"jurisdiction":"CABA","searches":["altura"],"clarification":null}'
            return "Respuesta [1]"
        result = consult("altura en CABA", [], "key", lambda *args: [{"id":"a","article_number":"1","content":"Texto"}], llm=llm)
        self.assertEqual(result["answer"], "Respuesta [1]")
        self.assertIn("Texto", calls[1][-1]["content"])


    def test_no_evidence_response_is_jurisdiction_neutral(self):
        from normative_assistant import answer
        result = answer(
            "¿Qué puedo construir?",
            [],
            {"jurisdiction": "Provincia de Buenos Aires", "searches": ["altura máxima", "usos admitidos"], "clarification": None},
            [],
            "key",
        )
        self.assertIn("Provincia de Buenos Aires", result)
        self.assertIn("altura máxima", result)
        self.assertIn("no significa que la normativa no exista", result)
        self.assertNotIn("CABA", result)

    def test_invalid_plan_fails_closed(self):
        with self.assertRaises(AssistantError):
            interpret("consulta", [], "key", llm=lambda *args: "no es JSON")

if __name__ == "__main__":
    unittest.main()


class ConversationFallbackTests(unittest.TestCase):
    def test_neighborhood_followup_does_not_force_parcel_address(self):
        history = [
            {"role": "user", "content": "¿Qué altura máxima puedo construir en un terreno ubicado en CABA?"},
            {"role": "assistant", "content": "¿En qué barrio está?"},
        ]
        result = consult(
            "Villa Ortúzar", history, "key",
            lambda *args: [],
            llm=lambda messages, *args: ("Respuesta sobre altura [1]." if "Evidencia normativa:" in messages[-1]["content"] else '{"jurisdiction":"CABA","searches":["altura máxima"],"clarification":null}'),
            online_search=lambda *args: {"results": []},
        )
        self.assertNotIn("calle y altura", result["answer"])
        self.assertIn("altura", result["answer"].lower())
        self.assertIn("[1]", result["answer"])
        self.assertNotIn("zonificación", result["answer"])


class FreeFormQueryTests(unittest.TestCase):
    def test_terse_height_query_does_not_request_address_first(self):
        captured = {}
        def llm(messages, *args):
            captured["system"] = messages[0]["content"]
            return '{"jurisdiction":"CABA","searches":["altura máxima edificable CABA","unidad de edificabilidad","plano límite"],"clarification":null}'
        plan = interpret("altura terrenos caba", [], "key", llm=llm)
        self.assertEqual(plan["jurisdiction"], "CABA")
        self.assertIsNone(plan["clarification"])
        self.assertIn("consultas libres", captured["system"])
        self.assertIn("no pidas dirección antes", captured["system"])
