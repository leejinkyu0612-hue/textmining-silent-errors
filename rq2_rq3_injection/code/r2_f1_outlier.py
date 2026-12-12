import json,sys,csv
from collections import Counter
import numpy as np
sys.path.insert(0,'.')
R='../results/main/runs/'
out=[]
for f in sorted(__import__('glob').glob(R+'bertopic_topics/F1b__*.json'))+sorted(__import__('glob').glob(R+'lda_topics/F1g__*.json')):
    run=json.load(open(f,encoding='utf-8'))
    rows=run['reported']['rows']; mk={int(k):v for k,v in run['diagnostics']['model_keywords'].items()}
    a=np.array(run['diagnostics'].get('assigned') or run['diagnostics']['dominant']); n=len(a); cnt=Counter(a.tolist())
    by={tuple(v):t for t,v in mk.items() if v}
    pairs=[(r['topic'],by.get(tuple(r['keywords']))) for r in rows if r['keywords'] and by.get(tuple(r['keywords'])) is not None]
    mad=np.mean([abs(cnt[t]/n-cnt[s]/n) for t,s in pairs])
    ex=[(t,s) for t,s in pairs if t!=-1]
    mad_ex=np.mean([abs(cnt[t]/n-cnt[s]/n) for t,s in ex])
    out.append((f.split('/')[-1].split('\\')[-1],len(rows),len(pairs),mad,mad_ex,cnt.get(-1,0)/n))
for o in out:
    if 'F1b' in o[0]: print(o)
import statistics
for key in ['corpus20ng','corpusnsmc']:
    v=[o for o in out if 'F1b' in o[0] and key in o[0]]
    print(key,'median incl',statistics.median([x[3] for x in v]),'excl',statistics.median([x[4] for x in v]))
lda=[o for o in out if 'F1g' in o[0]]; print('LDA pairs/rows all equal', all(o[1]==o[2] for o in lda), 'mad==excl', all(abs(o[3]-o[4])<1e-15 for o in lda))
json.dump([list(o) for o in out],open('../results/r2/f1_share_error_outlier.json','w'),indent=1)
