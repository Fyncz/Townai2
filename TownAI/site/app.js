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
  { id: "v7", name: "Version 7", sub: "Minecraft Jungle", img: "assets/card_v7.png?v=faces2", acc: "#58d13d",
    desc: "Blocky Minecraft Steve, Alex, a Villager or Brad the bad boy — voxel jungle or a plains village with farms, pixel textures and a square sun.",
    long: "The Minecraft world: a real voxel engine with procedural 16x16 pixel textures, per-vertex ambient occlusion and vanilla face shading. Steve — cyan shirt, blue pants, blocky pixel face — walks a jungle path under 2x2 jungle trees with hanging vines, cocoa pods, bamboo and melons, then waves at the camera. Put 'Alex' in your prompt for Alex: long orange hair, slim 3-pixel arms, green tunic with a dark belt and brown trousers. Put 'villager' or 'farmer' in your prompt for a proper Minecraft Villager: big long nose, green eyes, straw hat and brown robe with arms crossed, walking past oak-plank houses, a cobblestone well and fenced farms. Put 'Brad' in your prompt for Brad, a 90s bad boy in a black leather jacket and sunglasses, walking with his little buddy in a red propeller hat holding a lollipop.",
    examples: ["Steve walking through the Minecraft jungle", "Alex walking through the Minecraft jungle", "A villager walks through the village", "The farmer and his farm at sunrise", "Brad the bad boy and his little buddy"] },
  { id: "v8", name: "Version 8", sub: "Rick's Clips 1.1", img: "assets/card_v8.png?v=faces2", acc: "#f43f5e",
    desc: "The film-kit Rick: big wide head, thick outlines, chunky limbs - two characters act every beat while the camera flies.",
    long: "Rick's Clips 1.1 - the measured kit style rebuilt as its own engine, different from Version 3's Rick Doodle: round wider-than-tall heads with a thick brush outline, pear-shaped bodies with painted clothes, chunky brown limbs and a full vector face system (16 expressions, blinks, eye darts, talk flap). A new two-character cast is designed from your prompt every time - a main character plus a reacting buddy, told apart by costume colour and accent. The camera never parks: it opens macro on a star prop, pulls back to a wide two-shot, then pushes into faces as expressions and blendable poses (point, holdup, wave, thumb, chin, hip...) change every beat. Clouds drift, birds flap, crowd extras bob, a sign pops your current word, and one-word captions land on the beat, over a playful music bed with whooshes, pops and chimes synced to the camera moves — and props from your prompt join the act: say \u201cchess\u201d and a chess board with bobbing pieces appears, \u201ccoin\u201d drops a coin pile, \u201cdance\u201d brings music notes and a bounce.",
    examples: ["the golden star fell from the sky", "he found a coin under the bench", "the little robot learned to dance", "a penguin steals the lunchbox"] },
];

const FREE_VERSION_IDS = ["v1", "v2", "v3"];
function isPremiumVersionId(id) { return !FREE_VERSION_IDS.includes(id); }
function versionLocked(id) { return isPremiumVersionId(id) && !(ME && (ME.premium || (ME.features || []).includes(id))); }
const FEATURE_LABELS = {v4: "Version 4", v5: "Version 5", v6: "Version 6", v7: "Version 7", v8: "Version 8", long: "Long videos (up to 2.5 min)"};
function featureUnlocked(id) { return !!(ME && !ME.premium && (ME.features || []).includes(id)); }
function featureNames(feats) { return (feats || []).map(f => FEATURE_LABELS[f] || f).join(", "); }
function flairHtml() {
  const c = (ME && ME.fizzy && ME.fizzy.cosmetics) || {};
  let s = "";
  if (ME && ME.fizzy && ME.fizzy.bronze) s += " <span class='flair'>🥉 Bronze</span>";
  if (c.hat === "crown") s += " 👑";
  if (c.title === "champion") s += " <span class='flair'>🏆 Quest Champion</span>";
  return s;
}
function applyCosmetics() {
  const c = (ME && ME.fizzy && ME.fizzy.cosmetics) || {};
  document.body.classList.toggle("fizzy-theme-rainbow", c.theme === "rainbow");
  document.body.classList.toggle("fizzy-theme-party", c.theme === "party");
  document.body.classList.toggle("fizzy-hat-crown", c.hat === "crown");
  document.body.classList.toggle("fizzy-sparkle", !!c.sparkle);
}
const PLAN_LABELS = {silver: "🥈 Silver", gold: "🥇 Gold", diamond: "💎 Diamond"};
function paintVersionLocks() {
  document.querySelectorAll(".card[data-vid]").forEach(c => {
    const locked = versionLocked(c.dataset.vid);
    const isFree = FREE_VERSION_IDS.includes(c.dataset.vid);
    c.classList.toggle("locked", locked);
    const b = c.querySelector(".badge");
    if (b) {
      b.textContent = locked ? "🔒 PREMIUM" : (isFree ? "FREE \u2713" : (featureUnlocked(c.dataset.vid) ? "UNLOCKED \u2713" : "READY"));
      b.classList.toggle("badge-premium", locked);
      b.classList.toggle("badge-free", !locked && (isFree || featureUnlocked(c.dataset.vid)));
    }
    const lab = c.querySelector(".bar-label");
    if (lab) lab.textContent = locked ? "🔒 Premium \u2014 tap to unlock" : "Tap to create";
  });
}
function paintVersionAccess() {
  paintVersionLocks();
  if (!ME) return;
  const m = (location.hash || "").match(/^#\/(v[1-8])$/);
  if (!m) return;
  const v = VERSIONS.find(x => x.id === m[1]);
  if (!v) return;
  const locked = versionLocked(v.id);
  const hasGen = !!document.getElementById("genBtn");
  const hasLock = !!document.querySelector(".version-locked");
  if ((locked && hasGen) || (!locked && hasLock)) renderVersion(v);
}

const app = document.getElementById("app");
let pollTimer = null;

function esc(s) {
  return String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
}

function stopPoll() { if (pollTimer) { clearInterval(pollTimer); pollTimer = null; } }

function renderHome() {
  stopPoll();
  fetch("/api/fizzy/event", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({event: "visit_home"})}).catch(() => {});
  document.title = "TownAI — Create videos with eight AI versions";
  app.innerHTML = `
    <h1 class="home-title">Pick a version. Type anything. Watch it become a video.</h1>
    <p class="home-sub">Every Generate click runs that version's real engine and renders a brand-new MP4 from your prompt.</p>
    <p class="home-sub" style="font-weight:700">🆓 Versions 1–3 free &nbsp;·&nbsp; ⭐ Versions 4–8 Premium</p>
    <div class="grid">
      ${VERSIONS.map(v => `
        <a class="card${versionLocked(v.id) ? " locked" : ""}" data-vid="${v.id}" href="#/${v.id}" style="--acc:${v.acc}" aria-label="Create with ${esc(v.name)} ${esc(v.sub)}">
          <span class="card-media">
            <img src="${v.img}" alt="${esc(v.name)} preview" loading="lazy">
            <span class="badge${versionLocked(v.id) ? " badge-premium" : ((FREE_VERSION_IDS.includes(v.id) || featureUnlocked(v.id)) ? " badge-free" : "")}">${versionLocked(v.id) ? "🔒 PREMIUM" : (FREE_VERSION_IDS.includes(v.id) ? "FREE ✓" : (featureUnlocked(v.id) ? "UNLOCKED ✓" : "READY"))}</span>
            <span class="card-overlay"><strong>${esc(v.name)}</strong> <span class="ov-acc">${esc(v.sub)}</span></span>
          </span>
          <span class="card-body">
            <span class="card-title">${esc(v.name)} · ${esc(v.sub)}</span>
            <span class="card-desc">${esc(v.desc)}</span>
            <span class="bar"><span class="bar-fill"></span><span class="bar-label">${versionLocked(v.id) ? "🔒 Premium — tap to unlock" : "Tap to create"}</span></span>
          </span>
        </a>`).join("")}
    </div>`;
}

