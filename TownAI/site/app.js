"use strict";

const VERSIONS = [
  { id: "v1", name: "Version 1", sub: "Original Town", img: "assets/card_v1.png?v=faces2", acc: "#ff7eb6",
    desc: "The very first town — rounded kid characters, floating hearts and gentle storybook scenes.",
    long: "The original 2025 town style: small rounded characters with round hands and three floating hearts, warm square scenes and slow storybook camera moves.",
    examples: ["a cat learning to share its toys", "the little clock that stopped at midnight", "a puppy finding a lost golden key", "two friends planting flowers together"] },
  { id: "v2", name: "Version 2", sub: "Classic Town", img: "assets/card_v2.png?v=faces2", acc: "#5ac8fa",
    desc: "Classic blocky town characters with expressive faces in the sunny plaza.",
    long: "The classic blocky look: square hands, cylinder heads and the full classic face set, staged in the town square with walking, waving and big reactions.",
    examples: ["a robot dancing in the town square", "two friends racing to the fountain", "a baker showing off a giant cake", "a kid finding a glowing coin"] },
  { id: "v3", name: "Version 3", sub: "Rick Doodle", img: "assets/card_v3.png?v=faces2", acc: "#14b8a6",
    desc: "Flat 2D doodle characters acting over the 3D town — walks, points, laughs.",
    long: "Hand-drawn flat characters composited over the 3D square: procedural walks, bends, points and laughs, with one-word pop captions synced to your prompt.",
    examples: ["he found a coin glued to the ground", "a penguin learning to wave hello", "the tiny chef drops the giant soup ladle", "a cat sneaks past the sleeping guard"] },
  { id: "v4", name: "Version 4", sub: "Giant Chess Pieces", img: "assets/card_v4.png?v=faces2", acc: "#b07aff",
    desc: "Big human-size chess pieces with two eyes that slide, hop and stare each other down.",
    long: "The chess-stadium world: giant two-eyed chess-piece characters — pawns, knights, rooks, bishops, queens and kings at human height — that hop and slide across the board face to face.",
    examples: ["the knight challenges the king", "a pawn hops across the whole board", "the queen stares down the black king", "the rook guards the chess board"] },
  { id: "v5", name: "Version 5", sub: "Mint 3D Cast", img: "assets/card_v5.png?v=faces2", acc: "#ffd23f",
    desc: "Smooth modern 3D characters — the new Three.js engine cast in colourful scenes.",
    long: "The newest engine: smooth rounded 3D people (the civ cast) with painted outfits, soft shadows and orbiting cinematic cameras, rendered live in the browser engine.",
    examples: ["astronauts landing on a candy planet", "a robot learning to dance", "two friends walking through a sunny park", "a chef presenting a giant cake"] },
  { id: "v6", name: "Version 6", sub: "POV Mode", img: "assets/card_v6.png?v=faces2", acc: "#ff9a2a",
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
        <a class="card" href="#/${v.id}" style="--acc:${v.acc}" aria-label="Create with ${esc(v.name)} ${esc(v.sub)}">
          <span class="card-media">
            <img src="${v.img}" alt="${esc(v.name)} preview" loading="lazy">
            <span class="badge">READY</span>
            <span class="card-overlay"><strong>${esc(v.name)}</strong> <span class="ov-acc">${esc(v.sub)}</span></span>
          </span>
          <span class="card-body">
            <span class="card-title">${esc(v.name)} · ${esc(v.sub)}</span>
            <span class="card-desc">${esc(v.desc)}</span>
            <span class="bar"><span class="bar-fill"></span><span class="bar-label">Tap to create</span></span>
          </span>
        </a>`).join("")}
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
      <p class="hint">Real render — usually 1–4 minutes. <span id="genBalance"></span></p>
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
  refreshCredits().then(() => {
    const gb = document.getElementById("genBalance");
    if (gb && ME) gb.textContent = ME.owner ? "Owner: unlimited." : ("Your balance: " + ME.balance + ".");
  });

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
    const tick = async () => { refreshCredits();
      try {
        const r = await fetch("/api/jobs/" + job.job_id);
        const st = await r.json();
        const secs = Math.round((Date.now() - t0) / 1000);
        if (st.state === "done") {
          stopPoll();
          statusEl.classList.remove("show");
          genBtn.disabled = false;
          fizzyLast = {version: v.id, prompt: prompt, job_id: job.job_id};
          const fr = document.getElementById("fizzyFixRow"); if (fr) fr.hidden = false;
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

let ME = null;
async function refreshCredits() {
  try {
    const r = await fetch("/api/me");
    if (!r.ok) return null;
    ME = await r.json();
  } catch (e) { return ME; }
  const badge = document.getElementById("creditBadge");
  if (badge && ME) {
    badge.hidden = false;
    badge.textContent = ME.owner ? "⚡ Unlimited" : ("⚡ " + ME.balance + " credits");
    badge.title = ME.owner ? "Owner account — unlimited credits" : "Credits refill to 100 every day";
  }
  return ME;
}

function renderSettings() {
  stopPoll();
  document.title = "Settings · Credits & Promo Codes — TownAI";
  app.innerHTML = `
    <a class="back" href="#/">← All versions</a>
    <h1 class="home-title" style="margin-top:12px">Settings</h1>
    <div class="panel">
      <h2>⚡ Your credits</h2>
      <div id="setBalance" class="big-balance">…</div>
      <p class="panel-note" id="setBreakdown">You get <b>100 credits every day</b> — they refill at midnight (Manila). Failed renders are refunded automatically.</p>
      <p class="panel-note">🎁 Promo credits you redeem <b>never expire</b> — they stay in your balance even after the daily refill.</p>
    </div>
    <div class="panel">
      <h2>🎁 Redeem a promo code</h2>
      <p class="panel-note">Promo codes add bonus credits that never expire. Each code can be redeemed once per person.</p>
      <form id="promoForm" class="promo-form">
        <input id="promoCode" placeholder="Enter promo code" autocomplete="off" autocapitalize="characters" spellcheck="false" required>
        <button class="btn" type="submit">Redeem</button>
      </form>
      <div id="promoMsg" class="promo-msg"></div>
    </div>
    <div class="panel">
      <h2>Access</h2>
      <p class="panel-note">Signed in with a one-time access code (or the owner password). Your permanent access stays on this browser/device.</p>
      <a class="btn btn-ghost" href="/logout">Sign out</a>
    </div>
    <div class="panel" id="sysPanel" hidden>
      <h2>🛠 System check (owner)</h2>
      <p class="panel-note">Shows whether every video-engine library is installed on the server. If a version fails to render, check here first — anything "MISSING" is the culprit.</p>
      <button id="sysBtn" class="btn" type="button">Check video engines</button>
      <pre id="sysOut" class="sys-out"></pre>
    </div>`;
  const showBalance = () => {
    const el = document.getElementById("setBalance");
    const bd = document.getElementById("setBreakdown");
    if (el && ME) el.textContent = ME.owner ? "∞ Unlimited (owner)" : (ME.balance + " credits in total");
    if (bd && ME && !ME.owner) bd.innerHTML = "Daily credits left: <b>" + ME.daily_balance + "</b> · Promo credits (never expire): <b>" + ME.promo_balance + "</b>";
  };
  refreshCredits().then(() => {
    showBalance();
    if (ME && ME.owner) { const sp = document.getElementById("sysPanel"); if (sp) sp.hidden = false; }
  });
  const sysBtn = document.getElementById("sysBtn");
  if (sysBtn) sysBtn.addEventListener("click", async () => {
    const out = document.getElementById("sysOut");
    out.textContent = "Checking…";
    try {
      const r = await fetch("/api/health/deps");
      const j = await r.json();
      if (!r.ok) throw new Error(j.error || "check failed");
      out.textContent = Object.entries(j).map(([k, v]) => k + ": " + v).join("\n");
    } catch (err) { out.textContent = "⚠ " + err.message; }
  });
  document.getElementById("promoForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const codeEl = document.getElementById("promoCode");
    const msg = document.getElementById("promoMsg");
    const code = codeEl.value.trim();
    msg.textContent = "Redeeming…"; msg.className = "promo-msg";
    try {
      const r = await fetch("/api/redeem-promo", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({code})});
      const j = await r.json();
      if (!r.ok) throw new Error(j.error || "Could not redeem code");
      msg.textContent = `🎉 +${j.amount} credits added! New balance today: ${j.balance}`;
      msg.classList.add("ok");
      codeEl.value = "";
      await refreshCredits();
      showBalance();
    } catch (err) {
      msg.textContent = "⚠ " + err.message;
      msg.classList.add("bad");
    }
  });
}

let fizzyLast = null;
function fizzyMsg(text, who = "fizzy") {
  const box = document.getElementById("fizzyMsgs");
  if (!box) return;
  const d = document.createElement("div");
  d.className = "fizzy-msg " + who;
  if (who === "fizzy") {
    const img = document.createElement("img");
    img.src = "assets/fizzy.png"; img.alt = "Fizzy";
    d.appendChild(img);
  }
  const bubble = document.createElement("div");
  bubble.className = "fizzy-bubble";
  bubble.textContent = text;
  d.appendChild(bubble);
  box.appendChild(d);
  box.scrollTop = box.scrollHeight;
}
function fizzyInit() {
  const btn = document.getElementById("fizzyBtn");
  if (!btn || btn.dataset.init) return;
  btn.dataset.init = "1";
  const panel = document.getElementById("fizzyPanel");
  btn.addEventListener("click", () => {
    panel.hidden = !panel.hidden;
    if (!panel.hidden) {
      if (!panel.dataset.greeted) {
        panel.dataset.greeted = "1";
        fizzyMsg("Hi! I'm Fizzy ⚡ Didn't like your video? Tell me what to change — 'make it night', 'slower', 'make them dance' — chatting is free. When you like my suggestion, tap Fix my video and I'll re-render it (that uses credits).");
      }
      const fixRow = document.getElementById("fizzyFixRow");
      if (fixRow) fixRow.hidden = !fizzyLast;
      const inp = document.getElementById("fizzyInput");
      if (inp) inp.focus();
    }
  });
  document.getElementById("fizzyClose").addEventListener("click", () => { panel.hidden = true; });
  document.querySelectorAll(".fizzy-chips button").forEach(b => b.addEventListener("click", () => {
    const inp = document.getElementById("fizzyInput");
    inp.value = b.dataset.msg;
    document.getElementById("fizzyForm").requestSubmit();
  }));
  document.getElementById("fizzyForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const inp = document.getElementById("fizzyInput");
    const text = inp.value.trim();
    if (!text) return;
    fizzyMsg(text, "user");
    inp.value = "";
    const ctx = fizzyLast || {};
    try {
      const r = await fetch("/api/chat", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({message: text, version: ctx.version || "", prompt: ctx.revised || ctx.prompt || ""})});
      const j = await r.json();
      if (!r.ok) throw new Error(j.error || "Fizzy couldn't reply");
      fizzyMsg(j.reply);
      if (j.options && j.options.length) {
        const box = document.getElementById("fizzyMsgs");
        const wrap = document.createElement("div");
        wrap.className = "fizzy-options";
        j.options.forEach((o, idx) => {
          const b = document.createElement("button");
          b.type = "button";
          b.textContent = (idx + 1) + ". " + o.label;
          b.addEventListener("click", () => {
            const inp = document.getElementById("fizzyInput");
            inp.value = ["first one", "second one", "third one"][idx] || o.label;
            document.getElementById("fizzyForm").requestSubmit();
          });
          wrap.appendChild(b);
        });
        box.appendChild(wrap);
        box.scrollTop = box.scrollHeight;
      }
      if (j.revised_prompt && fizzyLast) fizzyLast.revised = j.revised_prompt;
    } catch (err) { fizzyMsg("⚠ " + err.message); }
  });
  document.getElementById("fizzyFixBtn").addEventListener("click", async () => {
    const fixBtn = document.getElementById("fizzyFixBtn");
    fixBtn.disabled = true;
    const bubbles = [...document.querySelectorAll(".fizzy-msg.user .fizzy-bubble")];
    const lastUser = bubbles.length ? bubbles[bubbles.length - 1].textContent : "";
    const message = lastUser || document.getElementById("fizzyInput").value.trim() || "fix it";
    if (!fizzyLast) { fizzyMsg("Generate a video first, then I can fix it for you."); fixBtn.disabled = false; return; }
    fizzyMsg("🔧 On it — re-rendering your video with that fix…");
    try {
      const r = await fetch("/api/chat/fix", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({version: fizzyLast.version, prompt: fizzyLast.revised || fizzyLast.prompt, message})});
      const j = await r.json();
      if (!r.ok) throw new Error(j.error || "Could not start the fix");
      fizzyMsg(j.reply || "Re-rendering…");
      refreshCredits();
      const jid = j.job_id;
      let done = false;
      for (let i = 0; i < 90 && !done; i++) {
        const st = await (await fetch("/api/jobs/" + jid)).json();
        if (st.state === "done") {
          done = true;
          fizzyLast = {version: fizzyLast.version, prompt: j.revised_prompt || fizzyLast.prompt, job_id: jid};
          fizzyMsg("Done! Here's your fixed video 🎬");
          const box = document.getElementById("fizzyMsgs");
          const vid = document.createElement("video");
          vid.src = st.video_url; vid.controls = true; vid.playsInline = true; vid.className = "fizzy-video";
          box.appendChild(vid); box.scrollTop = box.scrollHeight;
          const pv = document.getElementById("vid");
          if (pv) { pv.src = st.video_url; const res = document.getElementById("result"); if (res) res.classList.add("show"); }
          refreshCredits();
        } else if (st.state === "error") {
          done = true;
          fizzyMsg("⚠ The fix render failed — your credits were refunded. Try again, or describe the change differently.");
          refreshCredits();
        } else {
          await new Promise(res => setTimeout(res, 3000));
        }
      }
      if (!done) fizzyMsg("Still rendering… your fixed video will appear in the result area shortly.");
    } catch (err) {
      fizzyMsg("⚠ " + err.message);
      refreshCredits();
    }
    fixBtn.disabled = false;
  });
}

function route() {
  const h = location.hash || "#/";
  if (h === "#/settings") return renderSettings();
  const m = h.match(/^#\/(v[1-6])$/);
  if (m) {
    const v = VERSIONS.find(x => x.id === m[1]);
    if (v) return renderVersion(v);
  }
  renderHome();
}

window.addEventListener("hashchange", route);
route();
refreshCredits();
fizzyInit();
