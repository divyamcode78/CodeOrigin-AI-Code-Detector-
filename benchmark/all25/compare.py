import json,hashlib,collections,asyncio
from pathlib import Path
from unittest.mock import AsyncMock,patch
from baseline import detector as old
from candidate import detector as new

def read(p):return json.loads(Path(p).read_text())
def stats(rows,k):
 correct=sum(r[k]==r['truth'] for r in rows)
 abstain=sum(r[k]=='uncertain' for r in rows)
 wrong=len(rows)-correct-abstain
 return dict(correct=correct,wrong=wrong,uncertain=abstain,accuracy_among_decisions=round(correct/(len(rows)-abstain)*100,1) if len(rows)>abstain else None)
async def analyze(samples,judges):
 rows=[]
 for sample,j in zip(samples,judges,strict=True):
    assert j
    c=sample['code']
    row={k:v for k,v in sample.items() if k!='code'}
    row.update(truth='human' if sample['source']=='Human' else 'AI',length=len(c),short=len(c)<250,sha256=hashlib.sha256(c.encode()).hexdigest(),preview=old.detect(c),gemini=j['ai_probability'])
    for k,model in [('old',old),('new',new)]:
        with patch.object(model,'judge_with_llm',AsyncMock(return_value=j)):
            r=await model.analyze_files([('pasted_code.txt',c)])
        assert r['llm_used']
        f=r['files'][0]
        row.update(detected=f['language'])
        row[k]={'Leans human-written':'human','Leans AI-generated':'AI','Uncertain / mixed':'uncertain'}[r['verdict']]
        row[k+'_score']=r['overall_ai_score']
    rows.append(row)
 return rows
def main():
 samples=read('samples.json')
 assert len(samples)==100 and len(set(''.join(s['code'].split()) for s in samples))==100
 assert len({(s['language'],s['source']=='Human',len(s['code'])<250) for s in samples})==100
 js=sum([read(f'batch{i}.json') for i in range(0,100,10)],[])
 rows=asyncio.run(analyze(samples,js))
 summary={}
 for name,group in [('Overall',rows),('Short',[r for r in rows if r['short']]),('Longer',[r for r in rows if not r['short']])]+[(k,[r for r in rows if r['source']==k]) for k in sorted(set(r['source'] for r in rows))]:
    summary[name]=[stats(group,v) for v in ('old','new')]
    print(name,summary[name])
 print('language',sum(r['detected']==r['language'] for r in rows))
 Path('comparison.json').write_text(json.dumps(dict(summary=summary,samples=rows),indent=2))
if __name__=='__main__':main()
