"""RQ1 detectors D1-D10 over downloaded notebooks.

Usage: python detect.py --tag pilot|main
Inputs : data/<tag>/index_private.csv, data/notebooks/<blob>.ipynb
Outputs (private, data/<tag>/): notebooks.jsonl (inclusion + hashes + per-detector hit counts),
         detections.jsonl (one row per flagged instance incl. cell index + 3-line snippet + cell text),
         cell_hashes.jsonl (normalized non-trivial code-cell hashes for clone analysis)
Rule text: results/detector_rules.md (kept in sync with the code below).
"""
import argparse, ast, csv, hashlib, io, json, os, re, sys, tokenize
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
NBDIR = os.path.join(DATA, 'notebooks')
DETECTORS = ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8', 'D9', 'D10', 'D7d']  # D7d = secondary descriptive (not a detector)

HANGUL = re.compile(r'[\uac00-\ud7a3]')
TARGET_USE = re.compile(
    r'\b(LdaModel|LdaMulticore|ldamodel|ldamulticore|LdaMallet|ldamallet|BERTopic|bertopic|LatentDirichletAllocation|NMF|CountVectorizer|TfidfVectorizer|'
    r'SentimentIntensityAnalyzer|vaderSentiment|vader_lexicon|opinion_lexicon|SentiLex|SentiWord\w*|KNU\w*|afinn|Afinn|'
    r'textblob|TextBlob)\b|감성사전')
LEXICON_CTX = re.compile(
    r'opinion_lexicon|SentiWord|SentiLex|\bKNU|감성사전|afinn|AFINN|lexicon|Lexicon|positive[-_ ]words|negative[-_ ]words|'
    r'senti(ment)?_?dic|sentiment_dict|polarity_dict|word_score|sentiword', re.I)
PERM_CTX = re.compile(r'\bperm|permut|shuffl|null_dist|surrogate|bootstrap|resampl', re.I)
PERM_NAME = re.compile(r'null|perm|shuf|rand|boot|sim|surr|dist|resamp', re.I)
EN_ST_MODELS = re.compile(
    r'(?<![\w-])(?:sentence-transformers/)?(all-MiniLM-L6-v2|all-MiniLM-L12-v2|all-mpnet-base-v2|all-distilroberta-v1|'
    r'paraphrase-MiniLM-L6-v2|paraphrase-MiniLM-L3-v2|paraphrase-MiniLM-L12-v2|paraphrase-mpnet-base-v2|'
    r'paraphrase-albert-small-v2|multi-qa-MiniLM-L6-cos-v1|multi-qa-mpnet-base-dot-v1|multi-qa-distilbert-cos-v1|'
    r'all-MiniLM-L6-v1|all-mpnet-base-v1|bert-base-nli-mean-tokens|roberta-base-nli-mean-tokens|'
    r'distilbert-base-nli-mean-tokens|stsb-roberta-base|nli-roberta-base-v2)(?![\w-])')
STRINGY_NAME = re.compile(r'^(text|txt|doc|document|sentence|sent|review|content|body|tweet|comment|line|post|article|raw|string|s|t|paragraph|title|headline|abstract|speech|message|msg|full_text|raw_text)(_\w+|\d+)?$|_(text|txt|str|string|doc|sentence|review)$', re.I)
TOKENY_NAME = re.compile(r'token|words?$|^w$|vocab|list|set|dict|keys|stop|lemma|bigram|ngram|_lst|terms?$|^bow|corpus$|lexicon|dictionary|index|idx|cols?$|columns', re.I)
TOPIC_ID_METHODS = {'get_topic', 'show_topic', 'get_topic_terms'}
VECTORIZERS = {'CountVectorizer', 'TfidfVectorizer'}
MEAN_FUNCS = {'mean', 'sum', 'average', 'nanmean', 'nansum', 'fmean', 'median'}
STR_METHODS = {'lower', 'upper', 'read', 'replace', 'strip', 'lstrip', 'rstrip', 'join', 'sub', 'title', 'casefold', 'decode', 'format'}
TOK_METHODS = {'split', 'word_tokenize', 'tokenize', 'findall', 'morphs', 'nouns', 'pos', 'sent_tokenize', 'list', 'set', 'tolist', 'keys', 'values', 'items', 'get_feature_names', 'get_feature_names_out'}


# ---------------------------------------------------------------- notebook handling
def load_nb(path):
    with open(path, 'rb') as f:
        raw = f.read()
    try:
        nb = json.loads(raw.decode('utf-8-sig'))
    except Exception:
        return None, 'invalid_json'
    if not isinstance(nb, dict):
        return None, 'invalid_json'
    if 'cells' in nb and isinstance(nb['cells'], list):
        cells = nb['cells']
    elif 'worksheets' in nb:  # nbformat 3
        cells = [c for ws in nb.get('worksheets') or [] for c in ws.get('cells', [])]
        for c in cells:
            if c.get('cell_type') == 'code' and 'input' in c and 'source' not in c:
                c['source'] = c['input']
    else:
        return None, 'not_nbformat'
    return (nb, cells), None


