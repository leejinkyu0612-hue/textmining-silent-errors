"""RQ1 prevalence: sampling + download of public Jupyter notebooks via GitHub code search.

Subcommands
  search    run code-search queries (sliced by size:), resumable; appends to data/hits.jsonl
  download  stratified (by query family) deterministic sample of hits -> raw notebooks

All GitHub API calls go through `gh api` (already authenticated). Tokens are never read/printed.
Repository names/paths/URLs are written ONLY under data/ (private, not for publication).
"""
import argparse, base64, datetime as dt, hashlib, json, os, random, subprocess, sys, time
import urllib.request, urllib.error, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
NBDIR = os.path.join(DATA, 'notebooks')
HITS = os.path.join(DATA, 'hits.jsonl')
SEARCHLOG = os.path.join(DATA, 'search_log.jsonl')

# ---- pre-specified query families --------------------------------------------------------
# REST code search does not support OR (tested 2026-12-12: OR query returned 0 hits),
# so family q6 is the union of four sub-queries. 'KNU' alone matches >180k unrelated files,
# so the KNU dictionary is searched together with its file stem 'SentiWord'.
QUERIES = [
    ('q1', 'q1', 'LdaModel extension:ipynb'),
    ('q2', 'q2', 'filter_extremes extension:ipynb'),
    ('q3', 'q3', 'BERTopic extension:ipynb'),
    ('q4', 'q4', '"CountVectorizer" "max_features" extension:ipynb'),
    ('q5', 'q5', '"SentimentIntensityAnalyzer" extension:ipynb'),
    ('q6', 'q6a', 'opinion_lexicon extension:ipynb'),
    ('q6', 'q6b', 'SentiLex extension:ipynb'),
    ('q6', 'q6c', 'KNU SentiWord extension:ipynb'),
    ('q6', 'q6d', '감성사전 extension:ipynb'),
    ('q7', 'q7', 'LatentDirichletAllocation extension:ipynb'),
]
FAMILIES = ['q1', 'q2', 'q3', 'q4', 'q5', 'q6', 'q7']
# size slices in bytes (code search index only holds files < 384 KB)
EDGES = [0, 5000, 10000, 15000, 20000, 30000, 40000, 60000, 80000, 120000, 160000, 250000, 400000]
SLICES = [f'{EDGES[i]}..{EDGES[i+1]-1}' for i in range(len(EDGES) - 1)]
PER_PAGE = 100
SEARCH_SLEEP = 6.5          # ~9 req/min (limit 10/min)


def now():
    return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def log(*a):
    print(now(), *a, flush=True)


def gh_json(args, max_tries=8):
    """Call `gh api` and return parsed JSON; backoff on rate limits / transient errors."""
    env = dict(os.environ)
    for attempt in range(1, max_tries + 1):
        p = subprocess.run(['gh', 'api'] + args, capture_output=True, text=True, encoding='utf-8', env=env)
        if p.returncode == 0:
            return json.loads(p.stdout)
        err = (p.stderr or '') + (p.stdout or '')
        low = err.lower()
        if 'rate limit' in low or 'abuse' in low or 'secondary' in low or 'http 403' in low or 'http 429' in low:
            wait = min(60 * attempt, 300)
            log(f'rate limited (attempt {attempt}); sleeping {wait}s')
            time.sleep(wait)
            continue
        if 'http 5' in low or 'timeout' in low or 'connection' in low:
            time.sleep(10 * attempt)
            continue
        if 'http 422' in low:
            return {'_error': 422, 'message': err[:300]}
        log('gh error:', err[:300])
        time.sleep(5 * attempt)
    raise RuntimeError('gh api failed repeatedly')


def search_page(q, page):
    return gh_json(['-X', 'GET', 'search/code', '-f', f'q={q}', '-f', f'per_page={PER_PAGE}', '-f', f'page={page}'])


def load_done():
    done = {}
    if os.path.exists(SEARCHLOG):
        with open(SEARCHLOG, encoding='utf-8') as f:
            for line in f:
                r = json.loads(line)
                done[(r['qid'], r['slice'], r['page'])] = r
    return done


