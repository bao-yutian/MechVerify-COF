"""V5: traceable, conservative claim parser + independent evidence verification.

Uses only the raw claim, its paper ID, and curated evidence. Never reads
structured_claim or gold_label for inference. Pure Python; no model or API.
The explicit parser is a CONTROL BASELINE, not an LLM-based Auditor.
Unsupported language returns NOT_IMPLEMENTED rather than inventing facts.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .core import Judgment, LABELS, load_json
from .v4_checker import compare_claim_to_evidence

UNSUPPORTED = "NOT_IMPLEMENTED"


def _match(pattern: str, text: str):
    return re.search(pattern, text, re.I)


def _span(m):
    return {"text": m.group(0), "start": m.start(), "end": m.end()} if m else None


def parse_claim(claim: str, paper_id: str, evidence: list[dict]) -> tuple[dict | None, dict, str | None]:
    """Parse *only* a claim; provenance gives exact source-text spans.

    This limited domain parser makes no claims of generalizing to other
    scientific papers or paraphrases. It abstains when it cannot parse.
    """
    if not isinstance(claim, str) or not claim.strip():
        return None, {}, "Empty claim"
    facts = [f for f in evidence if f["paper_id"] == paper_id]
    if not facts:
        return None, {}, "Unknown paper ID"
    anchors: dict[str, Any] = {}

    named = [("COF-1", r"\bCOF-1\b"),
             ("DBrTP-TPB", r"\bDBrTP-TPB\b"),
             ("TFPPy-PDA", r"\bTFPPy-PDA\b"),
             ("AIE_based_COF", r"\bAIE[- ]based\s+COF\b")]
    matched = [(canonical, _match(regex, claim)) for canonical, regex in named]
    matched = [(name, m) for name, m in matched if m and any(f["system"] == name for f in facts)]
    if len(matched) > 1:
        return None, {}, "Multiple materials mentioned; single-claim parser abstains"
    if matched:
        system, m = matched[0]
        anchors["system"] = _span(m)
    elif any(f["system"] == "imine_model_reaction" for f in facts) and _match(
            r"\bimine exchange\b.*\b(?:direct )?condensation\b|\b(?:direct )?condensation\b.*\bimine exchange\b", claim):
        if _match(r"\b(?:model study|model reaction|NMR)\b", claim):
            system, m = "imine_model_reaction", _match(r"\b(?:model study|model reaction|NMR)\b", claim)
        else:
            system, m = "reported_imine_COFs", _match(r"\bimine exchange\b", claim)
        anchors["system"] = _span(m)
    elif any(f["system"] == "reported_imine_COFs" for f in facts) and _match(r"\b(?:imine COF|COF products)\b", claim):
        system, m = "reported_imine_COFs", _match(r"\b(?:imine COF|COF products)\b", claim)
        anchors["system"] = _span(m)
    else:
        return None, anchors, "Cannot ground material/system in the claim"

    property_name, m = None, None
    if _match(r"\b(?:full conversion|completion)\b", claim):
        property_name, m = "milling_completion_time_min", _match(r"\b(?:full conversion|completion)\b", claim)
    elif _match(r"\b(?:BET|surface areas?)\b", claim):
        m = _match(r"\b(?:BET|surface areas?)\b", claim)
        property_name = ("BET_area_comparison" if _match(r"\b(?:imine exchange|exchange route)\b", claim)
                         and _match(r"\b(?:direct condensation|direct imine condensation)\b", claim)
                         else "BET_surface_area")
    elif system == "AIE_based_COF" and _match(r"\b(?:made|synthesi[sz]ed|obtained|produced)\b", claim):
        property_name, m = "obtained_by_direct_condensation", _match(r"\b(?:made|synthesi[sz]ed|obtained|produced)\b", claim)
    elif system == "imine_model_reaction" and _match(r"\b(?:more slowly|slower|faster|more quickly)\b", claim):
        property_name, m = "exchange_rate_relative_to_condensation", _match(r"\b(?:more slowly|slower|faster|more quickly)\b", claim)
    elif _match(r"\bcrystallinity\b", claim):
        m = _match(r"\bcrystallinity\b", claim)
        if _match(r"\b2\s+hours?\b", claim) and _match(r"\b1\s+hours?\b", claim):
            property_name = "crystallinity_2h_vs_1h"
        elif _match(r"\bfrequen\w*\b", claim) or _match(r"\b\d+\s*(?:Hz\s*)?(?:to|[-–—])\s*\d+\s*Hz\b", claim):
            property_name = ("frequency_effect_on_crystallinity" if system == "COF-1"
                             else "crystallinity_change_with_frequency")
    elif _match(r"\breaction progress\b", claim) and _match(r"\bfrequen\w*\b", claim):
        property_name, m = "frequency_effect_on_reaction", _match(r"\breaction progress\b", claim)
    if not property_name or not any(f["property"] == property_name and f["system"] == system for f in facts):
        return None, anchors, "Cannot map scientific property to this paper's evidence ontology"
    anchors["property"] = _span(m)

    ctx: dict[str, Any] = {}
    ctx_spans = {}
    range_m = _match(r"\b(\d+)\s*(?:Hz\s*)?(?:to|[-–—])\s*(\d+)\s*Hz\b", claim)
    if range_m:
        ctx["frequency_range_hz"] = f"{int(range_m.group(1))}-{int(range_m.group(2))}"
        ctx_spans["frequency_range_hz"] = _span(range_m)
    else:
        single = _match(r"\b(\d+)\s*Hz\b", claim)
        if single:
            ctx["frequency_hz"] = int(single.group(1))
            ctx_spans["frequency_hz"] = _span(single)

    duration = _match(r"\b(?:2\s+hours?).*\b(?:1\s+hours?)\b", claim)
    if duration:
        ctx["duration_comparison_h"] = "2_vs_1"
        ctx_spans["duration_comparison_h"] = _span(duration)

    methods = [
        ("COP_to_COF", r"\b(?:COP[- ]to[- ]COF|amorphous polymer precursor|amorphous[- ]to[- ]crystalline)\b"),
        ("de_novo_mechanosynthesis", r"\bde novo\b"),
        ("mechanochemical_model", r"\bmechanochemical model (?:study|reaction)\b"),
        ("mechanochemical_direct_condensation", r"\b(?:direct imine condensation|mechanochemical direct condensation)\b"),
        ("exchange_vs_direct_condensation", r"\b(?:imine exchange|exchange route)\b.*\b(?:direct condensation|direct imine condensation)\b"),
        ("ball_milling", r"\b(?:ball[- ]milling|ball[- ]milled|milled at)\b"),
    ]
    if property_name == "BET_area_comparison":
        methods = sorted(methods, key=lambda p: p[0] != "exchange_vs_direct_condensation")
    for method, regex in methods:
        mm = _match(regex, claim)
        if mm:
            ctx["method"] = method
            ctx_spans["method"] = _span(mm)
            break

    nm = _match(r"\btime[- ]resolved\s+(?:proton\s+|1H\s+)?NMR\b", claim)
    if nm:
        ctx["measurement"] = "time_resolved_1H_NMR"
        ctx_spans["measurement"] = _span(nm)

    universal = _match(r"\b(?:every|all)\s+imine COF\b", claim)
    reported = _match(r"\b(?:reported COF products|reported imine COFs)\b", claim)
    tested = _match(r"\btested mechanochemical conditions\b", claim)
    if universal:
        ctx["scope"] = "all_imine_COFs"
        ctx_spans["scope"] = _span(universal)
    elif reported:
        ctx["scope"] = "reported_COFS"
        ctx_spans["scope"] = _span(reported)
    elif tested:
        ctx["scope"] = "tested_conditions"
        ctx_spans["scope"] = _span(tested)

    value: Any = None
    value_match = None
    unit = None
    if property_name == "milling_completion_time_min":
        value_match = _match(r"\b(?:in|within)\s+(?:approximately\s+|about\s+)?(\d+(?:\.\d+)?)\s*(?:minutes|min)\b", claim)
        if value_match:
            value = float(value_match.group(1))
            unit = "min"
    elif property_name == "BET_surface_area":
        value_match = _match(r"\b(\d+(?:\.\d+)?)\s*m(?:\^?2|²)/g\b", claim)
        if value_match:
            value = float(value_match.group(1))
            unit = "m2/g"
    elif property_name == "BET_area_comparison":
        value_match = _match(r"\bhigher\b|\blower\b", claim)
        if value_match:
            value = "higher_for_exchange" if value_match.group(0).lower() == "higher" else "lower_for_exchange"
    elif property_name == "obtained_by_direct_condensation":
        value_match = _match(r"\b(?:successfully|unsuccessfully|not\s+successfully|failed to)\b", claim)
        if value_match:
            value = value_match.group(0).lower() == "successfully"
    elif property_name == "exchange_rate_relative_to_condensation":
        value_match = _match(r"\b(?:more slowly|slower|faster|more quickly)\b", claim)
        if value_match:
            value = "slower" if "slow" in value_match.group(0).lower() else "faster"
    elif property_name == "crystallinity_2h_vs_1h":
        value_match = _match(r"\blower\b.*\bafter\s+2\s+hours?\b", claim)
        if value_match:
            value = "lower_at_2h"
    elif property_name in ("frequency_effect_on_crystallinity", "crystallinity_change_with_frequency"):
        value_match = _match(r"\b(?:significantly\s+improv\w*|improv\w*|reduc\w*|decreas\w*|increas\w*\s+crystallinity)\b", claim)
        if value_match:
            verb = value_match.group(0).lower()
            if "reduc" in verb or "decreas" in verb:
                value = "decreased"
            elif "significantly" in verb:
                value = "increased_significantly"
            else:
                value = "increased"
    elif property_name == "frequency_effect_on_reaction":
        value_match = _match(r"\b(?:accelerat\w*|decelerat\w*)\b", claim)
        if value_match:
            value = "accelerated" if value_match.group(0).lower().startswith("acceler") else "decelerated"
    if value is None:
        return None, {**anchors, "context": ctx_spans}, "Value/trend cannot be grounded in the claim"
    anchors["value"] = _span(value_match)
    anchors["context"] = ctx_spans
    return {"system": system, "property": property_name, "context": ctx, "value": value, "unit": unit}, anchors, None


def audit_one(claim: str, paper_id: str, facts: list[dict]) -> dict:
    extraction, spans, error = parse_claim(claim, paper_id, facts)
    if error:
        judgment = Judgment(UNSUPPORTED, error, [])
    else:
        judgment = compare_claim_to_evidence(extraction, paper_id, facts)
    return {"predicted": judgment.label, "reason": judgment.reason,
            "evidence_ids": judgment.evidence_ids,
            "extracted": extraction, "claim_spans": spans}


def evaluate(cases: list[dict], facts: list[dict]) -> dict:
    rows = []
    for case in cases:
        result = audit_one(case["claim"], case["paper_id"], facts)
        rows.append({"id": case["id"], "claim": case["claim"],
                     "gold_label": case["gold_label"],  # reporting only
                     **result})
    covered = [x for x in rows if x["predicted"] in LABELS]
    same = sum(x["predicted"] == x["gold_label"] for x in rows)
    non_ambiguous = [x for x in rows if x["id"] != "H-02"]
    summary = {
        "n": len(rows), "coverage": round(len(covered)/len(rows), 4) if rows else 0,
        "provisional_accuracy": round(same/len(rows), 4) if rows else None,
        "accuracy_excluding_disputed_H02": round(
            sum(x["predicted"] == x["gold_label"] for x in non_ambiguous)/len(non_ambiguous), 4
        ) if non_ambiguous else None,
        "packet_agreement": sum(row["predicted"] == case.get("text_packet_label", case["gold_label"])
                                for row, case in zip(rows, cases)) / len(rows) if rows else None,
        "prediction_counts": dict(Counter(x["predicted"] for x in rows)),
    }
    return {"version": "v5_deterministic_evidence_grounding_control",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "warning": "Development set only: handcrafted rules are not LLM evaluation. H-02 paper label uses Fig. 3a, unavailable in the text packet; U paper abstract only. No independent holdout.",
            "summary": summary, "predictions": rows}


def main() -> None:
    p = argparse.ArgumentParser(description="V5 grounded, CPU-only baseline: no Google Drive, no Qwen")
    p.add_argument("--output", default="results/v5_control.json")
    p.add_argument("--show-extractions", action="store_true")
    args = p.parse_args()
    report = evaluate(load_json("cases.json"), load_json("evidence.json"))
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    for r in report["predictions"]:
        print(f"{r['id']}: {r['predicted']:<17} (provisional gold {r['gold_label']})")
        if args.show_extractions:
            print("  parsed:", r["extracted"], "reason:", r["reason"])
    print(json.dumps(report["summary"], indent=2))
    print("Saved:", path)


if __name__ == "__main__":
    main()
