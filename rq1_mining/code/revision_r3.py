"""Post-hoc (review R3) checks for RQ1: (1) search completeness per query and size slice from data/search_log.jsonl;
(3) recomputation of the cross-repository code-cell reuse figure. Writes results/revision_R3.json and results/revision_R3.md
(item 2, labelling instructions, is described in the markdown and in labeling_instructions_rater1/2.md)."""
import json, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A
import collect as C

L = [json.loads(l) for l in open(os.path.join(A.DATA, 'search_log.jsonl'), encoding='utf-8')]
g = defaultdict(list)
for x in L:
    g[(x['qid'], x['slice'])].append(x)
first = {k: min(v, key=lambda r: r['page']) for k, v in g.items()}
rng = {k: (min(r['total_count'] for r in v), max(r['total_count'] for r in v)) for k, v in g.items()}
OUT = {'requests': len(L), 'errors': sum(1 for x in L if x['error']), 'incomplete_results_true': sum(1 for x in L if x['incomplete']),
       'groups_with_varying_total_across_pages': sum(1 for k in g if rng[k][0] != rng[k][1]),
       'max_relative_total_variation': max((rng[k][1] - rng[k][0]) / rng[k][1] for k in g if rng[k][1]), 'queries': {}}
for fam, qid, q in C.QUERIES:
    unsliced = first[(qid, 'all')]['total_count']
    sliced = unsliced > 1000
    slices = C.SLICES if sliced else ['all']
    rows = {}
    for s in slices:
        t = first[(qid, s)]['total_count']
        got = sum(r['n_items'] for r in g[(qid, s)])
        rows[s] = {'total_count': t, 'total_count_max_over_pages': rng[(qid, s)][1], 'over_1000': t > 1000, 'retrievable': min(t, 1000), 'retrieved': got,
                   'retrieved_exceeds_page1_total': got > t, 'pages': len(g[(qid, s)])}
    rep = sum(r['total_count'] for r in rows.values())
    ret = sum(r['retrievable'] for r in rows.values())
    got = sum(r['retrieved'] for r in rows.values())
    probe = sum(r['n_items'] for r in g[(qid, 'all')]) if sliced else 0
    OUT['queries'][qid] = {'family': fam, 'query': q, 'unsliced_total_count': unsliced, 'sliced': sliced, 'slices': rows,
                           'sum_reported': rep, 'sum_retrievable': ret, 'sum_retrieved_sliced_pages': got, 'unsliced_probe_hits': probe,
                           'slices_over_1000': sum(r['over_1000'] for r in rows.values()),
                           'share_not_retrievable_cap': (rep - ret) / rep if rep else 0.0}
fam = defaultdict(lambda: {'reported': 0, 'retrievable': 0, 'retrieved': 0, 'probe': 0, 'slices_over_1000': 0, 'cells': 0})
for qid, v in OUT['queries'].items():
    f = fam[v['family']]
    f['reported'] += v['sum_reported']; f['retrievable'] += v['sum_retrievable']; f['retrieved'] += v['sum_retrieved_sliced_pages']
    f['probe'] += v['unsliced_probe_hits']; f['slices_over_1000'] += v['slices_over_1000']; f['cells'] += len(v['slices'])
for f in fam.values():
    f['share_not_retrievable_cap'] = (f['reported'] - f['retrievable']) / f['reported'] if f['reported'] else 0.0
OUT['families'] = dict(fam)
tot = {k: sum(f[k] for f in fam.values()) for k in ('reported', 'retrievable', 'retrieved', 'probe', 'slices_over_1000', 'cells')}
tot['share_not_retrievable_cap'] = (tot['reported'] - tot['retrievable']) / tot['reported']
tot['share_retrieved_of_reported'] = (tot['retrieved'] + tot['probe']) / tot['reported']
OUT['total'] = tot
exc = [(q, s, r['total_count'], r['retrieved']) for q, v in OUT['queries'].items() for s, r in v['slices'].items() if r['retrieved_exceeds_page1_total']]
OUT['cells_retrieved_more_than_page1_total'] = len(exc)
OUT['retrieved_minus_page1_total_in_those_cells'] = sum(b - a for _, _, a, b in exc)
OUT['cells_over_1000_using_max_total'] = sum(r['total_count_max_over_pages'] > 1000 for v in OUT['queries'].values() for r in v['slices'].values())