function renderVersion(v) {
  stopPoll();
  document.title = `${v.name} · ${v.sub} — TownAI`;
  if (versionLocked(v.id)) {
    app.innerHTML = `
    <a class="back" href="#/">\u2190 All versions</a>
    <div class="vhead">
      <img src="${v.img}" alt="${esc(v.name)} preview">
      <div>
        <h1>${esc(v.name)} <span style="color:var(--mut);font-size:18px;font-weight:600">\u00b7 ${esc(v.sub)}</span></h1>
        <p>${esc(v.long)}</p>
      </div>
    </div>
    <div class="lockbox version-locked">
      <h2>🔒 ${esc(v.name)} \u00b7 ${esc(v.sub)} is Premium</h2>
      <p>Versions 1\u20133 are <b>free for everyone</b>. Versions 4\u20138 are <b>Premium</b> \u2014 and Premium also unlocks longer videos (up to 2.5 minutes) on every version.</p>
      <p>Redeem a <b>premium promo code</b> in Settings to unlock it on this browser, forever:</p>
      <p><a class="btn" href="#/settings">\u2b50 Settings \u2014 redeem a premium code</a></p>
      <p class="hint">No premium code yet? Versions 1\u20133 are free \u2014 or ask the owner for a premium code. Or unlock <b>just this version forever</b> with a <a href="#/shop">Feature Pass</a> in the Shop.</p>
    </div>`;
    return;
  }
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
    <label class="flab">Video length</label>
    <div class="durrow" id="durRow">
      ${[6,10,20,30,60,90,120,150].map(s => `<button type="button" class="chip dur-chip${s===6?" active":""}" data-sec="${s}">${s<=60 ? s+" seconds" : (s===90 ? "90 sec" : (s===120 ? "2 min" : "2.5 min"))}</button>`).join("")}
    </div>
    <p class="hint dur-note" id="durNote">Over 60 seconds is Premium — redeem a premium promo code in Settings. Longer videos take longer to render.</p>
    <div class="genrow">
      <button id="genBtn" class="btn" style="--acc:${v.acc}">🎬 Generate Video</button>
      <p class="hint">Real render — watch the live progress bar below. <span id="genBalance"></span></p>
    </div>
    <div id="status" class="status"><div class="spinner"></div><div class="status-main"><span id="statusText">Queued…</span><div class="render-bar"><div id="renderFill" class="render-fill"></div></div></div><span id="renderPct" class="render-pct">0%</span></div>
    <div id="errbox" class="errbox"></div>
    <div id="result" class="result">
      <video id="vid" controls playsinline preload="metadata"></video><br>
      <a id="dl" class="btn dl" href="#" download="townai-${v.id}.mp4">⬇ Download MP4</a>
    </div>`;

  const promptEl = document.getElementById("prompt");
  const genBtn = document.getElementById("genBtn");
  let selSec = 6;
  const durMaxSec = () => (ME && ME.max_seconds) ? ME.max_seconds : 60;
  const paintDurChips = () => {
    document.querySelectorAll(".dur-chip").forEach(c => {
      const s2 = parseInt(c.dataset.sec, 10);
      c.classList.toggle("locked", s2 > durMaxSec());
      if (s2 > durMaxSec() && selSec === s2) selSec = 6;
      c.classList.toggle("active", s2 === selSec);
    });
    const dn = document.getElementById("durNote");
    if (dn) dn.textContent = durMaxSec() >= 150 ? "Long videos unlocked — up to 2.5 minutes. Longer videos take longer to render." : "Over 60 seconds is Premium — redeem a premium promo code in Settings, or pick Long videos with a Feature Pass in the Shop. Longer videos take longer to render.";
  };
  document.querySelectorAll(".dur-chip").forEach(ch => {
    ch.addEventListener("click", () => {
      const s2 = parseInt(ch.dataset.sec, 10) || 6;
      if (s2 > durMaxSec()) {
        errbox.textContent = "🔒 Videos over 60 seconds are Premium (up to 2.5 minutes). Redeem a premium promo code in Settings, or pick Long videos with a Feature Pass in the Shop.";
        errbox.classList.add("show");
        return;
      }
      selSec = s2;
      paintDurChips();
    });
  });
  paintDurChips();
  const statusEl = document.getElementById("status");
  const statusText = document.getElementById("statusText");
  const renderFill = document.getElementById("renderFill");
  const renderPct = document.getElementById("renderPct");
  const setProgress = (pct, label) => {
    const p = Math.max(0, Math.min(100, Math.round(pct || 0)));
    if (renderFill) renderFill.style.width = p + "%";
    if (renderPct) renderPct.textContent = p + "%";
    if (label && statusText) statusText.textContent = label;
  };
  const errbox = document.getElementById("errbox");
  const resultEl = document.getElementById("result");
  const vid = document.getElementById("vid");
  const dl = document.getElementById("dl");
  refreshCredits().then(() => {
    const gb = document.getElementById("genBalance");
    if (gb && ME) gb.textContent = ME.owner ? "Owner: unlimited." : ("Your balance: " + ME.balance + ".");
    if (typeof paintDurChips === "function") paintDurChips();
  });

  app.querySelectorAll(".examples .chip").forEach(ch => {
    ch.addEventListener("click", () => { promptEl.value = ch.dataset.ex; promptEl.focus(); });
  });

  genBtn.addEventListener("click", async () => {
    const prompt = promptEl.value.trim();
    if (versionLocked(v.id)) {
      errbox.textContent = "🔒 " + v.name + " is Premium. Versions 1\u20133 are free \u2014 redeem a premium promo code in Settings to unlock Versions 4\u20138, or unlock just this version free forever with a Feature Pass in the Shop.";
      errbox.classList.add("show");
      return;
    }
    errbox.classList.remove("show");
    resultEl.classList.remove("show");
    if (!prompt) { promptEl.focus(); return; }
    genBtn.disabled = true;
    statusEl.classList.add("show");
    statusText.textContent = "Sending your prompt to " + v.name + "…";
    setProgress(0);
    let job;
    try {
      const r = await fetch("/api/generate", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ version: v.id, prompt, seconds: selSec })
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
          setProgress(100, "\u2713 Done! Your video is rendered.");
          fizzyLast = {version: v.id, prompt: prompt, job_id: job.job_id};
          const fr = document.getElementById("fizzyFixRow"); if (fr) fr.hidden = false;
          vid.src = st.video_url;
          dl.href = st.video_url;
          resultEl.classList.add("show");
          setTimeout(() => { statusEl.classList.remove("show"); genBtn.disabled = false; resultEl.scrollIntoView({ behavior: "smooth", block: "center" }); }, 900);
        } else if (st.state === "error") {
          stopPoll();
          statusEl.classList.remove("show");
          genBtn.disabled = false;
          errbox.textContent = "⚠ Generation failed:\n" + (st.error || "unknown error");
          errbox.classList.add("show");
        } else {
          const pct = (typeof st.progress === "number") ? st.progress : 0;
          if (st.state === "rendering") {
            if (st.stage === "finishing") setProgress(Math.max(pct, 95), `🎬 ${v.name} nearly done — putting the finishing touches…`);
            else setProgress(pct, `🎬 ${v.name} is rendering… frame ${st.frames_done || 0} / ${st.frames_total || "?"}`);
          } else {
            setProgress(0, "Queued — waiting for the renderer…");
          }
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
    applyCosmetics();
  } catch (e) { return ME; }
  const badge = document.getElementById("creditBadge");
  if (badge && ME) {
    badge.hidden = false;
    badge.textContent = ME.owner ? "⚡ Unlimited" : ("⚡ " + ME.balance + " credits");
    badge.title = ME.owner ? "Owner account — unlimited credits" : "Credits refill to 100 every day";
  }
  paintVersionAccess();
  return ME;
}


function renderShop() {
  stopPoll();
  document.title = "Shop \u00b7 Special Offers \u2014 TownAI";
  const offers = [
    {id: "planfree", img: "assets/shop_planfree.png?v=1", gems: 1, gemColor: "#22c55e", gemLabel: "100 daily", name: "Free Plan", price: "\u20b10", badge: "FREE",
     feats: ["Versions 1-3 free for everyone", "Videos up to 1 minute", "100 credits every day (refill at midnight)", "No payment or code needed - base plan for everyone", "Want more? Bronze (150/day) is in Fizzy's Shop - Silver+ right here"]},
    {id: "silver", img: "assets/shop_silver.png?v=1", gems: 2, gemColor: "#94a3b8", gemLabel: "500 bonus", name: "Silver Plan", price: "\u20b199/mo", badge: "MONTHLY",
     feats: ["Premium for 30 days", "Versions 4-8 unlocked", "Videos up to 2.5 minutes", "💰 500 bonus credits (never expire)", "📅 200 daily credits while plan is active (Free: 100)"]},
    {id: "gold", img: "assets/shop_gold.png?v=1", gems: 4, gemColor: "#f59e0b", gemLabel: "1,000 bonus", name: "Gold Plan", price: "\u20b1199/mo", badge: "⭐ POPULAR",
     feats: ["Premium for 30 days", "Versions 4-8 unlocked", "Videos up to 2.5 minutes", "💰 1,000 bonus credits (never expire)", "🔓 +1 Feature Pass pick - free forever (in Settings)", "📅 400 daily credits while plan is active (Free: 100)"]},
    {id: "diamond", img: "assets/shop_diamond.png?v=1", gems: 5, gemColor: "#22d3ee", gemLabel: "2,000 bonus", name: "Diamond Plan", price: "\u20b1299/mo", badge: "💎 BEST VALUE", featured: true,
     feats: ["Premium for 30 days", "Versions 4-8 unlocked", "Videos up to 2.5 minutes", "💰 2,000 bonus credits (never expire)", "🔓 +2 Feature Pass picks - free forever (in Settings)", "📅 600 daily credits while plan is active (Free: 100)"]},
    {id: "feature", img: "assets/shop_feature.png?v=1", gems: 2, gemColor: "#8b5cf6", gemLabel: "1 feature", name: "Unlock One Feature Pass", price: "\u20b1149", badge: "🔓 YOUR PICK",
     feats: ["Pick ANY ONE feature - free forever, no Premium needed for it", "Choices: Version 4 · 5 · 6 · 7 · 8, or Long Videos (2.5 min)", "Redeem the code in Settings, then choose your feature there", "💰 +100 bonus credits included"]},
    {id: "pack500", img: "assets/shop_pack500.png?v=1", gems: 3, gemColor: "#0ea5e9", gemLabel: "500", name: "Credits Pack 500", price: "\u20b179", badge: "",
     feats: ["500 credits, never expire", "Stack with your daily 100", "Works in every version"]},
    {id: "mega", img: "assets/shop_mega2000.png?v=1", gems: 5, gemColor: "#a855f7", gemLabel: "2,000", name: "MEGA Credits 2,000", price: "\u20b1199", badge: "MEGA VALUE",
     feats: ["2,000 credits, never expire", "Stack with your daily 100", "Best for long videos"]},
    {id: "free", img: "assets/shop_free100.png?v=1", gems: 1, gemColor: "#22c55e", gemLabel: "100 FREE", name: "Free Bonus 100", price: "\u20b10 FREE", badge: "FREE",
     feats: ["+100 credits, never expire", "One per person", "Code: J0HN"]},
  ];
  app.innerHTML = `
    <a class="back" href="#/">\u2190 All versions</a>
    <h1 class="home-title" style="margin-top:12px">🛍\ufe0f TownAI Shop</h1>
    <p class="home-sub">Special offers, just for you. Grab an offer from the owner, get your one-time code, and redeem it in Settings - it activates instantly.</p>
    <div class="panel"><p class="panel-note" id="shopStatus">Checking your Premium status\u2026</p></div>
    <div class="shop-grid">
      ${offers.map(o => `
      <div class="offer-card${o.featured ? " featured" : ""}">
        ${o.badge ? `<span class="offer-badge">${esc(o.badge)}</span>` : ""}
        <img class="offer-img" src="${o.img}" alt="${esc(o.name)} pack picture" loading="lazy">
        <div class="gem-row">${"◆".repeat(o.gems).split("").map(g => `<span class="gem-dot" style="color:${o.gemColor}">${g}</span>`).join("")}<b>${esc(o.gemLabel)}${o.id === "feature" ? " forever" : " credits"}</b></div>
        <h3>${esc(o.name)}</h3>
        <div class="offer-price">${esc(o.price)}</div>
        <div class="offer-price-note">${o.id === "planfree" ? "free for everyone \u00b7 no code needed" : o.id === "free" ? "free for everyone \u00b7 code below" : (o.id === "silver" || o.id === "gold" || o.id === "diamond") ? "monthly plan \u00b7 30 days \u00b7 stacks on renewal" : "one-time payment \u00b7 instant code"}</div>
        <ul>${o.feats.map(f => `<li>\u2713 ${esc(f)}</li>`).join("")}</ul>
        <p class="offer-detail">\u26a1 Instant code &nbsp;\u00b7&nbsp; 🔒 Redeem once per person</p>
        <button type="button" class="btn shop-buy" data-offer="${esc(o.id)}" data-name="${esc(o.name)}">${o.id === "planfree" ? "✓ Your base plan" : o.id === "free" ? "🎁 Get the free code" : (o.id === "silver" || o.id === "gold" || o.id === "diamond") ? "🛍\ufe0f Get this plan" : "🛍\ufe0f Get this offer"}</button>
        <p class="hint">Code from the owner \u00b7 Redeem in <a href="#/settings">Settings</a></p>
      </div>`).join("")}
    </div>
    <div id="shopNote" class="lockbox" hidden></div>`;
  const note = document.getElementById("shopNote");
  document.querySelectorAll(".shop-buy").forEach(btn => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.offer, name = btn.dataset.name;
      if (id === "planfree") {
        note.innerHTML = `<h2>✓ Free Plan</h2><p>You are already on the <b>Free Plan</b> - Versions 1-3 free, videos up to 1 minute, 100 credits every day. No code or payment needed.</p><p>Want more? <b>Bronze</b> (150 credits/day) is purchasable in <a href="#/fizzyshop">Fizzy's Shop</a> with Fizzy Points, and <b>Silver/Gold/Diamond</b> unlock Versions 4-8 right here.</p>`;
      } else if (id === "free") {
        note.innerHTML = `<h2>🎁 Free 100 credits</h2><p>Your code is <b>J0HN</b> (+100 credits, works once per person).</p><p><a class="btn" href="#/settings">\u2b50 Redeem it in Settings now</a></p>`;
      } else if (id === "feature") {
        note.innerHTML = `<h2>🔓 Unlock One Feature Pass</h2><p>Message / pay the owner first - he will send you a one-time Feature Pass code. Then redeem it in Settings and <b>pick your one feature</b>: Version 4, 5, 6, 7, 8, or Long Videos (up to 2.5 min).</p><p>That feature stays <b>free forever</b> for you - no Premium pass needed for it.</p><p><a class="btn" href="#/settings">\u2b50 Go to Settings to redeem + pick</a></p>`;
      } else {
        note.innerHTML = `<h2>🛍\ufe0f ${esc(name)}</h2><p>To get <b>${esc(name)}</b>: message / pay the owner first - he will send you a one-time code for it.</p><p>Then redeem that code in Settings - your offer activates instantly.</p><p><a class="btn" href="#/settings">\u2b50 Go to Settings to redeem</a></p>`;
      }
      note.hidden = false;
      note.scrollIntoView({behavior: "smooth", block: "center"});
    });
  });
  refreshCredits().then(() => {
    const el = document.getElementById("shopStatus"); if (!el || !ME) return;
    if (ME.owner) el.innerHTML = "👑 You are the <b>owner</b> - Premium is always on for you. Hand shop codes to buyers below.";
    else if (ME.premium && !ME.premium_permanent && ME.premium_until) el.innerHTML = "\u2b50 <b>" + (ME.plan ? PLAN_LABELS[ME.plan] + " plan active until " : "Premium active until ") + new Date(ME.premium_until * 1000).toLocaleString() + "</b> · Wallet: <b><span class='gem-ico'>◆</span> " + ME.balance + " gems</b> (your credits). Stack another pass any time!";
    else if (ME.premium) el.innerHTML = "\u2b50 <b>Premium lifetime active</b> · Wallet: <b><span class='gem-ico'>◆</span> " + ME.balance + " gems</b> (your credits).";
    else el.innerHTML = "Premium is <b>not active</b> yet - Versions 1\u20133 are free, grab a pass below to unlock 4\u20138. Wallet: <b><span class='gem-ico'>◆</span> " + ME.balance + " gems</b> (your credits)." + (ME.features && ME.features.length ? " 🔓 Free forever for you: <b>" + esc(featureNames(ME.features)) + "</b>." : "");
  });
}

