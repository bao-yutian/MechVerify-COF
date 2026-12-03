"""Run the same claim on two fixed evidence packets. No retrieval or gold labels in prompts."""
import json
import os
from pathlib import Path

import torch
import transformers

from mechverify.comparison import judge_evidence_first
from mechverify.v6_pair import qwen_generator

REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
CLAIM = "Doebner conversion of 2TTN-COF2 increased its optical band gap."
# p1 is the exact packet supplied by the user in the original Colab diagnostic.
P1 = (
    "While recent studies have explored COF isomerism by varying bidentate linkers "
    "to tune electronic properties, the impact of node isomerism remains largely "
    "unexplored. Here, we overcome these limitations using mechanochemistry to access "
    "COFs based on insoluble fused polycyclic heteroaromatic monomers. These COFs "
    "exhibit broad absorption across the visible spectrum with 3TTN COFs showing a "
    "red-shifted absorption compared to their 2TTN-counterparts. Microwave-assisted "
    "post-modification of COFs via the Doebner reaction converts imine into quinoline "
    "linkages, enhancing the chemical stability of the COF. We explore the effect of "
    "the node structure (2TTN vs. 3TTN) and the network connectivity "
    "(phenylenediamine, biphenylenediamine and biquinoline) on optical band-gaps of "
    "the COFs. All COFs have shown a marked increase in electrical conductivity, by "
    "6 orders of magnitude, upon p-doping with iodine. Quinoline-linked COFs showed "
    "proton conductivity up to 1.2 × 10^-3 S cm^-1 at 60 °C and a relative humidity "
    "of 75%."
)
# Explicit paraphrase of the optical-properties discussion following Figure 3.
MEASUREMENT = ("After Doebner conversion of 2TTN-COF2 to 2TTN-COF2-Q, "
               "the optical band gap changed from 2.07 eV to about 1.7 eV.")


def main():
    generate = qwen_generator(revision=REVISION)
    report = dict(model="Qwen/Qwen2.5-1.5B-Instruct", revision=generate.model_revision,
                  transformers=transformers.__version__, torch=torch.__version__, device="cpu",
                  commit=os.environ.get("GITHUB_SHA"), claim=CLAIM, doi="10.1039/D5SC04390E",
                  outputs={})
    for name, passage, expected in (("original_p1", P1, "INSUFFICIENT"),
                                    ("measurement_paraphrase", MEASUREMENT, "CONTRADICTED")):
        out = judge_evidence_first(generate, CLAIM, passage)
        report["outputs"][name] = dict(passage=passage, expected=expected, **out)
        print("MODEL_RESULT", name, json.dumps(out, ensure_ascii=False), flush=True)
    Path("results/doebner_pair_run.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
