import io
import json
import unittest
from collections import Counter
from pathlib import Path

from mechverify.comparison import compare, summarize
from mechverify.paper import get_paper, passages, retrieve
from mechverify.v6_pair import example_inputs, verify_pair


class PaperAuditTests(unittest.TestCase):
    def test_abstract_landing_and_repository_copy(self):
        landing=b'<h2>Abstract</h2><p>A claim about porosity.</p>'
        body=b'<h2>Results</h2><p>Area increased.</p><h2>References</h2><p>Different material.</p>'
        def fetch(url):
            if 'api.openalex' in url:
                return url,json.dumps(dict(display_name='Paper',best_oa_location=dict(landing_page_url='https://archive.edu/work'))).encode()
            return url,body if 'archive.edu' in url else landing
        rows,_=get_paper('10.1234/example',fetch)
        self.assertEqual([(r['level'],r['section']) for r in rows],[('BODY_TEXT','Results')])
        self.assertEqual(retrieve('area',rows)[0]['text'],'Area increased.')
        self.assertFalse(retrieve('crystallinity',rows))

    def test_abstract_and_block_page(self):
        self.assertFalse(passages(b'<title>Access denied</title>', 'example'))
        rows,_=get_paper('https://journal.edu/p',lambda u:(u,b'<h2>Abstract</h2><p>A.</p>'))
        self.assertEqual(rows[0]['level'],'ABSTRACT_ONLY')

    def test_failed_judgments_preserve_output_without_rerunning_c_or_d(self):
        outputs = iter([{"label": "UNCERTAIN"}, {"parse_error": "invalid", "raw_model_response": "Free text"}])
        result = compare("test", "demo", [{"passage_id": "p1", "text": "Evidence"}],
                         lambda *_: next(outputs))
        self.assertEqual(result["A"]["parsed_model_response"], {"label": "UNCERTAIN"})
        self.assertEqual(result["B"]["raw_model_response"], "Free text")
        for arm in "ABCD":
            self.assertEqual(result[arm]["label"], "EXTRACTION_ERROR")
        self.assertEqual(result["B"], result["D"])

    def test_external_supported_label_is_not_a_valid_judgment(self):
        # Abbreviated reproduction of the Doebner development run.
        raw = "**JSON:**\\n\\n```json\\n{\"reason\":\"Conductivity increased.\"}\\n```\\n\\n**Label:** SUPPORTED"
        out = compare("Doebner conversion increased the optical band gap.", "demo",
                      [{"passage_id": "p1", "text": "Iodine doping increased conductivity."}],
                      lambda *_: {"parse_error": "invalid JSON", "raw_model_response": raw})
        self.assertEqual(out["B"]["label"], "EXTRACTION_ERROR")
        self.assertEqual(out["B"]["raw_model_response"], raw)

    def test_result_subsection_retains_parent_and_stops_at_references(self):
        html = b"<h2>Results</h2><h3>Optical properties</h3><p>Measured gap.</p><h2>References</h2><p>Other work.</p>"
        rows = passages(html, "example")
        self.assertEqual([(r["section"], r["text"]) for r in rows],
                         [("Results > Optical properties", "Measured gap.")])

    def test_additional_open_location(self):
        def fetch(url):
            if "api.openalex" in url:
                work = {"display_name": "Paper", "locations": [
                    {"is_oa": True, "landing_page_url": "https://archive.edu/full"}]}
                return url, json.dumps(work).encode()
            if url.endswith("/full"):
                return url, b"<h2>Results</h2><p>Reported values.</p>"
            raise OSError()
        rows, _ = get_paper("10.1234/example", fetch)
        self.assertEqual(rows[0]["url"], "https://archive.edu/full")

    def test_dead_link(self):
        def missing(url): raise OSError()
        rows,attempts=get_paper('10.1234/example',missing)
        self.assertFalse(rows)
        self.assertEqual(len(attempts),2)

    def test_pdf_text_locator(self):
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, NameObject, DictionaryObject
        writer=PdfWriter()
        page=writer.add_blank_page(300,300)
        page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({
            NameObject('/F1'):DictionaryObject({NameObject('/Type'):NameObject('/Font'),
            NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})})})
        content=DecodedStreamObject()
        content.set_data(b'BT /F1 12 Tf 10 200 Td (framework porosity) Tj ET')
        page[NameObject('/Contents')]=writer._add_object(content)
        stream=io.BytesIO()
        writer.write(stream)
        rows=passages(stream.getvalue(),'https://example.edu/a.pdf')
        self.assertEqual((rows[0]['page'],rows[0]['text']),(1,'framework porosity'))

    def test_paired_judgments_and_provenance(self):
        c,e,cd,ed=example_inputs()
        row=dict(text=e,url='https://example.edu/a',section='Results',level='BODY_TEXT',passage_id='p1')
        seq=iter([dict(label='INSUFFICIENT'),dict(label='SUPPORTED',passage_id='p1',quote=e),cd,ed])
        out=compare(c,'demo',[row],lambda *_:next(seq))
        self.assertEqual([out[k]['label'] for k in 'ABCD'],['INSUFFICIENT','SUPPORTED','SUPPORTED','CONTRADICTED'])
        self.assertEqual(out['D']['evidence']['section'],'Results')

    def test_fabricated_quote_is_technical_failure(self):
        res=compare('claim','demo',[dict(passage_id='p1',text='observed')],lambda *_:dict(label='SUPPORTED',passage_id='p1',quote='invented'))
        self.assertEqual(res['C']['label'],'EXTRACTION_ERROR')
        case=dict(id='id',label='SUPPORTED',error_category='number')
        scores=summarize([case],{'id':res})
        self.assertEqual(scores['D']['coverage'],0)
        self.assertEqual(scores['D']['accuracy'],0)

    def test_balanced_development_and_reserved_dois(self):
        root=Path(__file__).resolve().parents[1]/'data'
        data=json.loads((root/'benchmark_candidates.json').read_text())
        cases=data['cases']
        self.assertEqual(len({c['id'] for c in cases}),36)
        self.assertEqual(Counter(c['label'] for c in cases),dict(SUPPORTED=12,CONTRADICTED=12,INSUFFICIENT=12))
        used={c['doi'].lower() for c in cases+json.loads((root/'papers.json').read_text())}
        self.assertFalse(used & {x.lower() for x in data['reserved_test_dois']})
        self.assertTrue(all(c['review_status']=='PENDING_DOMAIN_REVIEW' for c in cases))

    def test_unquoted_upper_bound(self):
        def data(n,source=None):
            return dict(material=dict(value='COF-1',quote='COF-1'),property=dict(value='completion',quote='completion'),
                        result=dict(type='numeric',value=n,unit='min',quote=f'{n} min'),source_quote=source)
        e='COF-1 completion within 45 min.'
        for c,n,want in [('COF-1 completion in 5 min.',5,'INSUFFICIENT'),
                         ('COF-1 completion within 60 min.',60,'SUPPORTED'),
                         ('COF-1 completion within 5 min.',5,'INSUFFICIENT')]:
            self.assertEqual(verify_pair(c,e,data(n),data(45,e))['label'],want)

    def test_truncated_number(self):
        c,e,cd,ed=example_inputs()
        ed["result"].update(value=50,quote="50 m2/g")
        self.assertEqual(verify_pair(c,e,cd,ed)["label"],"EXTRACTION_ERROR")

    def test_minute_conditions_on_area(self):
        c,e,cd,ed=example_inputs()
        self.assertEqual(verify_pair(c+' After 5 minutes.',e,cd,ed)['label'],'INSUFFICIENT')