function fizzyConfetti() {
  const pieces = ["🎈", "✨", "🎉", "💎", "🌈", "👑"];
  for (let i = 0; i < 26; i++) {
    const s = document.createElement("span");
    s.className = "confetti-piece";
    s.textContent = pieces[i % pieces.length];
    s.style.left = (Math.random() * 96) + "vw";
    s.style.animationDelay = (Math.random() * 0.7) + "s";
    s.style.fontSize = (20 + Math.random() * 18) + "px";
    document.body.appendChild(s);
    setTimeout(() => s.remove(), 4200);
  }
}
function drawFizzyShop(j) {
  app.innerHTML = `
    <a class="back" href="#/">← All versions</a>
    <h1 class="home-title" style="margin-top:12px">🎈 Fizzy's Shop</h1>
    <p class="home-sub">Fizzy's fun-event corner! Finish the <b>5 daily quests</b> to earn <b>✨ Fizzy Points</b>, then spend them here on fun stuff for Fizzy. No credits, no Premium, no power-ups in this shop - just for fun, so the real game economy stays safe.</p>
    <div class="panel"><h2>✨ Your Fizzy Points: <span class="fizzy-points">${j.points}</span></h2>
      <p class="panel-note">New quests every day at midnight (Manila). Points never expire, and they can only buy fun cosmetics here - they can't buy credits or Premium.</p></div>
    <div class="panel bronze-panel">
      <div class="bronze-icon">🥉</div>
      <div class="bronze-body">
        <h2>Bronze Plan <span class="offer-badge bronze-badge">200 ✨ PTS · 30 DAYS</span></h2>
        <p class="panel-note"><b>Buy Bronze here with Fizzy Points — active for 30 days, renew anytime (days stack).</b> Perks: <b>150 credits every day</b> (Free Plan: 100), a 🥉 Bronze flair by your username in Settings, and it stays active even when a monthly plan expires.</p>
        <p class="panel-note"><b>The catch:</b> Bronze still has no Versions 4–8 — those are Premium (Silver/Gold/Diamond in the main <a href="#/shop">Shop</a>).</p>
        ${j.bronze ? (j.points >= j.bronze_cost ? `<button type="button" class="btn bronze-buy">Renew Bronze · ${j.bronze_cost} ✨ pts (+30 days)</button>` : `<button type="button" class="btn bronze-buy" disabled>Renew needs ${j.bronze_cost} ✨ pts</button>`) : (j.points >= j.bronze_cost ? `<button type="button" class="btn bronze-buy">Buy Bronze · ${j.bronze_cost} ✨ pts (30 days)</button>` : `<button type="button" class="btn bronze-buy" disabled>Need ${j.bronze_cost} ✨ pts (earn them from quests)</button>`)}
        <p class="hint">${j.bronze ? "🥉 Bronze active until <b>" + new Date(j.bronze_until * 1000).toLocaleDateString() + "</b>: refill <b>150 credits/day</b> (Free Plan: 100)." : "Not Bronze yet? You are on the <b>Free Plan</b> (100 credits/day, Versions 1–3) — see it in the main <a href=\"#/shop\">Shop</a>."}</p>
      </div>
    </div>
    <h2 class="shop-h">📋 Today's 5 Daily Quests</h2>
    <div class="quest-grid">
      ${j.quests.map(q => `<div class="quest-card${q.claimed ? " done" : ""}">
        <div class="quest-title">${esc(q.title)}</div>
        <div class="quest-bar"><div class="quest-fill" style="width:${Math.min(100, q.target ? (q.progress / q.target) * 100 : 0)}%"></div></div>
        <div class="quest-meta">${q.claimed ? "✓ Done! +" + q.reward + " pts earned" : Math.min(q.progress, q.target) + " / " + q.target + " · reward +" + q.reward + " pts"}</div>
      </div>`).join("")}
    </div>
    <h2 class="shop-h">🛍️ Fizzy's Fun Items <span class="hint">(cosmetics only - nothing that wins the game)</span></h2>
    <div class="shop-grid">
      ${j.items.map(it => `<div class="offer-card fizzy-item">
        <div class="fizzy-item-icon">${it.icon}</div>
        <h3>${esc(it.name)}</h3>
        <p class="fizzy-item-desc">${esc(it.desc)}</p>
        <div class="offer-price">✨ ${it.cost} pts</div>
        ${it.owned ? `<button type="button" class="btn fizzy-buy" data-item="${esc(it.id)}">✓ Owned - tap to equip</button>` : (j.points >= it.cost ? `<button type="button" class="btn fizzy-buy" data-item="${esc(it.id)}">Buy for ${it.cost} pts</button>` : `<button type="button" class="btn fizzy-buy" data-item="${esc(it.id)}" disabled>Need ${it.cost} pts</button>`)}
      </div>`).join("")}
    </div>
    <div id="fizzyShopMsg" class="promo-msg"></div>`;
  document.querySelectorAll(".fizzy-buy").forEach(btn => {
    btn.addEventListener("click", async () => {
      const msg = document.getElementById("fizzyShopMsg");
      msg.textContent = "Buying…"; msg.className = "promo-msg";
      try {
        const r = await fetch("/api/fizzy/buy", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({item: btn.dataset.item})});
        const nj = await r.json();
        if (!r.ok) throw new Error(nj.error || "Could not buy that");
        await refreshCredits();
        applyCosmetics();
        drawFizzyShop(nj);
        const m2 = document.getElementById("fizzyShopMsg");
        if (m2) { m2.textContent = "🎉 Got it! Check Fizzy's new look in the chat (bottom-right)."; m2.className = "promo-msg ok"; }
      } catch (err) {
        msg.textContent = "⚠ " + err.message;
        msg.classList.add("bad");
      }
    });
  });
  document.querySelectorAll(".bronze-buy").forEach(btn => {
    btn.addEventListener("click", async () => {
      const msg = document.getElementById("fizzyShopMsg");
      msg.textContent = "Buying Bronze…"; msg.className = "promo-msg";
      try {
        const r = await fetch("/api/fizzy/buy", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({item: "bronze_plan"})});
        const nj = await r.json();
        if (!r.ok) throw new Error(nj.error || "Could not buy Bronze");
        await refreshCredits();
        applyCosmetics();
        drawFizzyShop(nj);
        const m2 = document.getElementById("fizzyShopMsg");
        if (m2) { m2.textContent = "🥉 Bronze active for 30 days! You now refill 150 credits every day (renew anytime - days stack). Flair shows in Settings."; m2.className = "promo-msg ok"; }
      } catch (err) {
        msg.textContent = "⚠ " + err.message;
        msg.classList.add("bad");
      }
    });
  });
  if (j.cosmetics && j.cosmetics.theme === "party") fizzyConfetti();
}
function renderFizzyShop() {
  stopPoll();
  document.title = "Fizzy's Shop · Daily Quests — TownAI";
  app.innerHTML = `<a class="back" href="#/">← All versions</a><h1 class="home-title" style="margin-top:12px">🎈 Fizzy's Shop</h1><p class="home-sub">Loading today's quests…</p>`;
  (async () => {
    try {
      const r = await fetch("/api/fizzy/event", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({event: "visit_shop"})});
      const j = await r.json();
      if (!r.ok) throw new Error(j.error || "Could not load Fizzy's Shop");
      drawFizzyShop(j);
    } catch (e) {
      app.innerHTML = `<a class="back" href="#/">← All versions</a><div class="panel"><p class="panel-note">⚠ ${esc(e.message)}</p></div>`;
    }
  })();
}

