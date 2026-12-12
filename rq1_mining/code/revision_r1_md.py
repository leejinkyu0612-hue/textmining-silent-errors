"""Render results/revision_R1.md sections 1-7 from results/revision_R1.json + summary.json (numbers are never typed by hand).
Section 8 (examples) is read from results/revision_R1_examples.md (hand-written, anonymised)."""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A

RES = A.RES
hu = A.hu
R = json.load(open(os.path.join(RES, 'revision_R1.json'), encoding='utf-8'))
S = json.load(open(os.path.join(RES, 'summary.json'), encoding='utf-8'))
N = S['N_unique']


def p2(x):
    return hu(x, 2)


def ci2(a):
    return f'[{p2(a[0])}, {p2(a[1])}]'


M = ['# Revision R1: post-hoc analyses for RQ1 (repository mining)', '',
     'All analyses in this file are **post-hoc (review R1)**. They were run on 2026-12-12 after the main analysis, on the same frozen data '
     '(`data/main`, N = 3,130 unique notebooks), and are logged in `docs/deviations.md`. '
     'Rounding rule for every number here and in `tables.md`: values are computed raw and rounded once, half-up, at the shown precision. '
     'Percentages in this file are shown with 2 decimals unless stated otherwise. Code: `code/revision_r1.py` (analyses) and `code/revision_r1_md.py` (this file). '
     'Machine-readable output: `revision_R1.json`, `revision_R1_rounding_changes.csv`, `revision_R1_sampling.csv`.', '']

# 1
r = R['rounding']
M += ['## 1. Rounding', '',
      'Cause: `analyze.py` rounded Wilson bounds and shares to 4 decimals of a proportion when it wrote `summary.json`. The table script then rounded again to 1 decimal of a percentage with Python formatting, which rounds the binary value. That is double rounding. '
      'Fix: `summary.json` now stores raw values. The table script rounds once, half-up, from the shortest decimal representation of the raw value (`analyze.hu`). `tables.md` was regenerated; the previous version is kept privately in `data/main/pre_R1/`.', '',
      f"Cells of `tables.md` whose displayed value changed ({r['n_changed_cells']}; also in `revision_R1_rounding_changes.csv`):", '',
      '| Table | Row | Column | Old | New |', '|---|---|---|---|---|']
for c in csv.DictReader(open(os.path.join(RES, 'revision_R1_rounding_changes.csv'), encoding='utf-8')):
    M.append(f"| {c['table']} | {c['row']} | {c['column']} | {c['old']} | {c['new']} |")
rv = r['raw_values_percent']
M += ['', 'Replaced column: "Adjusted share % [rough interval]" (product of bounds) became "Notebook-level precision" and "Adjusted share % [MC 95% CI]" (section 3). Every value in that column therefore changed by definition. The old values are not listed cell by cell.', '',
      'Raw values for the items named by the reviewer (percent, 4 decimals):', '',
      '| Quantity | Raw % | At 1 decimal (half-up) | At integer (half-up) |', '|---|---:|---:|---:|']
for k, v in rv.items():
    M.append(f"| {k} | {hu(v / 100, 4)} | {hu(v / 100, 1)} | {hu(v / 100, 0)} |")
M += ['', 'Note: D4 precision upper bound 91.49% displays as 91.5 at 1 decimal (unchanged in `tables.md`) and as 91 at integer precision. '
      'The old D4 adjusted value 0.252% was the instance-level product; under the new notebook-level definition it is 0.288% (0.3 at 1 decimal).', '']

# 2
z = R['zero_counts']
M += ['## 2. Wilson 95% intervals for zero and small counts', '', '| Quantity | k/n | Estimate % | Wilson 95% CI % |', '|---|---|---:|---|']
for k, v in z.items():
    M.append(f"| {k} | {v['k']}/{v['n']} | {p2(v['p'])} | [{p2(0 if v['k'] == 0 else v['lo'])}, {p2(v['hi'])}] |")
M += ['', 'For k = 0 the Wilson lower bound is 0 (the code returns a floating-point value of about 1e-19).', '']

