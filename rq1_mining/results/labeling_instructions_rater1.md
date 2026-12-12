# Rater 1 labelling instructions (RQ1 precision labels)

Rater 1 = "LLM-assisted inspection (agent)": the AI agent (Anthropic Claude, running in the Aside agent runtime) that built the RQ1 pipeline, labelling in the same working session on 2026-12-12 (pilot and main). There was **no separate labelling prompt file**. The instructions in effect are reproduced verbatim below, in four parts. Nothing was added to them for labelling.

Conditions that differ from rater 2: rater 1 was **not blind**. It had written the detectors and could open any file, including the full notebooks. Each instance was shown with its full flagged cell (`cell_code` in `data/main/precision_queue.jsonl`), printed by the helper `data/view_queue.py` (12 lines before and 8 after the flagged line by default). Labels were TP/FP only (no IND option), with confidence and a one-sentence rationale. They were stored in `data/main/labels_*.json` and merged into `results/precision_labels.csv` by `data/main/_merge_labels.py`.

## A. Task message from the research lead (Phase A), item 5, verbatim

> 5. Precision check: for each detector, randomly sample up to 30 flagged instances (seed 2026) and label each TP/FP against the written rule definition and the surrounding cell (does the flagged code actually produce the described wrong result in context?). Save mine\results\precision_labels.csv with a column `reviewer` = "LLM-assisted inspection (agent)" — be honest that this was done by you, an AI agent. In the pilot, do this on whatever is flagged.

## B. Follow-up message from the research lead (before the main run), labelling sentences, verbatim

> Rare detectors: label every flag if <30.

> Then run the full pipeline detached, do the precision labelling honestly (reviewer = LLM-assisted inspection (agent)), run summarize,

## C. Pre-main design change 10 (`results/design_changes_before_main.md`), verbatim

| 10 | 10:35 | Precision: when a detector has fewer than 30 flags in the main run, **every** flag is labelled. Otherwise a random 30 are labelled (seed 2026). Labels are TP/FP with a confidence level (high/medium/low) and a rationale. Reviewer = "LLM-assisted inspection (agent)". | Decision by the research lead. | Precision |

## D. Written rules (`results/detector_rules.md`, identical to the copy given to rater 2), verbatim

