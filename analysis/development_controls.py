"""Reproduce non-model controls for the two development collections."""
import json
from collections import Counter
from pathlib import Path
from mechverify.core import load_json
from mechverify.evaluation import metrics
from mechverify.v5 import evaluate

def main():
    data=load_json('benchmark_candidates.json')['cases']
    result=evaluate(load_json('cases.json'),load_json('evidence.json'))
    report={'scope':'Development diagnostics; provisional labels; no model inference.',
            'legacy_v5':result['summary'], 'candidate_papers':len({c['doi'] for c in data}),
            'candidate_labels':dict(Counter(c['label'] for c in data)),
            'always_supported':metrics([dict(id=c['id'],gold_label=c['label']) for c in data],
                                       {c['id']:'SUPPORTED' for c in data})}
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    main()
