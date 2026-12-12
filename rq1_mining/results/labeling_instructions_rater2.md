# Rater 2 labelling instructions (RQ1 precision labels, post hoc, review R1)

Rater 2: OpenAI GPT-6.2 Sol, run through an agent runtime on 12 Dec 2026. The runtime exposed no temperature control. Rater 2 was blind to rater 1's labels and to the full notebooks. Its inputs were `rater2/detector_rules.md` (identical to `results/detector_rules.md`) and `rater2/blinded_instances.jsonl`. Its output is `rater2/rater2_labels.csv`.

Instruction text, verbatim:

> Read detector_rules.md fully (detector definitions D1–D10 and the labelling rule) and blinded_instances.jsonl (157 flagged code instances; fields instance_id, detector, subtype, snippet, cell_code). Do not open any other file. For each instance decide, by the written rule and the surrounding cell: TP (an instance of the silent error the detector targets, in context), FP (pattern matched but not an error in context: deliberate, unrelated, or harmless), IND (cannot be decided from the cell). Give confidence (high/medium/low) and a one-sentence rationale.
