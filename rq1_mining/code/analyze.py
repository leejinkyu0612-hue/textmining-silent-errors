"""RQ1 analysis.

  python analyze.py sample    --tag pilot|main   -> precision sample (<=30 per detector, seed 2026)
        writes data/<tag>/precision_queue.jsonl (private: snippet + cell) and
               results/precision_labels[_pilot].csv (template: hashed ids only; label/rationale to be filled)
  python analyze.py summarize --tag pilot|main   -> results/summary_pilot.json | results/summary.json
        + results/notebook_flags[_pilot].csv (hashed ids only)
Publication outputs never contain repository names, owners, paths or URLs.
"""
import argparse, csv, hashlib, json, math, os, random
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
RES = os.path.join(ROOT, 'results')
DETS = ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8', 'D9', 'D10']
FAMS = ['q1', 'q2', 'q3', 'q4', 'q5', 'q6', 'q7']
SEED = 2026
REVIEWER = 'LLM-assisted inspection (agent)'


def hu(x, nd=1, scale=100):
    """Round-half-up of x*scale at nd decimals, computed from the raw value's shortest repr (no double rounding)."""
    from decimal import Decimal, ROUND_HALF_UP
    if x is None:
        return '-'
    d = Decimal(repr(float(x))) * scale
    return str(d.quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def mc_adjusted(k, n, t, m, draws=100000, seed=SEED):
    """share x notebook-level precision; point = (k/n)(t/m); 95% percentile interval from Jeffreys Beta posteriors."""
    rng = random.Random(seed)
    xs = sorted(rng.betavariate(k + 0.5, n - k + 0.5) * rng.betavariate(t + 0.5, m - t + 0.5) for _ in range(draws))
    return (k / n) * (t / m), [xs[int(0.025 * draws)], xs[int(0.975 * draws) - 1]]


def wilson(k, n, z=1.959964):
    if n == 0:
        return None, None, None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - hw), min(1.0, c + hw)  # raw values; rounding happens only at display (round-half-up)


def sfx(tag):
    return '' if tag == 'main' else f'_{tag}'


def load(tag):
    d = os.path.join(DATA, tag)
    nbs = [json.loads(l) for l in open(os.path.join(d, 'notebooks.jsonl'), encoding='utf-8')]
    dets = [json.loads(l) for l in open(os.path.join(d, 'detections.jsonl'), encoding='utf-8')]
    cells = [json.loads(l) for l in open(os.path.join(d, 'cell_hashes.jsonl'), encoding='utf-8')]
    for x in dets:
        x['instance_id'] = hashlib.sha256(f"{x['nb_id']}|{x['detector']}|{x['cell_index']}|{x['line_in_cell']}".encode()).hexdigest()[:12]
    return nbs, dets, cells


def unique_reps(nbs):
    inc = [n for n in nbs if n['status'] == 'included']
    groups = defaultdict(list)
    for n in inc:
        groups[n['nb_hash']].append(n)
    reps = {}
    for hsh, g in groups.items():
        g.sort(key=lambda n: n['nb_id'])
        r = dict(g[0])
        r['families'] = sorted(set(f for n in g for f in n['families']))
        r['n_copies'] = len(g)
        reps[r['nb_id']] = r
    return inc, reps


def cmd_sample(a):
    nbs, dets, _ = load(a.tag)
    _, reps = unique_reps(nbs)
    rng = random.Random(SEED)
    queue = []
    for det in DETS:
        pool = sorted([x for x in dets if x['detector'] == det and x['nb_id'] in reps], key=lambda x: x['instance_id'])
        pick = pool if len(pool) <= 30 else rng.sample(pool, 30)
        queue.extend(pick)
    with open(os.path.join(DATA, a.tag, 'precision_queue.jsonl'), 'w', encoding='utf-8') as f:
        for x in queue:
            f.write(json.dumps(x, ensure_ascii=False) + '\n')
    out = os.path.join(RES, f'precision_labels{sfx(a.tag)}.csv')
    old = {}
    if os.path.exists(out):
        for r in csv.DictReader(open(out, encoding='utf-8')):
            old[r['instance_id']] = r
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['instance_id', 'nb_id', 'detector', 'subtype', 'label', 'confidence', 'rationale', 'reviewer'])
        w.writeheader()
        for x in queue:
            o = old.get(x['instance_id'], {})
            w.writerow({'instance_id': x['instance_id'], 'nb_id': x['nb_id'], 'detector': x['detector'], 'subtype': x['subtype'],
                        'label': o.get('label', ''), 'confidence': o.get('confidence', ''), 'rationale': o.get('rationale', ''), 'reviewer': REVIEWER})
    print('sampled', Counter(x['detector'] for x in queue))


