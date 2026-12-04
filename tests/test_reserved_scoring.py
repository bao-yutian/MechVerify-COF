import unittest
from analysis.score_reserved_excerpts import score


class ReviewScoringTests(unittest.TestCase):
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
