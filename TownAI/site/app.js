"use strict";

const VERSIONS = [
  { id: "v1", name: "Version 1", sub: "Original Town", img: "assets/card_v1.png", acc: "#ff7eb6",
    desc: "The very first town — rounded kid characters, floating hearts and gentle storybook scenes.",
    long: "The original 2025 town style: small rounded characters with round hands and three floating hearts, warm square scenes and slow storybook camera moves.",
    examples: ["a cat learning to share its toys", "the little clock that stopped at midnight", "a puppy finding a lost golden key", "two friends planting flowers together"] },
  { id: "v2", name: "Version 2", sub: "Classic Town", img: "assets/card_v2.png", acc: "#5ac8fa",
    desc: "Classic blocky town characters with expressive faces in the sunny plaza.",
    long: "The classic blocky look: square hands, cylinder heads and the full classic face set, staged in the town square with walking, waving and big reactions.",
    examples: ["a robot dancing in the town square", "two friends racing to the fountain", "a baker showing off a giant cake", "a kid finding a glowing coin"] },
  { id: "v3", name: "Version 3", sub: "Rick Doodle", img: "assets/card_v3.png", acc: "#14b8a6",
    desc: "Flat 2D doodle characters acting over the 3D town — walks, points, laughs.",
    long: "Hand-drawn flat characters composited over the 3D square: procedural walks, bends, points and laughs, with one-word pop captions synced to your prompt.",
    examples: ["he found a coin glued to the ground", "a penguin learning to wave hello", "the tiny chef drops the giant soup ladle", "a cat sneaks past the sleeping guard"] },
  { id: "v4", name: "Version 4", sub: "Eyeball Chess", img: "assets/card_v4.png", acc: "#b07aff",
    desc: "Big human-size chess pieces with two eyes that slide, hop and stare each other down.",
    long: "The chess-stadium world: giant two-eyed chess-piece characters — pawns, knights, rooks, bishops, queens and kings at human height — that hop and slide across the board face to face.",
    examples: ["the knight challenges the king", "a pawn hops across the whole board", "the queen stares down the black king", "the rook guards the chess board"] },
  { id: "v5", name: "Version 5", sub: "Mint 3D Cast", img: "assets/card_v5.png", acc: "#ffd23f",
    desc: "Smooth modern 3D characters — the new Three.js engine cast in colourful scenes.",
    long: "The newest engine: smooth rounded 3D people (the civ cast) with painted outfits, soft shadows and orbiting cinematic cameras, rendered live in the browser engine.",
    examples: ["astronauts landing on a candy planet", "a robot learning to dance", "two friends walking through a sunny park", "a chef presenting a giant cake"] },
  { id: "v6", name: "Version 6", sub: "POV Mode", img: "assets/card_v6.png", acc: "#ff9a2a",
    desc: "First-person Roblox POV — you are there, with blocky arms in frame.",
    long: "Pure first-person: the camera is your eyes, blocky sleeve arms sway at the bottom of frame, and the town rushes past as you walk through it.",
    examples: ["walking through town at sunrise", "finding a glowing coin in the plaza", "running from a giant rolling ball", "a quiet walk home at night"] },
];

const app = document.getElementById("app");
let pollTimer = null;

function esc(s) {
  return String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
}

function stopPoll() { if (pollTimer) { clearInterval(pollTimer); pollTimer = null; } }

function renderHome() {
  stopPoll();
  document.title = "TownAI — Create videos with six AI versions";
  app.innerHTML = `
    <h1 class="home-title">Pick a version. Type anything. Watch it become a video.</h1>
    <p class="home-sub">Every Generate click runs that version's real engine and renders a brand-new MP4 from your prompt.</p>
    <div class="grid">
      ${VERSIONS.map(v => `
        <article class="card" style="--acc:${v.acc}">
          <img src="${v.img}" alt="${esc(v.name)} preview" loading="lazy">
          <div class="card-body">
            <h2>${esc(v.name)} <span style="color:var(--mut);font-weight:600;font-size:14px">· ${esc(v.sub)}</span></h2>
            <p>${esc(v.desc)}</p>
            <a class="btn" href="#/${v.id}" style="--acc:${v.acc}">Create with ${esc(v.name)}</a>
          </div>
        </article>`).join("")}
    </div>`;
}

