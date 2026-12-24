"""Local style model. Only numeric trees and recurrent token weights are loaded."""
import json, math, re, statistics
from pathlib import Path
from functools import lru_cache

def tokenize(code):
    return re.findall(r"[A-Za-z_]\w*|\d+|[^\s\w]",code)

def features(code):
    lines=code.splitlines()
    nonempty=[l for l in lines if l.strip()]
    n=max(1,len(nonempty))
    words=[t for t in tokenize(code) if t.isidentifier()]
    k=max(1,len(words))
    ls=[len(l) for l in nonempty] or [0]
    indent=[len(l)-len(l.lstrip()) for l in nonempty]
    return [len(lines)/n, len(set(l.strip() for l in nonempty))/n, len(set(words))/k,
            sum(map(len,words))/k, sum(len(w)==1 for w in words)/k, sum('_' in w for w in words)/k,
            sum(w.isupper() for w in words)/k, sum(bool(re.search('[a-z][A-Z]',w)) for w in words)/k,
            statistics.pstdev(ls),max(ls),sum(ls)/n,len(set(indent))/n,max(indent,default=0),
            sum(i%4!=0 for i in indent)/n,sum(i==0 for i in indent)/n,
            sum(l!=l.rstrip() for l in lines)/n, sum(l.strip().startswith(('#','//','*')) for l in nonempty)/n,
            *[code.count(c)/n for c in ('\t',';',':','"',"'","(",')','[','{','.',', ',' = ',' + ',' === ','//','@','!','?','\\','  ','\n\n',' #',' /*','->','=>')]]

@lru_cache(maxsize=1)
def model():
    return json.loads(Path(__file__).with_name('style_weights.json').read_text())

def predict(code):
    m=model()
    x=features(code)
    z=m['bias']
    for tree in m['trees']:
        while isinstance(tree,list):
            tree=tree[2 if x[tree[0]]<=tree[1] else 3]
        z+=tree
    weights=m['weights']
    tokens=set(tokenize(code)).intersection(weights)
    lexical=m['offset']+sum(weights[t] for t in sorted(tokens))/math.sqrt(max(1,len(tokens)))
    return round(1/(1+math.exp(-(.55*z+.45*lexical))),5)