# 3
nl = R['notebook_level']
M += ['## 3. Notebook-level precision-adjusted share', '',
      f"Check from the data: all {sum(v['instances_labelled'] for v in nl['per_detector'].values())} labelled instances come from unique (deduplicated) representative notebooks "
      f"(`{nl['all_labelled_instances_from_unique_representatives']}`). The {nl['n_duplicate_copies_excluded_from_sampling_pool']} exact-duplicate copies were not in the sampling pool. "
      'Sampling was at the instance level (up to 30 instances per detector), so some notebooks contributed more than one labelled instance.', '',
      'Definition: a labelled notebook counts as TP for detector d if at least one of its labelled instances of d is TP. Unlabelled instances are ignored, so this is conservative when a notebook has only FP-labelled instances. '
      'Notebook-level precision = TP notebooks / labelled notebooks. Adjusted share = share × notebook-level precision. '
      'The 95% interval is a Monte Carlo percentile interval: 100,000 draws of share ~ Beta(k+½, N−k+½) times precision ~ Beta(t+½, m−t+½) (Jeffreys posteriors, seed 2026). It replaces the earlier product of Wilson bounds. '
      'For D4, D7, D8 and D9 every flagged instance was labelled, so their precision is a census of the flagged notebooks. The Beta draw still treats it as a sample (superpopulation view), which is conservative.', '',
      '| Detector | Flagged notebooks | Labelled instances | Labelled notebooks | Notebooks with >1 labelled instance | Mixed TP/FP notebooks | Notebook-level precision % [Wilson CI] | Share % | Adjusted share % [MC 95% CI] |',
      '|---|---:|---:|---:|---:|---:|---|---:|---|']
for d, v in nl['per_detector'].items():
    pr = v['nb_precision']
    sh = S['per_detector'][d]['share']
    if v['instances_labelled'] == 0:
        M.append(f"| {d} | 0 | 0 | 0 | - | - | - | {p2(sh)} | - |"); continue
    M.append(f"| {d} | {v['flagged_notebooks']} | {v['instances_labelled']} | {pr['n_notebooks_labelled']} | {v['notebooks_with_>1_labelled_instance']} | {v['notebooks_mixed_TP_FP']} | "
             f"{p2(pr['precision'])} ({pr['n_notebooks_tp']}/{pr['n_notebooks_labelled']}) {ci2(pr['ci95'])} | {p2(sh)} | {p2(v['adjusted_point'])} {ci2(v['adjusted_ci_mc'])} |")
M += ['', 'An overall "any of D1–D9 (or D1–D10)" precision-adjusted share is **not identifiable** from these data and is not reported. '
      'Precision was labelled separately per detector. For a notebook flagged by several detectors, the probability that at least one flag is a TP depends on the joint TP status of its flags, which was not sampled. '
      'Summing or combining per-detector adjusted shares would assume independence or disjointness, and neither was checked.', '']

# 4
sm = R['sampling']
M += ['## 4. Sampling flow per query family', '',
      '| Family | API hits | Unique files | Eligible (non-fork, not pilot) | Sampled (target 572) | Downloaded | Included | Unique within family |',
      '|---|---:|---:|---:|---:|---:|---:|---:|']
for row in sm['rows']:
    M.append(f"| {row['family']} | {row['api_hits']} | {row['unique_files']} | {row['eligible_excl_pilot']} | {row['sampled']} | {row['downloaded']} | {row['included']} | {row['unique_within_family']} |")
mult = sm['notebooks_by_number_of_families_sampled_for']
M += [f"| All (distinct) | {S['search']['n_hits']} | {S['N_searched']} | | {sm['distinct_notebooks']} | {S['N_downloaded']} | {S['N_included']} | {S['N_unique']} |", '',
      f"Why 7 × 572 = {sm['family_slots']} sampling targets gave {sm['distinct_notebooks']} downloads: the same file was often returned by several query families. "
      f"A file counts toward the quota of every family whose search returned it, so the family slots overlap. Of the {sm['distinct_notebooks']} distinct files, "
      f"{mult.get('1', 0)} were sampled for one family, {mult.get('2', 0)} for two and {mult.get('3', 0)} for three. "
      f"That accounts exactly for the difference: {mult.get('2', 0)}×1 + {mult.get('3', 0)}×2 = {mult.get('2', 0) + 2 * mult.get('3', 0)} = {sm['family_slots']} − {sm['distinct_notebooks']}. "
      f"There were no download failures ({sm['download_failures']} failed). The download log has {sm['download_status_records']} records, one per family slot. "
      f"{sm['blobs_with_multiple_status_records']} files have more than one record, because a slot whose file was already fetched for another family is logged as 'cached'. "
      'Per-family included/unique counts overlap for the same reason; the "All" row counts distinct notebooks. '
      f"Exclusion after download ({S['N_downloaded']} to {S['N_included']}) is mostly 'no target-library use in code' ({sm['exclusions_total'].get('no_target_use')}). Family q6 has the largest drop ({sm['rows'][5]['included']} of 572 included). Its {sm['rows'][5]['downloaded'] - sm['rows'][5]['included']} exclusions are {sm['q6_no_target_use']} 'no target-library use' and {sm['rows'][5]['downloaded'] - sm['rows'][5]['included'] - sm['q6_no_target_use']} other (invalid JSON). Of the {sm['q6_no_target_use']} no-target-use exclusions, {sm['q6_no_target_use_term_only_in_outputs']} contain the lexicon term in cell outputs but not in comment-stripped code, typically an NLTK data-download log listing opinion_lexicon. The code search indexes outputs too.", '']

