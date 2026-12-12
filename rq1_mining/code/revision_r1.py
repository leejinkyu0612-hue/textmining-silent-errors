"""Post-hoc analyses for external review R1 (RQ1 mining). Writes results/revision_R1_auto.md + json/csv.
All analyses here are post-hoc (review R1). Publication outputs use hashed ids only."""
import csv, json, os, random, re, statistics, sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A
import detect as D

ROOT = A.ROOT; DATA = A.DATA; RES = A.RES
INJ = os.path.join(os.path.dirname(ROOT), 'inject', 'code')
DETS = A.DETS; FAMS = A.FAMS
OUT = {}
MD = []
hu = A.hu


def W(k, n):
    return A.wilson(k, n)


def fmt_ci(k, n):
    p, lo, hi = W(k, n)
    return f'{hu(p)}% [{hu(lo)}, {hu(hi)}]' if n else '-'


# ------------------------------------------------------------------ load
nbs, dets, cells = A.load('main')
inc, reps = A.unique_reps(nbs)
N = len(reps)
idx = {r['nb_id']: r for r in csv.DictReader(open(os.path.join(DATA, 'main', 'index_private.csv'), encoding='utf-8'))}
S = json.load(open(os.path.join(RES, 'summary.json'), encoding='utf-8'))
flag = {nid: {d for d in DETS if r['hit_counts'][d] > 0} for nid, r in reps.items()}
labels = list(csv.DictReader(open(os.path.join(RES, 'precision_labels.csv'), encoding='utf-8')))

# ------------------------------------------------------------------ 1. rounding: old vs new tables
def parse_md_tables(path):
    out = {}
    title = None
    header = None
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('## '):
            title = line[3:].split('.')[0]; header = None; continue
        if line.startswith('|') and not line.startswith('|---'):
            cellsx = [c.strip() for c in line.strip('|').split('|')]
            if header is None:
                header = cellsx; tkey = title + ('' if title not in [k[0] for k in out] else '')
                sub = sum(1 for k in out if k[0] == title and k[1] == '__hdr__' + '|'.join(header))
                out[(title, '__hdr__' + '|'.join(header))] = 1
                continue
            for h_, c in zip(header[1:], cellsx[1:]):
                out[(title, cellsx[0], h_)] = c
        elif not line.startswith('|'):
            header = None
    return out


old = parse_md_tables(os.path.join(DATA, 'main', 'pre_R1', 'tables.md'))
new = parse_md_tables(os.path.join(RES, 'tables.md'))
changes = []
for k, v in old.items():
    if len(k) == 3 and k in new and new[k] != v:
        changes.append({'table': k[0], 'row': k[1], 'column': k[2], 'old': v, 'new': new[k]})
