"""Post-hoc (review R2) analyses for RQ1. Frozen main data; detectors, sample and labels unchanged.
  1. Detector eligibility (exploratory): applicability denominators from the same AST parse detect.py uses.
  2. Precision sampling unit: instances per flagged notebook; inverse-inclusion-probability (Hajek) weighted notebook-level precision.
  3. Download identifier check (collect.py + on-disk git blob SHA re-verification).
  4. Hangul-data notebooks that also use a sentence-embedding model.
Step 'features' re-parses the 3,130 unique notebooks and writes data/main/r2_features.jsonl (private); step 'analyze' writes
results/revision_R2.json and results/revision_R2.md. Usage: python revision_r2.py [features] [analyze]"""
import ast, csv, hashlib, json, os, random, re, sys
from collections import Counter, defaultdict
from math import comb
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A
import detect as D

DM = os.path.join(A.DATA, 'main')
RES = A.RES
FEAT = os.path.join(DM, 'r2_features.jsonl')
sys.setrecursionlimit(10000)
PLT_BASES = {'plt', 'pyplot', 'matplotlib.pyplot', 'pylab'}
EMB_MODS = ('sentence_transformers', 'bertopic', 'keybert', 'top2vec')
EMB_CALLS = {'SentenceTransformer': 'sentence_transformers', 'BERTopic': 'bertopic', 'KeyBERT': 'keybert', 'Top2Vec': 'top2vec'}
PVAL = re.compile(r'p[_\s-]?val', re.I)
LOOPS = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp, ast.SetComp, ast.DictComp)


def trivial_lit(e):  # identical to detect.py (D5)
    return isinstance(e, ast.Constant) and isinstance(e.value, str) and (len(e.value) <= 1 or not re.search(r'[A-Za-z\uac00-\ud7a3]{2,}', e.value) or e.value.startswith(('http', '@', '#', 'www')))


def counting_ctx(n):  # identical to detect.py (D5)
    for a in D.ancestors(n):
        if isinstance(a, (ast.ListComp, ast.GeneratorExp, ast.SetComp, ast.DictComp, ast.Lambda)):
            return True
        if isinstance(a, ast.If) and any(isinstance(b, ast.For) for b in D.ancestors(a)):
            return True
        if isinstance(a, ast.Call) and D.call_name(a) in ('sum', 'len', 'mean', 'count', 'value_counts', 'apply', 'map'):
            return True
        if isinstance(a, (ast.FunctionDef, ast.Module)):
            return False
    return False


def in_loop(n):
    return any(isinstance(a, LOOPS) for a in D.ancestors(n))


