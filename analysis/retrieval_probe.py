"""Probe the two development papers with earlier empty evidence packets."""
import json
from pathlib import Path
from mechverify.paper import get_paper, retrieve

if __name__ == "__main__":
    cases = json.loads(Path("data/benchmark_candidates.json").read_text())["cases"]
    for doi in ("10.1016/j.chempr.2021.04.012", "10.1039/D5GC01728A"):
        rows, attempts = get_paper(doi)
        counts = {case["id"]: len(retrieve(case["claim"], rows))
                  for case in cases if case["doi"] == doi}
        print("RETRIEVAL_PROBE", json.dumps(dict(doi=doi, attempts=attempts, packets=counts,
              sources=sorted({(r["url"], r["level"], r.get("version", "")) for r in rows}),
              pages=sorted({r["page"] for r in rows if "page" in r}))), flush=True)
