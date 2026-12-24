import io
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
GITHUB_RE = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")


def validate_github_url(url: str) -> str:
    url = url.strip()
    match = GITHUB_RE.fullmatch(url)
    if not match or any(not x.strip(".") for x in match.groups()):
        raise ValueError("Only public URLs of the form https://github.com/owner/repo are supported")
    return url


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
    dest = pathlib.Path(workdir) / "repo"
    # Argument list, not a shell string, prevents command injection
    subprocess.run(["git","-c","http.followRedirects=false","-c","core.hooksPath=/dev/null", "clone","--single-branch","--no-tags", "--depth", "500", "--quiet", url, str(dest)],
                   env=git_env(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True, timeout=120)
    return dest


def git_signals(repo: pathlib.Path) -> dict:
    """One huge commit is a common sign of a bulk AI import."""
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
