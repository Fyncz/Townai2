# TownAI — making it PERMANENT (with password)

This folder is everything needed to put TownAI online forever at a
permanent address like `https://townai-xxxx.onrender.com`, protected by
your password. The only steps you must do yourself are the free account
sign-ups (they need your email — nobody else can create them for you).
Everything technical is already packed here.

## What you need
- A free GitHub account (github.com → Sign up)
- A free Render account (render.com → Sign up with GitHub is easiest)
- This `TownAI-Deploy` folder (or the .zip, unzipped)


## EASIEST WAY — you only upload the .zip itself

1. GitHub: create a new **empty** repository named `townai`
   (do NOT add a README when creating it).
2. Click **uploading an existing file**, upload ONLY
   `TownAI-Deploy.zip`, and commit. That's the whole upload.
3. On the repository page click the green **Code** button →
   **Codespaces** tab → **Create codespace on main**.
   (First time can take 1–2 minutes; private repo owners get free hours.)
4. When the terminal opens at the bottom, paste these lines and Enter:

   ```
   python3 -m zipfile -e TownAI-Deploy.zip .
   rm TownAI-Deploy.zip
   git add -A
   git commit -m "TownAI permanent website"
   git push
   ```

5. Refresh the repository page — you should now see `Dockerfile`,
   `render.yaml`, `requirements.txt` and the folders `TownAI/`,
   `roblox_chess/`, `Version3_Engine/`, `Version1_Engine/` at the top.
6. Continue with Step 2 (Render) below.

The long way (unzip on your computer and drag the folders) also works —
the result in the repo must look exactly the same.

## Step 1 — Put the files on GitHub (5 minutes)
1. On GitHub: **+** (top right) → **New repository**
2. Repository name: `townai` → **Create repository**
3. Click **uploading an existing file**
4. Drag in everything INSIDE the unzipped `TownAI-Deploy` folder
   (`Dockerfile`, `render.yaml`, `requirements.txt`, `TownAI/`,
   `roblox_chess/`, `Version3_Engine/`, `Version1_Engine/`)
   — NOT the password file (it is deliberately not included)
5. **Commit changes**

## Step 2 — Deploy on Render (5 minutes)
1. render.com → **New +** → **Web Service** → connect the `townai` repo
2. Render reads `render.yaml`/`Dockerfile` automatically:
   Runtime = **Docker**, Region = choose the closest (Singapore/Oregon)
3. When it asks for the `TOWNAI_PASSWORD` secret, paste the strong
   24-character password you were given (or invent your own:
   20+ characters mixing letters, numbers and symbols)
4. **Create Web Service** and wait ~3–6 minutes for the first build
   (it installs Chromium for V5/V6 — this is the slow part, once only)

## Step 3 — Use your permanent link
Your address looks like `https://townai-xxxx.onrender.com`.
Bookmark it. First visit after idle asks for the password; tick
"stay logged in" is automatic — the site remembers your device for
30 days. **Log out** link is at the top right of the site header.

## Good to know
- **Free tier sleeps** after ~15 minutes without visitors. The next
  visit wakes it in ~1 minute (you'll see Render's "sleeping" page
  briefly). Generation itself is unchanged.
- **Old videos:** on the free tier the server disk resets on restart,
  so a finished video stays downloadable right after generation, but
  very old job links may stop working after a restart. Download any
  video you want to keep.
- **Change the password anytime:** Render dashboard → your service →
  Environment → edit `TOWNAI_PASSWORD`. Never share it publicly.
- **Custom domain (optional, later):** Render dashboard → Settings →
  Custom Domains. Buy a domain (e.g. Namecheap/Porkbun, ~₱600/yr),
  point its DNS at Render as shown there. Not required for the
  permanent `onrender.com` address to work.
- **Test locally anytime:** `python3 server.py` inside `TownAI/`
  (password auto-generates to `.townai_password` if the
  `TOWNAI_PASSWORD` environment variable is not set).
