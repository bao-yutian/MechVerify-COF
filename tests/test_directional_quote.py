import unittest
import json
from pathlib import Path

from mechverify.comparison import audit_directional_reply, check_directional_quote, judge_evidence_first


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

    def test_replay_real_outputs(self):
        path = Path(__file__).resolve().parents[1] / "results" / "doebner_pair_replay.json"
        data = json.loads(path.read_text())
        aim, measurement = [audit_directional_reply(data["claim"], p["passage"], p["model_reply"])
                            for p in data["packets"]]
        self.assertEqual(aim["direction_check"], "STUDY_AIM_WITHOUT_DIRECTION")
        self.assertEqual(measurement["citation_check"], "MISSING_OR_INVALID_QUOTE")
        self.assertFalse(measurement["numeric_direction"]["label_agrees"])
        self.assertEqual(measurement["numeric_direction"]["implied_label"], "CONTRADICTED")

    def test_counterfactual_and_material_control(self):
        claim = "Doebner conversion of COF-A increased its optical band gap."
        passage = "After Doebner conversion of COF-A to COF-B, the optical band gap changed from 1.7 eV to 2.07 eV."
        reply = {"label": "SUPPORTED", "quote": passage}
        self.assertTrue(audit_directional_reply(claim, passage, reply)["numeric_direction"]["label_agrees"])
        self.assertNotIn("numeric_direction", audit_directional_reply(claim.replace("COF-A", "COF-X"), passage, reply))
