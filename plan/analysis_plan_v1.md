# Pre-specified analysis plan (사전계획) — Silent errors in text-mining analysis code

Version 1, fixed 2026-12-12 before main data collection and main fault-injection runs (pilot runs on ≤150 notebooks and ≤1,000 documents per corpus were used only to test code and estimate runtime).

## Research questions
- RQ1 (prevalence): How prevalent are code patterns associated with silent text-mining errors in public Python Jupyter notebooks that perform topic modelling, term-frequency analysis or lexicon-based sentiment analysis?
- RQ2 (consequence): When each error is injected into an otherwise correct reference pipeline, how much do reported results change on public corpora, and does the change depend on corpus, language, model and setting?
- RQ3 (detection): How often do generic linters (pylint, ruff) and lightweight invariant checks detect the injected errors, and how often do the invariant checks raise false alarms on correct pipelines?

## Error types (derived before this study from a practitioner audit of a reused notebook template; 14 result-changing errors, A1–A14)
F1 topic-id off-by-one; F2 truncated-vocabulary denominator; F3 aggressive document-frequency filter; F4 lexicon–tokenizer mismatch with unmatched documents scored as zero; F5 substring term matching; F6 permutation p-value without +1 correction; F7 weights parsed from rounded topic strings; F8 plt.show() before savefig; F9 English-only sentence embedding applied to Korean text. (Static detectors D1–D10 map to these; D10 = swallowing bare except.)

## RQ1 design
- Sampling frame: GitHub code search for .ipynb (query families q1–q7: LdaModel, filter_extremes, BERTopic, CountVectorizer+max_features, SentimentIntensityAnalyzer, opinion_lexicon/KNU/SentiLex, LatentDirichletAllocation), size-sliced; target up to ~4,000 unique notebooks.
- Inclusion: valid nbformat JSON, Python, uses at least one text-analysis API listed above; exclude >20 MB.
- Deduplication: exact normalized-code duplicates counted once; clone rate reported.
- Detectors: AST rules D1–D10 (rule text fixed in detector_rules.md before the main run).
- Primary estimand: per-detector share of unique notebooks with ≥1 hit, Wilson 95% CI; precision from a random sample of up to 30 hits per detector (seed 2026), Wilson CI; precision-adjusted prevalence.
- Secondary: any-detector share, co-occurrence, by query family, clone rate.
- Privacy: no repository names/owners in publications; findings are aggregate.

## RQ2 design
- Corpora: 20 Newsgroups (English), NSMC (Korean, gold sentiment), IMDB (English, gold sentiment); 5,000 documents each (seed 2026, label-stratified where labels exist).
- Models/settings: gensim LDA k ∈ {10, 20}, seeds 1–5; BERTopic (all-MiniLM-L6-v2 English; paraphrase-multilingual-MiniLM-L12-v2 Korean), 3 seeds; max_features m ∈ {100, 300, 1000, 5000}; no_above ∈ {0.05, 0.1, 0.2} vs 0.5; n_perm ∈ {100, 1000}.
- Outcome per fault: F1 share of displayed rows with keywords and document counts from different topics, mean absolute displayed share error, Spearman ρ of topic sizes, agreement of the "most negative topic"; F2 top-20 term-share inflation ratio; F3 % of reference top-10 topic words removed, vocabulary size, NPMI, Hungarian-matched Jaccard; F4 coverage, mean sentiment, accuracy vs gold, Cohen's d between gold groups; F5 overcount ratio; F6 frequency of p = 0; F7 ties/rank changes after 3-decimal rounding; F8 blank-figure check; F9 outlier share, topic size distribution, coherence.
- Uncertainty: medians/IQR over seeds; document-bootstrap 95% CIs (1,000 reps, seed 2026) for key measures.
- Materiality (descriptive, with sensitivity): a result change is called "material" if it alters the reported quantity by ≥10% relative (shares, inflation) or changes a top-ranked conclusion (most negative topic, top-10 keywords by ≥20%). These are operational thresholds for reporting, not universal standards; results are also reported continuously.

## RQ3 design
- Each fault is a minimal mutant script of the reference pipeline. Record: run completion without exception; pylint (default) and ruff (default; --select ALL) messages located on the mutated line(s).
- Invariant checks I1–I9 (mapping, share denominator, retention >20% [sensitivity 10/30%], lexicon coverage <30% [from the audit; sensitivity 20/40%], boundary ratio >1.05, p-value floor 1/(n+1), weight precision, non-blank figure, script–model language match).
- Metrics: detection rate per fault (mutation score) and false-alarm rate on correct pipelines over all corpus×seed×setting configurations, Wilson 95% CIs.
- Pre-specified expectation (not a confirmatory hypothesis test): generic linters will flag few or none of the semantic faults; invariant checks will flag most faults with low false-alarm rates.

## Deviations
Any change after this commit is recorded in EXP_실험/deviations.md with time and reason.

## Decisions taken from the pilot (before this commit)
- q6 is the union of four searches (opinion_lexicon, SentiLex, "KNU SentiWord", 감성사전) because code search does not support OR.
- Size slicing (12 ranges) only for queries with >1,000 results; cap 3,000 hits per family, allocated proportionally across ranges; within a range GitHub's best-match order (not random) — a stated limitation.
- Pilot notebooks (n = 145) are excluded from the main sample because detector rules were tuned on them.
- D4 explicit-zero path requires that the zero-filled scores are later averaged; D5 ignores loops over emoji/punctuation lists; D8 flags plt.savefig after plt.show() in the same cell; D9 counts Hangul only in code strings or outputs.
- D7 primary rule: weights recovered by parsing formatted topic strings and then converted to numbers; display-only parsing is reported separately (descriptive).
- Precision: all flags are labelled when a detector has <30 flags.
- Lexicon/corpus licences: KnuSentiLex and IMDB are used for research only and are not redistributed.
