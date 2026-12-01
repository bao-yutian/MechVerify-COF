"""V5 regression and adversarial smoke tests (not independent evaluation)."""
import unittest
from mechverify.core import load_json
from mechverify.v5 import audit_one, evaluate

class TestV5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence=load_json("evidence.json")
        cls.cases=load_json("cases.json")

    def check(self, claim, paper, expected):
        result=audit_one(claim,paper,self.evidence)
        self.assertEqual(result["predicted"],expected,result)
        return result

    def test_pilot_coverage_and_disputed_H02(self):
        result=evaluate(self.cases,self.evidence)
        self.assertEqual(result["summary"]["n"],15)
        self.assertEqual(result["summary"]["coverage"],1.0)
        self.assertEqual(result["summary"]["provisional_accuracy"],0.9333)
        self.assertEqual(result["summary"]["accuracy_excluding_disputed_H02"],1.0)

    def test_completion_upper_bound(self):
        self.check("For COF-1 milled at 25 Hz, completion occurred in approximately 5 minutes.","H","INSUFFICIENT")

    def test_crystallinity_contradiction_with_new_wording(self):
        c="For COF-1, 5 to 30 Hz ball-milling significantly improved the crystallinity."
        a=self.check(c,"H","CONTRADICTED")
        self.assertEqual(a["extracted"]["value"],"increased_significantly")

    def test_route_aware_BET(self):
        self.check("For TFPPy-PDA synthesized by a COP-to-COF method, the BET area was 150 m2/g.","B","CONTRADICTED")
        self.check("For TFPPy-PDA made via de novo mechanosynthesis, BET area was 150 m2/g.","B","SUPPORTED")
        self.check("The TFPPy-PDA BET surface area was 150 m2/g.","B","INSUFFICIENT")

    def test_untested_frequency(self):
        self.check("COF-1 at an untested frequency of 60 Hz reaches full conversion in 15 minutes.","H","INSUFFICIENT")

    def test_unrecognized_material_abstains(self):
        self.check("Material Z17 at 50 Hz has activation energy 0.15 eV.","H","NOT_IMPLEMENTED")

    def test_provenance_offsets(self):
        claim="For TFPPy-PDA, the COP-to-COF route gives BET surface area 150 m2/g."
        result=self.check(claim,"B","CONTRADICTED")
        spans=result["claim_spans"]
        for key in ("system","property","value"):
            span=spans[key]
            self.assertEqual(span["text"],claim[span["start"]:span["end"]])

if __name__=="__main__":
    unittest.main()
