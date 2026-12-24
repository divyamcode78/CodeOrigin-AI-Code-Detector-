import json,collections,math
from candidate.style_model import features,tokenize
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.preprocessing import normalize
rows=json.load(open('training.json'))
counts=collections.Counter(l for l,y,c,t in rows)
print(counts,flush=True)
codes=[c[:4200] for _,_,c,_ in rows]
y=[x[1] for x in rows]
w=[min(12,math.sqrt(500/counts[l])) for l,_,_,_ in rows]
gb=GradientBoostingClassifier(n_estimators=165,max_depth=3,min_samples_leaf=12,learning_rate=.075,random_state=32).fit([features(c) for c in codes],y,sample_weight=w)
cv=CountVectorizer(analyzer=tokenize,binary=True,min_df=5)
lr=LogisticRegression(C=9,max_iter=500).fit(normalize(cv.fit_transform(codes)),y,sample_weight=w)
def export(t,i=0):
    if t.feature[i]<0:return round(float(t.value[i,0,0])*.075,8)
    return [int(t.feature[i]),float(t.threshold[i]),export(t,t.children_left[i]),export(t,t.children_right[i])]
json.dump(dict(size=len(y),languages=dict(counts),short=sum(len(c)<250 for c in codes),bias=0,trees=[export(t.tree_) for t in gb.estimators_[:,0]],offset=float(lr.intercept_[0]),weights={k:round(float(lr.coef_[0][v]),6) for k,v in cv.vocabulary_.items()}),open('candidate/style_weights.json','w'))
