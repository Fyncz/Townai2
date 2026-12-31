# TownAI — deployment guide

TownAI is a real, working website: the static frontend in `site/` plus a Python
backend (`server.py`) that renders videos with the six existing TownAI version
engines (adapters in `gen/` import the original project code; nothing original
was overwritten — the only directed change was returning Version 3 to its old
head design).

## Run it locally (what's already set up)

```bash
cd TownAI
python3 server.py            # http://localhost:8791  (env PORT to change)
```

In the Arena workspace it also runs as a live preview while the server process
is up. That preview URL works for anyone with the link **for as long as the
server runs in the sandbox** — it is not a permanent public deployment.

## Make it permanently public

The frontend is static, but generation needs the Python backend (real CPU
rendering), so deploy the **whole folder** to a host that runs Python:

1. **Render / Railway / Fly.io (easiest):** push this `TownAI/` folder (with
   read access to the engine folders it imports — deploy the whole workspace
   project, or set `GEN` paths accordingly) and set the start command to
   `python3 server.py`. Set env `PORT` if the host requires it (the server
   already reads `PORT`, default 8791).
2. **Any VPS:** install Python 3 + Pillow + numpy + imageio-ffmpeg, copy the
   project, run under systemd/pm2: `python3 server.py`, then put Nginx/Caddy
   in front for HTTPS (Caddy does it automatically).
3. **Frontend-only on GitHub Pages/Netlify is not enough** — the Generate
   button needs the backend. If you only host the frontend anywhere, point
   `app.js` fetches at your deployed backend URL.

Notes:

- Renders are CPU-heavy (roughly 1–4 minutes per video) and queued one at a
  time in `server.py`. On free hosting tiers expect slow jobs; a small VPS is
  recommended.
- `jobs/` holds finished videos — clean it periodically or put it on a volume.
- Version 5 additionally needs a Chromium browser for Playwright capture
  (on most hosts: `python3 -m playwright install chromium`). If unavailable,
  V1–V4 + V6 still generate normally.
- To customise card images, replace `site/assets/card_v1.png` … `card_v6.png`.
"""

