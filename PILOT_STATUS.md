# COF mechanosynthesis auditor: initial pilot

## Research question

Can an auditor match a scientific claim to the experimental conditions and observations that support it? For example, a paper may report faster reaction progress during milling. A separate crystallinity measurement is needed to conclude that the product became more crystalline. The same principle applies when a claim extends beyond the milling frequencies tested.

## Initial release

1. The `mechverify/` package provided a structured evidence checker, an optional LLM interface and evaluation metrics.
2. The pilot comprised 15 claims from three papers in `data/pilot_cases_for_review.csv` and 11 experimental facts with source locations in `data/evidence.json`.
3. The always-supported and structured control reports illustrated how the metrics were calculated.
4. The first release included seven automated tests. See the [README](README.md) for the current experiments and results.

Evidence for the third paper was checked against the publisher abstract. The other papers received main-text checks. Independent annotation was pending for all three.

## Reproduce the pilot

From the repository root with Python 3.10 or later, run:

```bash
python -m pip install -r requirements-paper.txt
python -m mechverify inspect
python -m mechverify check H-04
python -m mechverify evaluate --strategy structured
python -m unittest discover -s tests -v
```

The first two pilot commands display the case list and the audit for H-04. The structured strategy checks program logic using manually annotated inputs. For the optional API baseline, configure the endpoint, model and credentials as described in the README and run `python -m mechverify evaluate --strategy llm`.

## Publish a separate copy on GitHub

Create an empty repository and replace the example URL with your own:

```bash
git init
git add .
git commit -m "Initial COF mechanosynthesis verification pilot"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/mechverify-cof.git
git push -u origin main
```

Keep credentials, unpublished research and article full text without redistribution rights out of the public repository.

## Priorities identified in the pilot

1. Independently check the 15 claims against the papers and supporting information, especially the 2026 ACS paper, and complete the reviewer notes.
2. Run an LLM baseline and retain raw responses. Use the observed errors to decide which domain checks and retrieval features to investigate.
