import unittest

from mechverify.comparison import check_directional_quote, judge_evidence_first


class DirectionalQuoteTests(unittest.TestCase):
    def test_study_aim_is_not_a_measured_direction(self):
        claim = "Conversion increased the optical band gap."
        quote = "We explore the effect of the node structure (2TTN vs. 3TTN) on optical band-gaps."
        reply = {"label": "SUPPORTED", "quote": quote}
        result = judge_evidence_first(lambda *_: reply, claim, quote)
        self.assertEqual(result["direction_check"], "STUDY_AIM_WITHOUT_DIRECTION")
        self.assertEqual(result["model_reply"], reply)

    def test_a_measurement_still_needs_comparator_review(self):
        claim = "Conversion increased the optical band gap."
        for quote in ("We explore the effect on the gap and observe a decrease.",
                      "We examine the effect on the gap: from 2.07 to 1.7 eV."):
            self.assertEqual(check_directional_quote(claim, quote), "REQUIRES_REVIEW")