function renderSettings() {
  stopPoll();
  fetch("/api/fizzy/event", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({event: "visit_settings"})}).catch(() => {});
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
      <h2>👤 Your username</h2>
      <p class="panel-note" id="userNameLine">…</p>
      <form id="usernameForm" class="promo-form" hidden>
        <input id="newUsername" placeholder="Choose a username" autocomplete="off" maxlength="20" required>
        <button class="btn" type="submit">Set username</button>
      </form>
      <div id="usernameMsg" class="promo-msg"></div>
      <p class="panel-note">3–20 letters, numbers or underscores, starting with a letter. No bad words or impersonation names (admin, staff, owner…) — abusive usernames get banned, and a banned name can never be used again.</p>
    </div>
    <div class="panel">
      <h2>🎁 Redeem a promo code</h2>
      <p class="panel-note">Promo codes add bonus credits that never expire. Each code can be redeemed once per person.</p>
      <p id="premStatus" class="hint"></p>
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
    <div class="panel">
      <h2>🔓 Feature Pass - pick one, free forever</h2>
      <p class="panel-note" id="featStatus">…</p>
      <form id="featureForm" class="promo-form">
        <select id="featurePick">
          <option value="v4">Version 4</option>
          <option value="v5">Version 5</option>
          <option value="v6">Version 6</option>
          <option value="v7">Version 7</option>
          <option value="v8">Version 8</option>
          <option value="long">Long videos (up to 2.5 min)</option>
        </select>
        <button class="btn" type="submit">Unlock it forever</button>
      </form>
      <div id="featureMsg" class="promo-msg"></div>
      <p class="panel-note">Get the <b>Unlock One Feature Pass</b> in the <a href="#/shop">Shop</a>, redeem its code above, then pick your ONE feature here. It stays free for you forever - no Premium pass needed for that feature. (The normal per-video credit cost still applies, like every other version.)</p>
    </div>
    <div class="panel" id="usersPanel" hidden>
      <h2>👥 Users &amp; bans (owner)</h2>
      <p class="panel-note">Everyone who signed up with a one-time code, with the username they chose. <b>Ban</b> kicks a user off the site immediately (their username can never be registered again). <b>Unban</b> lets them back in. One account per person/device is enforced - a second signup on the same browser is blocked. 🌐 flags accounts from the same network (possible second account in another browser). <b>Reset device</b> allows a new account on that device (e.g. family sharing one browser).</p>
      <button id="usersBtn" class="btn" type="button">Refresh user list</button>
      <div id="usersList"></div>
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
    if (bd && ME && !ME.owner) bd.innerHTML = "Daily credits: <b>" + ME.daily + "</b> every day · Daily left: <b>" + ME.daily_balance + "</b> · Promo credits (never expire): <b>" + ME.promo_balance + "</b>";
    { const ps = document.getElementById("premStatus"); if (ps && ME) { ps.innerHTML = ME.premium ? "⭐ <b>Premium active</b> — Versions 4–8 unlocked, plus videos up to 2.5 minutes." : "Premium is <b>not active</b> — Versions 1–3 are free. Redeem a <b>premium promo code</b> below to unlock Versions 4–8 and videos from 1.2 to 2.5 minutes."; if (!ME.premium && ME.features && ME.features.length) ps.innerHTML += "<br>🔓 Free forever for you: <b>" + esc(featureNames(ME.features)) + "</b> (your Feature Pass picks)."; } }
    { const psx = document.getElementById("premStatus"); if (psx && ME && ME.premium && !ME.premium_permanent && ME.premium_until) psx.innerHTML = "\u2b50 <b>" + (ME.plan ? PLAN_LABELS[ME.plan] + " plan active until " : "Premium active until ") + new Date(ME.premium_until * 1000).toLocaleString() + "</b> \u2014 Versions 4\u20138 unlocked, plus videos up to 2.5 minutes." + (ME.plan ? " (monthly plan)" : " (temporary pass)"); }
    { const fs = document.getElementById("featStatus"); const ff = document.getElementById("featureForm"); if (fs && ME) { if (ME.owner) fs.innerHTML = "👑 Owner — <b>every feature is already unlocked</b> for you."; else if (ME.feature_slots > 0) fs.innerHTML = "🎉 You have <b>" + ME.feature_slots + " Feature Pass pick(s)</b> waiting — choose one below!"; else if (ME.features && ME.features.length) fs.innerHTML = "🔓 Free forever for you: <b>" + esc(featureNames(ME.features)) + "</b>." + (ME.premium ? "" : " Everything else Premium stays locked."); else fs.innerHTML = 'No feature unlocked yet — get a Feature Pass in the <a href="#/shop">Shop</a>, redeem its code above, then pick your one feature here.'; } if (ff && ME) { const _dis = ME.owner || !(ME.feature_slots > 0); ff.querySelector("select").disabled = _dis; ff.querySelector("button[type=submit]").disabled = _dis; ff.querySelectorAll("option").forEach(op => { op.disabled = (ME.features || []).includes(op.value); }); } }
    { const ul = document.getElementById("userNameLine"); const uf = document.getElementById("usernameForm");
      if (ul && ME) {
        if (ME.owner) ul.innerHTML = "You are signed in as the <b>owner</b> — no username needed.";
        else if (ME.username) ul.innerHTML = "You are <b>" + esc(ME.username) + "</b>" + flairHtml() + " — this name is tied to your account forever and cannot be changed. Keep it clean: abuse = ban.";
        else ul.textContent = "You signed up before usernames were required — pick one now so the owner can identify your account:";
      }
      if (uf && ME) uf.hidden = !!(ME.owner || ME.username); }
  };
  refreshCredits().then(() => {
    showBalance();
    if (ME && ME.owner) { const sp = document.getElementById("sysPanel"); if (sp) sp.hidden = false; const up = document.getElementById("usersPanel"); if (up) up.hidden = false; loadUsers(); }
  });
  const loadUsers = async () => {
    const list = document.getElementById("usersList"); if (!list) return;
    try {
      const r = await fetch("/api/admin/users"); const j = await r.json();
      if (!r.ok) throw new Error(j.error || "Could not load users");
      const rows = (j.users || []).map(x => {
        const when = x.created ? new Date(x.created * 1000).toLocaleDateString() : "-";
        const name = x.username ? esc(x.username) : "<i>(no username yet)</i>";
        const btn = x.banned
          ? `<button type="button" class="btn btn-ghost user-ban-btn" data-ident="${esc(x.identity)}" data-ban="0">Unban</button>`
          : `<button type="button" class="btn btn-ghost user-ban-btn" data-ident="${esc(x.identity)}" data-ban="1">⛔ Ban</button>`;
        const sameNet = x.same_network_as ? ` <span class="hint">🌐 same network as <b>${esc(x.same_network_as)}</b> - possible 2nd account</span>` : "";
        const devBtn = x.device_linked ? `<button type="button" class="btn btn-ghost user-dev-btn" data-ident="${esc(x.identity)}" title="Unlink this device so a new account can be made on that browser">Reset device</button>` : "";
        return `<div class="user-row"><span><b>${name}</b>${x.premium ? " ⭐" : ""}${x.banned ? " ⛔ <b>banned</b>" : ""} <span class="hint">id ${esc(x.identity.slice(0, 8))} · joined ${when} · ${x.balance} credits</span>${sameNet}</span><span class="user-btns">${devBtn}${btn}</span></div>`;
      }).join("");
      list.innerHTML = rows || "<p class=\"hint\">No users yet.</p>";
    } catch (err) { list.innerHTML = "<p class=\"hint\">⚠ " + esc(err.message) + "</p>"; }
  };
  const usersBtn = document.getElementById("usersBtn");
  if (usersBtn) usersBtn.addEventListener("click", loadUsers);
  const usersListEl = document.getElementById("usersList");
  if (usersListEl) usersListEl.addEventListener("click", async (e) => {
    const db = e.target.closest(".user-dev-btn");
    if (db) {
      db.disabled = true;
      try {
        const r = await fetch("/api/admin/unlink-device", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({identity: db.dataset.ident})});
        const j = await r.json(); if (!r.ok) throw new Error(j.error || "Failed");
        await loadUsers();
      } catch (err) { alert("⚠ " + err.message); db.disabled = false; }
      return;
    }
    const b = e.target.closest(".user-ban-btn"); if (!b) return;
    const ban = b.dataset.ban === "1"; b.disabled = true;
    try {
      const r = await fetch(ban ? "/api/admin/ban" : "/api/admin/unban", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({identity: b.dataset.ident})});
      const j = await r.json(); if (!r.ok) throw new Error(j.error || "Failed");
      await loadUsers();
    } catch (err) { alert("⚠ " + err.message); b.disabled = false; }
  });
  const usernameForm = document.getElementById("usernameForm");
  if (usernameForm) usernameForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const inp = document.getElementById("newUsername"); const msg = document.getElementById("usernameMsg");
    msg.textContent = "Saving…"; msg.className = "promo-msg";
    try {
      const r = await fetch("/api/set-username", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({username: inp.value.trim()})});
      const j = await r.json(); if (!r.ok) throw new Error(j.error || "Could not save username");
      msg.textContent = "👍 You are " + j.username + "!";
      msg.classList.add("ok"); inp.value = "";
      await refreshCredits(); showBalance();
    } catch (err) { msg.textContent = "⚠ " + err.message; msg.classList.add("bad"); }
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
      msg.textContent = `🎉 +${j.amount} credits added!${j.premium ? " ⭐ Premium unlocked — Versions 4–8 + up to 2.5-minute videos!" : ""}${j.kind === "plan" ? " ⭐ Monthly plan activated - Versions 4-8 + up to 2.5-minute videos for 30 days! Now " + j.daily + " credits every day!" : ""}${j.kind === "feature" ? " 🔓 Feature Pass redeemed — pick your free-forever feature below!" : ""} New balance today: ${j.balance}`;
      msg.classList.add("ok");
      codeEl.value = "";
      await refreshCredits();
      showBalance();
    } catch (err) {
      msg.textContent = "⚠ " + err.message;
      msg.classList.add("bad");
    }
  });
  document.getElementById("featureForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const feat = document.getElementById("featurePick").value;
    const msg = document.getElementById("featureMsg");
    msg.textContent = "Unlocking…"; msg.className = "promo-msg";
    try {
      const r = await fetch("/api/unlock-feature", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({feature: feat})});
      const j = await r.json();
      if (!r.ok) throw new Error(j.error || "Could not unlock feature");
      msg.textContent = "🔓 " + (FEATURE_LABELS[feat] || feat) + " is now FREE FOREVER for you - no Premium pass needed for it! 🎉";
      msg.classList.add("ok");
      await refreshCredits();
      showBalance();
      paintVersionLocks();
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
  const composerInput = document.getElementById("fizzyInput");
  const syncComposer = () => {
    composerInput.style.height = "auto";
    composerInput.style.height = Math.min(composerInput.scrollHeight, 120) + "px";
  };
  composerInput.addEventListener("input", syncComposer);
  composerInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); document.getElementById("fizzyForm").requestSubmit(); }
  });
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
    inp.style.height = "auto";
    const ctx = fizzyLast || {};
    const typing = document.createElement("div");
    typing.className = "fizzy-msg fizzy";
    typing.innerHTML = '<img src="assets/fizzy.png" alt=""><div class="fizzy-bubble fizzy-typing"><span></span><span></span><span></span></div>';
    const msgsBox = document.getElementById("fizzyMsgs");
    msgsBox.appendChild(typing); msgsBox.scrollTop = msgsBox.scrollHeight;
    const stopTyping = () => typing.remove();
    try {
      const r = await fetch("/api/chat", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({message: text, version: ctx.version || "", prompt: ctx.revised || ctx.prompt || ""})});
      const j = await r.json();
      if (!r.ok) throw new Error(j.error || "Fizzy couldn't reply");
      stopTyping();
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
    } catch (err) { stopTyping(); fizzyMsg("⚠ " + err.message); }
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
  if (h === "#/shop") return renderShop();
  if (h === "#/fizzyshop") return renderFizzyShop();
  if (h === "#/settings") return renderSettings();
  const m = h.match(/^#\/(v[1-8])$/);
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
