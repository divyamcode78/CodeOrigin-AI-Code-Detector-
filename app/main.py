import asyncio
import secrets
from fastapi import Request
from . import security
import shutil
import tempfile
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .language import detect
from .auth import require_api_key
from .config import settings
from .detector import analyze_files
from .ingest import (LinkError, clone_github, files_from_dir, files_from_paste, files_from_zip,
                     git_signals, validate_github_url)

# Resolve paths from this file, so the app works no matter which folder uvicorn starts in
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="AI vs Human Code Detector", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(security.AnalysisSlots)
security.install(app)
OWNERS = {}

def expire(jid):
    JOBS.pop(jid,None)
    OWNERS.pop(jid,None)
app.mount("/studio", StaticFiles(directory=STATIC_DIR / "studio"), name="studio")
JOBS: dict[str, dict] = {}  # in-memory; use Redis or Postgres in production


class CodeIn(BaseModel):
    code: str = Field(min_length=1, max_length=2_000_000)


class GithubIn(BaseModel):
    url: str = Field(max_length=4096)


def new_job(request) -> str:
    jid = uuid.uuid4().hex
    JOBS[jid] = {"status": "queued"}
    OWNERS[jid] = security.owner(request)
    return jid


async def run_files_job(jid: str, files: list, local: bool = False, git: dict | None = None) -> None:
    try:
        if not files:
            raise ValueError("No supported source files found")
        JOBS[jid]["status"] = "running"
        JOBS[jid]["result"] = await analyze_files(files, git, local)
        JOBS[jid]["status"] = "done"
    except Exception:
        JOBS[jid].update(status="failed", error="Analysis failed. Check the source files and retry.")
    finally:
        asyncio.get_running_loop().call_later(900,expire,jid)


async def run_github_job(jid: str, url: str, local: bool) -> None:
    tmp = None
    try:
        tmp = tempfile.mkdtemp()
        JOBS[jid]["status"] = "cloning"
        repo = await asyncio.to_thread(clone_github, url, tmp)
        files = await asyncio.to_thread(files_from_dir, repo)
        if not files:
            raise LinkError("No supported source files found in this selection.")
        git = await asyncio.to_thread(git_signals, repo)
        await run_files_job(jid, files, local, git)
    except LinkError as exc:
        JOBS[jid].update(status="failed", error=str(exc))
        asyncio.get_running_loop().call_later(900,expire,jid)
    except Exception:
        JOBS[jid].update(status="failed", error="Unable to read this public repository. Check its URL and size.")
        asyncio.get_running_loop().call_later(900,expire,jid)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


@app.get("/")
async def index():
    return FileResponse(
        STATIC_DIR / "index.html",
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/api/health")
async def health():
    return {"ok": True, "llm_enabled": bool(settings.gemini_key)}


@app.post("/api/language", dependencies=[Depends(require_api_key)])
def language(body: CodeIn):
    return {"language": detect(body.code)}


@app.post("/api/analyze/code", dependencies=[Depends(require_api_key)])
async def analyze_code(request: Request, body: CodeIn, bg: BackgroundTasks, local: bool = False):
    jid = new_job(request)
    bg.add_task(run_files_job, jid, files_from_paste(body.code), local)
    return {"job_id": jid}


@app.post("/api/analyze/zip", dependencies=[Depends(require_api_key)])
async def analyze_zip(request: Request, bg: BackgroundTasks, file: UploadFile = File(...), local: bool = False):
    if file.size is None or file.size > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, "File too large")
    try:
        files = await asyncio.to_thread(files_from_zip,file.file)
    except Exception:
        raise HTTPException(400, "Invalid, unsafe or oversized ZIP. Use an unencrypted archive with supported source files.") from None
    finally:
        await file.close()
    if not files:
        raise HTTPException(400, "No supported source files found")
    jid = new_job(request)
    bg.add_task(run_files_job, jid, files, local)
    return {"job_id": jid}


@app.post("/api/analyze/github", dependencies=[Depends(require_api_key)])
async def analyze_github(request: Request, body: GithubIn, bg: BackgroundTasks, local: bool = False):
    try:
        url = validate_github_url(body.url)
    except ValueError as e:
        raise HTTPException(400, str(e))
    jid = new_job(request)
    bg.add_task(run_github_job, jid, url, local)
    return {"job_id": jid}


@app.get("/api/jobs/{jid}", dependencies=[Depends(require_api_key)])
async def job_status(request: Request, jid: str):
    if jid not in JOBS or not secrets.compare_digest(OWNERS[jid].encode(),security.owner(request).encode()):
        raise HTTPException(404, "Unknown job")
    return JOBS[jid]
