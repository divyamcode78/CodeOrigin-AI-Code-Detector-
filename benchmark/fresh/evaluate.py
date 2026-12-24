import asyncio,json,collections
from unittest.mock import patch,AsyncMock
from app import detector
from app.analyzer import heuristic_score,extract_features
from pathlib import Path

def classify(score,lo,hi):
    return 'AI' if score>=hi else 'human' if score<=lo else 'uncertain'

async def evaluate():
    samples=json.load(open('verified/samples.json'))
    prior=json.load(open('../samples.json'))
    def keys(data):return {''.join(s['code'].split()) for s in data}
    assert len(keys(samples))==100 and keys(samples).isdisjoint(keys(prior))
    assert set(collections.Counter((s['language'],s['source']=='Human') for s in samples).values())=={10}
    js=sum([json.load(open(f'verified/batch{i}.json')) for i in range(0,100,10)],[])
    assert len(js)==len(samples)==100 and all(js)
    rows=[]
    for s,j in zip(samples,js):
        c=s['code']
        f=extract_features(c)
        h=heuristic_score(f)
        old=detector.combine(h,j,f['lines'])
        with patch.object(detector,'judge_with_llm',AsyncMock(return_value=j)):
            out=await detector.analyze_files([('pasted_code.txt',c)])
        new=out['overall_ai_score']
        label='human' if s['source']=='Human' else 'AI'
        a,b=classify(old,.45,.55),classify(new,.42,.58)
        assert out['llm_used'] and {'AI':'Leans AI-generated','human':'Leans human-written','uncertain':'Uncertain / mixed'}[b]==out['verdict']
        rows.append(dict(row=s['row'],language=s['language'],source=s['source'],actual=label,gemini=j['ai_probability'],local=out['files'][0]['local_score'],previous_score=old,updated_score=new,previous=a,updated=b))
    def stats(group,version):
        c=collections.Counter('uncertain' if r[version]=='uncertain' else 'correct' if r[version]==r['actual'] else 'false_AI' if r[version]=='AI' else 'false_human' for r in group)
        return dict(c)
    summary={}
    for lang in ['Overall']+sorted({s['language'] for s in samples}):
        group=[r for r in rows if lang=='Overall' or r['language']==lang]
        summary[lang]={v:stats(group,v) for v in ['previous','updated']}
        print(lang,summary[lang])
    print('changed from correct to wrong:',sum(r['previous']==r['actual'] and r['updated'] not in (r['actual'],'uncertain') for r in rows))
    Path('comparison.json').write_text(json.dumps(dict(dataset='HanxiGuo/CodeMirage test.csv, zero-based rows',seed=93271,model='gemini-3.1-flash-lite',batch_size=10,summary=summary,samples=rows),indent=2))
asyncio.run(evaluate())
