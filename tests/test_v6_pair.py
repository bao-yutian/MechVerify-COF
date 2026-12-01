"""V6 provenance, refusal and comparison tests. Mocked extractions; no LLM inference."""
import copy
import unittest

from mechverify.v6_pair import example_inputs, run_hybrid, verify_pair, validate_extraction


class TestV6(unittest.TestCase):
    def setUp(self):
        self.c, self.e, self.cd, self.ed = example_inputs()

    def test_numeric_contradiction_cites_exact_source(self):
        out = verify_pair(self.c, self.e, self.cd, self.ed, "test_fragment")
        self.assertEqual(out["label"], "CONTRADICTED")
        citation = out["evidence"]
        self.assertEqual(citation["source_id"], "test_fragment")
        self.assertEqual(self.e[citation["start"]:citation["end"]], citation["quote"])
        self.assertIn("850 m2/g", citation["quote"])

    def test_correct_numeric_claim_supported(self):
        d = copy.deepcopy(self.cd)
        claim = self.c.replace("150 m2/g", "850 m2/g")
        d["result"] = copy.deepcopy(self.ed["result"])
        out = verify_pair(claim, self.e, d, self.ed)
        self.assertEqual(out["label"], "SUPPORTED")

    def test_same_material_different_route_is_insufficient(self):
        claim = self.c.replace("COP-to-COF", "de novo")
        d = copy.deepcopy(self.cd)
        d["method"] = {"value": "de novo", "quote": "de novo"}
        self.assertEqual(verify_pair(claim, self.e, d, self.ed)["label"], "INSUFFICIENT")

    def test_missing_claim_method_not_treated_as_match(self):
        claim = self.c.replace("synthesized via the COP-to-COF route, ", "")
        d = copy.deepcopy(self.cd)
        d["method"] = None
        self.assertEqual(verify_pair(claim, self.e, d, self.ed)["label"], "INSUFFICIENT")

    def test_nonexistent_citation_is_rejected(self):
        d = copy.deepcopy(self.ed)
        d["source_quote"] = "The paper proves 150 m2/g."
        result = verify_pair(self.c, self.e, self.cd, d)
        self.assertEqual(result["label"], "EXTRACTION_ERROR")
        self.assertIsNone(result["evidence"])

    def test_hallucinated_evidence_number_is_rejected(self):
        d = copy.deepcopy(self.ed)
        d["result"]["value"] = 150
        self.assertEqual(verify_pair(self.c, self.e, self.cd, d)["label"], "EXTRACTION_ERROR")

    def test_wrong_property_is_rejected(self):
        d = copy.deepcopy(self.ed)
        d["property"]["value"] = "crystallinity"
        self.assertEqual(verify_pair(self.c, self.e, self.cd, d)["label"], "EXTRACTION_ERROR")

    def test_different_material_abstains(self):
        claim = self.c.replace("TFPPy-PDA", "COF-1")
        d = copy.deepcopy(self.cd)
        d["material"] = {"value": "COF-1", "quote": "COF-1"}
        self.assertEqual(verify_pair(claim, self.e, d, self.ed)["label"], "INSUFFICIENT")

    def test_qualitative_contradiction(self):
        e = "For COF-1 milled at 25 Hz, crystallinity was unchanged."
        c = "For COF-1 milled at 25 Hz, crystallinity increased."
        d = {"material":{"value":"COF-1","quote":"COF-1"},
             "property":{"value":"crystallinity","quote":"crystallinity"},
             "method":None,"frequency_hz":{"value":25,"quote":"25 Hz"},
             "result":{"type":"qualitative","value":"increase","quote":"increased"}}
        de = copy.deepcopy(d)
        de["result"]={"type":"qualitative","value":"unchanged","quote":"unchanged"}
        de["source_quote"] = e
        self.assertEqual(verify_pair(c, e, d, de)["label"], "CONTRADICTED")

    def test_missing_frequency_fails_closed(self):
        c = "For COF-1 milled at 25 Hz, crystallinity increased."
        d = {"material":{"value":"COF-1","quote":"COF-1"},
             "property":{"value":"crystallinity","quote":"crystallinity"},
             "method":None,"frequency_hz":None,
             "result":{"type":"qualitative","value":"increase","quote":"increased"}}
        _, error = validate_extraction(c, d, evidence=False)
        self.assertIn("frequency", error)

    def test_upper_bound_not_exclusive(self):
        c = "For COF-1 at 25 Hz, completion occurred in 5 min."
        e = "For COF-1 at 25 Hz, completion occurred within 45 min."
        template = {"material":{"value":"COF-1","quote":"COF-1"},
                    "property":{"value":"completion","quote":"completion"},
                    "method":None,"frequency_hz":{"value":25,"quote":"25 Hz"},
                    "result":{"type":"numeric","value":5,"unit":"min","quote":"5 min"}}
        ce = copy.deepcopy(template)
        ee = copy.deepcopy(template)
        ee["result"] = {"type":"numeric","value":45,"unit":"min","quote":"within 45 min"}
        ee["source_quote"] = e
        self.assertEqual(verify_pair(c, e, ce, ee)["label"], "INSUFFICIENT")

    def test_separate_calls_only(self):
        calls=[]
        def fake_extractor(text, kind):
            calls.append((text, kind))
            return self.cd if kind == "claim" else self.ed
        res=run_hybrid(self.c,self.e,fake_extractor)
        self.assertEqual(res["label"],"CONTRADICTED")
        self.assertEqual(calls,[(self.c,"claim"),(self.e,"evidence")])


class TestUnsupportedConditions(unittest.TestCase):
    def test_pressure_conditions_abstain(self):
        c,e,cd,ed=example_inputs()
        c=c.replace("150 m2/g", "150 m2/g at 100 MPa")
        self.assertEqual(verify_pair(c,e,cd,ed)["label"],"INSUFFICIENT")

    def test_approximate_surface_area_tolerance_abstain(self):
        c,e,cd,ed=example_inputs()
        c=c.replace("150 m2/g", "845 m2/g")
        cd=copy.deepcopy(cd)
        cd["result"]["value"]=845
        cd["result"]["quote"]="845 m2/g"
        ed=copy.deepcopy(ed)
        ed["result"]["quote"]="approximately 850 m2/g"
        self.assertEqual(verify_pair(c,e,cd,ed)["label"],"INSUFFICIENT")


if __name__ == "__main__":
    unittest.main()
