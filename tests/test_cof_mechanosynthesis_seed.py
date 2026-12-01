"""Consistency checks for COF mechanosynthesis literature-annotation seed.

These tests validate record integrity, NOT the scientific correctness of claims.
Domain review and full-text/SI verification remain necessary.
"""
import json
import unittest
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def read(path):
    return json.loads((ROOT/path).read_text(encoding="utf-8"))

class TestCofMechanosynthesisSeed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed=read("data/cof_mechanosynthesis_benchmark_seed_v1.json")
        cls.previous=read("data/papers.json")

    def test_exactly_five_papers_ten_claims(self):
        self.assertEqual(len(self.seed["papers"]),5)
        self.assertEqual(len(self.seed["claims"]),10)
        self.assertEqual(len({x["id"] for x in self.seed["claims"]}),10)

    def test_two_claims_per_new_paper(self):
        counts=Counter(x["paper_id"] for x in self.seed["claims"])
        self.assertEqual(set(counts),{p["id"] for p in self.seed["papers"]})
        self.assertTrue(all(count==2 for count in counts.values()))

    def test_papers_not_existing_development_set(self):
        prior_dois={p["doi"].lower() for p in self.previous}
        current_dois={p["doi"].lower() for p in self.seed["papers"]}
        self.assertFalse(current_dois & prior_dois)
        self.assertEqual(len(current_dois),5)

    def test_evidence_locations_are_traceable(self):
        paper_ids={p["id"] for p in self.seed["papers"]}
        for p in self.seed["papers"]:
            self.assertTrue(p["doi"] and p["source_used_url"].startswith("https://"))
            self.assertTrue(p["access_reviewed"] and p["source_limitations"])
        for c in self.seed["claims"]:
            self.assertIn(c["paper_id"],paper_ids)
            self.assertTrue(c["source_locator"] and c["anchor"] and c["evidence_paraphrase"])
            self.assertLessEqual(len(c["anchor"].split()),17)
            self.assertTrue(c["claim"] and c["conditions"])

    def test_not_misrepresented_as_blind_gold_labels(self):
        self.assertEqual(self.seed["dataset_role"],"candidate_evidence_annotation_not_a_blind_test")
        for c in self.seed["claims"]:
            self.assertEqual(c["annotation_status"],"PENDING_DOMAIN_REVIEW")
            self.assertEqual(c["provisional_label"],"SUPPORTED")
            self.assertTrue(c["future_error_probe"])
        self.assertIn("holdout_warning",self.seed["annotation_policy"])

    def test_explicit_method_boundary(self):
        c=next(c for c in self.seed["claims"] if c["id"]=="P05-C02")
        self.assertEqual(c["conditions"]["process"],"post_synthetic_Doebner_modification")
        self.assertIn("separate step", c["claim"])
        c=next(c for c in self.seed["claims"] if c["id"]=="P04-C02")
        self.assertIn("not_bulk_COF_synthesis",c["conditions"]["experiment"])

if __name__=="__main__":
    unittest.main()
