import unittest
from mechverify.measurements import GAP_DOI, audit_measurement
from mechverify.bet_catalyst import CLAIM, DOI


class CuratedMeasurementTests(unittest.TestCase):
    def test_material_route_and_paper_scope(self):
        claim = "Doebner conversion of 2TTN-COF2 increased its optical band gap."
        for text, expected in [(claim, "CONTRADICTED"), (claim.replace("increased", "decreased"), "SUPPORTED"),
                               (claim.replace("2TTN", "3TTN"), "NOT_IMPLEMENTED"),
                               (claim.replace("Doebner", "Milling"), "NOT_IMPLEMENTED")]:
            self.assertEqual(audit_measurement("https://doi.org/" + GAP_DOI, text)["label"], expected)
        self.assertEqual(audit_measurement(DOI, claim)["label"], "NOT_IMPLEMENTED")
        self.assertEqual(audit_measurement(DOI, CLAIM)["label"], "CONTRADICTED")