def src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def outputs_text(c):
    out = []
    for o in c.get('outputs', []) or []:
        if 'text' in o:
            t = o['text']; out.append(''.join(t) if isinstance(t, list) else str(t))
        d = o.get('data') or {}
        for k in ('text/plain', 'text/html'):
            if k in d:
                t = d[k]; out.append(''.join(t) if isinstance(t, list) else str(t))
    return '\n'.join(out)


def strip_magics(code):
    lines = []
    for ln in code.splitlines():
        s = ln.lstrip()
        if s.startswith(('%', '!')) or (s.endswith('?') and not s.startswith('#') and re.match(r'^[\w.]+\??\?$', s)):
            lines.append('')  # keep line numbering
        else:
            lines.append(ln)
    return '\n'.join(lines)


def is_python(nb, code_cells_parsed):
    md = nb.get('metadata') or {}
    ks = (md.get('kernelspec') or {})
    li = (md.get('language_info') or {})
    langs = ' '.join(str(x) for x in (ks.get('language'), ks.get('name'), li.get('name')) if x).lower()
    if 'python' in langs:
        return code_cells_parsed > 0
    toks = set(re.split(r'[^a-z+#]+', langs))
    if toks & {'r', 'ir', 'julia', 'scala', 'java', 'sas', 'stata', 'bash', 'javascript', 'sql', 'matlab', 'octave', 'c++', 'spark', 'kotlin', 'go'}:
        return False
    return code_cells_parsed > 0


def normalize_code(code):
    """Remove comments/blank lines/whitespace differences (used for dedup + clone analysis)."""
    try:
        toks = []
        for t in tokenize.generate_tokens(io.StringIO(code).readline):
            if t.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER):
                if t.type in (tokenize.NEWLINE,):
                    toks.append('\n')
                continue
            toks.append(t.string)
        s = ' '.join(toks)
        return re.sub(r' *\n *', '\n', s).strip()
    except Exception:
        lines = [re.sub(r'\s+', ' ', l.split('#')[0]).strip() for l in code.splitlines()]
        return '\n'.join(l for l in lines if l)


def h(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()[:20]


# ---------------------------------------------------------------- AST helpers
def call_name(node):
    """Return the terminal name of a Call's function: foo(...) -> foo, a.b.foo(...) -> foo."""
    f = node.func if isinstance(node, ast.Call) else node
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return None


def dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr); node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return '.'.join(reversed(parts))
    return None


def root_name(node):
    while True:
        if isinstance(node, ast.Attribute):
            node = node.value
        elif isinstance(node, ast.Subscript):
            node = node.value
        elif isinstance(node, ast.Call):
            node = node.func
        else:
            break
    return node.id if isinstance(node, ast.Name) else None


def names_in(node):
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def is_num(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return True, node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant) and isinstance(node.operand.value, (int, float)):
        return True, -node.operand.value
    return False, None


def is_one(node):
    ok, v = is_num(node)
    return ok and v == 1


def kw(call, name):
    for k in call.keywords:
        if k.arg == name:
            return k.value
    return None


def target_names(t):
    if isinstance(t, ast.Name):
        return [t.id]
    if isinstance(t, (ast.Tuple, ast.List)):
        return [n for e in t.elts for n in target_names(e)]
    if isinstance(t, ast.Starred):
        return target_names(t.value)
    return []


def set_parents(tree):
    for p in ast.walk(tree):
        for c in ast.iter_child_nodes(p):
            c._parent = p


def ancestors(node):
    while hasattr(node, '_parent'):
        node = node._parent
        yield node