function renderVersion(v) {
  stopPoll();
  document.title = `${v.name} · ${v.sub} — TownAI`;
  app.innerHTML = `
    <a class="back" href="#/">← All versions</a>
    <div class="vhead">
      <img src="${v.img}" alt="${esc(v.name)} preview">
      <div>
        <h1>${esc(v.name)} <span style="color:var(--mut);font-size:18px;font-weight:600">· ${esc(v.sub)}</span></h1>
        <p>${esc(v.long)}</p>
      </div>
    </div>
    <label class="flab" for="prompt">Your prompt</label>
    <textarea id="prompt" placeholder="Describe your video… e.g. ${esc(v.examples[0])}" maxlength="300"></textarea>
    <div class="examples">
      ${v.examples.map(e => `<button type="button" class="chip" data-ex="${esc(e)}">${esc(e)}</button>`).join("")}
    </div>
    <div class="genrow">
      <button id="genBtn" class="btn" style="--acc:${v.acc}">🎬 Generate Video</button>
      <p class="hint">Real render — usually 1–4 minutes depending on the version.</p>
    </div>
    <div id="status" class="status"><div class="spinner"></div><span id="statusText">Queued…</span></div>
    <div id="errbox" class="errbox"></div>
    <div id="result" class="result">
      <video id="vid" controls playsinline preload="metadata"></video><br>
      <a id="dl" class="btn dl" href="#" download="townai-${v.id}.mp4">⬇ Download MP4</a>
    </div>`;

  const promptEl = document.getElementById("prompt");
  const genBtn = document.getElementById("genBtn");
  const statusEl = document.getElementById("status");
  const statusText = document.getElementById("statusText");
  const errbox = document.getElementById("errbox");
  const resultEl = document.getElementById("result");
  const vid = document.getElementById("vid");
  const dl = document.getElementById("dl");

  app.querySelectorAll(".chip").forEach(ch => {
    ch.addEventListener("click", () => { promptEl.value = ch.dataset.ex; promptEl.focus(); });
  });

  genBtn.addEventListener("click", async () => {
    const prompt = promptEl.value.trim();
    errbox.classList.remove("show");
    resultEl.classList.remove("show");
    if (!prompt) { promptEl.focus(); return; }
    genBtn.disabled = true;
    statusEl.classList.add("show");
    statusText.textContent = "Sending your prompt to " + v.name + "…";
    let job;
    try {
      const r = await fetch("/api/generate", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ version: v.id, prompt })
      });
      job = await r.json();
      if (!r.ok) throw new Error(job.error || "Could not start generation");
    } catch (e) {
      statusEl.classList.remove("show");
      genBtn.disabled = false;
      errbox.textContent = "⚠ " + e.message;
      errbox.classList.add("show");
      return;
    }
    const t0 = Date.now();
    const tick = async () => {
      try {
        const r = await fetch("/api/jobs/" + job.job_id);
        const st = await r.json();
        const secs = Math.round((Date.now() - t0) / 1000);
        if (st.state === "done") {
          stopPoll();
          statusEl.classList.remove("show");
          genBtn.disabled = false;
          vid.src = st.video_url;
          dl.href = st.video_url;
          resultEl.classList.add("show");
          resultEl.scrollIntoView({ behavior: "smooth", block: "center" });
        } else if (st.state === "error") {
          stopPoll();
          statusEl.classList.remove("show");
          genBtn.disabled = false;
          errbox.textContent = "⚠ Generation failed:\n" + (st.error || "unknown error");
          errbox.classList.add("show");
        } else {
          statusText.textContent = (st.state === "rendering"
            ? `🎬 ${v.name} is rendering your video… (${secs}s)`
            : "Queued — waiting for the renderer…");
        }
      } catch (e) { /* keep polling */ }
    };
    await tick();
    pollTimer = setInterval(tick, 2000);
  });
}

function route() {
  const h = location.hash || "#/";
  const m = h.match(/^#\/(v[1-6])$/);
  if (m) {
    const v = VERSIONS.find(x => x.id === m[1]);
    if (v) return renderVersion(v);
  }
  renderHome();
}

window.addEventListener("hashchange", route);
route();