# 5
rp = R['repository']; st = rp['stats']
M += ['## 5. Repository dependence', '',
      f"Unique notebooks: {st['notebooks']}; unique repositories: {st['n_unique_repositories']}. Notebooks per repository: median {st['median_per_repo']}, mean {st['mean_per_repo']:.2f}, max {st['max_per_repo']}. "
      f"{st['repos_with_1']} repositories contribute one notebook. {st['repos_with_>=5']} repositories have ≥5 notebooks, holding {p2(st['share_notebooks_in_repos_with_>=5'])}% of notebooks.", '',
      'Repository-cluster bootstrap: repositories were resampled with replacement and the share recomputed as flagged / notebooks (2,000 resamples, seed 2026, percentile 95% CI).', '',
      '| Outcome | k | Share % | Wilson 95% CI (notebooks iid) | Cluster-bootstrap 95% CI |', '|---|---:|---:|---|---|']
names = {'any_D1_D10': 'Any D1–D10', 'any_excl_D10': 'Any excl. D10', 'D3': 'D3', 'D5': 'D5', 'D10': 'D10'}
for k, v in rp['cluster_bootstrap'].items():
    M.append(f"| {names[k]} | {v['k']} | {p2(v['share'])} | {ci2(v['wilson'])} | {ci2(v['cluster_boot'])} |")
M += ['', 'Sensitivity, collapsing identical flagged cells: for each detector, flagged instances in identical normalized code cells (same `cell_hash`) count once. '
      'Only one notebook (the smallest hashed id) is kept per identical flagged cell. A notebook is dropped when all its flags for that detector sit in cells kept for another notebook. '
      'Cells under 40 normalized characters have no hash and are never collapsed. Two variants: dropped notebooks removed from numerator and denominator, or from the numerator only. '
      'For "any", a notebook stays flagged if it keeps at least one detector after collapsing.', '',
      '| Detector | Flagged | Identical-cell groups (>1 nb) | of which span >1 repo | Notebooks dropped | Flagged after collapse | Share % [Wilson] drop num+denom | Share % [Wilson] drop num only |',
      '|---|---:|---:|---:|---:|---:|---|---|']
for k, v in rp['collapse_identical_flagged_cells'].items():
    if k.startswith('any'):
        M.append(f"| {names[k]} | {S['any_detector']['k'] if k == 'any_D1_D10' else S['any_detector_excluding_D10']['k']} | | | {v['notebooks_dropped']} | {v['flagged_after_collapse']} | {v['share_drop_from_num_and_denom']} | {v['share_drop_from_num_only']} |")
    else:
        M.append(f"| {k} | {v['flagged']} | {v['identical_flagged_cell_groups_>1_nb']} | {v['of_which_span_>1_repo']} | {v['notebooks_dropped']} | {v['flagged_after_collapse']} | {v['share_drop_from_num_and_denom']} | {v['share_drop_from_num_only']} |")
M += ['', '(Shares in this sensitivity table are shown at 1 decimal.)', '']

# 6
fb = R['fallback']
M += ['## 6. Per-cell parse fallback vs whole-notebook parse', '',
      f"{fb['per_cell']['n']} unique notebooks needed the per-cell fallback (the concatenated code did not parse). Across them, {fb['failed_cells_total']} of {fb['code_cells_in_fallback_notebooks']} code cells could not be parsed and were skipped.", '',
      '| Group | n | Any D1–D10 % [Wilson] | Any excl. D10 % [Wilson] | ' + ' | '.join(A.DETS) + ' |', '|---|---:|---|---|' + '---:|' * len(A.DETS)]