# ---------------------------------------------------------------- per notebook analysis
class Units:
    """Ordered list of (cell_index, stmt) for the notebook; built from the concatenated parse,
    or per-cell parses when the concatenation fails."""

    def __init__(self, code_cells):
        self.code_cells = code_cells  # list of (cell_idx, cleaned_code)
        self.failed_cells = []
        self.mode = 'concat'
        offsets, buf, line = [], [], 1
        for ci, code in code_cells:
            n = code.count('\n') + 1
            offsets.append((line, line + n - 1, ci))
            buf.append(code)
            line += n
        self.trees = []
        try:
            tree = ast.parse('\n'.join(buf))
            set_parents(tree)
            self.offsets = offsets
            self.trees = [(None, tree)]
            self.cell_start = {ci: s for s, e, ci in offsets}
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            self.mode = 'per_cell'
            self.cell_start = {}
            for ci, code in code_cells:
                try:
                    t = ast.parse(code)
                    set_parents(t)
                    self.trees.append((ci, t))
                    self.cell_start[ci] = 1
                except (SyntaxError, ValueError, RecursionError, MemoryError):
                    self.failed_cells.append(ci)
        self.code_by_cell = dict(code_cells)

    def n_parsed_cells(self):
        if self.mode == 'concat':
            return len(self.code_cells)
        return len(self.trees)

    def locate(self, tree_ci, node):
        """-> (cell_idx, line_within_cell (1-based))."""
        ln = getattr(node, 'lineno', 1)
        if tree_ci is not None:
            return tree_ci, ln
        for s, e, ci in self.offsets:
            if s <= ln <= e:
                return ci, ln - s + 1
        return self.offsets[-1][2], 1

    def walk_ordered(self):
        """Yield (tree_ci, node) for all nodes, ordered by source position."""
        for tci, t in self.trees:
            nodes = [n for n in ast.walk(t) if hasattr(n, 'lineno')]
            nodes.sort(key=lambda n: (n.lineno, n.col_offset))
            for n in nodes:
                yield tci, n

    def stmts_ordered(self):
        for tci, t in self.trees:
            for n in t.body:
                yield tci, n


def snippet(units, ci, line):
    lines = units.code_by_cell.get(ci, '').splitlines()
    i = max(0, line - 1)
    lo = max(0, i - 1)
    return '\n'.join(lines[lo:lo + 3])


