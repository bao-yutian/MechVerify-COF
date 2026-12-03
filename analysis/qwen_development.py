"""Run Qwen on frozen development inputs. Keep retrieval errors in the denominator."""
import argparse
import json
import os
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

from mechverify.paper import chunks, get_paper, retrieve
from mechverify.comparison import compare, summarize
from mechverify.bet_catalyst import CLAIM, compare_table
from mechverify.v6_pair import qwen_generator

CASES = json.loads(Path("data/benchmark_candidates.json").read_text())["cases"]
ROOT = Path("results/qwen-development")
REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"


def write(name, data):
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2))


def read(name):
    return json.loads((ROOT/name).read_text())


def prepare():
    from lxml import html
    packets, attempts, papers = {}, {}, {}
    for case in CASES:
        doi = case["doi"]
        if doi not in papers:
            rows, tries = get_paper(doi)
            if not rows or all(p["level"] == "ABSTRACT_ONLY" for p in rows):
                alternate, extra = get_paper(case["url"])
                tries.extend(extra)
                if alternate and (not rows or any(p["level"] != "ABSTRACT_ONLY" for p in alternate)):
                    rows = alternate
            if not rows:
                url = "https://api.crossref.org/works/" + quote(doi, safe="")
                try:
                    with urlopen(url, timeout=20) as response:
                        abstract = json.load(response)["message"].get("abstract")
                    if abstract:
                        rows = chunks(html.fromstring(abstract).text_content(), "https://doi.org/"+doi,
                                      "ABSTRACT_ONLY", section="Crossref abstract")
                    tries.append(dict(url=url,passages=len(rows)))
                except (OSError, ValueError, KeyError) as error:
                    tries.append(dict(url=url,error=type(error).__name__))
            papers[doi], attempts[doi] = rows, tries
            print("SOURCE", doi, len(rows), dict(Counter(r["level"] for r in rows)), flush=True)
        packets[case["id"]] = retrieve(case["claim"], papers[doi])
    write("packets.json", packets)
    write("sources.json", attempts)


def run(shard, size):
    import torch
    import transformers
    inputs = read("packets.json")
    generate = qwen_generator(revision=REVISION)
    report = dict(commit=os.environ.get("GITHUB_SHA"), revision=generate.model_revision,
                  torch=torch.__version__, transformers=transformers.__version__, device="cpu",
                  max_new_tokens=420, do_sample=False, outputs={})
    if shard == 0:
        for key, claim in (("swapped", CLAIM), ("matched", CLAIM.replace("757", "1097"))):
            result = compare_table(claim=claim, generate=generate)
            print("BET_RESULT", key, json.dumps(result, ensure_ascii=False), flush=True)
            report.setdefault("bet", {})[key] = result
    for case in CASES[shard::size]:
        key = case["id"]
        result = compare(case["claim"], case["doi"], inputs[key], generate)
        report["outputs"][key] = result
        write(f"shard-{shard}.json", report)
        print("CASE", key, {arm:v["label"] for arm,v in result.items()}, flush=True)


def collect():
    runs = {}
    bet = None
    for path in ROOT.glob("shard-*.json"):
        shard = read(path.name)
        if runs.keys() & shard["outputs"].keys():
            raise ValueError("Duplicate case")
        runs.update(shard["outputs"])
        bet = shard.get("bet",bet)
    if not bet:
        raise ValueError("Missing BET control")
    packets = read("packets.json")
    metrics = summarize(CASES, runs)
    compact = {a:{k:v for k,v in m.items() if k!="by_error_category"} for a,m in metrics.items()}
    summary = dict(metrics=compact, cases={c["id"]:{a:r["label"] for a,r in runs[c["id"]].items()} for c in CASES},
                   bet={k:{"qwen":v["qwen"],"lookup":v["condition_check"]["label"]} for k,v in bet.items()},
                   evidence_levels={doi:dict(Counter(p["level"] for c in CASES if c["doi"]==doi for p in packets[c["id"]]))
                                    for doi in {c["doi"] for c in CASES}},
                   corrections=sum(r["C"]["label"]!=c["label"] and r["D"]["label"]==c["label"] for c in CASES for r in [runs[c["id"]]]),
                   regressions=sum(r["C"]["label"]==c["label"] and r["D"]["label"]!=c["label"] for c in CASES for r in [runs[c["id"]]]),
                   run_id=os.getenv("GITHUB_RUN_ID"), commit=os.getenv("GITHUB_SHA"), model_revision=REVISION)
    write("summary.json",summary)
    print("SUMMARY", json.dumps(summary,ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["prepare","run","collect"])
    parser.add_argument("--shard",type=int,default=0)
    parser.add_argument("--size",type=int,default=1)
    args = parser.parse_args()
    if args.operation=="prepare":
        prepare()
    elif args.operation=="collect":
        collect()
    else:
        run(args.shard,args.size)
