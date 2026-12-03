# Qwen development evaluation

Qwen2.5-1.5B-Instruct ran on CPU with greedy decoding at revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`. The 36 development claims derive from five papers. They share evidence across related claims. All labels are provisional. The reserved paper-level test set was excluded.

| Arm | Predictions with a scientific label | Agreements with provisional labels (all 36) |
| --- | ---: | ---: |
| A. Direct Qwen | 36 | 12 |
| B. Qwen with retrieved evidence | 21 | 7 |
| C. Generic verification | 0 | 0 |
| D. COF-specific verification | 0 | 0 |

All 21 B predictions on nonempty packets were CONTRADICTED. For C and D, 15 packets were empty, 16 outputs lacked a valid citation, and five failed extraction grounding. Engineering failures remain in the denominator and are separate from scientific abstention. Agreement among valid C/D predictions is undefined. The run yields no estimate of the benefit of applying domain checks to valid extractions.

A separate two-claim table control varied only the BET value assigned to scandium triflate for COF-LZU1. Qwen contradicted both claims. The deterministic row-and-column lookup supported 1097 m²/g and contradicted 757 m²/g. This tests a specific numerical lookup with a supplied table. Table retrieval from a DOI and generalization to other measurements require separate tests.

[Full development run](https://github.com/bao-yutian/MechVerify-COF/actions/runs/47009328120) · [Classifications and metrics](../results/qwen_development_summary.json)

## Frozen-input sentence selection

An experimental prompt gave each input sentence an ID and asked Qwen to select one. The model revision and the 21 nonempty evidence packets matched arm B. All 21 selected IDs resolved to their exact text. Qwen returned CONTRADICTED 21 times, agreeing with 7 provisional labels. Arm B agreed on exactly the same cases. For example, Qwen selected the sentence explicitly describing room-temperature solvent-free grinding for the Biswal synthesis claim and labeled the claim CONTRADICTED. Sentence selection fixed the missing text reference on this run but did not improve scientific judgment. The prompt and output representation changed together.

[Sentence-selection run and artifacts](https://github.com/bao-yutian/MechVerify-COF/actions/runs/47164459318) · [Predictions and run IDs](../results/qwen_sentence_summary.json)

To reproduce the paired counts, extract `packets.json` from the first run and the six `sentence-*.json` files from the second run into one directory. From the repository root, run `python analysis/summarize_sentence_selection.py DIRECTORY`. The script checks case coverage, duplicate cases and selected text against the frozen packets. GitHub artifact retention limits availability of the original inputs.

## Domain review

The [review worksheet](../data/development_domain_review.csv) contains shuffled development claims and suggested source locators. Predictions and provisional labels are hidden. For the paper-level judgment, record the material, route, measurement and conditions in the rationale, together with a short verified excerpt and a page, table or figure locator. Mark the source level actually inspected. Use CONTRADICTED only where comparable evidence rules out the claim. For a compound claim, describe which clauses are supported. Leave unresolved records pending if the source is unavailable.

For a packet-level review, judge only the retrieved passages and record the label separately. The claim text maps each worksheet row to the case ID in `data/benchmark_candidates.json`. A full-paper result can establish a direction of change even when the retrieved abstract merely mentions the measured property. Reserve the two held-out DOIs for evaluation after the protocol and model settings are fixed.
