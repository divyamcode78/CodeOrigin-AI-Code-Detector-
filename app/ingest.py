import io
from urllib.parse import unquote, urlsplit
import os
import stat
import struct
import pathlib
import re
import subprocess
import zipfile

CODE_EXT = {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rs", ".cpp", ".c",
            ".h", ".cs", ".rb", ".php", ".kt", ".swift"}
from .language import EXT
CODE_EXT.update("."+ext for ext in EXT)
SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "vendor", "dist", "build", "__pycache__"}
MAX_FILE_BYTES = 300_000

class LinkError(ValueError):
    """Messages safe to show to the visitor."""


def parse_link(url):
    url = url.strip()
    if url.startswith('git@github.com:'):
        url = 'https://github.com/' + url[15:]
    if '://' not in url:
        url = 'https://' + url
    parsed = urlsplit(url)
    host = parsed.netloc.lower()
    if parsed.scheme not in ('https','http') or host not in {
        'github.com','www.github.com','raw.githubusercontent.com','gist.github.com','gist.githubusercontent.com'
    }:
        raise LinkError('Use a public GitHub or GitHub Gist link.')
    parts = unquote(parsed.path.strip('/')).split('/')
    if any(not x or x in ('.','..') or x.lower()=='.git' or '\\' in x
           or any(ord(c)<32 for c in x) for x in parts):
        raise LinkError('Check the repository and path.')
    if host.startswith('gist.'):
        if len(parts)<2 or not re.fullmatch('[a-fA-F0-9]{5,64}',parts[1]):
            raise LinkError('Use the public Gist URL with its owner and ID.')
        tail = parts[2:]
        ref = None
        if tail and tail[0]=='raw':
            tail=tail[1:]
        if tail and re.fullmatch('[a-fA-F0-9]{40}',tail[0]):
            ref=tail.pop(0)
        return 'https://gist.github.com/'+parts[1]+'.git',ref,tail,'file' if tail else 'repo'
    if len(parts)<2 or not all(re.fullmatch(r'[\w.-]+',x) and x.strip('.') for x in parts[:2]):
        raise LinkError('Include the repository owner and name.')
    owner,project,*tail=parts
    base=f'https://github.com/{owner}/{project.removesuffix(".git")}.git'
    if host=='raw.githubusercontent.com':
        tail.insert(0,'raw')
    if not tail:
        return base,None,[],'repo'
    kind=tail.pop(0)
    if kind=='pull' and tail and re.fullmatch('[1-9][0-9]*',tail[0]):
        return base,'refs/pull/'+tail[0]+'/head',[],'repo'
    if kind=='commit' and len(tail)==1 and re.fullmatch('[a-fA-F0-9]{40}',tail[0]):
        return base,tail[0],[],'repo'
    if kind=='releases' and tail[:1]==['tag'] and len(tail)>1:
        return base,'refs/tags/'+'/'.join(tail[1:]),[],'repo'
    if kind not in ('tree','blob','raw') or not tail:
        raise LinkError('Use a repository, branch, folder, file, commit, pull request or release tag link.')
    if tail[:2] in (['refs','heads'],['refs','tags']):
        tail=tail[2:]
    if not tail:
        raise LinkError('Missing branch or tag.')
    return base,None,tail,'tree' if kind=='tree' else 'file'


def validate_github_url(url):
    parse_link(url)
    return url.strip()


def _keep(path: str) -> bool:
    p = pathlib.PurePosixPath(path)
    return p.suffix.lower() in CODE_EXT and not (set(p.parts) & SKIP_DIRS)


def files_from_paste(code: str) -> list[tuple[str, str]]:
    return [("pasted_code.txt", code)]


def files_from_zip(data: bytes) -> list[tuple[str, str]]:
    out = []
    stream = io.BytesIO(data) if isinstance(data,bytes) else data
    # Check the central directory before zipfile allocates an object for every entry.
    stream.seek(0,2)
    size=stream.tell()
    stream.seek(max(0,size-65557))
    tail=stream.read()
    pos=tail.rfind(b'PK\x05\x06')
    if pos<0 or len(tail)-pos<22:
        raise zipfile.BadZipFile("Missing directory")
    entries,directory,offset,comment=struct.unpack_from('<HIIH',tail,pos+10)
    if entries>20000 or directory>4*1048576 or offset+directory+22+comment!=size or (pos>=20 and tail[pos-20:pos-16]==b'PK\x06\x07'):
        raise ValueError('Unsupported directory')
    total=0
    names=set()
    with zipfile.ZipFile(stream) as z:
        if len(z.infolist())>20000:
            raise ValueError("Too many entries")
        for info in z.infolist():
            name = info.filename
            if ("\\" in name or name.startswith("/") or ".." in pathlib.PurePosixPath(name).parts
                    or stat.S_ISLNK(info.external_attr>>16) or info.flag_bits&1
                    or info.compress_type not in {zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED}):
                raise ValueError("Unsafe archive member")
            if info.is_dir():
                continue
            if not _keep(name) or info.file_size > MAX_FILE_BYTES:
                continue
            if name in names or len(name)>1024:
                raise ValueError("Ambiguous archive name")
            names.add(name)
            total+=info.file_size
            if total>100*1048576 or len(out)>=3000:
                raise ValueError("Source workload too large")
            with z.open(info) as source:
                content=source.read(MAX_FILE_BYTES+1)
            if len(content)!=info.file_size:
                raise ValueError("Invalid member size")
            out.append((name, content.decode("utf-8", errors="ignore")))
    return out


