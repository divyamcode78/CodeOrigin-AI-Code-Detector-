# CodeOrigin public hosting

Use run_local.py only for local loopback use. To host, run a single Uvicorn worker behind a managed TLS proxy. The proxy must redirect HTTP to HTTPS, preserve Host, set X-Forwarded-Proto, and allow at least 101 MiB request bodies including multipart overhead. Trust forwarded headers only from your actual proxy addresses. Keep the origin inaccessible directly. Use a non-root container with Git, a writable temporary volume with a disk quota, CPU and memory isolation, and no Git credentials. Do not serve the project directory.

Set these environment variables in the host's secret manager. Never upload .env or place secrets in client JavaScript.
- PUBLIC_ORIGIN set to the canonical HTTPS origin with no path, for example https://code.example.org
- TURNSTILE_SITE_KEY and TURNSTILE_SECRET_KEY from a managed Cloudflare Turnstile widget restricted to your hostname. Only the site key is public.
- GEMINI_API_KEY restricted to the Gemini API. Enable usage alerts in Google Cloud. Omit it for classifier-only operation.
- FORWARDED_ALLOW_IPS set to the trusted proxy IPs. Leave LOCAL_BROWSER unset.

Start with uvicorn app.main:app --host 0.0.0.0 --port "$PORT" --proxy-headers --no-access-log
Use /api/health over the configured origin for health checks. Without PUBLIC_ORIGIN the app defaults to private API-key mode unless launched with run_local.py. Public mode requires Turnstile verification per analysis. Confirm the HTTPS cookie, browser challenge, provider limits and upload size in staging before publishing. No login, per-person limits or daily caps. Three analysis requests run concurrently per process and others wait. Google and hosting quotas still apply.

ZIP size defaults to 100 MiB. Use standard stored or deflated ZIP archives without encryption, symlinks or ZIP64. Safety bounds include 20,000 entries, 4 MiB central directory, 3,000 eligible files and 100 MiB of eligible source. Files above 300,000 bytes are skipped. The largest 60 files are eligible for Gemini, others use local scoring. Server results expire 15 minutes after completion. Browser history and explicitly saved corrections persist separately and can be cleared in History.
