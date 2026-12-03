"""Compare frozen-input sentence selection with arm B on identical cases."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def summarize(cases, packets, baseline, rows):
    included = {case["id"]: case["label"] for case in cases if packets[case["id"]]}
    if included.keys() != rows.keys():
        raise ValueError("Sentence results must cover each nonempty packet exactly once")
    counts = Counter()
    predictions = Counter()
    for key, expected in included.items():
        row = rows[key]
        sentences = {
            f"{passage['passage_id']}-{i}": text
            for passage in packets[key]
            for i, text in enumerate(re.split(r"(?<=[.!?])\s+(?=[A-Z])", passage["text"]), 1)
        }
        selected = row.get("selected_text")
        sid = row.get("sentence_id")
        if selected and (not isinstance(sid, str) or sentences.get(sid) != selected):
            raise ValueError(f"Sentence differs from frozen input for {key}")
        predicted = row["label"]
        previous = baseline["cases"][key]["B"]
        predictions[predicted] += 1
        counts["sentence_id_resolved"] += bool(row.get("selected_text"))
        counts["baseline_correct"] += previous == expected
        counts["diagnostic_correct"] += predicted == expected
        counts["corrected"] += predicted == expected and previous != expected
        counts["regressed"] += predicted != expected and previous == expected
    return dict(n=len(rows), empty_packets=len(cases)-len(rows),
                predictions=dict(predictions), **counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Directory containing packets.json and sentence-*.json")
    args = parser.parse_args()
    cases = read(Path("data/benchmark_candidates.json"))["cases"]
    baseline = read(Path("results/qwen_development_summary.json"))
    rows = {}
    for path in sorted(args.folder.glob("sentence-*.json")):
        shard = read(path)
        if shard.keys() & rows.keys():
            raise ValueError("Duplicate case in diagnostic shards")
        rows.update(shard)
    print(json.dumps(summarize(cases, read(args.folder/"packets.json"), baseline, rows), indent=2))
