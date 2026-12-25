"""Anonymous hosted browser access. Local operation needs no external challenge."""
import os
import re
import secrets
from urllib.parse import urlsplit
import httpx
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from .config import settings

ORIGIN = os.getenv('PUBLIC_ORIGIN','').rstrip('/')
SITE = os.getenv('TURNSTILE_SITE_KEY','')
SECRET = os.getenv('TURNSTILE_SECRET_KEY','')
if ORIGIN and (not re.fullmatch(r'https://[a-zA-Z0-9.-]+',ORIGIN)
               or not SITE or not SECRET or SITE == SECRET or os.getenv('LOCAL_BROWSER')=='1'):
    raise RuntimeError("Hosted mode requires a public HTTPS origin, distinct Turnstile keys and LOCAL_BROWSER unset.")

COOKIE = '__Host-codeorigin'
def owner(request):
    return request.cookies.get(COOKIE, '') if ORIGIN else ''

async def verify(token):
    if not token or len(token)>2048:
        return False
    try:
        async with httpx.AsyncClient(timeout=10,trust_env=False) as client:
            response=await client.post('https://challenges.cloudflare.com/turnstile/v0/siteverify',
                data={'secret':SECRET,'response':token})
            response.raise_for_status()
            data=response.json()
            return (isinstance(data,dict) and data.get('success') is True
                    and data.get('hostname') == urlsplit(ORIGIN).hostname
                    and data.get('action') == 'analyze')
    except (httpx.HTTPError,ValueError):
        return False

def install(app):
    @app.exception_handler(RequestValidationError)
    async def bad_input(request,exc):
        return JSONResponse({'detail':'Invalid request. Check the input and try again.'},422)

    @app.get('/api/browser-config')
    async def config():
        return {'site': SITE if ORIGIN else '', 'upload':settings.max_upload_mb}

    @app.middleware('http')
    async def guard(request:Request,call_next):
        headers=request.headers
        path=request.url.path
        def reject(status,message):
            return JSONResponse({'detail':message},status,headers={'Cache-Control':'no-store'})
        # Render may probe the service over internal HTTP without public proxy headers.
        # Only expose readiness here. All other routes retain host and TLS checks.
        if request.method == 'GET' and path == '/readyz':
            return JSONResponse({'ok': True}, headers={'Cache-Control':'no-store'})
        if ORIGIN:
            if headers.get('host') != urlsplit(ORIGIN).netloc:
                return reject(400,'Unexpected host')
            if request.url.scheme != 'https':
                return reject(403,'HTTPS required')
            if request.method=='POST' and (headers.get('origin')!=ORIGIN or headers.get('sec-fetch-site')!='same-origin'):
                return reject(403,'Use this website to submit code.')
        if request.method=='POST':
            length=headers.get('content-length','')
            if not length.isdigit() or len(length)>12 or 'transfer-encoding' in headers:
                return reject(411,'Content length required')
            limit=(settings.max_upload_mb*1048576+65536 if path=='/api/analyze/zip'
                   else 12_000_100 if path=='/api/analyze/code' else 200000)
            if int(length)>limit:
                return reject(413,'Upload exceeds the allowed size.')
        if ORIGIN and request.method=='POST' and path.startswith('/api/analyze/'):
            if not owner(request) or not await verify(headers.get('x-turnstile-token','')):
                return reject(403,'Browser check failed. Please retry.')
            request.state.verified=True
        response=await call_next(request)
        if ORIGIN:
            response.headers['Strict-Transport-Security']='max-age=31536000'
            if path=='/' and not owner(request):
                response.set_cookie(COOKIE,secrets.token_urlsafe(32),secure=True,httponly=True,samesite='strict',path='/')
        response.headers.update({
            'Cache-Control':'no-store' if path.startswith('/api/') else 'no-cache',
            'Referrer-Policy':'no-referrer',
            'X-Content-Type-Options':'nosniff',
            'X-Frame-Options':'DENY',
            'Permissions-Policy':'camera=(), microphone=(), geolocation=()',
            'Content-Security-Policy':"default-src 'self'; script-src 'self' https://challenges.cloudflare.com; frame-src https://challenges.cloudflare.com; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        })
        return response


class AnalysisSlots:
    """Queue requests before reading upload bodies. No usage counters or quotas."""
    def __init__(self,app):
        import asyncio
        self.app=app
        self.slots=asyncio.Semaphore(3)

    async def __call__(self,scope,receive,send):
        if scope['type']=='http' and scope['path'].startswith('/api/analyze/'):
            async with self.slots:
                return await self.app(scope,receive,send)
        else:
            return await self.app(scope,receive,send)