def cmd_summarize(a):
    tag = a.tag
    nbs, dets, cells = load(tag)
    inc, reps = unique_reps(nbs)
    N = len(reps)
    ddir = os.path.join(DATA, tag)
    dl = json.load(open(os.path.join(ddir, 'download_summary.json')))
    slog = [json.loads(l) for l in open(os.path.join(DATA, 'search_log.jsonl'), encoding='utf-8')]
    reported = {r['qid']: r['total_count'] for r in slog if r['slice'] == 'all' and r['page'] == 1}
    status = Counter(n['status'] for n in nbs)
    flag = {nid: {d for d in DETS if r['hit_counts'][d] > 0} for nid, r in reps.items()}

    # precision labels
    lab_path = os.path.join(RES, f'precision_labels{sfx(tag)}.csv')
    labels = [r for r in csv.DictReader(open(lab_path, encoding='utf-8'))] if os.path.exists(lab_path) else []
    prec = {}
    for det in DETS:
        L = [r for r in labels if r['detector'] == det and r['label'] in ('TP', 'FP')]
        tp = sum(r['label'] == 'TP' for r in L)
        p, lo, hi = wilson(tp, len(L))
        tps = sum(r['label'] == 'TP' and r.get('confidence') in ('medium', 'high') for r in L)
        ps, slo, shi = wilson(tps, len(L))
        prec[det] = {'n_labeled': len(L), 'tp': tp, 'precision': p, 'ci95': [lo, hi],
                     'tp_strict_medium_or_high_confidence': tps, 'precision_strict': ps, 'precision_strict_ci95': [slo, shi]}

    per_det = {}
    for det in DETS:
        k = sum(det in f for f in flag.values())
        p, lo, hi = wilson(k, N)
        inst = [x for x in dets if x['detector'] == det and x['nb_id'] in reps]
        pr = prec[det]
        # notebook-level precision: a labelled notebook counts as TP if >= 1 of its labelled instances is TP
        nbl = defaultdict(list)
        for r in labels:
            if r['detector'] == det and r['label'] in ('TP', 'FP'):
                nbl[r['nb_id']].append(r['label'] == 'TP')
        m_nb = len(nbl); t_nb = sum(any(v) for v in nbl.values())
        pnb, plo, phi = wilson(t_nb, m_nb)
        pr['notebook_level'] = {'n_notebooks_labelled': m_nb, 'n_notebooks_tp': t_nb, 'precision': pnb, 'ci95': [plo, phi]}
        adj = adj_ci = None
        if m_nb and N:
            adj, adj_ci = mc_adjusted(k, N, t_nb, m_nb)
        per_det[det] = {'notebooks_flagged': k, 'share': p, 'ci95': [lo, hi], 'instances': len(inst),
                        'subtypes': dict(Counter(x['subtype'] for x in inst).most_common(8)),
                        'precision': pr, 'precision_adjusted_share': adj,
                        'precision_adjusted_ci95_mc': adj_ci}
    anyk = sum(1 for f in flag.values() if f)
    any_excl10 = sum(1 for f in flag.values() if f - {'D10'})
    co = {d1: {d2: sum(1 for f in flag.values() if d1 in f and d2 in f) for d2 in DETS} for d1 in DETS}

    by_fam = {}
    for fam in FAMS:
        ids = [nid for nid, r in reps.items() if fam in r['families']]
        n = len(ids)
        by_fam[fam] = {'n_unique': n, 'any': wilson(sum(1 for i in ids if flag[i]), n)[0],
                       'detectors': {d: {'k': sum(1 for i in ids if d in flag[i]), 'share': wilson(sum(1 for i in ids if d in flag[i]), n)[0]} for d in DETS}}

    # clone analysis over unique notebooks
    cell_map = {c['nb_id']: c for c in cells if c['nb_id'] in reps}
    occ_nb, occ_repo = defaultdict(set), defaultdict(set)
    n_cell_inst = 0
    for nid, c in cell_map.items():
        for ci, hh in c['cells'].items():
            occ_nb[hh].add(nid); occ_repo[hh].add(c['repo_h']); n_cell_inst += 1
    shared_any = {hh for hh, s in occ_nb.items() if len(s) >= 2}
    shared_x = {hh for hh, s in occ_repo.items() if len(s) >= 2}
    inst_shared = sum(1 for c in cell_map.values() for hh in c['cells'].values() if hh in shared_any)
    inst_shared_x = sum(1 for c in cell_map.values() for hh in c['cells'].values() if hh in shared_x)
    nb_with_x = sum(1 for c in cell_map.values() if any(hh in shared_x for hh in c['cells'].values()))
    det_in_shared = {}
    for det in DETS:
        inst = [x for x in dets if x['detector'] == det and x['nb_id'] in reps]
        k = sum(1 for x in inst if x.get('cell_hash') in shared_x)
        det_in_shared[det] = {'instances': len(inst), 'in_cross_repo_shared_cell': k, 'share': wilson(k, len(inst))[0]}
    clone = {
        'n_included_before_dedup': len(inc), 'n_unique': N,
        'exact_duplicate_notebook_rate': (1 - N / len(inc)) if inc else None,
        'nontrivial_cell_definition': 'normalized code cell (comments/whitespace removed) with >=40 characters',
        'n_nontrivial_cell_instances': n_cell_inst,
        'share_cell_instances_shared_with_another_notebook': (inst_shared / n_cell_inst) if n_cell_inst else None,
        'share_cell_instances_shared_across_repos': (inst_shared_x / n_cell_inst) if n_cell_inst else None,
        'share_notebooks_with_>=1_cross_repo_shared_cell': wilson(nb_with_x, N),
        'detector_instances_in_cross_repo_shared_cells': det_in_shared,
    }
    parse = Counter(r['parse_mode'] for r in reps.values())
    out = {
        'tag': tag, 'design_note': 'Notebook-level prevalence over unique (normalized-code-hash) notebooks. Wilson 95% CIs. '
                                   'Precision labels by ' + REVIEWER + ' against written rule definitions; adjusted share = share x notebook-level precision, 95% interval by Monte Carlo from Jeffreys Beta posteriors (100,000 draws, seed 2026) '
                                   '(rough interval = product of bounds).',
        'search': {'queries_reported_total_count_unsliced': reported, 'n_hits': dl['n_hits'],
                   'n_unique_blobs_searched': dl['n_unique_blobs_searched'], 'n_fork_hits_excluded': dl['n_fork_hits_excluded']},
        'N_searched': dl['n_unique_blobs_searched'], 'N_downloaded': sum(1 for n in nbs if n['status'] != 'missing'),
        'N_included': len(inc), 'N_unique': N,
        'selected_per_family': dl['selected_per_family'], 'download_status': dl['download_status_counts'],
        'exclusion_reasons': dict(status),
        'parse': {'concat_ok': parse.get('concat', 0), 'per_cell_fallback': parse.get('per_cell', 0),
                  'notebooks_with_failed_cells': sum(1 for r in reps.values() if r['failed_cells'])},
        'hangul_data_notebooks': sum(1 for r in reps.values() if r['hangul_data']),
        'D9_among_hangul_data_notebooks': wilson(sum(1 for nid, r in reps.items() if r['hangul_data'] and 'D9' in flag[nid]), sum(1 for r in reps.values() if r['hangul_data'])),
        'per_detector': per_det,
        'any_detector': {'k': anyk, 'share_ci95': wilson(anyk, N)},
        'any_detector_excluding_D10': {'k': any_excl10, 'share_ci95': wilson(any_excl10, N)},
        'secondary_D7d_topic_string_parsing_without_numeric_conversion': {
            'notebooks': sum(1 for r in reps.values() if r['hit_counts'].get('D7d', 0) > 0),
            'share_ci95': wilson(sum(1 for r in reps.values() if r['hit_counts'].get('D7d', 0) > 0), N),
            'instances': sum(1 for x in dets if x['detector'] == 'D7d' and x['nb_id'] in reps),
            'note': 'descriptive only; not a detector, no precision labelling'},
        'cooccurrence_notebooks': co,
        'by_query_family': by_fam,
        'by_last_commit_year': 'not collected (optional; would need one commits API call per notebook)',
        'clone': clone,
    }
    name = 'summary.json' if tag == 'main' else f'summary_{tag}.json'
    json.dump(out, open(os.path.join(RES, name), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    with open(os.path.join(RES, f'notebook_flags{sfx(tag)}.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['nb_id', 'families', 'n_copies', 'hangul_data'] + DETS + ['D7d_secondary'])
        for nid, r in sorted(reps.items()):
            w.writerow([nid, ';'.join(r['families']), r['n_copies'], int(r['hangul_data'])] + [r['hit_counts'][d] for d in DETS] + [r['hit_counts'].get('D7d', 0)])
    print(json.dumps({k: out[k] for k in ('N_searched', 'N_downloaded', 'N_included', 'N_unique')}),
          {d: (per_det[d]['notebooks_flagged'], per_det[d]['share'], per_det[d]['precision']['precision']) for d in DETS})


def pct(x):
    return '-' if x is None else hu(x, 1)


def ci(lo, hi):
    return '-' if lo is None else f'[{hu(lo, 1)}, {hu(hi, 1)}]'


def cmd_report(a):
    tag = a.tag
    name = 'summary.json' if tag == 'main' else f'summary_{tag}.json'
    s = json.load(open(os.path.join(RES, name), encoding='utf-8'))
    N = s['N_unique']
    L = [f'# RQ1 tables ({tag})', '', f'Unique notebooks N = {N}. Shares are notebook-level (>=1 flag); 95% Wilson CIs in brackets. '
         'Precision = TP / labelled instances (LLM-assisted inspection (agent)); precision-adjusted share = share x notebook-level precision (labelled notebook = TP if >= 1 labelled instance is TP), 95% interval by Monte Carlo from Jeffreys Beta posteriors (100,000 draws, seed 2026). All values rounded half-up from raw values at the shown precision. '
         'Strict precision counts only TP labels with medium/high confidence (sensitivity analysis).', '',
         '## Table 1. Prevalence and precision per detector', '',
         '| Detector | Notebooks flagged | Share % [95% CI] | Instances | Labelled | TP | Precision % [95% CI] | Strict precision % [95% CI] | Notebook-level precision % (TP nb / labelled nb) | Adjusted share % [MC 95% CI] |',
         '|---|---:|---|---:|---:|---:|---|---|---|---|']
    for d, v in s['per_detector'].items():
        pr = v['precision']
        adj = v['precision_adjusted_share']; ai = v['precision_adjusted_ci95_mc']; nl = pr.get('notebook_level', {})
        L.append(f"| {d} | {v['notebooks_flagged']} | {pct(v['share'])} {ci(*v['ci95'])} | {v['instances']} | {pr['n_labeled']} | {pr['tp']} | "
                 f"{pct(pr['precision'])} {ci(*pr['ci95'])} | {pct(pr['precision_strict'])} {ci(*pr['precision_strict_ci95'])} | {pct(nl.get('precision'))} ({nl.get('n_notebooks_tp', 0)}/{nl.get('n_notebooks_labelled', 0)}) | {pct(adj)} {ci(*ai) if ai else '-'} |")
    a1 = s['any_detector']; a2 = s['any_detector_excluding_D10']
    L.append(f"| Any D1-D10 | {a1['k']} | {pct(a1['share_ci95'][0])} {ci(a1['share_ci95'][1], a1['share_ci95'][2])} | | | | | | | |")
    L.append(f"| Any excl. D10 | {a2['k']} | {pct(a2['share_ci95'][0])} {ci(a2['share_ci95'][1], a2['share_ci95'][2])} | | | | | | | |")
    sec = s['secondary_D7d_topic_string_parsing_without_numeric_conversion']
    L += ['', f"Secondary (descriptive, not a detector): D7d formatted-topic-string parsing without numeric conversion: {sec['notebooks']} notebooks "
          f"({pct(sec['share_ci95'][0])}% {ci(sec['share_ci95'][1], sec['share_ci95'][2])}), {sec['instances']} instances.",
          f"D9 among notebooks with Hangul text data (n = {s['hangul_data_notebooks']}): {pct(s['D9_among_hangul_data_notebooks'][0])}% "
          f"{ci(s['D9_among_hangul_data_notebooks'][1], s['D9_among_hangul_data_notebooks'][2])}.", '']
    L += ['## Table 2. Share of notebooks flagged, by query family (%; a notebook counts in every family whose search returned it)', '',
          '| Family | n | ' + ' | '.join(DETS) + ' | Any |', '|---|---:|' + '---:|' * (len(DETS) + 1)]
    for f, v in s['by_query_family'].items():
        L.append(f"| {f} | {v['n_unique']} | " + ' | '.join(f"{pct(v['detectors'][d]['share'])} ({v['detectors'][d]['k']})" for d in DETS) + f" | {pct(v['any'])} |")
    L += ['', '## Table 3. Co-occurrence (number of notebooks flagged by both; diagonal = flagged by detector)', '',
          '| | ' + ' | '.join(DETS) + ' |', '|---|' + '---:|' * len(DETS)]
    for d1 in DETS:
        L.append(f'| {d1} | ' + ' | '.join(str(s['cooccurrence_notebooks'][d1][d2]) for d2 in DETS) + ' |')
    c = s['clone']
    nb = c['share_notebooks_with_>=1_cross_repo_shared_cell']
    L += ['', '## Table 4. Duplication and clone statistics', '',
          '| Statistic | Value |', '|---|---|',
          f"| Included notebooks (before dedup) | {c['n_included_before_dedup']} |",
          f"| Unique notebooks (normalized-code hash) | {c['n_unique']} |",
          f"| Exact-duplicate notebook rate | {pct(c['exact_duplicate_notebook_rate'])}% |",
          f"| Non-trivial code-cell instances (>=40 normalized chars) | {c['n_nontrivial_cell_instances']} |",
          f"| Cell instances shared with >=1 other notebook | {pct(c['share_cell_instances_shared_with_another_notebook'])}% |",
          f"| Cell instances shared across >=2 repositories | {pct(c['share_cell_instances_shared_across_repos'])}% |",
          f"| Notebooks with >=1 cross-repo shared cell | {pct(nb[0])}% {ci(nb[1], nb[2])} |", '',
          '| Detector | Instances | In cross-repo shared cell | Share % |', '|---|---:|---:|---:|']
    for d, v in c['detector_instances_in_cross_repo_shared_cells'].items():
        L.append(f"| {d} | {v['instances']} | {v['in_cross_repo_shared_cell']} | {pct(v['share'])} |")
    open(os.path.join(RES, 'tables.md' if tag == 'main' else f'tables_{tag}.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

    # ---------------- method notes
    slog = [json.loads(l) for l in open(os.path.join(DATA, 'search_log.jsonl'), encoding='utf-8')]
    hits = [json.loads(l) for l in open(os.path.join(DATA, 'hits.jsonl'), encoding='utf-8')]
    dl = json.load(open(os.path.join(DATA, tag, 'download_summary.json')))
    st = [json.loads(l) for l in open(os.path.join(DATA, tag, 'download_status.jsonl'), encoding='utf-8')]
    import collect
    qtext = {qid: q for fam, qid, q in collect.QUERIES}
    M = [f'# Method notes for RQ1 ({tag})', '', '## Search', '',
         f"GitHub REST code search (`/search/code`, legacy code-search index) via the authenticated `gh` CLI, 100 results per page, "
         f"throttled to about 9 requests/min with backoff. {len(slog)} search requests were issued between {min(r['retrieved_at'] for r in slog)} and "
         f"{max(r['retrieved_at'] for r in slog)} (UTC). Forks are excluded by the search index (0 fork hits observed).", '',
         '| qid | family | query | reported total (unsliced) | sliced? | requests | hits returned | unique files |', '|---|---|---|---:|---|---:|---:|---:|']
    for fam, qid, q in collect.QUERIES:
        rs = [r for r in slog if r['qid'] == qid]
        tot = next((r['total_count'] for r in rs if r['slice'] == 'all' and r['page'] == 1), None)
        hq = [h for h in hits if h['qid'] == qid]
        M.append(f"| {qid} | {fam} | `{q}` | {tot} | {'yes' if tot and tot > 1000 else 'no'} | {len(rs)} | {len(hq)} | {len(set(h['blob_sha'] for h in hq))} |")
    M += ['', f"Size slices (bytes, `size:a..b`): {', '.join(collect.SLICES)}. Slicing is applied when the unsliced total is > 1000. "
          f"Main search: at most 3,000 hits per family; per-slice page counts proportional to min(slice total, 1000), at most 10 pages per slice.", '',
          f"Total hits: {len(hits)}; unique files (blob SHA): {len(set(h['blob_sha'] for h in hits))}.", '',
          '## Sampling and download', '',
          f"Deterministic stratified sample: per family up to {dl['per_family']} notebooks taken in order of sha256('{dl['seed']}:' + blob sha) "
          f"among that family's non-fork hits{' excluding the 145 pilot notebooks' if tag == 'main' else ''}; a notebook counts for every family whose search returned it. "
          f"Files fetched from raw.githubusercontent.com at the commit of the search hit (fallback: git blobs API), git-blob SHA-1 verified. "
          f"Downloads ran {min(r['downloaded_at'] for r in st)} to {max(r['downloaded_at'] for r in st)} (UTC).", '',
          f"Selected notebooks: {dl['n_selected']} (per family: {dl['selected_per_family']}); download outcomes: {dl['download_status_counts']}.", '',
          '## Inclusion, deduplication, parsing', '',
          f"N searched (unique files in hits) = {s['N_searched']}; N downloaded = {s['N_downloaded']}; N included = {s['N_included']}; N unique = {s['N_unique']}.", '',
          f"Exclusion reasons: {s['exclusion_reasons']}.", '',
          f"Parsing: {s['parse']['concat_ok']} unique notebooks parsed as one concatenated module; {s['parse']['per_cell_fallback']} needed the per-cell fallback "
          f"({s['parse']['notebooks_with_failed_cells']} had >= 1 cell that could not be parsed and was skipped). Parser: Python 3.11.9 `ast`; IPython `%`/`!` lines blanked.", '',
          f"Notebooks with Hangul text data: {s['hangul_data_notebooks']}.", '',
          '## Detection and precision', '',
          'Rules: `detector_rules.md`; pre-main changes: `design_changes_before_main.md`. Precision: every flag labelled when a detector has < 30 flags, '
          'otherwise a random 30 (Python `random.Random(2026)`); labels TP/FP by an AI agent ("LLM-assisted inspection (agent)") against the written rule and the cell context.', '',
          f"Precision sample sizes: " + ', '.join(f"{d} {v['precision']['n_labeled']}" for d, v in s['per_detector'].items()) + '. D7d (parsing of formatted topic strings without numeric conversion) is reported descriptively only.', '',
          'Notes: (i) the search request count includes the 95 probe requests made during the pilot on the same day; the main search reused them (resumable log). '
          '(ii) Download outcome "cached" = the same blob was already fetched for another family in the same run; no download failed. '
          '(iii) Timeline (KST, UTC+9): pilot probe search 10:13-10:25; main search 10:35-10:55; main download/detection deliberately not started before 11:05 (analysis-plan commit window set by the research lead); main download 11:06-12:05; detection and precision sampling 12:05-12:07; precision labelling and summary afterwards on 2026-12-12. '
          '(iv) Year of last commit not collected.', '',
          'Software: Python 3.11.9 standard library only (no third-party packages).']
    open(os.path.join(RES, 'method_notes.md' if tag == 'main' else f'method_notes_{tag}.md'), 'w', encoding='utf-8').write('\n'.join(M) + '\n')
    print('report written')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['sample', 'summarize', 'report'])
    ap.add_argument('--tag', required=True)
    a = ap.parse_args()
    os.makedirs(RES, exist_ok=True)
    {'sample': cmd_sample, 'summarize': cmd_summarize, 'report': cmd_report}[a.cmd](a)
