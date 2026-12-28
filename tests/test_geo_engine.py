"""Pure-logic tests for the Part 3 engine (standard library only)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_engine.geo_evidence import answer_question, compare_documents, detect_discrepancies  # noqa: E402
from document_processing.advanced_extractor import extract_advanced_geological_facts  # noqa: E402


def doc(doc_id, *lines):
    text = "\n".join(lines)
    return {"id": doc_id, "filename": f"d{doc_id}.pdf",
            "pages": [{"page_number": 1, "text": text}],
            "facts": extract_advanced_geological_facts(text, page_number=1)}


A = doc(1, "Borehole ID: BH-KR-001", "Depth: 125 metres", "Mineral: Limestone",
        "Formation: Karur Formation", "Latitude: 10.9601")
B = doc(2, "Borehole ID: BH-KR-001", "Depth: 140 metres", "Mineral: Gypsum", "Latitude: 10.9601")


class AssistantTests(unittest.TestCase):
    def test_answer_cites_file_and_page(self):
        result = answer_question("What is the depth?", [A])
        self.assertTrue(result["grounded"])
        self.assertEqual(result["evidence"][0]["source_text"], "Depth: 125 metres")
        self.assertEqual(result["evidence"][0]["page_number"], 1)
        self.assertIn("d1.pdf", result["answer"])

    def test_no_evidence_is_not_invented(self):
        for question in ("What is the gold grade?", "Who is the prime minister?",
                         "What is the depth of BH-ZZ-999?"):
            result = answer_question(question, [A])
            self.assertFalse(result["grounded"], question)
            self.assertEqual(result["evidence"], [])

    def test_no_documents(self):
        self.assertFalse(answer_question("What is the depth?", [])["grounded"])

    def test_borehole_question(self):
        result = answer_question("What is the depth of BH-KR-001?", [A])
        self.assertEqual([e["source_text"] for e in result["evidence"]], ["Depth: 125 metres"])

    def test_rejected_facts_are_ignored(self):
        rejected = {**A, "pages": [], "facts": [{**f, "status": "rejected"} for f in A["facts"]]}
        self.assertFalse(answer_question("What is the depth?", [rejected])["grounded"])


class DiscrepancyTests(unittest.TestCase):
    def test_conflicting_depth_across_documents(self):
        found = detect_discrepancies([A, B])
        self.assertEqual([(d["field"], d["scope"]) for d in found], [("depth", "across_documents")])
        self.assertEqual(found[0]["values"], [125.0, 140.0])
        self.assertEqual(len(found[0]["evidence"]), 2)

    def test_unit_conversion_is_not_a_conflict(self):
        feet = doc(3, "BH-KR-001", "Depth: 410.105 feet")
        self.assertEqual(detect_discrepancies([A, feet]), [])

    def test_different_boreholes_do_not_conflict(self):
        other = doc(3, "Borehole ID: BH-KR-002", "Depth: 300 metres")
        self.assertEqual(detect_discrepancies([A, other]), [])

    def test_depth_and_thickness_are_separate(self):
        self.assertEqual(detect_discrepancies(
            [doc(4, "BH-KR-001", "Depth: 125 m", "Thickness: 12 m")]), [])

    def test_within_document_coordinates(self):
        found = detect_discrepancies([doc(5, "Latitude: 10.1", "Latitude: 11.2")])
        self.assertEqual(found[0]["scope"], "within_document")

    def test_unattributable_depths_are_skipped(self):
        self.assertEqual(detect_discrepancies(
            [doc(6, "BH-AA-001", "BH-AA-002", "Depth: 10 m", "Depth: 90 m")]), [])


class ComparisonTests(unittest.TestCase):
    def test_common_and_unique_values(self):
        rows = {r["category"]: r for r in compare_documents([A, B])["categories"]}
        self.assertEqual(rows["latitude"]["common"], ["10.9601"])
        self.assertEqual(rows["mineral"]["documents"][0]["unique"], ["limestone"])
        self.assertEqual(rows["mineral"]["documents"][1]["unique"], ["gypsum"])
        self.assertEqual(rows["formation"]["documents"][1]["values"], [])


if __name__ == "__main__":
    unittest.main()
