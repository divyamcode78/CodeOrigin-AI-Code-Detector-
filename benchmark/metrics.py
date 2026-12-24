import json,collections,statistics
from app.detector import combine
def verdict(s):return "Leans AI-generated" if s>=.55 else "Leans human-written" if s<=.45 else "Uncertain / mixed"
from app.analyzer import extract_features,heuristic_score
rows=json.load(open('samples.json'))
reviews=sum([json.load(open(f'batch{i}.json')) for i in range(0,100,10)],[])
report=[]
for row,j in zip(rows,reviews,strict=True):
    f=extract_features(row['code'])
    h=heuristic_score(f)
    g=j['ai_probability']
    old=round(.4*h+.6*g,3)
    s=combine(h,j,f['lines'])
    report.append({**{k:v for k,v in row.items() if k!='code'},'human':row['source']=='Human','rules':h,'gemini':g,'old':old,'new':s,'verdict':verdict(s),'marks':len(j['highlights'])})
def stats(rows,k='new',a=.45,b=.55):
    c=collections.Counter()
    for r in rows:
        p=r[k]
        y=int(not r['human'])
        c['uncertain' if a<p<b else 'correct' if (p>=b)==y else 'fp' if not y else 'fn']+=1
    return dict(c),round(statistics.mean((r[k]-int(not r['human']))**2 for r in rows),4)
for name,group in [('cal',report[:40]),('test',report[40:]),('all',report)]:
    print(name,stats(group),stats(group,'old',.3,.7),stats(group,'gemini',.3,.7))
for lang in sorted(set(r['language'] for r in report)):
    print(lang,stats([r for r in report[40:] if r['language']==lang]))
print('test marks',sum(bool(r['marks']) for r in report[40:]))
json.dump(report,open('results.json','w'),indent=2)
