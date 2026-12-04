"""Cross two atomic direction claims with two evidence levels from one reviewed paper."""
import json
import os
from pathlib import Path

from analysis.doebner_pair import P1, REVISION
from mechverify.comparison import check_gap_measurement, judge_evidence_first
from mechverify.v6_pair import qwen_generator

# Figure values were independently read by the domain reviewer on 2026-12-04.
# This controlled transcription is not a publisher quote or automatic retrieval.
FIGURE = ("After Doebner conversion of 2TTN-COF2 to 2TTN-COF2-Q, "
          "the optical band gap changed from 2.07 eV to 1.71 eV.")
CLAIMS = {trend: f"Doebner conversion of 2TTN-COF2 {trend} its optical band gap."
          for trend in ("increased", "decreased")}


def main():
    import torch
    import transformers

    gen = qwen_generator(revision=REVISION)
    rows = []
    for trend, claim in CLAIMS.items():
        for source, passage in (("abstract", P1), ("figure_3_transcription", FIGURE)):
            reply = judge_evidence_first(gen, claim, passage)["model_reply"]
            label = reply.get("label") if isinstance(reply, dict) else None
            measured = check_gap_measurement(claim, passage)
            expected = ("INSUFFICIENT" if source == "abstract" else
                        {"increased": "CONTRADICTED", "decreased": "SUPPORTED"}[trend])
            row = dict(claim=claim, source=source, expected_packet_label=expected,
                       model_reply=reply, model_agrees=label == expected,
                       numeric_check=measured)
            rows.append(row)
            print("PACKET_RESULT", json.dumps(row), flush=True)
    report = dict(doi="10.1039/D5SC04390E", review_ids=["R10", "R24"],
                  scope="One-paper development diagnostic using atomic direction claims.",
                  model="Qwen/Qwen2.5-1.5B-Instruct", revision=gen.model_revision,
                  commit=os.environ.get("GITHUB_SHA"), torch=torch.__version__,
                  transformers=transformers.__version__, device="cpu", do_sample=False,
                  packets={"abstract": P1, "figure_3_transcription": FIGURE}, results=rows)
    Path("results/reviewed_gap_run.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