removed_cols = sorted({k[2] for k in old if len(k) == 3 and k not in new})
added_cols = sorted({k[2] for k in new if len(k) == 3 and k not in old})
with open(os.path.join(RES, 'revision_R1_rounding_changes.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['table', 'row', 'column', 'old', 'new']); w.writeheader(); w.writerows(changes)
# raw values requested by the reviewer
raw_checks = {
    'D2 precision CI upper (%)': W(0, 30)[2] * 100,
    'D7 share CI lower (%)': W(9, N)[1] * 100,
    'D4 precision CI upper (%)': W(15, 19)[2] * 100,
    'D4 instance-level adjusted share, old definition share x instance precision (%)': (10 / N) * (15 / 19) * 100,
    'D4 notebook-level adjusted share, new definition (%)': S['per_detector']['D4']['precision_adjusted_share'] * 100,
}
OUT['rounding'] = {'n_changed_cells': len(changes), 'removed_columns': removed_cols, 'added_columns': added_cols,
                   'raw_values_percent': raw_checks}

# ------------------------------------------------------------------ 2. zero counts / small n
z = {}
for lab_, (k, n) in {'D1 share 0/3130': (0, N), 'D6 share 0/3130': (0, N), 'D9 precision 2/2': (2, 2)}.items():
    p, lo, hi = W(k, n); z[lab_] = {'k': k, 'n': n, 'p': p, 'lo': lo, 'hi': hi}
hang = [nid for nid, r in reps.items() if r['hangul_data']]
k9 = sum(1 for nid in hang if 'D9' in flag[nid])
p, lo, hi = W(k9, len(hang)); z['D9 among Hangul-data notebooks'] = {'k': k9, 'n': len(hang), 'p': p, 'lo': lo, 'hi': hi}
OUT['zero_counts'] = z

# ------------------------------------------------------------------ 3. notebook-level adjustment
queue = [json.loads(l) for l in open(os.path.join(DATA, 'main', 'precision_queue.jsonl'), encoding='utf-8')]
all_inst_from_reps = all(x['nb_id'] in reps for x in queue)
dup_member_ids = {n['nb_id'] for n in inc} - set(reps)
nbl = {}
for det in DETS:
    L = [r for r in labels if r['detector'] == det]
    byn = defaultdict(list)
    for r in L:
        byn[r['nb_id']].append(r['label'] == 'TP')
    pool_nb = {x['nb_id'] for x in dets if x['detector'] == det and x['nb_id'] in reps}
    v = S['per_detector'][det]
    nbl[det] = {'instances_labelled': len(L), 'distinct_notebooks': len(byn),
                'notebooks_with_>1_labelled_instance': sum(1 for b in byn.values() if len(b) > 1),
                'notebooks_mixed_TP_FP': sum(1 for b in byn.values() if any(b) and not all(b)),
                'flagged_notebooks': len(pool_nb),
                'nb_precision': v['precision'].get('notebook_level'),
                'adjusted_point': v['precision_adjusted_share'], 'adjusted_ci_mc': v['precision_adjusted_ci95_mc']}
OUT['notebook_level'] = {'all_labelled_instances_from_unique_representatives': all_inst_from_reps,
                         'n_duplicate_copies_excluded_from_sampling_pool': len(dup_member_ids), 'per_detector': nbl}

# ------------------------------------------------------------------ 4. sampling table
hits = [json.loads(l) for l in open(os.path.join(DATA, 'hits.jsonl'), encoding='utf-8')]
pilot_blobs = {r['blob_sha'] for r in csv.DictReader(open(os.path.join(DATA, 'pilot', 'index_private.csv'), encoding='utf-8'))}
fam_hits = Counter(h['family'] for h in hits)
fam_blobs = defaultdict(set)
for h in hits:
    fam_blobs[h['family']].add(h['blob_sha'])
nb_by_id = {n['nb_id']: n for n in nbs}
st_lines = [json.loads(l) for l in open(os.path.join(DATA, 'main', 'download_status.jsonl'), encoding='utf-8')]
st_per_blob = Counter(r['blob_sha'] for r in st_lines)
samp_rows = []
for f in FAMS:
    sel = [r for r in idx.values() if f in r['sampled_for'].split(';')]
    incl = [r for r in sel if nb_by_id[r['nb_id']]['status'] == 'included']
    uniq = {nb_by_id[r['nb_id']]['nb_hash'] for r in incl}
    samp_rows.append({'family': f, 'api_hits': fam_hits[f], 'unique_files': len(fam_blobs[f]),
                      'eligible_excl_pilot': len(fam_blobs[f] - pilot_blobs), 'sampled_target': 572, 'sampled': len(sel),
                      'downloaded': sum(1 for r in sel if os.path.exists(os.path.join(DATA, 'notebooks', r['blob_sha'] + '.ipynb'))),
                      'included': len(incl), 'unique_within_family': len(uniq)})
mult = Counter(len(r['sampled_for'].split(';')) for r in idx.values())
slots = sum(len(r['sampled_for'].split(';')) for r in idx.values())
OUT['sampling'] = {'rows': samp_rows, 'family_slots': slots, 'distinct_notebooks': len(idx),
                   'notebooks_by_number_of_families_sampled_for': dict(sorted(mult.items())),
                   'download_status_records': len(st_lines), 'blobs_with_multiple_status_records': sum(1 for v in st_per_blob.values() if v > 1),
                   'download_failures': sum(1 for r in st_lines if r['how'].startswith(('fail', 'excluded')))}
q6_ex = [r for r in idx.values() if 'q6' in r['sampled_for'].split(';') and nb_by_id[r['nb_id']]['status'] == 'no_target_use']
LEXRE = re.compile(r'opinion_lexicon|SentiLex|SentiWord|감성사전')
n_out_only = 0
for r in q6_ex:
    (nb_, cells_), _e = D.load_nb(os.path.join(DATA, 'notebooks', r['blob_sha'] + '.ipynb'))
    code_ = '\n'.join(D.src(c) for c in cells_ if c.get('cell_type') == 'code')
    outs_ = '\n'.join(D.outputs_text(c) for c in cells_ if c.get('cell_type') == 'code')
    if LEXRE.search(outs_) and not LEXRE.search(D.normalize_code(code_)):
        n_out_only += 1
OUT['sampling']['q6_no_target_use'] = len(q6_ex)
OUT['sampling']['q6_no_target_use_term_only_in_outputs'] = n_out_only
OUT['sampling']['exclusions_total'] = dict(Counter(n['status'] for n in nbs))
with open(os.path.join(RES, 'revision_R1_sampling.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(samp_rows[0])); w.writeheader(); w.writerows(samp_rows)

# ------------------------------------------------------------------ 5. repository dependence
repo_of = {nid: idx[nid]['repo'] for nid in reps}
per_repo = Counter(repo_of.values())
sizes = sorted(per_repo.values())
in5 = sum(c for c in per_repo.values() if c >= 5)
repo_stats = {'n_unique_repositories': len(per_repo), 'notebooks': N, 'median_per_repo': statistics.median(sizes),
              'mean_per_repo': N / len(per_repo), 'max_per_repo': max(sizes),
              'repos_with_>=5': sum(1 for c in sizes if c >= 5), 'share_notebooks_in_repos_with_>=5': in5 / N,
              'repos_with_1': sum(1 for c in sizes if c == 1)}
targets = {'any_D1_D10': lambda f: bool(f), 'any_excl_D10': lambda f: bool(f - {'D10'}),
           'D3': lambda f: 'D3' in f, 'D5': lambda f: 'D5' in f, 'D10': lambda f: 'D10' in f}
repo_nbs = defaultdict(list)
for nid in reps:
    repo_nbs[repo_of[nid]].append(nid)
repo_list = sorted(repo_nbs)
agg = {r: (len(repo_nbs[r]), {t: sum(1 for nid in repo_nbs[r] if fn(flag[nid])) for t, fn in targets.items()}) for r in repo_list}
rng = random.Random(2026)
boots = {t: [] for t in targets}
for _ in range(2000):
    smp = rng.choices(repo_list, k=len(repo_list))
    n_ = sum(agg[r][0] for r in smp)
    for t in targets:
        boots[t].append(sum(agg[r][1][t] for r in smp) / n_)
clus = {}
for t, fn in targets.items():
    k = sum(1 for nid in reps if fn(flag[nid])); b = sorted(boots[t])
    pw, lw, hw = W(k, N)
    clus[t] = {'k': k, 'share': k / N, 'wilson': [lw, hw], 'cluster_boot': [b[49], b[1949]]}
# collapse identical flagged cells (keep one notebook per identical flagged cell hash)
coll = {}
keep_flag = {nid: set() for nid in reps}
dropped_any = set()
for det in DETS:
    inst = [x for x in dets if x['detector'] == det and x['nb_id'] in reps]
    groups = defaultdict(set)
    for x in inst:
        if x.get('cell_hash'):
            groups[x['cell_hash']].add(x['nb_id'])
    keeper = {hh: min(s) for hh, s in groups.items()}
    multi = {hh: s for hh, s in groups.items() if len(s) > 1}
    cross = sum(1 for s in multi.values() if len({repo_of[n] for n in s}) > 1)
    nb_inst = defaultdict(list)
    for x in inst:
        nb_inst[x['nb_id']].append(x)
    kept, dropped = set(), set()
    for nid, xs in nb_inst.items():
        if any((not x.get('cell_hash')) or keeper[x['cell_hash']] == nid for x in xs):
            kept.add(nid)
        else:
            dropped.add(nid)
    for nid in kept:
        keep_flag[nid].add(det)
    dropped_any |= dropped
    k0 = len(nb_inst)
    coll[det] = {'flagged': k0, 'identical_flagged_cell_groups_>1_nb': len(multi), 'of_which_span_>1_repo': cross,
                 'notebooks_dropped': len(dropped), 'flagged_after_collapse': len(kept),
                 'share_drop_from_num_and_denom': fmt_ci(len(kept), N - len(dropped)) if k0 else '0',
                 'share_drop_from_num_only': fmt_ci(len(kept), N) if k0 else '0'}
# any-flag after collapse: a notebook counts as flagged if it keeps >=1 detector after collapse
anyk = sum(1 for nid in reps if keep_flag[nid]); anyk10 = sum(1 for nid in reps if keep_flag[nid] - {'D10'})
only_dropped = {nid for nid in reps if flag[nid] and not keep_flag[nid]}
coll['any_D1_D10'] = {'flagged_after_collapse': anyk, 'notebooks_dropped': len(only_dropped),
                      'share_drop_from_num_and_denom': fmt_ci(anyk, N - len(only_dropped)), 'share_drop_from_num_only': fmt_ci(anyk, N)}
only_dropped10 = {nid for nid in reps if (flag[nid] - {'D10'}) and not (keep_flag[nid] - {'D10'})}
coll['any_excl_D10'] = {'flagged_after_collapse': anyk10, 'notebooks_dropped': len(only_dropped10),
                        'share_drop_from_num_and_denom': fmt_ci(anyk10, N - len(only_dropped10)), 'share_drop_from_num_only': fmt_ci(anyk10, N)}
OUT['repository'] = {'stats': repo_stats, 'cluster_bootstrap': clus, 'collapse_identical_flagged_cells': coll}

# ------------------------------------------------------------------ 6. per-cell fallback
grp = {'per_cell': [n for n in reps if reps[n]['parse_mode'] == 'per_cell'], 'concat': [n for n in reps if reps[n]['parse_mode'] == 'concat']}
fb = {}
for g, ids in grp.items():
    fb[g] = {'n': len(ids), 'any': fmt_ci(sum(1 for i in ids if flag[i]), len(ids)),
             'any_excl_D10': fmt_ci(sum(1 for i in ids if flag[i] - {'D10'}), len(ids)),
             **{d: f"{sum(1 for i in ids if d in flag[i])} ({hu(sum(1 for i in ids if d in flag[i]) / len(ids))}%)" for d in DETS}}
fb['failed_cells_total'] = sum(len(reps[n]['failed_cells']) for n in grp['per_cell'])
fb['code_cells_in_fallback_notebooks'] = sum(reps[n]['n_code_cells'] for n in grp['per_cell'])
OUT['fallback'] = fb

# ------------------------------------------------------------------ 7. synthetic detection sensitivity (exploratory)
def run_code(cells_, hangul_force=None):
    cc = [(i, D.strip_magics(c)) for i, c in enumerate(cells_)]
    u = D.Units(cc)
    code_text = '\n'.join(c for _, c in cc)
    hd = len(D.HANGUL.findall(code_text)) >= 10 if hangul_force is None else hangul_force
    return sorted({h[0] for h in D.detect(u, None, code_text, hd)}), u.mode, u.failed_cells


def rd(p):
    return open(p, encoding='utf-8').read()


manifest = json.load(open(os.path.join(INJ, 'mutants', 'manifest.json'), encoding='utf-8'))
INTENDED = {'F1g': 'D1', 'F1b': 'D1', 'F2': 'D2', 'F3_005': 'D3', 'F3_010': 'D3', 'F3_020': 'D3', 'F4a': None, 'F4b': 'D4',
            'F4ab': 'D4', 'F5': 'D5', 'F6': 'D6', 'F7': 'D7', 'F8': 'D8', 'F9': 'D9'}
refs = {}
for fn in sorted(os.listdir(os.path.join(INJ, 'ref'))):
    if fn.endswith('.py'):
        code = rd(os.path.join(INJ, 'ref', fn))
        refs[fn] = {'strict': run_code([code])[0], 'hangul_forced': run_code([code], True)[0]}
syn = []
for mid, m in manifest.items():
    code = rd(os.path.join(INJ, 'mutants', f'm_{mid.lower()}.py'))
    got, mode, _ = run_code([code]); got_h = run_code([code], True)[0]
    ref = refs[m['script']]
    tgt = INTENDED[mid]
    syn.append({'mutant': mid, 'script': m['script'], 'intended': tgt or '(none)',
                'flags_strict': got, 'flags_hangul_forced': got_h,
                'new_vs_ref_strict': sorted(set(got) - set(ref['strict'])),
                'intended_fired_strict': (tgt in got) if tgt else None,
                'intended_fired_hangul_forced': (tgt in got_h) if tgt else None})
# variants
def sub1(code, a, b):
    assert a in code, (a[:50])
    return code.replace(a, b, 1)


f1 = rd(os.path.join(INJ, 'mutants', 'm_f1b.py')); f2 = rd(os.path.join(INJ, 'mutants', 'm_f2.py')); f5 = rd(os.path.join(INJ, 'mutants', 'm_f5.py'))
variants = []
def addv(fault, det, name, cells_):
    got = run_code(cells_)[0]
    variants.append({'fault': fault, 'detector': det, 'variant': name, 'fires': det in got, 'flags': got})

addv('F1b', 'D1', 'original mutant', [f1])
addv('F1b', 'D1', 'v1 rename (tid->k, topic_model->tm)', [re.sub(r'\btopic_model\b', 'tm', re.sub(r'\btid\b', 'k', f1))])
addv('F1b', 'D1', 'v2 intermediate variable (nxt = tid + 1; get_topic(nxt))',
     [sub1(f1, 'words = topic_model.get_topic(tid + 1)', 'nxt = tid + 1\n    words = topic_model.get_topic(nxt)')])
i = f1.index('# --- topic table'); addv('F1b', 'D1', 'v3 split across two cells', [f1[:i], f1[i:]])
addv('F2', 'D2', 'original mutant', [f2])
addv('F2', 'D2', 'v1 rename (X->dtm, vectorizer->cv, denominator->total_n)',
     [re.sub(r'\bdenominator\b', 'total_n', re.sub(r'\bvectorizer\b', 'cv', re.sub(r'\bX\b', 'dtm', f2)))])
addv('F2', 'D2', 'v2 intermediate variable (Xc = X.tocsr(); denominator = Xc.sum())',
     [sub1(f2, 'denominator = X.sum()', 'Xc = X.tocsr()\ndenominator = Xc.sum()')])
i = f2.index('# share of all tokens'); addv('F2', 'D2', 'v3 split across two cells', [f2[:i], f2[i:]])
addv('F5', 'D5', 'original mutant', [f5])
addv('F5', 'D5', 'v1 rename (doc->x, raw_docs->lowered)', [sub1(re.sub(r'\braw_docs\b', 'lowered', f5), 'sum(doc.count(term) for doc in lowered)', 'sum(x.count(term) for x in lowered)')])
addv('F5', 'D5', 'v2 intermediate variable (loop: s = doc; total += s.count(term))',
     [sub1(f5, '    term_counts[term] = sum(doc.count(term) for doc in raw_docs)',
           '    total = 0\n    for doc in raw_docs:\n        s = doc\n        total += s.count(term)\n    term_counts[term] = total')])
i = f5.index('top_terms = '); addv('F5', 'D5', 'v3 split across two cells', [f5[:i], f5[i:]])
OUT['synthetic'] = {'refs': refs, 'mutants': syn, 'variants': variants}

json.dump(OUT, open(os.path.join(RES, 'revision_R1.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=str)
print(json.dumps(OUT, indent=1, ensure_ascii=False, default=str)[:20000])
