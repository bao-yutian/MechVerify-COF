"""V7 literature-scout tests using local synthetic API records, no network."""
import unittest
from unittest.mock import patch
from mechverify.v7_scout import reconstruct_abstract, keywords, rank_record, work_to_record, search_openalex


class TestLiteratureScout(unittest.TestCase):
    def test_reconstruct_abstract_preserves_word_order(self):
        inv = {"Ball": [0], "milling": [1], "accelerates": [2], "reactions": [3]}
        self.assertEqual(reconstruct_abstract(inv), "Ball milling accelerates reactions")
        self.assertIsNone(reconstruct_abstract(None))

    def test_work_record_without_abstract_is_metadata_only(self):
        row = work_to_record({
            "display_name": "Mechanochemistry and synthesis",
            "id": "https://openalex.org/W123",
            "doi": "https://doi.org/10.1234/test",
            "publication_year": 2025,
            "open_access": {"is_oa": False},
            "primary_location": {"source": {"display_name": "Example Journal"}},
        })
        self.assertEqual(row["reading_level"], "METADATA_ONLY")
        self.assertFalse(row["full_text_read"])
        self.assertEqual(row["journal"], "Example Journal")

    def test_abstract_available_does_not_claim_full_text_read(self):
        row = work_to_record({
            "display_name": "Mechanochemical COF synthesis",
            "abstract_inverted_index": {"Catalytic": [0], "reaction": [1]},
            "best_oa_location": {"landing_page_url": "https://example.org/oa", "pdf_url": "https://example.org/paper.pdf"},
            "open_access": {"is_oa": True},
        })
        self.assertEqual(row["reading_level"], "ABSTRACT_ONLY")
        self.assertFalse(row["full_text_read"])
        self.assertEqual(row["oa_pdf_url"], "https://example.org/paper.pdf")

    def test_ranking_is_explainable(self):
        record={"title":"Mechanochemistry of COF synthesis", "abstract":"COF ball milling chemistry",
                "is_open_access":False, "year":2025}
        ranked=rank_record(record,"COF ball milling")
        self.assertEqual(ranked["relevance_score"],9)
        self.assertTrue(any("Title matches" in r for r in ranked["recommendation_reasons"]))

    def test_blank_query_rejected_without_network(self):
        with self.assertRaises(ValueError):
            search_openalex(" ")

    def test_request_builds_encoded_query_and_returns_results(self):
        from unittest.mock import MagicMock
        import json
        payload={"results":[
            {"id":"https://openalex.org/W1", "display_name":"Milling COFs",
             "publication_year":2024, "abstract_inverted_index":{"Powder":[0],"milling":[1]}},
            {"id":"https://openalex.org/W1", "display_name":"Milling COFs",
             "publication_year":2024}
        ]}
        from io import BytesIO
        class Resp:
            def __enter__(self): return BytesIO(json.dumps(payload).encode())
            def __exit__(self,*args): pass
        with patch("mechverify.v7_scout.urlopen",return_value=Resp()) as mock_url:
            report=search_openalex("milling COFs",limit=5,since_year=2022)
        self.assertEqual(report["count"],1)
        self.assertEqual(report["papers"][0]["reading_level"],"ABSTRACT_ONLY")
        self.assertIn("from_publication_date%3A2022",mock_url.call_args.args[0].full_url)

    def test_oversized_page_rejected(self):
        with self.assertRaises(ValueError):
            search_openalex("COF",limit=100)


if __name__=="__main__":
    unittest.main()
