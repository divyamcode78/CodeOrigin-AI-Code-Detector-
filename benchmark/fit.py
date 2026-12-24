import json,math
from app.analyzer import extract_features,heuristic_score
data=json.load(open('samples.json'))[:40]
judgments=sum([json.load(open(f'batch{i}.json')) for i in range(0,40,10)],[])
def features(row,j):
    h=heuristic_score(extract_features(row['code']))
    return [1,2*j['ai_probability']-1, h*2]
pairs=[(features(r,j),int(r['source']!='Human')) for r,j in zip(data,judgments)]
w=[0,0,0]
for _ in range(2000):
    grad=[0,w[1],w[2]]
    for x,y in pairs:
        p=1/(1+math.exp(-sum(a*b for a,b in zip(w,x))))
        for k in range(3):grad[k]+=(p-y)*x[k]
    w=[a-.03*b for a,b in zip(w,grad)]
print('coefficients',w)
print([(x[1],x[2],y) for x,y in pairs])