def record_page(fam, qid, q, slc, page, res, done):
    t = now()
    items = res.get('items', []) if isinstance(res, dict) else []
    with open(HITS, 'a', encoding='utf-8') as f:
        for rank, it in enumerate(items):
            repo = it['repository']
            f.write(json.dumps({
                'family': fam, 'qid': qid, 'query': q, 'slice': slc, 'page': page, 'rank': rank,
                'retrieved_at': t, 'repo': repo['full_name'], 'fork': repo.get('fork'),
                'path': it['path'], 'blob_sha': it['sha'], 'html_url': it['html_url'],
            }, ensure_ascii=False) + '\n')
    rec = {'qid': qid, 'family': fam, 'query': q, 'slice': slc, 'page': page, 'retrieved_at': t,
           'total_count': res.get('total_count'), 'incomplete': res.get('incomplete_results'),
           'n_items': len(items), 'error': res.get('_error')}
    with open(SEARCHLOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    done[(qid, slc, page)] = rec
    return rec


def cmd_search(a):
    os.makedirs(DATA, exist_ok=True)
    done = load_done()

    def get(fam, qid, q, slc, page):
        if (qid, slc, page) in done:
            return done[(qid, slc, page)]
        full = q if slc == 'all' else f'{q} size:{slc}'
        res = search_page(full, page)
        time.sleep(SEARCH_SLEEP)
        rec = record_page(fam, qid, q, slc, page, res, done)
        log(f'{qid} slice={slc} page={page} total={rec["total_count"]} n={rec["n_items"]}')
        return rec

    # phase 1 (probe): unsliced page 1 for every query; if total > 1000, page 1 of every size slice
    plan = {}
    for fam, qid, q in QUERIES:
        r0 = get(fam, qid, q, 'all', 1)
        tot = r0['total_count'] or 0
        if tot <= 1000:
            plan[qid] = (fam, q, {'all': tot})
        else:
            st = {}
            for slc in SLICES:
                st[slc] = get(fam, qid, q, slc, 1)['total_count'] or 0
            plan[qid] = (fam, q, st)
    if a.mode == 'probe':
        log('probe done'); return
    # phase 2 (full): per-family hit budget, pages allocated proportionally to min(total,1000) per slice
    fam_q = {}
    for qid, (fam, q, st) in plan.items():
        fam_q.setdefault(fam, []).append((qid, q, st))
    for fam, lst in fam_q.items():
        cap_tot = sum(min(t, 1000) for _, _, st in lst for t in st.values())
        budget = min(a.max_hits_per_family, cap_tot)
        for qid, q, st in lst:
            for slc, t in st.items():
                avail = min(t, 1000)
                if avail == 0:
                    continue
                want = avail if cap_tot <= budget else max(1, round(budget * avail / cap_tot))
                npages = min(10, -(-want // PER_PAGE))
                for page in range(1, npages + 1):
                    r = get(fam, qid, q, slc, page)
                    if r['n_items'] < PER_PAGE:
                        break
    log('full search done')


# ---- download -----------------------------------------------------------------------------
def git_blob_sha(b):
    return hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()


def raw_url(html_url):
    u = urllib.parse.urlparse(html_url)
    parts = u.path.split('/')  # ['', owner, repo, 'blob', ref, ...path]
    assert parts[3] == 'blob'
    return 'https://raw.githubusercontent.com/' + '/'.join(parts[1:3] + parts[4:])


def fetch(h):
    dest = os.path.join(NBDIR, h['blob_sha'] + '.ipynb')
    if os.path.exists(dest):
        return h, 'cached', os.path.getsize(dest)
    data, how = None, None
    for attempt in range(3):
        try:
            req = urllib.request.Request(raw_url(h['html_url']), headers={'User-Agent': 'k14-rq1-research'})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read(); how = 'raw'
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                break
            time.sleep(5 * (attempt + 1))
        except Exception:
            time.sleep(5 * (attempt + 1))
    if data is None or git_blob_sha(data) != h['blob_sha']:
        try:
            owner_repo = h['repo']
            res = gh_json([f'repos/{owner_repo}/git/blobs/{h["blob_sha"]}'], max_tries=3)
            if isinstance(res, dict) and res.get('content') is not None:
                data = base64.b64decode(res['content']); how = 'blob_api'
        except Exception as e:
            return h, f'fail:{type(e).__name__}', 0
    if data is None:
        return h, 'fail:notfound', 0
    if git_blob_sha(data) != h['blob_sha']:
        how += '+sha_mismatch'
    if len(data) > 20 * 1024 * 1024:
        return h, 'excluded:>20MB', len(data)
    with open(dest, 'wb') as f:
        f.write(data)
    return h, how, len(data)


def order_key(seed, blob):
    return hashlib.sha256(f'{seed}:{blob}'.encode()).hexdigest()


def cmd_download(a):
    os.makedirs(NBDIR, exist_ok=True)
    outdir = os.path.join(DATA, a.tag); os.makedirs(outdir, exist_ok=True)
    hits = [json.loads(l) for l in open(HITS, encoding='utf-8')]
    # every (family, blob) membership; first-seen hit metadata kept per blob
    by_blob, fam_members = {}, {f: set() for f in FAMILIES}
    hit_rows = {}
    for h in hits:
        by_blob.setdefault(h['blob_sha'], h)
        fam_members[h['family']].add(h['blob_sha'])
        hit_rows.setdefault(h['blob_sha'], []).append(h)
    n_fork = sum(1 for b, h in by_blob.items() if h.get('fork'))
    log(f'hits={len(hits)} unique_blobs={len(by_blob)} forks={n_fork}')
    status = {}
    stpath = os.path.join(outdir, 'download_status.jsonl')
    if os.path.exists(stpath):
        for l in open(stpath, encoding='utf-8'):
            r = json.loads(l); status[r['blob_sha']] = r
    selected = {f: [] for f in FAMILIES}
    excl = set()
    for et in (a.exclude_tag or []):
        import csv as _csv
        excl |= {r['blob_sha'] for r in _csv.DictReader(open(os.path.join(DATA, et, 'index_private.csv'), encoding='utf-8'))}
    log(f'excluding {len(excl)} blobs from tags {a.exclude_tag}')
    queues = {f: sorted((b for b in fam_members[f] if not by_blob[b].get('fork') and b not in excl), key=lambda b: order_key(a.seed, b)) for f in FAMILIES}
    pos = {f: 0 for f in FAMILIES}

    def ok(b):
        s = status.get(b)
        return s is not None and not s['how'].startswith(('fail', 'excluded'))

    with ThreadPoolExecutor(max_workers=a.workers) as ex, open(stpath, 'a', encoding='utf-8') as stf:
        progress = True
        while progress:
            progress = False
            batch = []
            for f in FAMILIES:
                need = a.per_family - len(selected[f])
                q = queues[f]
                while need > 0 and pos[f] < len(q):
                    b = q[pos[f]]; pos[f] += 1
                    if b in status:
                        if ok(b):
                            selected[f].append(b); need -= 1
                        continue
                    batch.append((f, b)); need -= 1
            if not batch:
                break
            progress = True
            futs = {ex.submit(fetch, by_blob[b]): (f, b) for f, b in batch}
            for fu in as_completed(futs):
                f, b = futs[fu]
                h, how, size = fu.result()
                r = {'blob_sha': b, 'how': how, 'bytes': size, 'downloaded_at': now()}
                status[b] = r
                stf.write(json.dumps(r) + '\n'); stf.flush()
                if ok(b):
                    selected[f].append(b)
            log('selected per family:', {f: len(v) for f, v in selected.items()})
    # membership: a selected blob belongs to every family whose search returned it
    sel_all = sorted(set(b for v in selected.values() for b in v))
    with open(os.path.join(outdir, 'index_private.csv'), 'w', encoding='utf-8', newline='') as f:
        import csv
        w = csv.writer(f)
        w.writerow(['nb_id', 'blob_sha', 'repo', 'path', 'commit_ref', 'families', 'sampled_for', 'qids', 'slices', 'first_retrieved_at', 'fork'])
        for b in sel_all:
            h = by_blob[b]
            ref = urllib.parse.urlparse(h['html_url']).path.split('/')[4]
            rows = hit_rows[b]
            w.writerow([nb_id(h['repo'], h['path'], b), b, h['repo'], h['path'], ref,
                        ';'.join(sorted(set(r['family'] for r in rows))),
                        ';'.join(f for f in FAMILIES if b in selected[f]),
                        ';'.join(sorted(set(r['qid'] for r in rows))),
                        ';'.join(sorted(set(f"{r['qid']}:{r['slice']}" for r in rows))),
                        min(r['retrieved_at'] for r in rows), h.get('fork')])
    json.dump({'tag': a.tag, 'seed': a.seed, 'per_family': a.per_family, 'n_hits': len(hits),
               'n_unique_blobs_searched': len(by_blob), 'n_fork_hits_excluded': n_fork,
               'n_selected': len(sel_all), 'selected_per_family': {f: len(v) for f, v in selected.items()},
               'download_status_counts': _count(status[b]['how'] for b in status)},
              open(os.path.join(outdir, 'download_summary.json'), 'w'), indent=2)
    log('download done; selected', len(sel_all))


def _count(it):
    c = {}
    for x in it:
        k = x.split('+')[0] if not x.startswith('fail') else 'fail'
        c[k] = c.get(k, 0) + 1
    return c


def nb_id(repo, path, blob):
    return hashlib.sha256(f'k14|{repo}|{path}|{blob}'.encode('utf-8')).hexdigest()[:16]


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('search'); s.add_argument('--mode', choices=['probe', 'full'], default='probe')
    s.add_argument('--max-hits-per-family', type=int, default=3000)
    d = sp.add_parser('download'); d.add_argument('--tag', required=True)
    d.add_argument('--per-family', type=int, required=True); d.add_argument('--seed', type=int, default=2026)
    d.add_argument('--workers', type=int, default=4)
    d.add_argument('--exclude-tag', action='append', help='exclude notebooks already sampled under this tag (e.g. pilot)')
    a = ap.parse_args()
    {'search': cmd_search, 'download': cmd_download}[a.cmd](a)
