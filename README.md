# JioTV Stream Proxy — Cloud Deployment Guide

Runs your JioTV stream proxy in the cloud for FREE.
TiviMate connects to your cloud URL instead of needing a PC running locally.

---

## Files in this folder

| File | Purpose |
|------|---------|
| `app.py` | Main Flask proxy server |
| `requirements.txt` | Python dependencies |
| `Procfile` | Tells cloud platform how to start the server |
| `runtime.txt` | Python version |

---

## Option 1: Koyeb (BEST — Always-on, No credit card, No sleep)

### Step 1 — Push to GitHub
1. Create a free account at https://github.com
2. Create a new repository (e.g. `jiotv-proxy`)
3. Upload all 4 files into it

### Step 2 — Deploy on Koyeb
1. Go to https://koyeb.com → Sign up free (no credit card)
2. Click **Create App → Web Service**
3. Select **GitHub** → choose your `jiotv-proxy` repo
4. Settings:
   - **Run command**: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`
   - **Instance**: Free
   - **Region**: Washington D.C. or Frankfurt
5. Click **Deploy**
6. Wait ~2 minutes → you get a URL like:
   `https://jiotv-proxy-yourname.koyeb.app`

### Step 3 — TiviMate Setup
In TiviMate → Settings → Playlists → Add Playlist → M3U URL:
```
https://jiotv-proxy-yourname.koyeb.app/playlist.m3u
```

---

## Option 2: Render (Free but sleeps after 15 min inactivity)

1. Go to https://render.com → Sign up free
2. New → Web Service → Connect GitHub repo
3. Settings:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT`
   - **Instance**: Free
4. Deploy → get URL like `https://jiotv-proxy.onrender.com`
5. Use in TiviMate: `https://jiotv-proxy.onrender.com/playlist.m3u`

> To prevent sleep: use https://uptimerobot.com (free) to ping
> `https://your-app.onrender.com/ping` every 14 minutes.

---

## Environment Variables (optional — for auth)

Set these in the cloud platform dashboard if your stream needs a cookie or token:

| Variable | Example | Purpose |
|----------|---------|---------|
| `SOURCE_URL` | `https://...` | Override source URL |
| `CHANNEL_NAME` | `History HD` | Channel name in TiviMate |
| `CHANNEL_GROUP` | `Entertainment` | Group/category in TiviMate |
| `STREAM_COOKIE` | `sessionid=abc123` | Auth cookie if needed |
| `STREAM_TOKEN` | `eyJhbGc...` | Bearer token if needed |

---

## Endpoints

| URL | Purpose |
|-----|---------|
| `/` | Dashboard — shows your M3U URL |
| `/playlist.m3u` | M3U file for TiviMate |
| `/stream` | Direct stream URL |
| `/proxy?url=...` | Internal segment proxy |
| `/ping` | Health check (for uptime monitors) |

---

## If you still get 403 errors

The stream server may need a session cookie. To find it:
1. Open the original URL in Chrome
2. Press F12 → Network tab → reload
3. Find the `.m3u8` request → copy its `Cookie:` header
4. Set it as `STREAM_COOKIE` environment variable in your cloud dashboard