# ---- 3 cross-repository code-cell reuse (recomputed exactly as analyze.py summarize)
S = json.load(open(os.path.join(A.RES, 'summary.json'), encoding='utf-8'))
nbs, dets, cells = A.load('main')
_, reps = A.unique_reps(nbs)
cm = {c['nb_id']: c for c in cells if c['nb_id'] in reps}
occ_repo = defaultdict(set)
for c in cm.values():
    for hh in c['cells'].values():
        occ_repo[hh].add(c['repo_h'])
shared_x = {hh for hh, s in occ_repo.items() if len(s) >= 2}
k = sum(1 for c in cm.values() if any(hh in shared_x for hh in c['cells'].values()))
n_with_cells = sum(1 for c in cm.values() if c['cells'])
w = A.wilson(k, len(reps))
assert abs(w[0] - S['clone']['share_notebooks_with_>=1_cross_repo_shared_cell'][0]) < 1e-12
OUT['cross_repo_reuse'] = {'k': k, 'n': len(reps), 'share': w[0], 'wilson95': [w[1], w[2]], 'summary_json_value': S['clone']['share_notebooks_with_>=1_cross_repo_shared_cell'],
                           'notebooks_with_any_nontrivial_cell': n_with_cells, 'distinct_cross_repo_cell_hashes': len(shared_x),
                           'cell_instances_shared_across_repos_share': S['clone']['share_cell_instances_shared_across_repos'],
                           'n_nontrivial_cell_instances': S['clone']['n_nontrivial_cell_instances']}