def feats(units, code_text, hangul):
    nodes = [n for _, n in units.walk_ordered()]
    calls = [n for n in nodes if isinstance(n, ast.Call)]
    attr = lambda n: n.func.attr if isinstance(n.func, ast.Attribute) else None
    F = {}
    # D1: topic-id lookup APIs covered by D1
    api = any(attr(n) in D.TOPIC_ID_METHODS for n in calls)
    F['D1'] = api or any(isinstance(n, ast.Subscript) and isinstance(n.value, ast.Call) and D.call_name(n.value) == 'get_document_topics' for n in nodes)
    F['D1_broad'] = api or any(D.call_name(n) == 'get_document_topics' for n in calls)
    # D2: D2's taint flow with ANY CountVectorizer/TfidfVectorizer (max_features not required): a division whose denominator sums vectorizer output
    vec, taint, sums = set(), set(), set()
    isvec = lambda v: isinstance(v, ast.Call) and D.call_name(v) in D.VECTORIZERS

    def tsum(e):
        for m in ast.walk(e):
            if isinstance(m, ast.Call) and isinstance(m.func, ast.Attribute) and m.func.attr == 'sum':
                if D.names_in(m.func.value) & taint or any(isvec(x) for x in ast.walk(m.func.value)):
                    return True
            if isinstance(m, ast.Call) and D.call_name(m) == 'sum' and isinstance(m.func, (ast.Attribute, ast.Name)) and m.args:
                if D.names_in(m.args[0]) & taint:
                    return True
        return False
    den = lambda e: tsum(e) or bool(D.names_in(e) & sums)
    VA = {'get_feature_names', 'get_feature_names_out', 'vocabulary_', 'stop_words_', 'get_params', 'shape'}
    d2 = False
    for n in nodes:
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
            tg = [x for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) for x in D.target_names(t)]
            v = n.value
            vl = any(isinstance(m, ast.Attribute) and m.attr in VA for m in ast.walk(v))
            if isvec(v):
                vec.update(tg)
            elif not vl and (any(isvec(x) for x in ast.walk(v)) or D.names_in(v) & (vec | taint)):
                if tsum(v) and not isinstance(v, ast.BinOp):
                    sums.update(tg)
                else:
                    taint.update(tg)
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Div, ast.FloorDiv)) and den(n.right):
            d2 = True
        if isinstance(n, ast.AugAssign) and isinstance(n.op, ast.Div) and den(n.value):
            d2 = True
        if isinstance(n, ast.Call) and D.call_name(n) in ('divide', 'div', 'truediv') and n.args:
            dd = n.args[1] if (D.call_name(n) == 'divide' and len(n.args) > 1) else n.args[0] if D.call_name(n) != 'divide' else None
            if dd is not None and den(dd):
                d2 = True
    F['D2'] = d2
    F['D2_vec'] = any(isvec(n) for n in calls)
    F['D2_vec_maxfeat'] = any(isvec(n) and D.kw(n, 'max_features') is not None and not (isinstance(D.kw(n, 'max_features'), ast.Constant) and D.kw(n, 'max_features').value is None) for n in calls)
    # D3: any document-frequency upper cut-off
    F['D3_filter_extremes'] = any(D.call_name(n) == 'filter_extremes' for n in calls)
    F['D3_max_df'] = any(isvec(n) and D.kw(n, 'max_df') is not None for n in calls)
    F['D3'] = F['D3_filter_extremes'] or F['D3_max_df']
    # D4: detector gate (lexicon context) + user-written lexicon lookup
    F['D4_gate'] = bool(D.LEXICON_CTX.search(code_text))
    get_num = any(attr(n) == 'get' and len(n.args) == 2 and D.is_num(n.args[1])[0] for n in calls)
    mem_loop = any(isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], (ast.In, ast.NotIn)) and in_loop(n) for n in nodes)
    F['D4'] = F['D4_gate'] and (get_num or mem_loop)
    # D5: term matching / counting operations
    cnt = any(attr(n) == 'count' and len(n.args) == 1 and not trivial_lit(n.args[0]) and not (isinstance(n.func.value, ast.Attribute) and n.func.value.attr == 'str') for n in calls)
    strc = any(attr(n) in ('contains', 'count') and isinstance(n.func.value, ast.Attribute) and n.func.value.attr == 'str' and n.args for n in calls)
    inc = any(isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], ast.In) and not trivial_lit(n.left)
              and not isinstance(n.left, (ast.Tuple, ast.List)) and counting_ctx(n) for n in nodes)
    F['D5_explicit'] = cnt or strc
    F['D5'] = cnt or strc or inc
    # D6: permutation/shuffle inside a loop, plus a p-value cue
    F['D6_permloop'] = any((D.call_name(n) in ('permutation', 'shuffle', 'permuted') or (D.call_name(n) == 'sample' and D.is_num(D.kw(n, 'frac'))[0] if D.kw(n, 'frac') is not None else False)) and in_loop(n) for n in calls)
    F['D6'] = F['D6_permloop'] and bool(PVAL.search(code_text))
    # D7: formatted topic strings (same call set as D7)

    def fmt(n):
        cn = D.call_name(n)
        if cn not in ('print_topics', 'show_topics', 'print_topic'):
            return False
        f = D.kw(n, 'formatted')
        return not (cn == 'show_topics' and isinstance(f, ast.Constant) and f.value is False)
    F['D7'] = any(fmt(n) for n in calls)
    # D8: pyplot savefig
    F['D8'] = any(attr(n) == 'savefig' and (D.dotted(n.func.value) or '') in PLT_BASES for n in calls)
    F['D8_any_savefig'] = any(attr(n) == 'savefig' for n in calls)
    # D9: Hangul text data AND sentence-embedding model use
    mods = set()
    for n in nodes:
        if isinstance(n, ast.Import):
            mods |= {a.name.split('.')[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module.split('.')[0])
    emb = {k: k in mods for k in EMB_MODS}
    for n in calls:
        if D.call_name(n) in EMB_CALLS:
            emb[EMB_CALLS[D.call_name(n)]] = True
    strs = [n.value for n in nodes if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    emb['model_name_string'] = any(D.EN_ST_MODELS.search(s) or 'sentence-transformers/' in s for s in strs)
    F['emb'] = emb
    F['emb_any'] = any(emb.values())
    F['D9'] = hangul and F['emb_any']
    bt = [n for n in calls if D.call_name(n) == 'BERTopic']
    F['bertopic_calls'] = [{'embedding_model': D.kw(n, 'embedding_model') is not None,
                            'language': (repr(D.kw(n, 'language').value) if isinstance(D.kw(n, 'language'), ast.Constant) else ('expr' if D.kw(n, 'language') is not None else None)),
                            'positional_args': len(n.args)} for n in bt]
    F['fit_with_precomputed_embeddings'] = any(attr(n) in ('fit_transform', 'fit') and (len(n.args) >= 2 or D.kw(n, 'embeddings') is not None) for n in calls)
    F['D10'] = True
    F['D10_try'] = any(isinstance(n, ast.ExceptHandler) for n in nodes)
    F['hangul_data'] = hangul
    return F


def cmd_features():
    nbs, dets, _ = A.load('main')
    _, reps = A.unique_reps(nbs)
    idx = {r['nb_id']: r for r in csv.DictReader(open(os.path.join(DM, 'index_private.csv'), encoding='utf-8'))}
    mism = Counter()
    with open(FEAT, 'w', encoding='utf-8') as fo:
        for k, (nid, rep) in enumerate(sorted(reps.items())):
            (nb, cells), err = D.load_nb(os.path.join(D.NBDIR, idx[nid]['blob_sha'] + '.ipynb'))
            code_cells, out_text = [], []
            for i, c in enumerate(cells):
                if c.get('cell_type') == 'code':
                    s = D.src(c)
                    if s.strip():
                        code_cells.append((i, D.strip_magics(s)))
                    out_text.append(D.outputs_text(c))
            units = D.Units(code_cells)
            code_text = '\n'.join(c for _, c in code_cells)
            outs = '\n'.join(out_text)
            hl = sum(len(D.HANGUL.findall(m[1])) for m in re.findall(r'(["\'])(.*?)\1', code_text)) + len(D.HANGUL.findall(outs))
            hangul = hl >= 10
            # integrity: re-detection must reproduce the stored per-detector flags, parse mode and Hangul flag
            hits = D.detect(units, None, code_text, hangul)
            hc = Counter(h[0] for h in hits)
            same = all(hc.get(d, 0) == rep['hit_counts'].get(d, 0) for d in A.DETS) and units.mode == rep['parse_mode'] and hangul == rep['hangul_data']
            mism['match' if same else 'mismatch'] += 1
            F = feats(units, code_text, hangul)
            F['nb_id'] = nid
            F['flags'] = {d: rep['hit_counts'].get(d, 0) > 0 for d in A.DETS}
            F['redetect_match'] = same
            fo.write(json.dumps(F) + '\n')
            if (k + 1) % 500 == 0:
                print(k + 1, dict(mism), flush=True)
    print('features done', dict(mism))


RULES = {
    'D1': 'calls `.get_topic` / `.show_topic` / `.get_topic_terms` (any arguments), or subscripts the result of `get_document_topics(...)` (the APIs D1 covers)',
    'D2': 'a division (`/`, `//`, `/=`, `divide/div/truediv`) whose denominator is a sum over the output of any CountVectorizer/TfidfVectorizer, traced with the D2 data flow but without requiring `max_features`',
    'D3': 'calls `filter_extremes` (any arguments; gensim applies `no_above=0.5` by default) or passes an explicit `max_df` to CountVectorizer/TfidfVectorizer',
    'D4': 'the D4 gate (a sentiment-lexicon term such as opinion_lexicon, SentiWord, SentiLex, KNU, AFINN, "lexicon", positive_words in code) AND a user-written lookup: `.get(key, <number>)` or a membership test (`in` / `not in`) inside a loop or comprehension',
    'D5': 'a term matching or counting operation: `.count(x)` with a non-trivial argument, `.str.contains` / `.str.count`, or `x in y` (non-trivial `x`) inside a counting context (comprehension, lambda, if-inside-for, or sum/len/mean/count/value_counts/apply/map)',
    'D6': '`permutation` / `shuffle` / `permuted` / `sample(frac=...)` called inside a loop or comprehension, AND a p-value cue (`p_val`, `pval`, `p-value`, `pvalue`) in code',
    'D7': 'calls `print_topics` / `print_topic` / `show_topics` (except `show_topics(formatted=False)`), i.e. produces the formatted topic strings D7 looks for',
    'D8': 'calls `savefig` on `plt` / `pyplot` / `matplotlib.pyplot` / `pylab` (D8 is pyplot-only)',
    'D9': 'Hangul text data (the D9 rule: ≥10 Hangul characters in code string literals plus outputs) AND use of a sentence-embedding library: imports or calls of sentence_transformers/SentenceTransformer, bertopic/BERTopic, keybert/KeyBERT, top2vec/Top2Vec, or a sentence-transformers model-name string',
    'D10': 'all included notebooks (any code can swallow errors). Secondary: notebooks with at least one `except` handler',
}
SECONDARY = {'D1': ('D1_broad', 'any `get_document_topics` call counted'), 'D2': ('D2_vec', 'any CountVectorizer/TfidfVectorizer call'),
             'D4': ('D4_gate', 'D4 gate only'), 'D5': ('D5_explicit', '`.count` / `.str.contains` / `.str.count` only'),
             'D6': ('D6_permloop', 'permutation in a loop, no p-value cue required'), 'D8': ('D8_any_savefig', 'any `.savefig`'),
             'D10': ('D10_try', 'notebooks with any `except` handler')}
RELIABILITY = {
    'D1': 'Partly reliable. It covers the APIs D1 inspects. Off-by-one indexing of plain topic-word lists (e.g. `topic_words[tid - 1]`) is outside D1 and cannot be told apart from ordinary list indexing, so that part of the applicable population has no reliable denominator.',
    'D2': 'Approximate. A name-based flow without types; it also catches non-term sums (e.g. confusion matrices), the same reason D2 had 0/30 TP.',
    'D3': 'Reliable (explicit calls).',
    'D4': 'Approximate. The lookup test is broad (membership tests in loops are common) and relies on the D4 lexicon gate; a lexicon read from a file under a neutral name is missed.',
    'D5': 'Not reliable as a narrow denominator. Whether the right-hand side is raw text or a token list needs types, which the AST does not give; the broad rule includes token-list membership and is close to an upper bound.',
    'D6': 'Approximate. Small n; loop-based resampling without a p-value cue or with a renamed variable is missed.',
    'D7': 'Reliable (explicit calls).',
    'D8': 'Reliable (explicit calls).',
    'D9': 'Reliable for the libraries listed; embedding through other APIs (e.g. a transformers pipeline) is not counted.',
    'D10': 'Trivial (all notebooks).',
}


def mc_w(k, n, a, b, draws=100000, seed=A.SEED):
    """share ~ Beta(k+.5, n-k+.5) times precision ~ Beta(a+.5, b+.5), a/b possibly fractional (Kish effective counts)."""
    rng = random.Random(seed)
    xs = sorted(rng.betavariate(k + 0.5, n - k + 0.5) * rng.betavariate(a + 0.5, b + 0.5) for _ in range(draws))
    return [xs[int(0.025 * draws)], xs[int(0.975 * draws) - 1]]


def cmd_analyze():
    S = json.load(open(os.path.join(RES, 'summary.json'), encoding='utf-8'))
    N = S['N_unique']
    FE = [json.loads(l) for l in open(FEAT, encoding='utf-8')]
    assert len(FE) == N
    OUT = {'note': __doc__, 'redetect_match': dict(Counter(f['redetect_match'] for f in FE))}
    # ---- 1 eligibility
    el = {}
    for d in A.DETS:
        E = [f for f in FE if f[d]]
        fl = [f for f in FE if f['flags'][d]]
        kin = sum(f['flags'][d] for f in E)
        p, lo, hi = A.wilson(kin, len(E)) if E else (None, None, None)
        row = {'rule': RULES[d], 'reliability': RELIABILITY[d], 'eligible_n': len(E), 'eligible_share_of_all': len(E) / N,
               'flagged_total': len(fl), 'flagged_among_eligible': kin, 'flagged_outside_eligible': len(fl) - kin,
               'share_among_eligible': p, 'wilson95': [lo, hi]}
        if d in SECONDARY:
            key, lab = SECONDARY[d]
            E2 = [f for f in FE if f[key]]
            k2 = sum(f['flags'][d] for f in E2)
            p2, l2, h2 = A.wilson(k2, len(E2)) if E2 else (None, None, None)
            row['secondary'] = {'rule': lab, 'eligible_n': len(E2), 'flagged_among_eligible': k2, 'share': p2, 'wilson95': [l2, h2]}
        el[d] = row
    el['_subrules'] = {'D3_filter_extremes': sum(f['D3_filter_extremes'] for f in FE), 'D3_max_df': sum(f['D3_max_df'] for f in FE),
                       'D2_vec_maxfeat': sum(f['D2_vec_maxfeat'] for f in FE)}
    OUT['eligibility'] = el
    # ---- 2 sampling unit
    nbs, dets, _ = A.load('main')
    _, reps = A.unique_reps(nbs)
    r1 = {r['instance_id']: r for r in csv.DictReader(open(os.path.join(RES, 'precision_labels.csv'), encoding='utf-8'))}
    r2 = {r['instance_id']: r for r in csv.DictReader(open(os.path.join(A.ROOT, 'rater2', 'rater2_labels.csv'), encoding='utf-8-sig'))}
    SCH = {'rater1': lambda a, b: a == 'TP', 'rater2': lambda a, b: b == 'TP',
           'both_lower': lambda a, b: a == 'TP' and b == 'TP', 'either_upper': lambda a, b: a == 'TP' or b == 'TP'}
    su = {}
    for d in ('D2', 'D3', 'D5', 'D10'):
        pool = [x for x in dets if x['detector'] == d and x['nb_id'] in reps]
        Ni = len(pool); n = min(30, Ni)
        kpn = Counter(x['nb_id'] for x in pool)
        dist = Counter(kpn.values())
        k = len(kpn)
        lab = [i for i in r1 if r1[i]['detector'] == d]
        nb_lab = defaultdict(list)
        for i in lab:
            nb_lab[r1[i]['nb_id']].append(i)
        pi = {j: 1 - comb(Ni - kpn[j], n) / comb(Ni, n) for j in nb_lab}
        row = {'instance_pool': Ni, 'sampled_instances': n, 'flagged_notebooks': k,
               'instances_per_flagged_notebook': {str(a): dist[a] for a in sorted(dist)},
               'flagged_notebooks_with_>1_instance': sum(v for a, v in dist.items() if a > 1),
               'mean_instances_per_flagged_notebook': Ni / k,
               'labelled_notebooks': len(nb_lab), 'labelled_notebooks_by_k': {str(a): c for a, c in sorted(Counter(kpn[j] for j in nb_lab).items())},
               'inclusion_prob_range': [min(pi.values()), max(pi.values())], 'schemes': {}}
        for s, fn in SCH.items():
            y = {j: any(fn(r1[i]['label'], r2[i]['label']) for i in ii) for j, ii in nb_lab.items()}
            m = len(y); t = sum(y.values())
            w = {j: 1 / pi[j] for j in y}
            sw = sum(w.values()); pw = sum(w[j] for j in y if y[j]) / sw
            neff = sw ** 2 / sum(v * v for v in w.values())
            unw_pt, unw_ci = A.mc_adjusted(k, N, t, m)
            wci = mc_w(k, N, pw * neff, (1 - pw) * neff)
            row['schemes'][s] = {'tp_nb': t, 'labelled_nb': m, 'precision_unweighted': t / m, 'precision_weighted': pw, 'kish_n_eff': neff,
                                 'adjusted_unweighted': unw_pt, 'adjusted_unweighted_ci': unw_ci,
                                 'adjusted_weighted': (k / N) * pw, 'adjusted_weighted_ci': wci,
                                 'weighted_point_inside_unweighted_ci': float(A.hu(unw_ci[0], 2)) <= float(A.hu((k / N) * pw, 2)) <= float(A.hu(unw_ci[1], 2)),
                                 'precision_diff_pp': (pw - t / m) * 100}
        su[d] = row
    OUT['sampling_unit'] = su
    # ---- 3 download identifier
    idx = list(csv.DictReader(open(os.path.join(DM, 'index_private.csv'), encoding='utf-8')))
    st = [json.loads(l) for l in open(os.path.join(DM, 'download_status.jsonl'), encoding='utf-8')]
    how = {}
    for s in st:
        if s['how'] != 'cached':
            how[s['blob_sha']] = s['how']
    ok = 0
    for r in idx:
        b = open(os.path.join(D.NBDIR, r['blob_sha'] + '.ipynb'), 'rb').read()
        ok += hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest() == r['blob_sha']
    rep_blob = {r['nb_id']: r['blob_sha'] for r in idx}
    OUT['download'] = {'files': len(idx), 'commit_ref_40hex': sum(bool(re.fullmatch('[0-9a-f]{40}', r['commit_ref'])) for r in idx),
                       'how_first_fetch': dict(Counter(how.values())), 'sha_mismatch_records': sum('sha_mismatch' in s['how'] for s in st),
                       'on_disk_blob_sha_verified_now': ok,
                       'how_among_unique': dict(Counter(how[rep_blob[j]] for j in reps)),
                       'downloaded_at_range': [min(s['downloaded_at'] for s in st), max(s['downloaded_at'] for s in st)]}
    # ---- 4 Hangul + embedding
    H = [f for f in FE if f['hangul_data']]
    E = [f for f in H if f['emb_any']]
    bt_nb = [f for f in E if f['bertopic_calls']]
    OUT['hangul_embedding'] = {
        'hangul_data_notebooks': len(H), 'with_embedding_library': len(E),
        'by_library': {k: sum(f['emb'][k] for f in E) for k in list(EMB_MODS) + ['model_name_string']},
        'D9_flagged_among_hangul': sum(f['flags']['D9'] for f in H), 'D9_flagged_among_eligible': sum(f['flags']['D9'] for f in E),
        'bertopic_constructed': len(bt_nb),
        'bertopic_all_calls_without_embedding_model_or_language': sum(all(not c['embedding_model'] and c['language'] is None and c['positional_args'] == 0 for c in f['bertopic_calls']) for f in bt_nb),
        'bertopic_language_values': dict(Counter(c['language'] for f in bt_nb for c in f['bertopic_calls'])),
        'bertopic_any_embedding_model_arg': sum(any(c['embedding_model'] for c in f['bertopic_calls']) for f in bt_nb),
        'bertopic_nb_fit_with_precomputed_embeddings': sum(f['fit_with_precomputed_embeddings'] for f in bt_nb),
        'all_notebooks_with_embedding_library': sum(f['emb_any'] for f in FE)}
    w95 = A.wilson(len(E), len(H)); OUT['hangul_embedding']['share_wilson'] = list(w95)
    idx2 = {r['nb_id']: r['blob_sha'] for r in idx}
    MODEL = re.compile(r'(?i)minilm|mpnet|roberta|bert|\be5\b|e5-|bge|simcse|multilingual|sbert|sentence-transformers')
    mc = Counter()
    for f in E:
        (nb_, cells_), _e = D.load_nb(os.path.join(D.NBDIR, idx2[f['nb_id']] + '.ipynb'))
        code_ = '\n'.join(D.src(c) for c in cells_ if c.get('cell_type') == 'code')
        found = set(m[1] for m in re.findall(r'(["\'])([^"\'\s]{3,80})\1', code_) if MODEL.search(m[1]) and not m[1].endswith(('.py', '.csv', '.pkl', '.json')))
        mc.update(found)
    OUT['hangul_embedding']['model_name_strings_in_eligible'] = dict(sorted(mc.items()))
    json.dump(OUT, open(os.path.join(RES, 'revision_R2.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    render(OUT, S)


def render(O, S):
    hu = A.hu
    p2 = lambda x: hu(x, 2)
    ci = lambda a: f'[{p2(a[0])}, {p2(a[1])}]'
    N = S['N_unique']
    M = ['# Revision R2: post-hoc analyses for RQ1 (repository mining)', '',
         'All analyses here are **post-hoc (review R2)** and were run on 2026-12-12 on the frozen main data (N = 3,130 unique notebooks). They are logged in `docs/deviations.md`. '
         'Detectors, sample and labels are unchanged. Percentages are rounded once, half-up, at 2 decimals. Code: `code/revision_r2.py`; machine-readable output: `revision_R2.json`.', '',
         f"Integrity check: every unique notebook was re-parsed with `detect.py`; re-detection reproduced the stored per-detector flags, parse mode and Hangul-data flag for {O['redetect_match'].get('True', O['redetect_match'].get(True, 0))} of {N} notebooks.", '',
         '## 1. Detector eligibility (exploratory)', '',
         'Each denominator is a notebook-level applicability rule computed from the same AST parse that `detect.py` uses (concatenated parse, or per-cell fallback). The rules were written after the main results and were not pre-specified. '
         '"Share among eligible" = flagged and eligible / eligible, with a Wilson 95% CI. "Flagged outside" counts flagged notebooks the rule does not cover; it is 0 when the rule contains the detector precondition.', '',
         '| Detector | Eligible n (% of 3,130) | Flagged (all) | Flagged among eligible | Flagged outside | Share among eligible % [Wilson 95% CI] | Denominator reliable? |',
         '|---|---:|---:|---:|---:|---|---|']
    for d in A.DETS:
        r = O['eligibility'][d]
        sh = '-' if r['share_among_eligible'] is None else f"{p2(r['share_among_eligible'])} {ci(r['wilson95'])}"
        M.append(f"| {d} | {r['eligible_n']} ({p2(r['eligible_share_of_all'])}) | {r['flagged_total']} | {r['flagged_among_eligible']} | {r['flagged_outside_eligible']} | {sh} | {r['reliability'].split('.')[0]} |")
    M += ['', 'Rules and caveats:', '']
    for d in A.DETS:
        r = O['eligibility'][d]
        s = f"- **{d}**: {r['rule']}. {r['reliability']}"
        if 'secondary' in r:
            x = r['secondary']
            s += f" Alternative denominator ({x['rule']}): {x['flagged_among_eligible']}/{x['eligible_n']} = " + ('-' if x['share'] is None else f"{p2(x['share'])}% {ci(x['wilson95'])}") + '.'
        M.append(s)
    sr = O['eligibility']['_subrules']
    M += ['', f"D3 components: {sr['D3_filter_extremes']} notebooks call `filter_extremes`, {sr['D3_max_df']} pass an explicit `max_df`. "
          f"D2 precondition (a vectorizer with `max_features` set): {sr['D2_vec_maxfeat']} notebooks.", '']
    # 2
    M += ['## 2. Precision sampling unit and inclusion-probability weighting', '',
          'Precision was sampled at the instance level: a simple random sample of 30 instances without replacement from all flagged instances of a detector in unique notebooks (`analyze.py sample`, seed 2026). '
          'A flagged notebook with k instances therefore enters the labelled set with probability π = 1 − C(N_inst − k, 30) / C(N_inst, 30) (exact hypergeometric), so notebooks with many instances are over-represented. '
          'Sensitivity check: the notebook-level precision is reweighted by 1/π (Hájek ratio estimator: Σ w·y / Σ w over labelled notebooks, y = notebook has ≥1 TP-labelled instance). '
          'The weighted adjusted share = share × weighted precision. Its interval uses the same Monte Carlo as section 3 of R1 (100,000 draws, seed 2026), with the precision Beta built from Kish effective counts (n_eff = (Σw)² / Σw²). This is an approximation. '
          'D4, D7, D8 and D9 were labelled in full (census), so weighting does not apply. D2 is included for completeness.', '',
          '| Detector | Instances | Flagged notebooks | Instances per flagged notebook (k: notebooks) | Notebooks with >1 | Labelled notebooks (by k) | π range |', '|---|---:|---:|---|---:|---|---|']
    for d, r in O['sampling_unit'].items():
        M.append(f"| {d} | {r['instance_pool']} | {r['flagged_notebooks']} | " + ', '.join(f'{a}: {b}' for a, b in r['instances_per_flagged_notebook'].items()) +
                 f" | {r['flagged_notebooks_with_>1_instance']} | {r['labelled_notebooks']} (" + ', '.join(f'k={a}: {b}' for a, b in r['labelled_notebooks_by_k'].items()) +
                 f") | {r['inclusion_prob_range'][0]:.3f}–{r['inclusion_prob_range'][1]:.3f} |")
    names = {'rater1': 'Rater 1', 'rater2': 'Rater 2', 'both_lower': 'Lower (both TP)', 'either_upper': 'Upper (either TP)'}
    M += ['', '| Detector | Scheme | NB precision unweighted % (t/m) | NB precision weighted % | Diff (pp) | Kish n_eff | Adjusted share unweighted % [MC 95%] | Adjusted share weighted % [MC 95%] | Weighted point inside unweighted CI |',
          '|---|---|---|---:|---:|---:|---|---|---|']
    for d, r in O['sampling_unit'].items():
        for s, x in r['schemes'].items():
            M.append(f"| {d} | {names[s]} | {p2(x['precision_unweighted'])} ({x['tp_nb']}/{x['labelled_nb']}) | {p2(x['precision_weighted'])} | {x['precision_diff_pp']:+.2f} | {x['kish_n_eff']:.1f} | "
                     f"{p2(x['adjusted_unweighted'])} {ci(x['adjusted_unweighted_ci'])} | {p2(x['adjusted_weighted'])} {ci(x['adjusted_weighted_ci'])} | {'yes' if x['weighted_point_inside_unweighted_ci'] else 'no'} |")
    allin = all(x['weighted_point_inside_unweighted_ci'] for r in O['sampling_unit'].values() for x in r['schemes'].values())
    mx = max(abs(x['precision_diff_pp']) for r in O['sampling_unit'].values() for x in r['schemes'].values())
    M += ['', f"Criterion for a material difference: the weighted adjusted share (at the displayed 2 decimals) falls outside the unweighted 95% interval. "
          f"Result: {'no scheme meets it' if allin else 'at least one scheme meets it (see table)'}; the largest absolute change in notebook-level precision is {mx:.2f} percentage points.", '']
    # 3
    dl = O['download']
    hw = dl['how_first_fetch']; hu_ = dl['how_among_unique']
    M += ['## 3. Download identifier', '',
          'From `code/collect.py` (`fetch`): each code-search hit carries the file path, the git **blob SHA** of the matched file (`sha`) and an `html_url` of the form `github.com/<owner>/<repo>/blob/<ref>/<path>`. '
          f"In all {dl['commit_ref_40hex']} of {dl['files']} downloaded files the `<ref>` was a 40-hex commit SHA. "
          'Step 1 requests `raw.githubusercontent.com/<owner>/<repo>/<ref>/<path>`, i.e. the file at the commit named in the search hit. '
          'Step 2 computes the git blob SHA-1 of the downloaded bytes (`sha1("blob <len>\\0" + bytes)`) and compares it with the blob SHA from the hit. '
          'Step 3: if step 1 failed or the hash differed, the file is fetched by blob SHA through `GET /repos/<owner>/<repo>/git/blobs/<sha>` (content-addressed). '
          'The file is stored under its blob SHA; the hashed notebook id is derived from repository, path and blob SHA.', '',
          f"Outcome: {hw.get('raw', 0)} files came from the commit-pinned raw URL with a matching hash, and {hw.get('blob_api', 0)} were fetched by blob SHA through the API "
          f"(among the {N} unique notebooks: {hu_.get('raw', 0)} raw, {hu_.get('blob_api', 0)} blob API). The log records no hash mismatch ({dl['sha_mismatch_records']} records). "
          f"Re-hashing the stored files now gives {dl['on_disk_blob_sha_verified_now']} of {dl['files']} matching their blob SHA. The log does not record why step 1 was not used for the {hw.get('blob_api', 0)} files (HTTP error or different bytes). "
          f"Downloads ran {dl['downloaded_at_range'][0]} to {dl['downloaded_at_range'][1]} (UTC).", '',
          'Suggested wording: "Each notebook was retrieved as the exact file version indexed by the code search. We requested the file at the commit referenced in the search hit, or, if that failed, by its git blob SHA through the GitHub API, '
          f"and verified that the git blob SHA-1 of the downloaded bytes equalled the blob SHA reported by the search ({dl['on_disk_blob_sha_verified_now']}/{dl['files']}).\" "
          'Avoid saying that every file was downloaded "at the commit of the hit": some were retrieved by blob SHA. Because the blob SHA is a content hash, both routes yield identical bytes.', '']
    # 4
    he = O['hangul_embedding']
    M += ['## 4. Korean-text notebooks that use a sentence-embedding model', '',
          f"Of the {he['hangul_data_notebooks']} notebooks with Hangul text data (the D9 rule), {he['with_embedding_library']} ({p2(he['share_wilson'][0])}% [{p2(he['share_wilson'][1])}, {p2(he['share_wilson'][2])}]) also use a sentence-embedding library (the D9 eligibility rule in section 1). "
          'By library (not exclusive): ' + ', '.join(f'{k}: {v}' for k, v in he['by_library'].items()) + '. '
          f"D9 flags {he['D9_flagged_among_eligible']} of these {he['with_embedding_library']} (D9 among all Hangul-data notebooks: {he['D9_flagged_among_hangul']}/{he['hangul_data_notebooks']}). "
          f"Across all {N} notebooks, {he['all_notebooks_with_embedding_library']} use one of these libraries.", '',
          f"Descriptive, not a detector change: {he['bertopic_constructed']} of the eligible notebooks construct BERTopic. In {he['bertopic_all_calls_without_embedding_model_or_language']} of them every BERTopic call passes neither `embedding_model` nor `language`, "
          f"{he['bertopic_any_embedding_model_arg']} pass `embedding_model`, and {he['bertopic_nb_fit_with_precomputed_embeddings']} call fit/fit_transform with a second argument or `embeddings=` (precomputed embeddings). "
          f"`language` values seen: {he['bertopic_language_values']} (None = not passed). "
          f"Model-name strings in the code cells of the eligible notebooks, comments included (number of notebooks): {he['model_name_strings_in_eligible']}. "
          f"Checked by hand: of the two notebooks with all-MiniLM-L6-v2, one uses it (the D9 flag) and one names it only in a commented-out line; a third notebook mentions it in a comment without quotes and uses a multilingual model. "
          f"In {he['bertopic_all_calls_without_embedding_model_or_language']} notebooks BERTopic would fall back to its default English model without naming it. Whether the named models suit Korean text was not labelled beyond D9.", '']
    open(os.path.join(RES, 'revision_R2.md'), 'w', encoding='utf-8').write('\n'.join(M) + '\n')
    print('\n'.join(M))


if __name__ == '__main__':
    steps = sys.argv[1:] or ['features', 'analyze']
    if 'features' in steps:
        cmd_features()
    if 'analyze' in steps:
        cmd_analyze()
