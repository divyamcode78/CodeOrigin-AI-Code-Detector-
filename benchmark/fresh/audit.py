from check_overlap import *
env={}
exec(open('train.py').read().split('gb=Gradient')[0],env)
prev=json.load(open('../samples.json'))
training=env['codes']+[x['code'] for x in prev]
test=json.load(open('verified/samples.json'))
ts=[windows(s['code']) for s in test]
idx=collections.defaultdict(list)
for i,grams in enumerate(ts):
    for g in grams:idx[g].append(i)
peak=0
for c in training:
    grams=windows(c)
    overlap=collections.Counter(i for g in grams for i in idx.get(g,()))
    for i,n in overlap.items():
        peak=max(peak,n/(len(ts[i])+len(grams)-n))
print('Maximum overlap with development or training:',peak)
print('Within test:',max(len(a&b)/len(a|b) for i,a in enumerate(ts) for b in ts[:i]))
assert peak<=.8