json.dump(OUT, open(os.path.join(A.RES, 'revision_R3.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

hu = A.hu
M = ['# Revision R3: post-hoc checks for RQ1 (repository mining)', '',
     'All checks here are **post-hoc (review R3)**, run on 2026-12-12 on the frozen data, and logged in `docs/deviations.md`. Code: `code/revision_r3.py`; output: `revision_R3.json`. Nothing in the detectors, sample or labels changed.', '',
     '## 1. Search completeness (GitHub code search, 1,000-result cap)', '',
     'Procedure (`collect.py search`): for each query, page 1 of the unsliced query was requested. If its `total_count` was ≤ 1,000 the query was not sliced. Otherwise page 1 of each of the 12 `size:` ranges (bytes) was requested, and `total_count` was taken from that page. '
     'The API returns at most 1,000 results per query string, so a range with `total_count` > 1,000 is truncated. Pages were then fetched up to a budget of 3,000 hits per family, allocated across ranges in proportion to min(total, 1,000). '
     f"Log: {OUT['requests']} requests, {OUT['errors']} errors, {OUT['incomplete_results_true']} with `incomplete_results = true`. "
     f"`total_count` is approximate: it differed between pages of the same query and range in {OUT['groups_with_varying_total_across_pages']} of {len(g)} query-range groups (largest relative difference {hu(OUT['max_relative_total_variation'], 1)}%). The tables use the page-1 value.", '',
     'Reported `total_count` per query and size range (bytes); **bold** = over 1,000 (truncated):', '',
     '| Query | Family | Unsliced total | ' + ' | '.join(C.SLICES) + ' |', '|---|---|---:|' + '---:|' * len(C.SLICES)]
for qid, v in OUT['queries'].items():
    cells = []
    for s in C.SLICES:
        if not v['sliced']:
            cells.append('·'); continue
        t = v['slices'][s]['total_count']
        cells.append(f'**{t}**' if t > 1000 else str(t))
    M.append(f"| {qid} | {v['family']} | {v['unsliced_total_count']} | " + ' | '.join(cells) + ' |')
M += ['', '(· = not sliced: the unsliced total was ≤ 1,000, so the unsliced query itself was used.)', '',
      '| Family | Query-range cells | Cells over 1,000 | Reported total (sum) | Retrievable (Σ min(total, 1,000)) | Not retrievable because of the cap | Retrieved hits (budgeted pages) |',
      '|---|---:|---:|---:|---:|---:|---:|']
for fm in C.FAMILIES:
    f = OUT['families'][fm]
    M.append(f"| {fm} | {f['cells']} | {f['slices_over_1000']} | {f['reported']} | {f['retrievable']} | {f['reported'] - f['retrievable']} ({hu(f['share_not_retrievable_cap'], 1)}%) | {f['retrieved'] + f['probe']} |")
M.append(f"| All | {tot['cells']} | {tot['slices_over_1000']} | {tot['reported']} | {tot['retrievable']} | {tot['reported'] - tot['retrievable']} ({hu(tot['share_not_retrievable_cap'], 1)}%) | {tot['retrieved'] + tot['probe']} |")
M += ['', f"Summary: {tot['slices_over_1000']} of {tot['cells']} query-range cells exceeded 1,000 and were truncated. Of {tot['reported']} reported matches (sum over cells), {tot['retrievable']} were retrievable under the cap, "
      f"so {tot['reported'] - tot['retrievable']} ({hu(tot['share_not_retrievable_cap'], 1)}%) could not be retrieved because of it. "
      f"By design the run then fetched only a budgeted part of the retrievable results: {tot['retrieved'] + tot['probe']} hit records ({hu(tot['share_retrieved_of_reported'], 1)}% of the reported total; this count includes the unsliced page-1 probe of sliced queries). "
      'Hits within a range come in the API\'s ranking order, not as a random sample, and truncated ranges are covered only by their top-ranked 1,000. Reported totals per range overlap across queries (the same file can match several queries). '
      'The unsliced total of a sliced query is not equal to the sum of its range totals (see the first table), which is another sign that `total_count` is an estimate. '
      f"In {OUT['cells_retrieved_more_than_page1_total']} query-range cells the pages actually returned more hits than the page-1 `total_count` (by {OUT['retrieved_minus_page1_total_in_those_cells']} in total), so for those cells the reported total understates the matches; this is why q2 and q6 show more retrieved hits than their summed totals. "
      f"Using the largest `total_count` seen on any page instead of page 1, {OUT['cells_over_1000_using_max_total']} cells exceed 1,000.", '']
# 2
M += ['## 2. Labelling instructions', '',
      'Rater 1 (`results/labeling_instructions_rater1.md`): there was no separate prompt file for labelling. Rater 1 was the AI agent that built the pipeline, in the same working session. '
      'The instructions in effect were (a) item 5 of the research lead\'s task message for Phase A and the labelling sentences of the follow-up message, and (b) the written rule in `detector_rules.md` ("Precision labelling (step 5)" and the detector definitions). '
      'The file quotes all of these verbatim. Rater 1 was not blind: it wrote the detectors and could open any file. Cell context came from `precision_queue.jsonl` (full flagged cell) through `data/view_queue.py`.', '',
      'Rater 2 (`results/labeling_instructions_rater2.md`): the instruction text supplied by the research lead, with model and runtime details.', '']
# 3
cr = OUT['cross_repo_reuse']
M += ['## 3. Cross-repository code-cell reuse (38.8%)', '',
      f"Yes. It is `clone.share_notebooks_with_>=1_cross_repo_shared_cell` in `summary.json`, written by `analyze.py summarize`, and Table \"Clone statistics\" in `tables.md` shows it as 38.8% [37.1, 40.5]. Recomputed here: {cr['k']}/{cr['n']} = {hu(cr['share'], 2)}% (Wilson 95% CI {hu(cr['wilson95'][0], 2)} to {hu(cr['wilson95'][1], 2)}).", '',
      'Definition: among the 3,130 unique notebooks, the share with at least one non-trivial code cell whose normalized code also occurs in a unique notebook from a different repository. '
      'A non-trivial cell has normalized code (comments, blank lines and whitespace removed, IPython `%`/`!` lines blanked) of ≥ 40 characters, and cells are compared by sha256 of that code. Repository identity is a hash of the repository name. '
      f"Exact-duplicate notebooks are collapsed first, so a copy of the same notebook does not count. {cr['distinct_cross_repo_cell_hashes']} distinct cell hashes occur in ≥ 2 repositories.", '',
      f"CI source: Wilson score interval (`analyze.wilson`, z = 1.959964) on k = {cr['k']}, n = {cr['n']}. It treats notebooks as independent. Shared status is not independent between notebooks (a shared cell links two notebooks), so the interval is optimistic. "
      'Caveat for wording: the figure counts any shared non-trivial cell, which can be boilerplate (imports, standard download or plotting cells; not checked), so it measures code-cell reuse, not reuse of flagged code. '
      f"At the cell level, {hu(cr['cell_instances_shared_across_repos_share'], 1)}% of {cr['n_nontrivial_cell_instances']} non-trivial cell instances are shared across repositories (also in `summary.json`).", '']
open(os.path.join(A.RES, 'revision_R3.md'), 'w', encoding='utf-8').write('\n'.join(M) + '\n')
print('\n'.join(M))