The labelling rule is the section "Precision labelling (step 5)" at the end. The detector definitions above it are the "written rule definition" referred to in A.

    # RQ1 detector rules (implemented in `code/detect.py`)
    
    Version: 2026-12-12 (Phase A, pilot). Rules are applied to the code cells of each included notebook.
    
    ## Pre-processing (all detectors)
    
    - Code cells are taken in notebook order. Lines whose first non-blank character is `%` or `!` (IPython magics / shell) and bare `name?` help lines are blanked (line numbers are kept).
    - The cleaned cells are concatenated and parsed with Python's `ast` (Python 3.11 grammar). If the concatenation fails to parse, every cell is parsed on its own; cells that still fail are recorded (`failed_cells`) and skipped.
    - AST nodes are visited in source order (line, column), so simple data-flow ("taint") sets built from assignments only see assignments that occur earlier in the notebook. Taint is by variable name, notebook-wide (no scoping).
    - Each flagged instance records detector id, subtype, code-cell index, line within the cell and a 3-line snippet (snippets are kept locally in `data/`, never published).
    - One instance per (detector, cell, line).
    
    ## D1 Topic-id shift
    Flag a call `X.get_topic(a)`, `X.show_topic(a)` or `X.get_topic_terms(a)` where the topic-id argument (first positional argument, or keyword `topicid`/`topic_id`/`topic`) is a binary expression `e + 1`, `1 + e` or `e - 1`. Also flag a subscript of a `get_document_topics(...)` call result whose index is such an expression (`model.get_document_topics(bow)[k+1]`).
    
    ## D2 Truncated-vocabulary denominator
    1. Vectorizer variables: targets of `CountVectorizer(...)`/`TfidfVectorizer(...)` constructed with a `max_features=` keyword (not `None`).
    2. Tainted outputs: targets of any later assignment whose right-hand side contains a vectorizer variable, an already tainted name, or an inline `CountVectorizer(max_features=...)` call (e.g. `X = cv.fit_transform(d)`, `A = X.toarray()`, `df = pd.DataFrame(X.toarray())`). Right-hand sides that touch `get_feature_names(_out)`, `vocabulary_`, `stop_words_`, `get_params` or `shape` are not tainted (vocabulary lists, not counts).
    3. Sum names: targets of a non-division assignment whose value contains `T.sum(...)` or `sum(T)`/`np.sum(T)` with `T` tainted (e.g. `total = X.sum()`).
    4. Flag a division (`/`, `//`, `/=`, `np.divide(a, b)`, `.div(b)`, `.truediv(b)`) whose denominator contains `T.sum(...)`/`np.sum(T)` over a tainted name, or a sum name.
    Intended error: relative frequencies/proportions computed against a total restricted to the top-`max_features` vocabulary.
    
    ## D3 Aggressive document-frequency filter
    Flag `filter_extremes(no_above=x)` (keyword or 2nd positional argument) with a numeric literal `x <= 0.2`, or `CountVectorizer`/`TfidfVectorizer(max_df=x)` with a float literal `x <= 0.2` (integer `max_df` is an absolute count and is not flagged).
    
    ## D4 Lexicon unmatched-as-zero
    Only in notebooks whose code mentions a sentiment lexicon (regex: `opinion_lexicon|SentiWord|SentiLex|KNU|감성사전|afinn|lexicon|positive[-_ ]words|negative[-_ ]words|senti(ment)?_?dic|sentiment_dict|polarity_dict|word_score|sentiword`, case-insensitive). Flag:
    - (i) `sum/mean/np.mean/np.sum/np.average/np.nanmean/statistics.mean/median(<list/generator comprehension containing d.get(w, 0)>)`;
    - (ii) `<expr containing d.get(w, 0)>.mean()/.sum()` (e.g. `.map(lambda w: d.get(w, 0)).mean()`);
    - (iii) `s += <expr containing d.get(w, 0)>` inside a `for`/`while` loop;
    - (iv) `lst.append(<expr containing d.get(w, 0)>)` inside a loop, followed later by `sum/mean(lst)`;
    - (v) inside a loop, `if w in lex: ... else: lst.append(0)` (or `s = 0` followed by `lst.append(s)`; or the `not in` mirror), **and** that list is later averaged: `mean/np.mean/np.average/np.nanmean/statistics.fmean(... lst ...)` or `sum(lst)/len(lst)` (the instance is reported at the zero-assignment line). *(Pilot refinement: the averaging requirement was added after the pilot showed an unused zero list.)*
    `d.get(w, 0)` means a `.get` call with two arguments whose second is the literal `0`/`0.0`.
    Intended error: tokens/documents with no lexicon coverage are silently scored as neutral 0 and enter the per-document sum/mean.
    
    ## D5 Substring term matching
    A value is treated as a *raw string* if it is a call to a string method (`lower, upper, read, replace, strip, join, sub, title, casefold, decode, format, str`), or a name that was last assigned a string literal / f-string / such a call, or (fallback) a name matching common text-variable names (`text`, `doc`, `sentence`, `review`, `content`, `tweet`, `comment`, `line`, `title`, `abstract`, ... optionally with `_suffix` or digits, or ending in `_text/_str/_doc/...`). Names last assigned a list/set/dict/comprehension or a tokenizer/`split`/`keys`/... call, and names matching token/list-like patterns (`token`, `words`, `vocab`, `list`, `set`, `dict`, `stop`, `terms`, ...), are not raw strings.
    Flag:
    - `kw in S` where `S` is a raw string, `kw` is not a single character / non-alphabetic / URL-hashtag-mention literal (nor a loop/comprehension variable iterating over a literal list made only of such items, e.g. emoji or punctuation; pilot refinement), and the comparison sits in a counting context (inside a comprehension, generator, lambda, an `if` inside a `for`, or an argument of `sum/len/mean/count/value_counts/apply/map`);
    - `S.count(kw)` with one argument on a raw string `S` (same literal exclusion);
    - pandas `s.str.contains(kw)` / `s.str.count(kw)` whose pattern contains no `\b` word boundary (and, when the pattern is a variable, no `\b` in its assignment), used in a counting/aggregation context (inside `sum/len/mean/count/value_counts`, followed by `.sum()/.mean()/.value_counts()`, or inside a loop/comprehension).
    
    ## D6 Permutation p-value without +1
    Only in notebooks whose code matches `\bperm|permut|shuffl|null_dist|surrogate|bootstrap|resampl`. A *null comparison* is a `>=`, `>`, `<=` or `<` comparison where one of the names involved matches `null|perm|shuf|rand|boot|sim|surr|dist|resamp`. Flag `mean/np.mean/np.average/np.nanmean(<null comparison>)` or `(<null comparison>).mean()`, and a division whose numerator contains a null comparison inside `sum/np.sum/count_nonzero/len/count` when neither numerator nor denominator is of the form `expr + 1`.
    
    ## D7 Parsing print_topics strings
    *Primary rule fixed on 2026-12-12 10:35 KST, before the main run: D7 = parsed weights converted to numbers.*
    
    Formatted-topic values: results of `print_topics(...)`, `print_topic(...)` and `show_topics(...)` (unless `formatted=False`), names assigned from expressions containing them, and `for`-loop and comprehension targets iterating over them (taint by name).
    
    *Parse calls* on a formatted-topic value: `V.split(s)`/`V.rsplit(s)` where the literal `s` contains `*` or `+`, and `re.findall/sub/search/split/match/finditer/fullmatch(pattern, V)`.
    
    *Parsed provenance:* names assigned from expressions containing a parse call or a parsed name, and `for`/comprehension targets iterating over such expressions. This is computed in two passes over the notebook so that comprehension targets are resolved.
    
    **D7 (primary)** is flagged at a numeric conversion whose argument derives from a parse call: `float(x)`, `pd.to_numeric(x)`, `Decimal(x)`, `np.float64/float32(x)`, `ast.literal_eval(x)`, `x.astype(float|'float..'|np.float..)`, `np.array/asarray/pd.Series/DataFrame(x, dtype=float..)`, or `map(float, x)`. There is one instance per conversion that links at least one not-yet-converted parse call. Intended error: topic-word weights recovered from rounded (3-decimal) formatted strings and then used numerically.
    
    **D7d (secondary, descriptive only):** parse calls whose result is never numerically converted (display-only parsing or word extraction). This is reported as a separate count. It is not a detector and gets no precision labelling. Flag `V.split(s)`/`V.rsplit(s)` where `V` is (derived from) a formatted-topic value and the literal `s` contains `*` or `+`, and `re.findall/sub/search/split/match/finditer/fullmatch(pattern, V)` on such a value.
    
    ## D8 Show-before-savefig
    Within one cell, in source order: a `plt.show()` (or `pyplot.show()` / `pylab.show()`) followed by `plt.savefig(...)` with no intervening figure-creating or drawing call (`plt.figure/subplots/subplot/plot/bar/barh/hist/scatter/imshow/pie/boxplot/...`, any `sns.*`, any `.plot(...)`). `fig.savefig(...)` on an explicit figure object is NOT flagged (an explicit figure object can still be saved after `show()`; the rule targets the implicit current figure).
    
    ## D9 English-only sentence embedding on Korean text
    In notebooks with Hangul *text data* (>= 10 Hangul characters in code string literals plus cell outputs; Hangul only in markdown prose is not counted), flag any string literal naming a non-multilingual sentence-transformers model: `all-MiniLM-L6-v2`, `all-MiniLM-L12-v2`, `all-mpnet-base-v2`, `all-distilroberta-v1`, `paraphrase-MiniLM-L6-v2`, `paraphrase-MiniLM-L3-v2`, `paraphrase-MiniLM-L12-v2`, `paraphrase-mpnet-base-v2`, `paraphrase-albert-small-v2`, `multi-qa-MiniLM-L6-cos-v1`, `multi-qa-mpnet-base-dot-v1`, `multi-qa-distilbert-cos-v1`, `all-MiniLM-L6-v1`, `all-mpnet-base-v1`, `bert-base-nli-mean-tokens`, `roberta-base-nli-mean-tokens`, `distilbert-base-nli-mean-tokens`, `stsb-roberta-base`, `nli-roberta-base-v2` (optionally prefixed `sentence-transformers/`). Models with `multilingual` in the name do not match. (The implicit BERTopic default English model is not counted in D9.)
    
    ## D10 Swallowing bare except
    Flag an exception handler `except:`, `except Exception:` or `except BaseException:` (with or without `as e`) whose body consists only of `pass` and/or `continue` statements.
    
    ## Inclusion (step 2)
    Valid nbformat JSON (v4 `cells` or v3 `worksheets`); Python kernel (kernelspec/language_info mentions python, or no non-Python language declared) with >= 1 parseable code cell; comment-stripped code matches `LdaModel|LdaMulticore|ldamodel|ldamulticore|LdaMallet|BERTopic|LatentDirichletAllocation|NMF|CountVectorizer|TfidfVectorizer|SentimentIntensityAnalyzer|vaderSentiment|vader_lexicon|opinion_lexicon|SentiLex|SentiWord*|KNU*|afinn|textblob|TextBlob|감성사전` (word-bounded). Forks excluded; files > 20 MB excluded. Unique = distinct hash of the concatenated normalized code (tokens without comments/whitespace).
    
    ## Precision labelling (step 5)
    For each detector, up to 30 flagged instances from unique notebooks are sampled (Python `random.Random(2026).sample` over instances sorted by instance id). Each is labelled TP if the flagged code matches the rule *and*, in the context of its cell, would produce the described wrong result (silent error); otherwise FP. Labels were produced by an AI agent ("LLM-assisted inspection (agent)"), not by a human expert.
    

## E. Viewing helper (`data/view_queue.py`), verbatim

```python
"""Private helper: print precision-queue instances with cell context for labelling. Usage: python view_queue.py main D5 [before] [after]"""
import json, sys
tag, det = sys.argv[1], sys.argv[2]
B = int(sys.argv[3]) if len(sys.argv) > 3 else 12
A = int(sys.argv[4]) if len(sys.argv) > 4 else 8
for x in [json.loads(l) for l in open(f'data/{tag}/precision_queue.jsonl', encoding='utf-8')]:
    if x['detector'] != det:
        continue
    code = x['cell_code'].splitlines(); ln = x['line_in_cell']
    print('=====', x['instance_id'], x['subtype'], 'nb', x['nb_id'][:8], 'cell', x['cell_index'], 'line', ln, '/', len(code))
    for i in range(max(0, ln - 1 - B), min(len(code), ln + A)):
        print(f'{i + 1:4d}{">" if i + 1 == ln else "|"} {code[i][:150]}')
```
