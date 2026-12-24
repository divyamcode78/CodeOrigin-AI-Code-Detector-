"""Fast syntax hints for pasted snippets. No execution or remote calls."""
import re
from pathlib import Path

EXT = dict(py='Python', js='JavaScript', ts='TypeScript', tsx='TypeScript (TSX)',
           jsx='JavaScript (JSX)', java='Java', go='Go', rs='Rust', cpp='C++',
           c='C', cs='C#', rb='Ruby', php='PHP', kt='Kotlin', swift='Swift')
EXT.update(html='HTML',css='CSS',sql='SQL',sh='Bash',ps1='PowerShell',scala='Scala',r='R',lua='Lua',dart='Dart',hs='Haskell',pl='Perl',jl='Julia')
RULES = [
 ('PHP', r'<\?php|\becho\s+\$|\$this->'),
 ('HTML', r'(?i:<!doctype html|<html\b|<head>|<body\b|<div\b[^>]*>)'),
 ('SQL', r'(?i:^\s*(?:select\b[\s\S]{0,500}?\bfrom\b|insert into |create table |update \w+ set |delete from ))'),
 ('Bash', r'^#![^\n]*(?:bash|/sh\b)|^\s*(?:echo |export \w+=|if \[\[)'),
 ('PowerShell', r'\b(?:Write-Host|Get-ChildItem|Write-Output)\b'),
 ('Rust', r'\b(?:pub )?fn \w+\s*\(|\b(?:println|vec)!\(|\blet mut '),
 ('Go', r'^\s*package \w+\s*$[\s\S]{0,500}\bfunc |\bfmt\.Print|\bfunc \w+\([^)]*\)\s*\{'),
 ('Swift', r'\bimport (?:Foundation|SwiftUI|UIKit)|\bfunc \w+\([^)]*:\s*\w+\)|\blet \w+\s*=.*\n\s*print\('),
 ('Kotlin', r'\bfun \w+\s*\(|\b(?:val|var) \w+\s*:[ ]*(?:Int|String)\b'),
 ('Scala', r'\bobject \w+ extends App|\bdef \w+\([^)]*\)[ \t]*:[ \t]*\w+[ \t]*='),
 ('C#', r'\b(?:using System|Console\.Write|namespace \w+;|static void Main\()'),
 ('Java', r'\b(?:System\.out\.|import java\.|public static void main\s*\(|public class \w+\s+(?:extends|implements))'),
 ('C++', r'#\s*include\s*<(?:iostream|vector|string|bits/|algorithm)|\bstd::|\busing namespace std|\bcout\s*<<|\btemplate\s*<'),
 ('C', r'#\s*include\s*<(?:stdio|stdlib|string|stdint)\.h>|\bprintf\s*\('),
 ('Python', r'^#![^\n]*python|^\s*(?:(?:async )?def \w+\([^\n]*\)[^\n]*:|from [\w.]+ import |if __name__|class \w+[^\n]*:|for \w+ in .+:\s*$|import (?:os|sys|numpy|pandas|math)\b)'),
 ('Ruby', r'^\s*(?:puts |require_relative |require [\x27"]|def [\w!?]+[^:\n]*$)|\.each do \|'),
 ('TypeScript', r'\b(?:interface \w+\s*\{|type \w+\s*=|(?:const|let|var) \w+\s*:|\w+\??:\s*(?:number|string|boolean|unknown|any)\b)'),
 ('JavaScript', r'\b(?:console\.(?:log|warn|error)\(|document\.|(?:const|let) \w+\s*=|function \w+\s*\(|require\()|=>\s*\{'),
 ('R', r'\b\w+\s*<-\s*|\blibrary\(ggplot2\)'),
 ('Lua', r'\blocal function |\bipairs\(|\blocal \w+\s*='),
 ('Dart', r"import 'package:flutter|\bvoid main\(\)\s*\{\s*print\("),
 ('Haskell', r'^\w+\s*::\s*.+->|^main\s*=\s*(?:do|putStrLn)'),
 ('CSS', r'^[.#]?[\w-]+\s*\{\s*[\w-]+\s*:'),
 ('Perl', r'\buse strict;|\bmy \$\w+'),
 ('Julia', r'^using (?:LinearAlgebra|DataFrames)|^function \w+\([^)]*\)\s*$[\s\S]{0,500}^end\b'),
]
PATTERNS = [(name,re.compile(rule,re.M)) for name,rule in RULES]

def detect(code, path='', review=None):
    ext = EXT.get(Path(path).suffix.lower().lstrip('.'))
    if ext:
        return ext
    text=code[:12000].strip()
    hint=next((name for name,pattern in PATTERNS if pattern.search(text)),None)
    guess=(review or {}).get('language')
    if isinstance(guess,str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9 #.+()/+-]{0,39}',guess) and guess.lower() not in {'unknown','none','ambiguous','plain text','text','uncertain'}:
        if hint or len(text)>25 or '\n' in text or re.search(r'[{}()<>;]',text):
            return guess
    return hint or 'Unknown'
