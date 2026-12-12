# Second independent rater (post-hoc, review R1)

Rater 1: LLM-assisted inspection by the agent that ran the study (labels in precision_labels.csv). Rater 2: a different model family (OpenAI GPT-6.2 Sol, run 2026-12-12) labelled the same 157 instances blind to rater 1, using only detector_rules.md and the code cell (TP / FP / IND). For agreement, IND is counted as not-TP.

| Detector | n | R1 TP | R2 TP | R2 IND | Both TP (lower) | Either TP (upper) | Agreement | Cohen's kappa |
|---|---|---|---|---|---|---|---|---|
| D2 | 30 | 0 | 0 | 0 | 0 (0.0%; 0.0–11.4) | 0 (0.0%; 0.0–11.4) | 100.0% | n/a |
| D3 | 30 | 29 | 1 | 10 | 1 (3.3%; 0.6–16.7) | 29 (96.7%; 83.3–99.4) | 6.7% | 0.00 |
| D4 | 19 | 15 | 5 | 3 | 5 (26.3%; 11.8–48.8) | 15 (78.9%; 56.7–91.5) | 47.4% | 0.17 |
| D5 | 30 | 15 | 13 | 5 | 11 (36.7%; 21.9–54.5) | 17 (56.7%; 39.2–72.6) | 80.0% | 0.60 |
| D7 | 9 | 7 | 2 | 0 | 2 (22.2%; 6.3–54.7) | 7 (77.8%; 45.3–93.7) | 44.4% | 0.15 |
| D8 | 7 | 6 | 6 | 0 | 6 (85.7%; 48.7–97.4) | 6 (85.7%; 48.7–97.4) | 100.0% | 1.00 |
| D9 | 2 | 2 | 0 | 2 | 0 (0.0%; 0.0–65.8) | 2 (100.0%; 34.2–100.0) | 0.0% | 0.00 |
| D10 | 30 | 12 | 16 | 4 | 9 (30.0%; 16.7–47.9) | 19 (63.3%; 45.5–78.1) | 66.7% | 0.34 |
| ALL | 157 | 86 | 43 | 24 | 34 (21.7%; 15.9–28.7) | 95 (60.5%; 52.7–67.8) | 61.1% | 0.26 |

Main disagreement: D3 (aggressive document-frequency filter). Rater 2 judged 18/30 as deliberate (the cut-off is stated in a comment or exercise text) and 10/30 as undecidable from the cell; rater 1 had judged 29/30 as instances of the risky configuration. The disagreement reflects whether a stated, intended low cut-off counts as an error; it cannot be decided from code alone.