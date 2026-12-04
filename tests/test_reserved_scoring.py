import json
import unittest
from pathlib import Path
from analysis.score_reserved_excerpts import score


class ReviewScoringTests(unittest.TestCase):
    def test_reserved_dois_and_case_ids(self):
        data = Path(__file__).resolve().parents[1] / "data"
        dev = json.loads((data / "benchmark_candidates.json").read_text())
        inputs = json.loads((data / "reserved_excerpt_pilot.json").read_text())
        dois = {paper["doi"].lower() for paper in inputs}
        self.assertEqual(dois, {doi.lower() for doi in dev["reserved_test_dois"]})
        self.assertTrue(dois.isdisjoint(c["doi"].lower() for c in dev["cases"]))
        ids = [key for paper in inputs for key, _ in paper["cases"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_requires_independent_annotations_and_identical_packet(self):
        papers = [dict(doi="example", excerpt="A.", cases=[["sample", "A claim."]])]
        row = dict(id="sample", packet_label="SUPPORTED", reviewer="Reviewer", rationale="A.")
        report = dict(doi="example", packet={"text": "A."},
                      outputs={"sample": {arm: {"label": "SUPPORTED"} for arm in "ABCD"}})
        self.assertEqual(score(papers, [row], [report])["D"]["coverage"], 1)
        with self.assertRaises(ValueError):
            score(papers, [dict(row, packet_label="")], [report])
        with self.assertRaises(ValueError):
            score(papers, [row], [dict(report, packet={"text": "B."})])
