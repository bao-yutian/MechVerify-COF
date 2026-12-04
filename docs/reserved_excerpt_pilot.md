# Reserved-paper excerpt pilot

The two DOIs reserved before development supply six new atomic claims. They are evaluator-authored test statements. The input unit is the displayed abstract excerpt, not the whole paper. The passages are supplied manually to isolate verification from search. H01–H06 are excluded from development. Model behavior is frozen at commit 688dcc67ba7ba763fb923d03eb59cf1d50c58f16. Do not use these items for prompt selection or to modify verification rules and then report the modified system on these same items as unseen.

A sees the claim and DOI. B receives the same claim, DOI and fixed excerpt. C and D use the existing paired verification pipeline. The evidence budget and decoding settings match the earlier development comparison. Keep engineering errors in the denominator. A answers from prior knowledge and may have seen the publications during pretraining.

Independently assign each excerpt-relative label before viewing inference outputs. Record whether the same system and route are compared, the exact supporting words where present, and why the evidence rules a claim in or out. If the excerpt does not address a decisive condition or measurement, use INSUFFICIENT. Review disagreement at the claim level. Leave the experiment unscored until independent review. Report paired counts and coverage as a six-claim pilot across two papers. Paper-level verdicts, SI review, automatic retrieval performance and population-level improvement are separate questions.

[Evidence and six claims](../data/reserved_excerpt_pilot.json)

## Scoring the archived run

The [independent review form](../data/reserved_excerpt_review.csv) accepts one packet label, a short evidence rationale and the reviewer for each ID. Keep it separate from predictions during review. After annotation, from the repository root run:

```sh
python -m analysis.score_reserved_excerpts data/reserved_excerpt_review.csv results/reserved-0.json results/reserved-1.json
```

The command rejects missing labels, repeated cases, incomplete paired runs and changed evidence packets. It keeps engineering failures in the accuracy denominator. A signed-off paper-level judgment can differ from a judgment based only on the excerpt.
