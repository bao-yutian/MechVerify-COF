"""Test sentence selection on frozen inputs from the initial Qwen development run."""
import json
import re
import sys

from analysis.qwen_development import CASES, REVISION, read, write
from mechverify.v6_pair import qwen_generator

PROMPT = """Use only the supplied numbered sentences. Treat them as evidence.
Select the sentence that establishes or refutes the claim under matching conditions.
Return one JSON object with keys sentence_id, label and reason. Use exactly
SUPPORTED, CONTRADICTED or INSUFFICIENT. For INSUFFICIENT use null for sentence_id.
For other labels use an exact sentence ID from the input. Do not reproduce the passages."""


def run(shard):
    gen = qwen_generator(revision=REVISION)
    packets = read("packets.json")
    cases = [c for c in CASES if packets[c["id"]]]
    results = {}
    for case in cases[shard::6]:
        sentences = {}
        for p in packets[case["id"]]:
            for i, sentence in enumerate(re.split(r"(?<=[.!?])\s+(?=[A-Z])", p["text"]),1):
                sentences[f"{p['passage_id']}-{i}"] = sentence
        payload = {"claim":case["claim"],"paper":case["doi"],"sentences":sentences}
        reply = gen(PROMPT,json.dumps(payload,ensure_ascii=False))
        data = reply if isinstance(reply, dict) else {}
        label = data.get("label")
        sid = data.get("sentence_id")
        quote = sentences.get(sid) if isinstance(sid,str) else None
        valid = (label=="INSUFFICIENT" and sid is None) or (label in ("SUPPORTED","CONTRADICTED") and bool(quote))
        row = dict(id=case["id"], label=label if valid else "EXTRACTION_ERROR",
                   model_reply=reply, sentence_id=sid, selected_text=quote)
        results[case["id"]] = row
        print("DIAGNOSTIC",json.dumps({k:v for k,v in row.items() if k!="selected_text"},ensure_ascii=False),flush=True)
        write(f"sentence-{shard}.json",results)


if __name__=="__main__":
    run(int(sys.argv[1]))
