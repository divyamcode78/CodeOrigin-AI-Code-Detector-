"""Local, non-executing style and maintainability checks."""
import ast
import re
from collections import Counter
from .style_model import predict

HEADER = re.compile(r'^\s*(?:(?:public|private|protected|static|export|async|pub|local|final|override|virtual|inline|default)\s+)*(?:(?:function|func|fn|fun|def|sub|void|[\w<>\[\]?]+)\s+(\w+)\s*\(|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>|(\w+)\s*\([^)]*\)\s*\{|(\w+)\s*<-\s*function\s*\()')
BRANCH = re.compile(r'\b(if|elif|while|for|case|catch|except|unless|and|or)\b|&&|\|\|')

def spans(code, rows, language):
    if language == 'Python':
        try:
            tree = ast.parse(code)
            for n in ast.walk(tree):
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield n.name, n.lineno, n.end_lineno
            return
        except (SyntaxError, ValueError, RecursionError):
            pass
    for i, row in enumerate(rows):
        m = HEADER.match(row[:500])
        if not m:
            continue
        name = next(x for x in m.groups() if x)
        if name in {'if','while','switch','for','catch','with'} or row.strip().startswith(('return ', 'throw ', 'new ')):
            continue
        depth = 0
        for j in range(i, min(i+500,len(rows))):
            s = rows[j]
            if j == i and s.rstrip().endswith(';') and '{' not in s:
                break
            if '{' in s or depth:
                depth += s.count('{') - s.count('}')
                if depth <= 0:
                    yield name,i+1,j+1
                    break
            elif j>i and s.strip() == 'end':
                yield name,i+1,j+1
                break
            elif j>i and s.strip() and not s.startswith((' ', '\t')) and language=='Python':
                yield name,i+1,j
                break

def inspect_source(code, language):
    rows = code.splitlines()
    clean = [x.strip() for x in rows if len(x.strip())>=12 and not x.strip().startswith(('#','//'))]
    duplicates = sum(v-1 for v in Counter(clean).values())
    functions = []
    for name,a,b in spans(code[:100000],code[:100000].splitlines(),language):
        body = '\n'.join(rows[a-1:b])[:4200]
        score = predict(body) if len(body.strip())>=65 and sum(bool(x.strip()) for x in body.splitlines())>=3 else None
        functions.append(dict(name=name,start=a,end=b,score=score,complexity=1+len(BRANCH.findall(body))))
        if len(functions)>=100:
            break
    scores = [f['score'] for f in functions if f['score'] is not None]
    return dict(functions=functions,mixed=bool(scores and min(scores)<=.2 and max(scores)>=.8),
                total=len(rows),duplicates=duplicates,long_lines=sum(len(x)>100 for x in rows),
                branches=len(BRANCH.findall(code)),limited=len(code)>100000 or len(functions)==100)
