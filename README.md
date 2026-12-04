# MechVerify-COF

MechVerify checks individual scientific claims about COF mechanosynthesis against traceable paper evidence. The [paper audit notebook](https://colab.research.google.com/github/bao-yutian/MechVerify-COF/blob/main/notebooks/MechVerify_Paper_Audit.ipynb) accepts a DOI, an HTTPS article URL or a local PDF. Start with the retrieval cell to inspect the actual passages before loading Qwen. No Drive mount or automatic downloads of results.

## Reviewed measurements on CPU

```sh
python -m mechverify measurement 10.1039/D5SC04390E "Doebner conversion of 2TTN-COF2 increased its optical band gap."
```

This opt-in command uses the reviewed Gohari Fig. 3 transcription and the Emmerling preprint Table 1 catalyst lookup, each restricted to its own DOI and claim format. The output identifies the evidence type. Unsupported formats return `NOT_IMPLEMENTED`. The frozen A–D comparison continues to use only its retrieved packets.

[Reviewed optical-gap run](results/reviewed_gap_summary.json) · [DOI retrieval probe](results/development_retrieval_probe.json)

## Current experiment

The [development collection](data/benchmark_candidates.json) contains 36 candidates from five papers, with 12 provisional examples of each scientific label. Ten literature claims from the [original seed](data/cof_mechanosynthesis_benchmark_seed_v1.json) were checked and refined. Two additional reported BET measurements supply quantitative controls. Every constructed probe is marked. The [domain review worksheet](data/development_domain_review.csv) contains independent paper-level labels for R10 and R24. The remaining 34 await review. Short source anchors locate evidence; some need the surrounding sentence or table header to adjudicate the claim. Two additional DOIs were reserved before tuning. The [six-claim excerpt pilot](docs/reserved_excerpt_pilot.md) keeps predictions separate from independent annotation.

The notebook ranks paragraphs against a claim using lexical overlap weighted by inverse document frequency. It displays abstract/body status or PDF page number and keeps the retrieved inputs for the paired experiment. PDF text and HTML are whitespace-normalized. A citation offset indexes the displayed passage. Image-only plots, scanned PDFs, equations and complex tables require separate inspection. A PDF page can itself be an abstract. Retrieval failure has its own status.

| Arm | Input and decision |
| --- | --- |
| A | Qwen receives the claim and paper identifier. |
| B | Same Qwen receives the claim, identifier and up to three retrieved passages. |
| C | Reuses B's judgment, verifies its decisive quote and checks verbatim anchors from two independent Qwen extractions. |
| D | Reuses C's inputs and extractions and applies V6 scientific comparison to the cited passage. |

B, C and D share retrieval results. C and D share the same model calls. An abstention in B is carried through C and D. A decisive but malformed answer can become an engineering error. Results record model revision, software versions, decoding settings, source, retrieved text and predictions. Macro F1 and accuracy include engineering failures as missed cases. Coverage counts all three scientific labels. A located quote can still be scientifically irrelevant, so its correctness needs separate annotation. Report reading level and abstentions alongside any score.

## Reproduction

```bash
python -m pip install -r requirements-paper.txt
python -m unittest discover -s tests -v
python -m analysis.development_controls
```

See the [source review and technical report](analysis/paper_audit_review.md) and the [reproduced CPU controls](results/development_controls.json). The [completed four-arm CPU run](docs/qwen_development_evaluation.md) covers 36 development cases. [Historical V4 responses](results/v4_all_15.json) preserve the original 15-case extraction diagnostic.

## V7 — Mechanochemistry Literature Scout (first milestone)

**Goal:** search new mechanochemistry papers by topic and get explainable reading suggestions.

[Open the V7 Colab — No Drive, No Qwen download](https://colab.research.google.com/github/bao-yutian/MechVerify-COF/blob/main/notebooks/MechVerify_V7_Literature_Scout.ipynb)

Run from a cloned checkout:

```bash
python -m unittest tests.test_v7_scout -v
python -m mechverify.v7_scout --query "mechanochemical synthesis covalent organic frameworks" --since 2022 --limit 12
```

The tool searches **live OpenAlex metadata**, reconstructs abstracts when available, provides DOI and open-access URLs, and ranks matches with transparent keyword heuristics. Records are explicitly labeled `ABSTRACT_ONLY` or `METADATA_ONLY`; they are **not** reported as papers read in full. Ranking measures topic relevance, *not* scientific quality. A free OpenAlex API key may be useful for larger workloads (set `OPENALEX_API_KEY` in environment); browser-free anonymous queries have smaller limits.

**Outside the V7 scout itself:** DOI/webpage/PDF full-text ingestion, Qwen scientific reading, paper-section citations, semantic ranking, automatic claim audit across a corpus, or independent recommendation evaluation. No live scientific reading or publication-quality recommendations should be inferred from the existence of this code. The 7 isolated V7 tests use mocked metadata and do not exercise a live OpenAlex connection; run the notebook to check that workflow.

## V6 — Paste a new passage and claim (experimental hybrid)

[Open the V6 no-Google-Drive Colab](https://colab.research.google.com/github/bao-yutian/MechVerify-COF/blob/main/notebooks/MechVerify_V6_New_Evidence_No_Drive.ipynb)

V6 accepts a **new evidence paragraph** and **one atomic scientific claim**. It uses two *independent* Qwen 2.5 1.5B extractions (one for claim, one for evidence), checks extracted values and quotations against their source strings, compares material/property/synthesis route/frequency and result, and returns a verdict with a **verbatim quote plus character offsets** in the supplied evidence. It does not use the 11 hand-curated facts as evidence, and it never needs a Google Drive mount or automatic file download.

Run the CPU-only control and tests without loading a model:

```bash
python -m unittest discover -s tests -v
python -m mechverify.v6_pair --demo
```

To test **real Qwen inference** after installing `transformers`, `torch`, and `accelerate`:

```bash
python -m mechverify.v6_pair --qwen --claim "For TFPPy-PDA synthesized via the COP-to-COF route, the BET surface area was 150 m2/g." --evidence "For TFPPy-PDA synthesized via the COP-to-COF route, the measured BET surface area was approximately 850 m2/g."
```

**Measured:** The local deterministic regression suite passed 14/14 tests, using mock extraction data and illustrative text. **Real Qwen end-to-end accuracy has not yet been measured.** The excerpt is an illustrative paraphrase, not a publisher-verified verbatim passage. One passage/atomic claim only; comparisons for pressure, temperature, strain, frequency ranges, duration, and multi-result paragraphs need additional work. Exact quote presence is **not** proof that a paper really supports a claim or that the excerpt is authentic. New blind benchmark cases are required.

# MechVerify · COF Mechanosynthesis Pilot

**A reproducible starter project for evaluating whether AI-generated explanations of mechanochemical COF synthesis are supported by experimental evidence.**

## What is in this repository?

- `data/papers.json` — bibliographic records for three peer-reviewed COF mechanosynthesis papers.
- `data/evidence.json` — manually curated, structured experimental evidence (11 facts), with source locators.
- `data/cases.json` — **15 pilot claims**, including supported, contradicted, and insufficient-evidence examples.
- `mechverify/core.py` — transparent condition-matching and structured-value checking (a *software sanity test*, not an AI judge).
- `mechverify/llm.py` — optional zero-shot baseline that sends *claim text + evidence text* to a user-configured OpenAI-compatible LLM API.
- `mechverify/evaluation.py` — classification accuracy, class precision/recall/F1 and confusion matrices.
- `tests/` — repeatable unit tests.

## Quick start (Python 3.10+; stdlib only)

```bash
python -m mechverify papers
python -m mechverify inspect
python -m mechverify check H-04
python -m mechverify evaluate --strategy always-supported --output results/always_supported.json
python -m mechverify evaluate --strategy structured --output results/structured_sanity.json
python -m unittest discover -s tests -v
```

### Optional: run a *real LLM* baseline

Configure your own OpenAI-compatible endpoint and key (for example, one from a model provider you already use):

```bash
export LLM_BASE_URL="https://YOUR_PROVIDER/v1"
export LLM_MODEL="YOUR_MODEL"
export LLM_API_KEY="YOUR_KEY"
python -m mechverify evaluate --strategy llm --output results/llm_baseline.json
```

**Privacy:** this sends the claim text and curated evidence to your chosen third-party API. Use only public-source data and check your institution's requirements. Do not put keys in your Git repository. An API costs money depending on provider.

## V4 experimental hybrid: Qwen extraction + Python evidence checking

The archived 15-case run recorded three extraction errors, twelve INSUFFICIENT predictions and two agreements with provisional labels.

- Claim extractor: mechverify/v4_qwen.py calls local Hugging Face Qwen to parse ONLY the raw claim into a system, property, conditions, value and unit. No gold labels or manually structured claim fields are provided to the model.
- Evidence checker: mechverify/v4_checker.py compares the extracted fields with curated source evidence, with explicit synthesis-route, frequency, material, property, scope, and unit matching.
- Tests: tests/test_v4.py uses predetermined input extractions; passing these does NOT measure Qwen extraction quality.
- Colab: notebooks/MechVerify_V4_Colab.ipynb saves partial model results to Google Drive.

**Run in Colab:** [Open V4 notebook](https://colab.research.google.com/github/bao-yutian/MechVerify-COF/blob/main/notebooks/MechVerify_V4_Colab.ipynb). Choose a GPU runtime when available; run the notebook cells in order.

**Run with Python already installed in cloned repository:**

~~~bash
python -m unittest discover -s tests -v
python -m mechverify.v4_qwen --limit 3
python -m mechverify.v4_qwen --output results/v4_qwen.json
~~~

**CPU-only replay after an extraction run:**

~~~bash
python -m mechverify.v4_qwen --replay results/v4_qwen.json --output results/v4_replay.json
~~~

The Qwen run requires transformers, accelerate and torch, downloads model weights into the Colab cloud VM, and does not require an API key. On each completed case it writes a checkpoint. A Colab runtime disconnect can still stop execution; the Drive-backed notebook preserves completed outputs.

Only SUPPORTED, CONTRADICTED and INSUFFICIENT are scientific labels. EXTRACTION_ERROR and NOT_IMPLEMENTED represent technical coverage limits and are included in the overall denominator. This remains a 15-case development-set diagnostic. H-02 has a figure-based paper label and a separate text-packet label; U-paper evidence is abstract-only; a held-out paper-level experiment is still required.

## V5 — traceable claim-grounding control (CPU only)

V5 is now implemented in `mechverify/v5.py` with an easy no-Drive notebook:

[Open V5 in Colab](https://colab.research.google.com/github/bao-yutian/MechVerify-COF/blob/main/notebooks/MechVerify_V5_CPU_No_Drive.ipynb)

Run locally from a cloned checkout:

~~~bash
python -m unittest discover -s tests -v
python -m mechverify.v5 --show-extractions
~~~

It uses only the raw scientific claim, the paper ID and the manually curated evidence records; it never consults the human `structured_claim` or gold label for a decision. It reports exact character spans for the material, property, conditions and value, rejects unknown materials, matches COP-to-COF vs de novo routes, detects out-of-scope frequencies, and handles `INSUFFICIENT` separately from `NOT_IMPLEMENTED`.

**Measured during local development:** 15/15 claims covered, 14/15 provisional labels matched (93.3%); excluding the disputed H-02 annotation, 14/14 matched. **This is not independent AI accuracy.** The extraction here is *deterministic and handcrafted*, tailored to these development examples, and does not run Qwen. Fig. 3a supports the paper-level H-02 contradiction. The text packet alone is insufficient because its source phrase 'completed within 45 min' does not exclude completion at 5 min. The U-paper cases currently rely on abstract-level evidence. Run the checks in GitHub/Colab to verify them on your runtime.

**Next scientific milestone:** Evaluate an actual hybrid LLM extractor with strict grounding validation on new, paper-held-out claims and independently reviewed evidence. Do not represent the V5 control result as an LLM performance improvement.

## Why this matters

Mechanical milling conditions do not map trivially to molecular forces; faster bond formation does not guarantee improved crystallinity. We test claims that confuse **reaction progress**, **crystallinity**, **route comparisons**, and **untested milling parameters**.

## Important scientific limitations

1. **The structured checker is not an LLM.** A human has already mapped each claim to a system, property, conditions, and value. It compares these to the curated evidence registry. It is expected to match the curated gold labels and cannot measure generalization. Its 15/15 on this data, if observed, is *not* AI accuracy or a research contribution.
2. **This is a pilot, not an independent benchmark.** There are only 15 cases from three papers. Claims are manually paraphrased. The third paper (`U`) has been checked against the **publisher abstract only**; its full text and SI require further review before publication-ready labels.
3. **Insufficient evidence is not necessarily falsity.** A claim about an untested milling frequency could be true, but cannot be inferred from reported conditions.
4. **No general claim that faster milling improves crystallinity.** Hamzehpoor et al. report faster reaction without a significant crystallinity change for COF-1 over their tested frequency range; Brown et al. report improved crystallinity for a *different* imine COF made from a COP precursor. These are different systems/routes.
5. **Independent annotation is incomplete.** Before research use, have at least one independent expert verify each label and its paper/SI locator, freeze document-level splits, and expand the dataset.
6. **Structured claims are human annotations.** To make a complete Auditor, implement text-to-structured-claim extraction (LLM) and evaluate extraction errors separately, ideally with an independent retrieval stage and a tool-based numeric checker.

## Next experiments

- Run real LLM zero-shot baseline, storing raw model output and cost.
- Add an automated claim extractor; report end-to-end scores distinct from oracle-structured checks.
- Add document-level train/validation/test splits to prevent leakage.
- Expand to 20–30 papers and ~100+ independently reviewed claims.
- Compare LLM only, LLM + evidence, condition-aware checking, and physics checking using a held-out set.
- Include a clear taxonomy: force/energy confusion, condition mismatch, conversion/crystallinity confusion, kinetics/generalization, and unsupported causal inference.

## Primary papers

1. Hamzehpoor, E. et al. *Mechanochemical Synthesis of Boroxine-linked Covalent Organic Frameworks.* **Angew. Chem. Int. Ed.** (2024). https://doi.org/10.1002/anie.202404539  
   Evidence: publisher full text (Results, Fig. 3) on COF-1 25 Hz/45 min and milling-frequency effects.
2. Brown, N. et al. *Amorphous-to-crystalline transformation: a mechanochemical pathway to imine-linked covalent organic frameworks.* **RSC Mechanochem.** (2026). https://doi.org/10.1039/D5MR00161G  
   Evidence: publisher HTML full text, Figs. 1 and 5.
3. Uddin, M. H. et al. *A Mechanochemical Imine Exchange Route to 2D Imine-Linked Covalent Organic Frameworks.* **ACS Mater. Lett.** (2026). https://doi.org/10.1021/acsmaterialslett.6c00282  
   Evidence: publisher abstract only so far.

## Suggested portfolio statement (only after a true evaluation)

> Developed a condition-aware scientific verification benchmark for mechanochemical COF synthesis and evaluated LLM judgments against curated evidence, tracking unsupported extrapolations and confusion between reaction rate and crystallinity.

Do **not** claim an accuracy improvement until a real LLM experiment on a sufficiently large independently checked evaluation set is complete.

## Chinese quick guide

See [the initial pilot overview](PILOT_STATUS.md) for project background and [the running guide](RUNNING.md) for setup instructions. Open `data/pilot_cases_for_review.csv` to review and annotate all 15 pilot cases in Excel or Google Sheets.