"""Score frozen predictions once excerpt-relative domain annotations are complete."""
import argparse
import csv
import json
from pathlib import Path

from mechverify.comparison import summarize
from mechverify.core import LABELS


def score(papers, reviews, reports):
    cases = {key: (paper["doi"], claim) for paper in papers for key, claim in paper["cases"]}
    labels = {}
    for row in reviews:
        key = row["id"]
        if key not in cases or key in labels or row["packet_label"] not in LABELS:
            raise ValueError(f"Missing, duplicate or invalid annotation: {key}")
        if not row["reviewer"].strip() or not row["rationale"].strip():
            raise ValueError(f"Missing reviewer or evidence rationale: {key}")
        labels[key] = row["packet_label"]
    if labels.keys() != cases.keys():
        raise ValueError("Review every excerpt claim before scoring")
    runs = {}
    for report in reports:
        matching = [paper for paper in papers if paper["doi"] == report["doi"]]
        if len(matching) != 1 or report["packet"]["text"] != matching[0]["excerpt"]:
            raise ValueError("Unexpected evidence packet")
        outputs = report["outputs"]
        if set(outputs) != {key for key, _ in matching[0]["cases"]} or runs.keys() & outputs.keys():
            raise ValueError("Missing, duplicate or unrelated predictions")
        runs.update(outputs)
    scored = [dict(id=key, label=label, error_category="reserved_excerpt_pilot")
              for key, label in labels.items()]
    return summarize(scored, runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reviews", type=Path)
    parser.add_argument("reports", nargs="+", type=Path)
    args = parser.parse_args()
    inputs = json.loads(Path("data/reserved_excerpt_pilot.json").read_text())
    with args.reviews.open(newline="") as handle:
        result = score(inputs, csv.DictReader(handle), [json.loads(p.read_text()) for p in args.reports])
    print(json.dumps(result, indent=2))