def files_from_dir(root: pathlib.Path) -> list[tuple[str, str]]:
    out = []
    total=0
    if root.is_file():
        if root.is_symlink() or not _keep(root.name) or root.stat().st_size>MAX_FILE_BYTES:
            raise LinkError("Select a supported source file up to 300 KB.")
        return [(root.name,root.read_text(errors="ignore"))]
    for p in root.rglob("*"):
        rel = str(p.relative_to(root))
        if not p.is_symlink() and p.is_file() and _keep(rel) and p.stat().st_size <= MAX_FILE_BYTES:
            total+=p.stat().st_size
            if total>100*1048576 or len(out)>=3000:
                raise ValueError("Repository too large")
            out.append((rel, p.read_text(errors="ignore")))
    return out


def git_env():
    return {"PATH":os.defpath,"GIT_TERMINAL_PROMPT":"0","GIT_CONFIG_GLOBAL":os.devnull,
            "GIT_CONFIG_NOSYSTEM":"1","GIT_ALLOW_PROTOCOL":"https","GIT_LFS_SKIP_SMUDGE":"1"}

def clone_github(url: str, workdir: str) -> pathlib.Path:
    base,ref,tail,kind=parse_link(url)
    dest=pathlib.Path(workdir)/'repo'
    dest.mkdir()
    def git(*args, data=None):
        return subprocess.run(['git','-C',str(dest),'--literal-pathspecs','-c','http.followRedirects=false',
            '-c','core.hooksPath=/dev/null',*args],input=data,env=git_env(),stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,check=True,timeout=120).stdout
    if tail and kind in ('tree','file') and not base.startswith('https://gist.'):
        if re.fullmatch('[a-fA-F0-9]{40}',tail[0]):
            ref=tail.pop(0)
        else:
            refs=git('ls-remote','--heads','--tags',base).decode(errors='replace').splitlines()
            names={line.split('\t',1)[1] for line in refs if '\t' in line}
            for i in range(len(tail),0,-1):
                name='/'.join(tail[:i])
                ref=next((prefix+name for prefix in ('refs/heads/','refs/tags/') if prefix+name in names),None)
                if ref:
                    tail=tail[i:]
                    break
            if not ref:
                raise LinkError('Branch or tag not found. Copy the current GitHub URL.')
    if kind=='file' and not tail:
        raise LinkError('Missing file path.')
    if ref and ref.startswith('refs/'):
        git('check-ref-format',ref)
    git('init','--quiet')
    git('remote','add','origin',base)
    depth='1' if ref or tail else '500'
    git('fetch','--quiet','--no-tags','--depth',depth,'--filter=blob:none','origin',ref or 'HEAD')
    git('update-ref','HEAD',git('rev-parse','FETCH_HEAD^{commit}').decode().strip())
    target=dest.joinpath(*tail)
    # Restore only regular source files. Skip images, archives and symlinks.
    paths=[]
    objects=set()
    prefix='/'.join(tail)
    for record in git('ls-tree','-r','-z','HEAD','--',prefix or '.').split(b'\0'):
        if not record.startswith(b'100'):
            continue
        raw=record.split(b'\t',1)[1]
        name=os.fsdecode(raw)
        if _keep(name) and (kind!='file' or name==prefix):
            paths.append(raw)
            objects.add(record.split(b"\t",1)[0].split()[-1])
    if not paths:
        raise LinkError('No supported source files at this path.')
    if len(paths)>3000:
        raise LinkError('Select a smaller folder with at most 3,000 source files.')
    if len(objects)>1:
        try:
            git('-c','fetch.negotiationAlgorithm=noop','fetch','--quiet','--no-tags',
                '--no-write-fetch-head','--filter=blob:none','--stdin','origin',
                data=b'\n'.join(sorted(objects))+b'\n')
        except subprocess.CalledProcessError:
            # Some servers reject direct blob requests. Restore fetches missing objects.
            pass
    git('restore','--source=HEAD','--staged','--worktree','--pathspec-from-file=-',
        '--pathspec-file-nul',data=b'\0'.join(paths)+b'\0')
    if target.resolve()!=dest.resolve().joinpath(*tail) or not (target.is_file() if kind=='file' else target.is_dir()):
        raise LinkError('The selected file or directory is unavailable.')
    return target


def git_signals(repo: pathlib.Path) -> dict:
    """One huge commit is a common sign of a bulk AI import."""
    if not (repo / ".git").is_dir():
        return {}
    if (repo / ".git/shallow").exists():
        head = subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],env=git_env())
        if head.decode().strip() in (repo / ".git/shallow").read_text().splitlines():
            return {}
    out = subprocess.run(
        ["git", "-C", str(repo), "log", "--pretty=format:@@%H", "--numstat"],
        env=git_env(),timeout=30,capture_output=True, text=True,
    ).stdout
    per_commit: list[int] = []
    for line in out.splitlines():
        if line.startswith("@@"):
            per_commit.append(0)
        else:
            parts = line.split("\t")
            if len(parts) == 3 and parts[0].isdigit() and per_commit:
                per_commit[-1] += int(parts[0])
    total = sum(per_commit)
    if not per_commit or total == 0:
        return {}
    return {"commits": len(per_commit),
            "largest_commit_share": round(max(per_commit) / total, 3)}
