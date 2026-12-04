# Source and implementation review · 2026-12-01

## Evidence decisions

| Source | Evidence checked | Annotation decision |
| --- | --- | --- |
| [Biswal, JACS](https://pubs.acs.org/doi/full/10.1021/ja4017842) | Publisher abstract, synthesis and stability sentences. A full-paper copy also describes manual mortar-and-pestle grinding and the distinct base treatments. | Benchmark anchors use the publisher abstract. Three frameworks were reported. The 9 N NaOH observation names TpPa-2 (MC). |
| [Emmerling, Chem preprint](https://chemrxiv.org/engage/api-gateway/chemrxiv/assets/orp/resource/item/60c750130f50db873e39750a/original/in-situ-monitoring-of-mechanochemical-covalent-organic-framework-formation-reveals-templating-effect-of-liquid-additive.pdf) | Introduction, text accompanying Fig. 6 and Table 1 of the preprint. | Replaced the composite catalyst/pathway/porosity claim with the first COF-LZU1 diffraction signal at about one minute under scandium triflate. Onset and completion have different experimental definitions. Added two BET pairs keyed by material and catalyst. Verify numbering against the journal version before adjudication. |
| [Chen, Angewandte](https://onlinelibrary.wiley.com/doi/pdfdirect/10.1002/anie.202415454) | Abstract and Fig. 1a. | Preserve both stages of the cocrystal route. Attribute the protonation-dependent sequence to the authors' mechanistic interpretation. |
| [Nailwal, Green Chemistry](https://www.researchgate.net/publication/392940024_Ambient_Mechanosynthesis_of_Flexible_Two-dimensional_Covalent_Organic_Frameworks) | Abstract and author-uploaded article text accompanying Fig. 3a–b. | Library of 16 frameworks, five reported as new. The five-minute NMR observation concerns product detection in molecular imine scrambling. |
| [Gohari, Chemical Science](https://pmc.ncbi.nlm.nih.gov/articles/PMC12421326/) | Abstract and optical-property discussion after Fig. 3. | Distinguish both initial node isomers. Optical gap decreases from 2.07 to around 1.7 eV following Doebner conversion. The text points to Fig. S22b. |

The reviewed locators above refer to main articles, an author copy, or the specified preprint. No seed annotation was approved from independent inspection of SI. For example the Chen SI endpoint returned 403, and the Gohari PMC attachment returned a browser challenge. Human adjudication should review the surrounding text or the complete table, including row and column headings, before approving a candidate. Record disagreements and revisions separately from predictions.

## Implementation findings

* V6 previously returned CONTRADICTED for an exact five-minute claim when the input said “within 45 min” but the model selected just “45 min”. The comparison now reads the qualifier adjacent to the measurement in the original text. It handles exact values and inclusive upper bounds on either side and abstains on unsupported inequalities. The approximation tolerance remains a development heuristic.
* H-02 has two evidence scopes. The reaction-conversion series in [Fig. 3a](https://pure-oai.bham.ac.uk/ws/portalfiles/portal/256783144/Angew_Chem_Int_Ed_-_2024_-_Hamzehpoor_-_Mechanochemical_Synthesis_of_Boroxine_linked_Covalent_Organic_Frameworks.pdf) shows incomplete conversion near five minutes at 25 Hz. The historical V5 text input carries only the upper bound. The case now distinguishes the plotted observation from what the text packet establishes.
* The historical [V4 inference output](../results/v4_all_15.json) was recovered from the original project attachment on 2026-12-04. Its 15 individual predictions reproduce 2 agreements against the original provisional labels, 12 INSUFFICIENT predictions and 3 extraction errors. The original model responses and labels are preserved. The V5 development control is reproducible from the checked-in fixtures.
* The paper reader retains a normalized text location but cannot interpret an image-only kinetic curve. A system evaluating H-02 with text alone must report the evidence it actually received. Keyword retrieval can also miss synonyms or retrieve the right number from another experiment. The V6 extractor expects one atomic result per passage. Exact anchors alone do not prove that slots belong to the same experimental observation.

## Evaluation and release status

The committed CPU controls give the class-frequency baseline and V5 agreement. The 36 candidate cases are correlated within 12 factual anchors and five papers. The always-supported control obtains accuracy 1/3 and macro F1 1/6 by construction. Neither this control nor passing software tests measures a domain-verifier benefit.

The notebook runs all four arms with identical retrieved inputs for B–D. Compare C versus D per case and per paper, including lost coverage, corrected errors and newly introduced errors. Report counts for abstention precision and recall, material/condition mix-ups, mechanistic overclaims, and extraction failures. A human reviewer should grade citation entailment and exact locator separately. A retrieval failure must remain visible in the denominator. With this sample size, report counts with each rate.

Freeze the model revision, retrieval settings, prompts, verifier commit and DOI allocations before collecting predictions on the reserved papers. Keep every paraphrase, supplementary file, preprint and derivative of each reserved paper on the test side. Reserve more papers for a meaningful estimate of generalization. Independent labels, a completed Qwen run and a held-out comparison are pending.
