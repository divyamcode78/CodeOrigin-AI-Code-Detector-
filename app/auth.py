import hmac
import os

from fastapi import Header, HTTPException, Request

from .config import settings
from . import security


def require_api_key(request: Request, x_api_key: str = Header(default="")) -> None:
    if security.ORIGIN:
        if security.owner(request) and (request.url.path == '/api/language' or request.url.path.startswith('/api/jobs/') or getattr(request.state,'verified',False)):
            return
        raise HTTPException(403, "Browser verification required")
    # Opt in only for a direct, same-origin browser on the local machine.
    if (
        os.getenv("LOCAL_BROWSER") == "1"
        and request.client
        and request.client.host in {"127.0.0.1", "::1"}
        and request.url.hostname in {"127.0.0.1", "localhost", "::1"}
        and request.headers.get("sec-fetch-site") == "same-origin"
        and request.headers.get("origin", str(request.base_url).rstrip("/"))
        == str(request.base_url).rstrip("/")
    ):
        return
    if not settings.api_keys:
        raise HTTPException(status_code=401, detail="API authentication required")
    # compare_digest avoids timing attacks
    if not any(hmac.compare_digest(x_api_key, k) for k in settings.api_keys):
        raise HTTPException(status_code=401, detail="Invalid API key")
