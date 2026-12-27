import unittest
from normative_assistant import consult, interpret, retrieve, AssistantError

class AssistantTests(unittest.TestCase):
    def test_missing_jurisdiction_does_not_search(self):
        def llm(*args):
            return '{"jurisdiction":null,"searches":["altura"],"clarification":"¿En qué jurisdicción?"}'
        result = consult("¿Qué altura puedo construir?", [], "key", lambda *args: self.fail("no debe buscar"), llm=llm)
        self.assertEqual(result["sources"], [])
        self.assertIn("jurisdicción", result["answer"])

    def test_retrieval_deduplicates(self):
        plan = {"searches":["altura","edificabilidad"],"jurisdiction":"CABA"}
        rows = retrieve(plan, lambda *args: [{"id":"a"},{"id":"b"}])
        self.assertEqual(len(rows), 2)

    def test_no_evidence_does_not_call_answer_model(self):
        calls = []
        def llm(*args):
            calls.append(1)
            return '{"jurisdiction":"CABA","searches":["altura"],"clarification":null}'
        result = consult("altura en CABA", [], "key", lambda *args: [], llm=llm)
        self.assertEqual(len(calls), 1)
        self.assertIn("No encontré", result["answer"])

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

    def test_invalid_plan_fails_closed(self):
        with self.assertRaises(AssistantError):
            interpret("consulta", [], "key", llm=lambda *args: "no es JSON")

if __name__ == "__main__":
    unittest.main()