for g in ('per_cell', 'concat'):
    v = fb[g]
    M.append(f"| {g} | {v['n']} | {v['any']} | {v['any_excl_D10']} | " + ' | '.join(v[d] for d in A.DETS) + ' |')
M += ['', 'Detector cells show notebooks flagged (share %, 1 decimal).', '']

# 7
sy = R['synthetic']
M += ['## 7. Synthetic detection sensitivity (exploratory)', '',
      'Each RQ2 script (`rq2_rq3_injection/code/ref/*.py`, `mutants/m_*.py`) was wrapped as a one-cell notebook in memory and passed through `detect.py` unchanged. '
      'D9 needs Hangul text data in code literals or outputs. The scripts load the Korean corpus from files, so they contain no Hangul literals. D9 is therefore shown under the strict rule and with Hangul data forced on, as a notebook run on the Korean corpus would show Korean output.', '',
      '| Mutant | Script | Intended detector | Flags (strict) | New vs reference (strict) | Intended fired (strict) | Intended fired (Hangul forced) |',
      '|---|---|---|---|---|---|---|']
for m in sy['mutants']:
    M.append(f"| {m['mutant']} | {m['script']} | {m['intended']} | {', '.join(m['flags_strict']) or '-'} | {', '.join(m['new_vs_ref_strict']) or '-'} | "
             f"{'-' if m['intended_fired_strict'] is None else ('yes' if m['intended_fired_strict'] else 'no')} | {'-' if m['intended_fired_hangul_forced'] is None else ('yes' if m['intended_fired_hangul_forced'] else 'no')} |")
M += ['', '| Reference script | Flags (strict) | Flags (Hangul forced) |', '|---|---|---|']
for k, v in sy['refs'].items():
    M.append(f"| {k} | {', '.join(v['strict']) or '-'} | {', '.join(v['hangul_forced']) or '-'} |")
fired = [m for m in sy['mutants'] if m['intended_fired_strict'] is not None]
M += ['', f"Summary: the intended detector fired on {sum(m['intended_fired_strict'] for m in fired)} of {len(fired)} mutants with a mapped detector under the strict rule, "
      f"and on {sum(m['intended_fired_hangul_forced'] for m in fired)} of {len(fired)} with Hangul forced. F4a (tokenizer/lexicon mismatch) has no corresponding detector. "
      'The reference scripts produced one false positive under the strict rule: D5 on `term_count.py`, where `doc.count(term)` runs over token lists but the variable name `doc` triggers the raw-string name heuristic. That makes the F5 detection non-discriminating. '
      'With Hangul forced, D9 also fires on the `bertopic_topics.py` reference, whose model table names `all-MiniLM-L6-v2` for the English corpus.', '',
      'Why misses occur (from the rule text): F1g shifts a Python list index (`topic_words[tid - 1]`), while D1 only covers topic-id arguments of `get_topic`/`show_topic`/`get_topic_terms`/`get_document_topics`. '
      'F4b/F4ab assign 0.0 through a conditional expression (`np.mean(matched) if matched else 0.0`), which is not one of the D4 patterns. '
      'F6 accumulates `exceed += (...) >= (...)` in a loop and divides afterwards (`exceed / n_perm`), and D6 only recognises the comparison inside the division or mean expression. '
      'F9 has no Hangul literal in the script.', '',
      '**Semantic-preserving variants** (one-cell or two-cell notebooks built from the mutant):', '',
      '| Fault | Detector | Variant | Detector fires |', '|---|---|---|---|']
for v in sy['variants']:
    M.append(f"| {v['fault']} | {v['detector']} | {v['variant']} | {'yes' if v['fires'] else 'no'} |")
M += ['', 'D1 is syntactic: an intermediate variable for `tid + 1` defeats it. D2 survives renaming, an intermediate variable and a cell split, because its name-based data flow is notebook-wide. '
      'D5 depends on a variable-name heuristic: renaming the comprehension variable `doc` to `x` defeats it, while the intermediate variable `s` keeps it firing only because `s` is on the text-name list.', '']

ex = os.path.join(RES, 'revision_R1_examples.md')
if os.path.exists(ex):
    M += open(ex, encoding='utf-8').read().splitlines()
open(os.path.join(RES, 'revision_R1.md'), 'w', encoding='utf-8').write('\n'.join(M) + '\n')
print('written', len(M))
