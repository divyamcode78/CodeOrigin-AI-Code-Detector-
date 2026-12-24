from style_model import predict
import json
samples=json.load(open('../samples.json'))
r=json.load(open('../results.json'))
local=[predict(s['code']) for s in samples]
def stats(scores,t):
 c=w=u=0
 for v,m in zip(scores,r):
    if abs(v-.5)<t:u+=1
    elif (v>.5)==m['human']:w+=1
    else:c+=1
 return c,w,u
print('old',stats([m['new'] for m in r],.0499))
for a in [.5,.7,.85,1]:
 print(a,[stats([a*v+(1-a)*m['new'] for v,m in zip(local,r)],t) for t in [.05,.08,.1,.12,.15]])