def detect(units, all_text_ctx, code_text, hangul_data):
    hits = []
    add = lambda det, tci, node, sub='': hits.append((det, sub) + units.locate(tci, node))
    nodes = list(units.walk_ordered())

    # ---------------- D1 topic-id shift
    def pm1(e):
        return isinstance(e, ast.BinOp) and isinstance(e.op, (ast.Add, ast.Sub)) and (is_one(e.right) or (isinstance(e.op, ast.Add) and is_one(e.left)))
    for tci, n in nodes:
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in TOPIC_ID_METHODS:
            idarg = n.args[0] if n.args else (kw(n, 'topicid') or kw(n, 'topic_id') or kw(n, 'topic'))
            if idarg is not None and pm1(idarg):
                add('D1', tci, n, n.func.attr)
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Call) and call_name(n.value) == 'get_document_topics':
            sl = n.slice
            if pm1(sl):
                add('D1', tci, n, 'get_document_topics[]')

    # ---------------- D2 truncated-vocabulary denominator (simple taint flow in notebook order)
    vec_names, tainted, sum_names = set(), set(), set()

    def is_trunc_vec_call(v):
        return isinstance(v, ast.Call) and call_name(v) in VECTORIZERS and kw(v, 'max_features') is not None and not (isinstance(kw(v, 'max_features'), ast.Constant) and kw(v, 'max_features').value is None)

    def has_tainted_sum(e):
        for m in ast.walk(e):
            if isinstance(m, ast.Call) and isinstance(m.func, ast.Attribute) and m.func.attr == 'sum':
                if names_in(m.func.value) & tainted or any(is_trunc_vec_call(x) for x in ast.walk(m.func.value)):
                    return True
            if isinstance(m, ast.Call) and call_name(m) == 'sum' and isinstance(m.func, (ast.Attribute, ast.Name)) and m.args:
                if names_in(m.args[0]) & tainted:
                    return True
        return False

    def denom_flag(den):
        return has_tainted_sum(den) or bool(names_in(den) & sum_names)

    VOCAB_ATTRS = {'get_feature_names', 'get_feature_names_out', 'vocabulary_', 'stop_words_', 'get_params', 'shape'}
    for tci, n in nodes:
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
            tgts = [x for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) for x in target_names(t)]
            v = n.value
            vocab_like = any(isinstance(m, ast.Attribute) and m.attr in VOCAB_ATTRS for m in ast.walk(v))
            if is_trunc_vec_call(v):
                vec_names.update(tgts)
            elif not vocab_like and (any(is_trunc_vec_call(x) for x in ast.walk(v)) or names_in(v) & (vec_names | tainted)):
                # output of (or derived from) a max_features vectorizer: X = cv.fit_transform(..), X.toarray(), DataFrame(X..), ...
                if has_tainted_sum(v) and not isinstance(v, ast.BinOp):
                    sum_names.update(tgts)
                else:
                    tainted.update(tgts)
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Div, ast.FloorDiv)) and denom_flag(n.right):
            add('D2', tci, n, '/')
        if isinstance(n, ast.AugAssign) and isinstance(n.op, ast.Div) and denom_flag(n.value):
            add('D2', tci, n, '/=')
        if isinstance(n, ast.Call) and call_name(n) in ('divide', 'div', 'truediv') and n.args:
            den = n.args[1] if (call_name(n) == 'divide' and len(n.args) > 1) else n.args[0] if call_name(n) != 'divide' else None
            if den is not None and denom_flag(den):
                add('D2', tci, n, call_name(n))

    # ---------------- D3 aggressive df filter
    for tci, n in nodes:
        if isinstance(n, ast.Call):
            cn = call_name(n)
            if cn == 'filter_extremes':
                v = kw(n, 'no_above')
                if v is None and len(n.args) >= 2:
                    v = n.args[1]
                ok, x = is_num(v) if v is not None else (False, None)
                if ok and x <= 0.2:
                    add('D3', tci, n, f'no_above={x}')
            elif cn in VECTORIZERS:
                v = kw(n, 'max_df')
                if isinstance(v, ast.Constant) and isinstance(v.value, float) and v.value <= 0.2:
                    add('D3', tci, n, f'max_df={v.value}')

    # ---------------- D4 lexicon unmatched-as-zero (only in notebooks that load a sentiment lexicon)
    if LEXICON_CTX.search(code_text):
        def get0(e):
            for m in ast.walk(e):
                if isinstance(m, ast.Call) and isinstance(m.func, ast.Attribute) and m.func.attr == 'get' and len(m.args) == 2:
                    ok, x = is_num(m.args[1])
                    if ok and x == 0:
                        return m
            return None
        appended_lists, zero_vars, zero_lists = {}, {}, {}
        flagged_nodes = set()
        for tci, n in nodes:
            # (i) sum/mean(<comprehension with .get(w,0)>)
            if isinstance(n, ast.Call) and call_name(n) in MEAN_FUNCS and n.args and isinstance(n.args[0], (ast.ListComp, ast.GeneratorExp)) and get0(n.args[0]):
                add('D4', tci, n, 'agg(comprehension .get(w,0))'); flagged_nodes.add(id(n))
            # (iv) <...get(w,0)...>.mean()/.sum()  (e.g. .map/.apply chains)
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in MEAN_FUNCS and get0(n.func.value) and not n.args:
                add('D4', tci, n, 'method-agg(.get(w,0))')
            # (ii) for-loop accumulation  score += d.get(w,0)
            if isinstance(n, ast.AugAssign) and isinstance(n.op, ast.Add) and get0(n.value) and any(isinstance(a, (ast.For, ast.While)) for a in ancestors(n)):
                add('D4', tci, n, 'loop += .get(w,0)')
            # (iii) lst.append(d.get(w,0)) in loop, later sum/mean(lst)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'append' and n.args and get0(n.args[0]) and isinstance(n.func.value, ast.Name):
                if any(isinstance(a, (ast.For, ast.While, ast.ListComp)) for a in ancestors(n)):
                    appended_lists[n.func.value.id] = (tci, n)
            if isinstance(n, ast.Call) and call_name(n) in MEAN_FUNCS and n.args and isinstance(n.args[0], ast.Name) and n.args[0].id in appended_lists:
                t0, n0 = appended_lists.pop(n.args[0].id)
                add('D4', t0, n0, 'append(.get(w,0)) then agg')
            # (b) explicit 0 when no lexicon match:  if w in lex: ... else: s = 0 / append(0)
            if isinstance(n, ast.If) and isinstance(n.test, ast.Compare) and len(n.test.ops) == 1 and isinstance(n.test.ops[0], (ast.In, ast.NotIn)) \
                    and any(isinstance(a, (ast.For, ast.While)) for a in ancestors(n)):
                branch = n.orelse if isinstance(n.test.ops[0], ast.In) else n.body
                for st in branch:
                    if isinstance(st, ast.Assign) and is_num(st.value)[0] and is_num(st.value)[1] == 0:
                        for v in (x for t in st.targets for x in target_names(t)):
                            zero_vars[v] = (tci, st)
                    if isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and call_name(st.value) == 'append' and isinstance(st.value.func, ast.Attribute) \
                            and isinstance(st.value.func.value, ast.Name) and st.value.args and is_num(st.value.args[0])[0] and is_num(st.value.args[0])[1] == 0:
                        zero_lists[st.value.func.value.id] = (tci, st)
            # zero-scored variable appended to a list inside a loop
            if isinstance(n, ast.Call) and call_name(n) == 'append' and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) \
                    and n.args and isinstance(n.args[0], ast.Name) and n.args[0].id in zero_vars:
                zero_lists.setdefault(n.func.value.id, zero_vars[n.args[0].id])
            # ... and that list later averaged: mean/np.mean/np.average/statistics.mean(lst) or sum(lst)/len(lst)
            if zero_lists:
                hit_list = None
                if isinstance(n, ast.Call) and call_name(n) in ('mean', 'average', 'nanmean', 'fmean'):
                    hit_list = next((x for x in names_in(n) if x in zero_lists), None)
                elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) and any(isinstance(m, ast.Call) and call_name(m) == 'len' for m in ast.walk(n.right)):
                    hit_list = next((x for x in names_in(n.left) & names_in(n.right) if x in zero_lists), None)
                if hit_list:
                    t0, s0 = zero_lists.pop(hit_list)
                    add('D4', t0, s0, 'explicit 0 on no-match then mean')

    # ---------------- D5 substring term matching
    stringy, tokeny = set(), set()
    for tci, n in nodes:
        if isinstance(n, ast.Assign):
            tg = [x for t in n.targets for x in target_names(t)]
            v = n.value
            if isinstance(v, ast.Constant) and isinstance(v.value, str) or isinstance(v, ast.JoinedStr) or \
                    (isinstance(v, ast.Call) and call_name(v) in STR_METHODS | {'str'}):
                stringy.update(tg); tokeny.difference_update(tg)
            elif isinstance(v, (ast.List, ast.ListComp, ast.Set, ast.SetComp, ast.Dict, ast.Tuple)) or (isinstance(v, ast.Call) and call_name(v) in TOK_METHODS):
                tokeny.update(tg); stringy.difference_update(tg)

    def raw_string(e):
        if isinstance(e, ast.Call) and call_name(e) in STR_METHODS | {'str'}:
            return True
        if isinstance(e, ast.Call) and call_name(e) in TOK_METHODS:
            return False
        nm = e.id if isinstance(e, ast.Name) else (e.attr if isinstance(e, ast.Attribute) else None)
        if nm is None:
            return False
        if nm in tokeny or TOKENY_NAME.search(nm):
            return False
        return nm in stringy or bool(STRINGY_NAME.search(nm))

    def trivial_lit(e):
        return isinstance(e, ast.Constant) and isinstance(e.value, str) and (len(e.value) <= 1 or not re.search(r'[A-Za-z\uac00-\ud7a3]{2,}', e.value) or e.value.startswith(('http', '@', '#', 'www')))

    literal_lists = {}
    for tci, n in nodes:
        if isinstance(n, ast.Assign) and isinstance(n.value, (ast.List, ast.Tuple, ast.Set)):
            for v in (x for t in n.targets for x in target_names(t)):
                literal_lists[v] = n.value

    def trivial_iter_var(e):
        """True if name e is bound (comprehension/for) to a literal list whose items are all trivial (emoji, punctuation, 1 char)."""
        if not isinstance(e, ast.Name):
            return False
        for a in ancestors(e):
            gens = a.generators if isinstance(a, (ast.ListComp, ast.GeneratorExp, ast.SetComp, ast.DictComp)) else ([a] if isinstance(a, ast.For) else [])
            for g in gens:
                if e.id in target_names(g.target):
                    it = g.iter
                    if isinstance(it, ast.Name) and it.id in literal_lists:
                        it = literal_lists[it.id]
                    return isinstance(it, (ast.List, ast.Tuple, ast.Set)) and len(it.elts) > 0 and all(trivial_lit(x) for x in it.elts)
        return False

    def counting_ctx(n):
        for a in ancestors(n):
            if isinstance(a, (ast.ListComp, ast.GeneratorExp, ast.SetComp, ast.DictComp, ast.Lambda)):
                return True
            if isinstance(a, ast.If) and any(isinstance(b, ast.For) for b in ancestors(a)):
                return True
            if isinstance(a, ast.Call) and call_name(a) in ('sum', 'len', 'mean', 'count', 'value_counts', 'apply', 'map'):
                return True
            if isinstance(a, (ast.FunctionDef, ast.Module)):
                return False
        return False

    for tci, n in nodes:
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], ast.In) and not trivial_lit(n.left) and not trivial_iter_var(n.left) \
                and not isinstance(n.left, (ast.Tuple, ast.List)) and raw_string(n.comparators[0]) and counting_ctx(n):
            add('D5', tci, n, 'kw in text')
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'count' and len(n.args) == 1 \
                and not trivial_lit(n.args[0]) and raw_string(n.func.value) and not (isinstance(n.func.value, ast.Attribute) and n.func.value.attr == 'str'):
            add('D5', tci, n, 'str.count(kw)')
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ('contains', 'count') and isinstance(n.func.value, ast.Attribute) and n.func.value.attr == 'str' and n.args:
            pat = n.args[0]
            pat_src = ast.unparse(pat) if hasattr(ast, 'unparse') else ''
            if '\\b' in pat_src or '\\\\b' in pat_src or trivial_lit(pat):
                continue
            if isinstance(pat, ast.Name) and re.search(r'\\b', code_text) and re.search(rf'{re.escape(pat.id)}\s*=.*\\b', code_text):
                continue
            ctx = counting_ctx(n) or any(isinstance(a, ast.Call) and call_name(a) in ('sum', 'len', 'mean', 'count', 'value_counts') for a in ancestors(n)) \
                or (isinstance(n._parent, ast.Attribute) and n._parent.attr in ('sum', 'mean', 'value_counts')) or any(isinstance(a, ast.For) for a in ancestors(n))
            if ctx:
                add('D5', tci, n, f'.str.{n.func.attr}(kw)')

    # ---------------- D6 permutation p-value without +1
    if PERM_CTX.search(code_text):
        def perm_cmp(e):
            for m in ast.walk(e):
                if isinstance(m, ast.Compare) and len(m.ops) == 1 and isinstance(m.ops[0], (ast.GtE, ast.Gt, ast.LtE, ast.Lt)):
                    nm = ' '.join(names_in(m))
                    if PERM_NAME.search(nm):
                        return m
            return None

        def plus1(e):
            return isinstance(e, ast.BinOp) and isinstance(e.op, ast.Add) and (is_one(e.left) or is_one(e.right))
        for tci, n in nodes:
            if isinstance(n, ast.Call) and call_name(n) in ('mean', 'average', 'nanmean') and (
                    (n.args and perm_cmp(n.args[0])) or (isinstance(n.func, ast.Attribute) and not n.args and perm_cmp(n.func.value))):
                add('D6', tci, n, 'mean(null>=obs)')
            elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) and perm_cmp(n.left) and not plus1(n.left) and not plus1(n.right):
                if any(isinstance(m, ast.Call) and call_name(m) in ('sum', 'count_nonzero', 'len', 'count') for m in ast.walk(n.left)):
                    add('D6', tci, n, 'sum(null>=obs)/n')

    # ---------------- D7 parsing print_topics strings
    fmt_t = set()

    def fmt_call(e):
        for m in ast.walk(e):
            if isinstance(m, ast.Call) and call_name(m) in ('print_topics', 'show_topics', 'print_topic'):
                f = kw(m, 'formatted')
                if call_name(m) == 'show_topics' and isinstance(f, ast.Constant) and f.value is False:
                    continue
                return True
        return False

    def fmt_expr(e):
        return fmt_call(e) or bool(names_in(e) & fmt_t)

    parse_nodes = {}            # id(parse call) -> (tci, node, subtype)
    parsed = {}                 # name -> set(id(parse call)) it derives from
    converted = set()

    def is_parse(n):
        if not isinstance(n, ast.Call) or not isinstance(n.func, ast.Attribute):
            return None
        cn = n.func.attr
        if cn in ('split', 'rsplit') and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str) \
                and re.search(r'[*+]', n.args[0].value) and fmt_expr(n.func.value):
            return f'split({n.args[0].value!r})'
        if cn in ('findall', 'sub', 'search', 'split', 'match', 'finditer', 'fullmatch') and isinstance(n.func.value, ast.Name) \
                and n.func.value.id == 're' and len(n.args) >= 2 and fmt_expr(n.args[1]):
            return f're.{cn}'
        return None

    def origins(e):
        o = set()
        for m in ast.walk(e):
            if isinstance(m, ast.Call) and id(m) not in parse_nodes:
                sb = is_parse(m)
                if sb:
                    parse_nodes[id(m)] = (cur_tci[0], m, sb)
            if isinstance(m, ast.Call) and id(m) in parse_nodes:
                o.add(id(m))
            if isinstance(m, ast.Name) and m.id in parsed:
                o |= parsed[m.id]
        return o

    def is_numconv(n):
        if not isinstance(n, ast.Call):
            return None
        cn = call_name(n)
        if cn in ('float', 'to_numeric', 'Decimal', 'float64', 'float32', 'literal_eval') and n.args:
            return n.args[0]
        if cn == 'astype' and isinstance(n.func, ast.Attribute) and n.args and (
                (isinstance(n.args[0], ast.Name) and n.args[0].id == 'float') or
                (isinstance(n.args[0], ast.Constant) and str(n.args[0].value).startswith('float')) or
                (isinstance(n.args[0], ast.Attribute) and n.args[0].attr.startswith('float'))):
            return n.func.value
        if cn in ('array', 'asarray', 'Series', 'DataFrame') and n.args and isinstance(kw(n, 'dtype'), (ast.Name, ast.Constant, ast.Attribute)) \
                and 'float' in ast.unparse(kw(n, 'dtype')):
            return n.args[0]
        if cn == 'map' and isinstance(n.func, ast.Name) and len(n.args) >= 2 and isinstance(n.args[0], ast.Name) and n.args[0].id == 'float':
            return n.args[1]
        return None

    for pass_no in (0, 1):  # pass 0 settles formatted-string/parsed provenance; pass 1 emits
        parse_nodes.clear(); parsed.clear(); converted.clear()
        cur_tci = [None]
        for tci, n in nodes:
            cur_tci[0] = tci
            if isinstance(n, ast.Assign) and fmt_expr(n.value):
                fmt_t.update(x for t in n.targets for x in target_names(t))
            if isinstance(n, ast.For) and fmt_expr(n.iter):
                fmt_t.update(target_names(n.target))
            if isinstance(n, (ast.ListComp, ast.GeneratorExp, ast.SetComp, ast.DictComp)):
                for g in n.generators:
                    if fmt_expr(g.iter):
                        fmt_t.update(target_names(g.target))
            sub = is_parse(n) if id(n) not in parse_nodes else None
            if sub:
                parse_nodes[id(n)] = (tci, n, sub)
            # propagate "parsed" provenance through assignments, for-loops and comprehensions
            if isinstance(n, ast.Assign):
                o = origins(n.value)
                if o:
                    for x in (y for t in n.targets for y in target_names(t)):
                        parsed.setdefault(x, set()).update(o)
            if isinstance(n, ast.For):
                o = origins(n.iter)
                if o:
                    for x in target_names(n.target):
                        parsed.setdefault(x, set()).update(o)
            if isinstance(n, (ast.ListComp, ast.GeneratorExp, ast.SetComp, ast.DictComp)):
                for g in n.generators:
                    o = origins(g.iter)
                    if o:
                        for x in target_names(g.target):
                            parsed.setdefault(x, set()).update(o)
            arg = is_numconv(n)
            if arg is not None:
                o = origins(arg)
                new_o = o - converted
                if new_o:
                    converted |= o
                    subs = sorted(set(parse_nodes[i][2] for i in o if i in parse_nodes))
                    pass_no and add('D7', tci, n, 'numeric(' + ','.join(subs) + ')')
    for i, (tci, n, sub) in parse_nodes.items():
        if i not in converted:
            add('D7d', tci, n, sub)  # secondary descriptive count: parsing without numeric conversion (display/word extraction)
    # ---------------- D8 show-before-savefig in the same cell
    by_cell = defaultdict(list)
    for tci, n in nodes:
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            ci, ln = units.locate(tci, n)
            by_cell[ci].append((ln, n.col_offset, n, tci))
    for ci, calls in by_cell.items():
        calls.sort(key=lambda x: (x[0], x[1]))
        shown = False
        PLT_DRAW = {'figure', 'subplots', 'subplot', 'plot', 'bar', 'barh', 'hist', 'scatter', 'imshow', 'pie', 'boxplot', 'violinplot',
                    'errorbar', 'fill_between', 'stackplot', 'step', 'stem', 'matshow', 'pcolor', 'pcolormesh', 'contour', 'contourf', 'hexbin', 'loglog',
                    'semilogx', 'semilogy', 'subplot2grid', 'gcf', 'axes'}
        for ln, col, n, tci in calls:
            base = dotted(n.func.value) or ''
            attr = n.func.attr
            is_plt = base in ('plt', 'pyplot', 'matplotlib.pyplot', 'pylab')
            if is_plt and attr == 'show':
                shown = True
            elif is_plt and attr == 'savefig' and shown:
                add('D8', tci, n, 'plt.savefig'); shown = False
            elif (is_plt and attr in PLT_DRAW) or base.split('.')[0] in ('sns', 'seaborn') or attr == 'plot' or base.endswith('.plot'):
                shown = False  # a new implicit figure is drawn after show()

    # ---------------- D9 English-only sentence embedding on Korean text
    if hangul_data:
        for tci, n in nodes:
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                m = EN_ST_MODELS.search(n.value)
                if m:
                    add('D9', tci, n, m.group(1))

    # ---------------- D10 swallowing bare except
    for tci, n in nodes:
        if isinstance(n, ast.ExceptHandler):
            t = n.type
            broad = t is None or (isinstance(t, ast.Name) and t.id in ('Exception', 'BaseException'))
            if broad and all(isinstance(s, (ast.Pass, ast.Continue)) for s in n.body):
                add('D10', tci, n, 'except:' if t is None else f'except {t.id}:')

    # dedup identical (det, cell, line)
    seen, out = set(), []
    for det, sub, ci, ln in hits:
        k = (det, ci, ln)
        if k not in seen:
            seen.add(k); out.append((det, sub, ci, ln))
    return out


