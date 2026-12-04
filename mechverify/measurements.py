"""Audit atomic claims using explicitly curated figure or table transcriptions."""
import re
from .bet_catalyst import DOI as BET_DOI, compare_table
from .comparison import check_gap_measurement

GAP_DOI = "10.1039/D5SC04390E"
FIGURE = ("After Doebner conversion of 2TTN-COF2 to 2TTN-COF2-Q, "
          "the optical band gap changed from 2.07 eV to 1.71 eV.")


def audit_measurement(doi, claim):
    key = re.sub(r"^https://(?:dx\.)?doi\.org/", "", doi.strip(), flags=re.I).lower()
    result = {"label": "NOT_IMPLEMENTED", "reason": "No curated check covers this input."}
    if key == BET_DOI.lower():
        result = compare_table(claim)["condition_check"]
        level = "preprint_table_transcription"
    elif key == GAP_DOI.lower():
        level = "reviewed_figure_transcription"
        comparison = check_gap_measurement(claim, FIGURE)
        if comparison:
            result = dict(label=comparison["implied_label"], source="https://doi.org/" + GAP_DOI,
                          locator="Fig. 3", evidence=FIGURE, before_eV=comparison["before_eV"],
                          after_eV=comparison["after_eV"])
    else:
        level = None
    return dict(doi=key, claim=claim, evidence_type=level, **result)
