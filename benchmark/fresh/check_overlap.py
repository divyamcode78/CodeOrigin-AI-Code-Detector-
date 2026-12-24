import json,re,collections
from style_model import tokenize
def windows(s):
 t=tokenize(s)
 return set(zip(t,t[1:],t[2:],t[3:],t[4:]))
def check(training):
    idx=collections.defaultdict(list)
    test=[windows(x['code']) for x in json.load(open('samples.json'))]
    for i,grams in enumerate(test):
        for g in grams:idx[g].append(i)
    maxima=[0]*len(test)
    for c in training:
        grams=windows(c)
        overlap=collections.Counter(i for g in grams for i in idx.get(g,()))
        for i,n in overlap.items():
            maxima[i]=max(maxima[i],n/(len(test[i])+len(grams)-n))
    print('max token 5-gram Jaccard',max(maxima),'over .8',sum(m>.8 for m in maxima))
    return maxima
if __name__=='__main__':
    check([x['code'] for x in json.load(open('../samples.json'))])
    env={}
    exec(open('train.py').read().split('gb=Gradient')[0],env)
    check(env['codes'])
