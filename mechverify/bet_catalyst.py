"""Controlled Table 1 experiment. Inputs are transcribed measurements, not labels."""
import re
from .comparison import judge

DOI = "10.1016/j.chempr.2021.04.012"
SOURCE = "https://chemrxiv.org/engage/api-gateway/chemrxiv/assets/orp/resource/item/60c750130f50db873e39750a/original/in-situ-monitoring-of-mechanochemical-covalent-organic-framework-formation-reveals-templating-effect-of-liquid-additive.pdf"
# Mechanical synthesis columns only, transcribed from preprint Table 1.
TABLE = (("COF-LZU1", "AcOH", 757), ("COF-LZU1", "Sc(OTf)3", 1097),
         ("TbBd-COF", "AcOH", 167), ("TbBd-COF", "Sc(OTf)3", 799))
CLAIM = "Mechanochemical COF-LZU1 prepared with scandium triflate had a reported BET surface area of 757 m²/g."
ALIASES = {"acoh": "AcOH", "acetic acid": "AcOH", "scandium triflate": "Sc(OTf)3",
           "sc(otf)3": "Sc(OTf)3"}


def compare_table(claim=CLAIM, table=TABLE, generate=None):
    """Compare direct judgment with a condition lookup on identical table data."""
    lines = [f"{material} | {cat} | {value}" for material, cat, value in table]
    text = "Mechanochemical material | catalyst | BET area (m²/g)\n" + "\n".join(lines)
    passage = dict(passage_id="table1", text=text, url=SOURCE, section="Table 1 (transcribed)")
    baseline = judge(generate, claim, DOI, [passage]) if generate else None
    match = re.fullmatch(r"Mechanochemical ([\w-]+) prepared with (.+?) had a reported BET surface area of (\d+(?:\.\d+)?) m²/g\.?", claim, re.I)
    check = dict(label="NOT_IMPLEMENTED", reason="Claim is outside the supported BET statement format.")
    if match:
        material, catalyst, value = match.groups()
        canonical = ALIASES.get(catalyst.casefold(), catalyst)
        rows = [(line, area) for line, (name, cat, area) in zip(lines, table)
                if name.casefold() == material.casefold() and cat.casefold() == canonical.casefold()]
        if len(rows) == 1:
            line, area = rows[0]
            check = dict(label="SUPPORTED" if float(value)==area else "CONTRADICTED",
                         material=material, catalyst=canonical, claimed_area=float(value),
                         reported_area=area, unit="m²/g", evidence=line, source=SOURCE, locator="Table 1")
        else:
            check = dict(label="INSUFFICIENT", reason="No unique row for this material and catalyst.")
    return dict(claim=claim, supplied_table=text, qwen=baseline, condition_check=check)
