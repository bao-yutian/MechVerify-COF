import unittest
from mechverify.bet_catalyst import CLAIM, TABLE, compare_table


class TestCatalystLookup(unittest.TestCase):
    def test_matching_column_and_material(self):
        for claim, expected in [(CLAIM,'CONTRADICTED'),(CLAIM.replace('757','1097'),'SUPPORTED'),
                                (CLAIM.replace('scandium triflate','acetic acid'),'SUPPORTED'),
                                (CLAIM.replace('COF-LZU1','TbBd-COF').replace('757','799'),'SUPPORTED'),
                                (CLAIM.replace('scandium triflate','formic acid'),'INSUFFICIENT')]:
            self.assertEqual(compare_table(claim)['condition_check']['label'],expected)

    def test_uses_input_table(self):
        result=compare_table(table=[('COF-LZU1','Sc(OTf)3',757)])
        self.assertEqual(result['condition_check']['label'],'SUPPORTED')

    def test_same_evidence_for_model(self):
        import json
        def model(prompt, user):
            self.payload=json.loads(user)
            return {'label':'SUPPORTED'}
        result=compare_table(generate=model)
        self.assertEqual(self.payload['passages'][0]['text'],result['supplied_table'])
        self.assertNotIn('condition_check',self.payload)
        self.assertNotEqual(result['qwen']['label'],result['condition_check']['label'])
