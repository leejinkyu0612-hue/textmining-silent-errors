"""Post-hoc (review R1): two-rater range of the notebook-level precision-adjusted share.
Same method as revision item 3: labelled notebook = TP if >= 1 of its labelled instances is TP; adjusted share = share x notebook-level
precision; 95% interval = Monte Carlo percentile interval from Jeffreys Beta posteriors (100,000 draws, seed 2026; analyze.mc_adjusted).
Schemes: rater1 (existing), rater2 (IND = not TP), both (TP by both raters = lower bound), either (TP by either rater = upper bound)."""
import csv, json, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A

RES = A.RES
S = json.load(open(os.path.join(RES, 'summary.json'), encoding='utf-8'))
N = S['N_unique']
r1 = {r['instance_id']: r for r in csv.DictReader(open(os.path.join(RES, 'precision_labels.csv'), encoding='utf-8'))}
r2 = {r['instance_id']: r for r in csv.DictReader(open(os.path.join(A.ROOT, 'rater2', 'rater2_labels.csv'), encoding='utf-8-sig'))}
assert set(r1) == set(r2), 'instance sets differ'
assert all(r1[i]['detector'] == r2[i]['detector'] for i in r1), 'detector mismatch'
SCHEMES = {
    'rater1': lambda a, b: a == 'TP',
    'rater2': lambda a, b: b == 'TP',
    'both_lower': lambda a, b: a == 'TP' and b == 'TP',
    'either_upper': lambda a, b: a == 'TP' or b == 'TP',
}
out = {'method': __doc__, 'N_unique': N, 'per_detector': {}}
for det in A.DETS:
    k = S['per_detector'][det]['notebooks_flagged']
    ids = [i for i in r1 if r1[i]['detector'] == det]
    d = {'flagged_notebooks': k, 'share': k / N, 'instances_labelled': len(ids)}
    for name, fn in SCHEMES.items():
        nb = defaultdict(list)
        for i in ids:
            nb[r1[i]['nb_id']].append(fn(r1[i]['label'], r2[i]['label']))
        m = len(nb); t = sum(any(v) for v in nb.values())
        if m == 0:
            d[name] = None; continue
        adj, ci = A.mc_adjusted(k, N, t, m)
        d[name] = {'nb_tp': t, 'nb_labelled': m, 'nb_precision': t / m, 'adjusted_share': adj, 'ci95_mc': ci}
    out['per_detector'][det] = d
# consistency check with the existing rater-1 numbers (revision item 3)
for det, d in out['per_detector'].items():
    if d.get('rater1'):
        v = S['per_detector'][det]
        assert abs(d['rater1']['adjusted_share'] - v['precision_adjusted_share']) < 1e-12
        assert all(abs(x - y) < 1e-12 for x, y in zip(d['rater1']['ci95_mc'], v['precision_adjusted_ci95_mc']))
out['check_rater1_matches_summary'] = True
json.dump(out, open(os.path.join(RES, 'rater_range_R1.json'), 'w', encoding='utf-8'), indent=1)

hu = A.hu
L = ['', '## Two-rater range (post-hoc, review R1)', '',
     'This uses the same notebook-level method as section 3. A labelled notebook counts as TP if at least one of its labelled instances is TP. Adjusted share = share × notebook-level precision. The 95% interval is a Monte Carlo percentile interval from Jeffreys Beta posteriors (100,000 draws, seed 2026). '
     'Rater 1 is the agent (existing labels). Rater 2 is an independent, blind rater from a different model family (`rater2/rater2_labels.csv`; agreement in `rater_agreement_R1.md`), with IND counted as not TP. '
     'The lower bound counts only instances that both raters labelled TP; the upper bound counts instances that either rater labelled TP. '
     'Cells show adjusted share % [95% MC interval] (TP notebooks / labelled notebooks); percentages are rounded half-up to 2 decimals. Output: `rater_range_R1.json`.', '',
     '| Detector | Flagged nb | Share % | (a) Rater 1 | (b) Rater 2 | (c) Lower: both TP | (d) Upper: either TP |', '|---|---:|---:|---|---|---|---|']
for det, d in out['per_detector'].items():
    cells = []
    for name in SCHEMES:
        x = d.get(name)
        cells.append('-' if x is None else f"{hu(x['adjusted_share'], 2)} [{hu(x['ci95_mc'][0], 2)}, {hu(x['ci95_mc'][1], 2)}] ({x['nb_tp']}/{x['nb_labelled']})")
    L.append(f"| {det} | {d['flagged_notebooks']} | {hu(d['share'], 2)} | " + ' | '.join(cells) + ' |')
L += ['', 'D1 and D6 had no flags. No combined any-detector range is reported, for the reason given in section 3.']
md = os.path.join(RES, 'revision_R1.md')
txt = open(md, encoding='utf-8').read()
if '## Two-rater range' in txt:
    txt = txt[:txt.index('\n## Two-rater range')].rstrip('\n') + '\n'
open(md, 'w', encoding='utf-8').write(txt.rstrip('\n') + '\n' + '\n'.join(L) + '\n')
print('\n'.join(L))
