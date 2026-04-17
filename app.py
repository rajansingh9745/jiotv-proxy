"""
JioTV Stream Proxy — Cloud Edition (Flask)
==========================================
Deploy on Koyeb / Render for free.
TiviMate M3U URL: https://<your-app>.koyeb.app/playlist.m3u
"""

import os
import requests
from flask import Flask, Response, request, stream_with_context
from urllib.parse import urljoin, urlparse

app = Flask(__name__)

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────

SOURCE_URL   = os.getenv("SOURCE_URL",
    "https://mini.allinonereborn.fun/jiotv-www/app/play_486973746f72795f48443d3f3d313436")
CHANNEL_NAME  = os.getenv("CHANNEL_NAME",  "History HD")
CHANNEL_GROUP = os.getenv("CHANNEL_GROUP", "Entertainment")
CHANNEL_LOGO  = os.getenv("CHANNEL_LOGO",  "")

# Headers sent to upstream (mimic Android JioTV app)
BASE_HEADERS = {
    "User-Agent":      "okhttp/4.9.0",
    "Accept":          "*/*",
    "Connection":      "keep-alive",
    "Referer":         "https://mini.allinonereborn.fun/",
    "Origin":          "https://mini.allinonereborn.fun",
    "Accept-Encoding": "identity",   # prevent gzip so we can rewrite m3u8 as text
}

# Additional headers from env (e.g. cookie, token)
EXTRA_COOKIE = os.getenv("STREAM_COOKIE", "")
EXTRA_TOKEN  = os.getenv("STREAM_TOKEN", "")
if EXTRA_COOKIE:
    BASE_HEADERS["Cookie"] = EXTRA_COOKIE
if EXTRA_TOKEN:
    BASE_HEADERS["Authorization"] = f"Bearer {EXTRA_TOKEN}"

TIMEOUT = 20

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def get_public_base():
    """Return the public base URL of this app."""
    host = request.host_url.rstrip("/")
    return host


def rewrite_m3u8(content: str, upstream_base: str, proxy_base: str) -> str:
    """
    Replace all .m3u8 / .ts / segment URLs inside an M3U8 playlist
    so they are fetched through /proxy?url=<encoded>
    """
    from urllib.parse import quote
    lines = content.splitlines()
    out = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            absolute = urljoin(upstream_base, stripped)
            proxied  = f"{proxy_base}/proxy?url={quote(absolute, safe='')}"
            out.append(proxied)
        else:
            out.append(line)
    return "\n".join(out)


def fetch_and_proxy(url, stream=True):
    """Fetch upstream URL with auth headers; return requests.Response."""
    return requests.get(url, headers=BASE_HEADERS, stream=stream,
                        timeout=TIMEOUT, allow_redirects=True)


# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────

@app.route("/")
def index():
    base = get_public_base()
    return (
        f"<h2>JioTV Stream Proxy</h2>"
        f"<p><b>M3U for TiviMate:</b><br>"
        f"<code>{base}/playlist.m3u</code></p>"
        f"<p><b>Direct stream:</b><br>"
        f"<code>{base}/stream</code></p>"
    ), 200


@app.route("/playlist.m3u")
def playlist():
    base = get_public_base()
    stream_url = f"{base}/stream"
    logo_attr = f' tvg-logo="{CHANNEL_LOGO}"' if CHANNEL_LOGO else ""
    content = (
        f'#EXTM3U\n'
        f'#EXTINF:-1 tvg-name="{CHANNEL_NAME}"{logo_attr} '
        f'group-title="{CHANNEL_GROUP}",{CHANNEL_NAME}\n'
        f'{stream_url}\n'
    )
    return Response(content, mimetype="application/vnd.apple.mpegurl",
                    headers={"Cache-Control": "no-cache"})


@app.route("/stream")
def stream():
    """Main entry — fetches SOURCE_URL and proxies it (or its .m3u8)."""
    return _proxy_url(SOURCE_URL)


@app.route("/proxy")
def proxy():
    """Proxy internal m3u8 / ts segment URLs (rewritten from m3u8 playlist)."""
    from urllib.parse import unquote
    url = unquote(request.args.get("url", ""))
    if not url:
        return "Missing url param", 400
    return _proxy_url(url)


def _proxy_url(url):
    try:
        resp = fetch_and_proxy(url)
        content_type = resp.headers.get("Content-Type", "application/octet-stream")

        # ── If it's an M3U8 playlist → rewrite internal URLs ──────
        if "mpegurl" in content_type.lower() or url.endswith(".m3u8"):
            text = resp.text
            parsed   = urlparse(url)
            upstream_base = f"{parsed.scheme}://{parsed.netloc}{parsed.path.rsplit('/', 1)[0]}/"
            proxy_base    = get_public_base()
            rewritten = rewrite_m3u8(text, upstream_base, proxy_base)
            return Response(rewritten, mimetype="application/vnd.apple.mpegurl",
                            headers={"Cache-Control": "no-cache"})

        # ── Binary TS segments / raw stream → chunk relay ─────────
        def generate():
            for chunk in resp.iter_content(chunk_size=65536):
                if chunk:
                    yield chunk

        return Response(
            stream_with_context(generate()),
            content_type=content_type,
            headers={
                "Cache-Control": "no-cache",
                "Transfer-Encoding": "chunked",
            }
        )

    except requests.exceptions.Timeout:
        return "Upstream timeout", 504
    except requests.exceptions.ConnectionError as e:
        return f"Connection error: {e}", 502
    except Exception as e:
        return f"Proxy error: {e}", 500


# ─────────────────────────────────────────────
# KEEP-ALIVE (prevents Koyeb/Render free tier sleep)
# ─────────────────────────────────────────────

@app.route("/ping")
def ping():
    return "pong", 200


# ─────────────────────────────────────────────
# ENTRYPOINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8888))
    print(f"Starting JioTV proxy on port {port}")
    app.run(host="0.0.0.0", port=port, debug=False)