def process(nbpath):
    loaded, err = load_nb(nbpath)
    if err:
        return {'status': err}
    nb, cells = loaded
    code_cells, md_text, out_text = [], [], []
    for i, c in enumerate(cells):
        t = c.get('cell_type')
        if t == 'code':
            s = src(c)
            if s.strip():
                code_cells.append((i, strip_magics(s)))
            out_text.append(outputs_text(c))
        elif t == 'markdown':
            md_text.append(src(c))
    if not code_cells:
        return {'status': 'no_code'}
    units = Units(code_cells)
    if not is_python(nb, units.n_parsed_cells()):
        return {'status': 'not_python'}
    if units.n_parsed_cells() == 0:
        return {'status': 'unparseable'}
    # code text without comments for the 'uses target library' criterion
    norm_cells = [(ci, normalize_code(code)) for ci, code in code_cells]
    code_nc = '\n'.join(c for _, c in norm_cells)
    if not TARGET_USE.search(code_nc):
        return {'status': 'no_target_use'}
    code_text = '\n'.join(c for _, c in code_cells)
    outs = '\n'.join(out_text)
    str_lits_hangul = sum(len(HANGUL.findall(m[1])) for m in re.findall(r'(["\'])(.*?)\1', code_text))
    hangul_out = len(HANGUL.findall(outs))
    hangul_data = (str_lits_hangul + hangul_out) >= 10
    hangul_md_only = (not hangul_data) and len(HANGUL.findall('\n'.join(md_text))) >= 10
    hits = detect(units, None, code_text, hangul_data)
    nb_hash = h('\n\n'.join(c for _, c in norm_cells))
    cell_hash = {ci: h(c) for ci, c in norm_cells if len(c) >= 40}
    libs = sorted(set(m.group(0) for m in TARGET_USE.finditer(code_nc)))
    return {'status': 'included', 'parse_mode': units.mode, 'failed_cells': units.failed_cells, 'n_code_cells': len(code_cells),
            'hits': hits, 'nb_hash': nb_hash, 'cell_hash': cell_hash, 'hangul_data': hangul_data, 'hangul_md_only': hangul_md_only,
            'libs': libs, 'units': units}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--tag', required=True)
    a = ap.parse_args()
    d = os.path.join(DATA, a.tag)
    idx = list(csv.DictReader(open(os.path.join(d, 'index_private.csv'), encoding='utf-8')))
    fnb = open(os.path.join(d, 'notebooks.jsonl'), 'w', encoding='utf-8')
    fdet = open(os.path.join(d, 'detections.jsonl'), 'w', encoding='utf-8')
    fcell = open(os.path.join(d, 'cell_hashes.jsonl'), 'w', encoding='utf-8')
    sys.setrecursionlimit(10000)
    for k, row in enumerate(idx):
        p = os.path.join(NBDIR, row['blob_sha'] + '.ipynb')
        try:
            r = process(p) if os.path.exists(p) else {'status': 'missing'}
        except Exception as e:  # never stop the batch
            r = {'status': f'error:{type(e).__name__}:{str(e)[:80]}'}
        rec = {'nb_id': row['nb_id'], 'families': row['families'].split(';'), 'sampled_for': row['sampled_for'].split(';'),
               'status': r['status'], 'bytes': os.path.getsize(p) if os.path.exists(p) else None}
        if r['status'] == 'included':
            cnt = defaultdict(int)
            for det, sub, ci, ln in r['hits']:
                cnt[det] += 1
                fdet.write(json.dumps({'nb_id': row['nb_id'], 'detector': det, 'subtype': sub, 'cell_index': ci, 'line_in_cell': ln,
                                       'snippet': snippet(r['units'], ci, ln), 'cell_code': r['units'].code_by_cell.get(ci, ''),
                                       'cell_hash': r['cell_hash'].get(ci)}, ensure_ascii=False) + '\n')
            rec.update({k2: r[k2] for k2 in ('parse_mode', 'failed_cells', 'n_code_cells', 'nb_hash', 'hangul_data', 'hangul_md_only', 'libs')})
            rec['hit_counts'] = {det: cnt.get(det, 0) for det in DETECTORS}
            fcell.write(json.dumps({'nb_id': row['nb_id'], 'repo_h': h('repo|' + row['repo']), 'cells': r['cell_hash']}) + '\n')
        fnb.write(json.dumps(rec, ensure_ascii=False) + '\n')
        if (k + 1) % 200 == 0:
            print(f'{k + 1}/{len(idx)}', flush=True)
    for f in (fnb, fdet, fcell):
        f.close()
    print('detect done', len(idx))


if __name__ == '__main__':
    main()
