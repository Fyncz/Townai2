"""TownAI adapter — Version 7 (Minecraft style: voxel jungle + blocky Steve).

Built from Minecraft-clone research: procedural 16x16 canvas pixel textures,
a face-culled voxel mesher with vanilla directional shading (top 100%,
front/back 80%, sides 60%, bottom 50%), square sun, flat blocky clouds,
and tall 2x2 jungle trees with hanging vines. Steve follows the real skin
layout: 8px head with hair/eyes/nose/beard, cyan shirt (sleeves + untucked
front), indigo pants, grey shoes, 4px arms. Driven headlessly with
Playwright/Chromium, frames stepped in 1/24s increments and encoded to MP4.

  python3 v7_gen.py <job_dir> "<prompt>"
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import parse_prompt

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "v7assets")
DUR, FPS = 6.0, 24
try:
    import os as _os_dur
    DUR = float(_os_dur.environ.get("TOWNAI_DUR", DUR))
except Exception:
    pass


def _find_chromium():
    import glob as _glob
    cands = ["/opt/playwright/browsers/chromium-1243/chrome-linux64/chrome"]
    for pat in ("/ms-playwright/chromium-*/chrome-linux64/chrome",
                "/opt/playwright/browsers/chromium-*/chrome-linux64/chrome",
                os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome"),
                "/root/.cache/ms-playwright/chromium-*/chrome-linux64/chrome"):
        cands += sorted(_glob.glob(pat))
    for c in cands:
        if os.path.exists(c):
            return c
    return ""


CHROMIUM = _find_chromium()

PAGE = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
html,body{margin:0;height:100%;overflow:hidden;background:#000}
canvas{display:block}
#cap{position:fixed;left:0;right:0;bottom:5%;width:100%;text-align:center;pointer-events:none;
  font-family:"Courier New",monospace;font-weight:900;font-size:34px;letter-spacing:2px;color:#fff;
  text-shadow:3px 3px 0 rgba(0,0,0,.55)}
</style>
<script type="importmap">
{"imports":{"three":"./vendor/three/build/three.module.js","three/addons/":"./vendor/three/examples/jsm/"}}
</script></head><body>
<div id="cap"></div>
<script type="module">
import * as THREE from 'three';
const CFG = window.__CFG || {};
const NIGHT = !!CFG.night;
const VILLAGE = CFG.scene === 'village';
const renderer = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:true});
renderer.setPixelRatio(1); renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.NoToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(NIGHT ? 0x0a0e24 : 0x78a7ff);
scene.fog = new THREE.Fog(NIGHT ? 0x0a0e24 : 0x9fc6ff, 20, 60);
scene.add(new THREE.HemisphereLight(NIGHT ? 0x33406e : 0xdfefff, NIGHT ? 0x1c2a18 : 0x5a7a3a, NIGHT ? 0.55 : 0.95));
const sun = new THREE.DirectionalLight(NIGHT ? 0x8fa8ff : 0xfff2d8, NIGHT ? 0.5 : 1.55);
sun.position.set(9, 17, 7); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -20; sun.shadow.camera.right = 20;
sun.shadow.camera.top = 20; sun.shadow.camera.bottom = -20;
sun.shadow.camera.far = 60; sun.shadow.bias = -0.0006;
scene.add(sun);

// ---------- seeded rand ----------
function mulberry(seed){ return function(){ seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const R = mulberry(1337);
function hash2(x, z){ let h = Math.sin(x * 127.1 + z * 311.7) * 43758.5453; return h - Math.floor(h); }

// ---------- procedural 16x16 block texture atlas ----------
const TILES = {GRASS_TOP:0, GRASS_SIDE:1, DIRT:2, LOG_SIDE:3, LOG_TOP:4, LEAVES:5, MELON_SIDE:6, MELON_TOP:7, STONE:8, PLANKS:9, SAND:10, FARMLAND:11, COBBLE:12, OAKPLANK:13, HAY_SIDE:14, HAY_TOP:15};
const NTILES = 16;
function pick(r, arr){ return arr[Math.floor(r() * arr.length)]; }
function noiseTile(r, palette, speckDark, speckLight){
  const c = document.createElement('canvas'); c.width = 16; c.height = 16;
  const x = c.getContext('2d');
  for (let j = 0; j < 16; j++) for (let i = 0; i < 16; i++){
    let col = pick(r, palette);
    const v = r(); if (v < 0.07) col = speckDark; else if (v > 0.93) col = speckLight;
    x.fillStyle = col; x.fillRect(i, j, 1, 1);
  }
  return c;
}
function drawDirt(x, r){
  x.drawImage(noiseTile(r, ['#8a5f3c','#7d5636','#96693f','#855c39'], '#5f4128', '#a87c50'), 0, 0);
}
const tileCanvases = [];
{ // GRASS_TOP (jungle grass #59C93C family)
  const r = mulberry(11);
  tileCanvases[TILES.GRASS_TOP] = noiseTile(r, ['#59c93c','#52bd36','#61d144','#4eb233','#57c239'], '#3f9428', '#79dd5c');
}
{ // GRASS_SIDE
  const r = mulberry(22);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  drawDirt(x, r);
  for (let i = 0; i < 16; i++){
    const depth = 3 + Math.floor(r() * 3);
    for (let j = 0; j < depth; j++){
      x.fillStyle = pick(r, ['#59c93c','#52bd36','#61d144']);
      x.fillRect(i, j, 1, 1);
    }
    x.fillStyle = '#3f9428'; x.fillRect(i, depth, 1, 1);
  }
  tileCanvases[TILES.GRASS_SIDE] = c;
}
{ const r = mulberry(33); const c = document.createElement('canvas'); c.width = 16; c.height = 16; drawDirt(c.getContext('2d'), r); tileCanvases[TILES.DIRT] = c; }
{ // LOG_SIDE jungle wood: pale brown vertical bark stripes
  const r = mulberry(44);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  const cols = ['#8a6f4a','#7a6242','#97805a','#6d5638','#867052'];
  for (let i = 0; i < 16; i++){ x.fillStyle = pick(r, cols); x.fillRect(i, 0, 1, 16); }
  for (let n = 0; n < 26; n++){ x.fillStyle = pick(r, ['#4e3b26','#937c55']); x.fillRect(Math.floor(r()*16), Math.floor(r()*16), 1, 1 + Math.floor(r()*3)); }
  tileCanvases[TILES.LOG_SIDE] = c;
}
{ // LOG_TOP rings
  const r = mulberry(55);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  x.fillStyle = '#5d4830'; x.fillRect(0, 0, 16, 16);
  const ring = (m, col) => { x.fillStyle = col; x.fillRect(m, m, 16 - 2*m, 16 - 2*m); };
  ring(1, '#b09a6a'); ring(2, '#8a7648'); ring(3, '#b8a373'); ring(4, '#97805a'); ring(5, '#b09a6a'); ring(6, '#8a7648'); ring(7, '#6d5638');
  for (let n = 0; n < 14; n++){ x.fillStyle = '#4e3b26'; x.fillRect(Math.floor(r()*16), Math.floor(r()*16), 1, 1); }
  tileCanvases[TILES.LOG_TOP] = c;
}
{ // LEAVES with cutout holes
  const r = mulberry(66);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  x.clearRect(0, 0, 16, 16);
  for (let j = 0; j < 16; j++) for (let i = 0; i < 16; i++){
    if (r() < 0.08) continue;
    x.fillStyle = pick(r, ['#1d7105','#256b14','#2f7d1e','#174f08','#35931f']);
    x.fillRect(i, j, 1, 1);
  }
  tileCanvases[TILES.LEAVES] = c;
}
{ // MELON_SIDE vertical stripes
  const r = mulberry(77);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  let i = 0;
  while (i < 16){ const w = 2 + Math.floor(r()*3); const col = pick(r, ['#7fb02a','#67951d','#8cbc34']); x.fillStyle = col; x.fillRect(i, 0, w, 16); i += w; }
  for (let n = 0; n < 20; n++){ x.fillStyle = '#557d18'; x.fillRect(Math.floor(r()*16), Math.floor(r()*16), 1, 2); }
  tileCanvases[TILES.MELON_SIDE] = c;
}
{ // MELON_TOP radial stripes
  const r = mulberry(88);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  x.fillStyle = '#7fb02a'; x.fillRect(0, 0, 16, 16);
  x.fillStyle = '#67951d';
  for (const [lx, ly, w, h] of [[0,7,16,2],[7,0,2,16],[3,3,2,2],[11,3,2,2],[3,11,2,2],[11,11,2,2]]){ x.fillRect(lx, ly, w, h); }
  for (let n = 0; n < 12; n++){ x.fillStyle = '#8cbc34'; x.fillRect(Math.floor(r()*16), Math.floor(r()*16), 1, 1); }
  tileCanvases[TILES.MELON_TOP] = c;
}
{ const r = mulberry(99); tileCanvases[TILES.STONE] = noiseTile(r, ['#7d7d7d','#747474','#858585','#6e6e6e'], '#5a5a5a', '#9a9a9a'); }
{ // PLANKS (jungle planks)
  const r = mulberry(111);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  for (let row = 0; row < 4; row++){
    x.fillStyle = pick(r, ['#a07c4f','#96744a','#aa8658']);
    x.fillRect(0, row*4, 16, 4);
    x.fillStyle = '#6d5638'; x.fillRect(0, row*4 + 3, 16, 1);
    const joint = Math.floor(r() * 12);
    x.fillRect(joint, row*4, 1, 3);
    for (let n = 0; n < 5; n++){ x.fillStyle = '#8a6a44'; x.fillRect(Math.floor(r()*16), row*4 + Math.floor(r()*3), 2, 1); }
  }
  tileCanvases[TILES.PLANKS] = c;
}
{ const r = mulberry(122); tileCanvases[TILES.SAND] = noiseTile(r, ['#dcd29a','#d5ca8f','#e3daa8','#cfc186'], '#b8ab72', '#efe6bb'); }

{ // FARMLAND furrows
  const r = mulberry(201);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  x.fillStyle = '#5d4128'; x.fillRect(0, 0, 16, 16);
  for (let row = 0; row < 4; row++){ x.fillStyle = '#4a3220'; x.fillRect(0, row*4+2, 16, 2); x.fillStyle = '#6d4c30'; x.fillRect(0, row*4, 16, 1); }
  for (let n = 0; n < 16; n++){ x.fillStyle = pick(r, ['#77552f','#3d2a18']); x.fillRect(Math.floor(r()*16), Math.floor(r()*16), 2, 1); }
  tileCanvases[TILES.FARMLAND] = c;
}
{ // COBBLESTONE cells
  const r = mulberry(202);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  x.fillStyle = '#555555'; x.fillRect(0, 0, 16, 16);
  for (let cy = 0; cy < 4; cy++) for (let cx = 0; cx < 4; cx++){
    const ox = cx*4 + (cy % 2 ? 1 : 0), oy = cy*4;
    x.fillStyle = pick(r, ['#8a8a8a','#828282','#939393','#7a7a7a']);
    x.fillRect(ox % 16, oy, 3, 3);
    x.fillStyle = '#a8a8a8'; x.fillRect(ox % 16, oy, 3, 1);
  }
  for (let n = 0; n < 10; n++){ x.fillStyle = '#6a6a6a'; x.fillRect(Math.floor(r()*16), Math.floor(r()*16), 1, 1); }
  tileCanvases[TILES.COBBLE] = c;
}
{ // OAK PLANKS (lighter plains-village wood)
  const r = mulberry(203);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  for (let row = 0; row < 4; row++){
    x.fillStyle = pick(r, ['#b08d55','#a6824e','#ba9963']); x.fillRect(0, row*4, 16, 4);
    x.fillStyle = '#7d6238'; x.fillRect(0, row*4 + 3, 16, 1);
    const joint = Math.floor(r() * 12); x.fillRect(joint, row*4, 1, 3);
    for (let n = 0; n < 4; n++){ x.fillStyle = '#96754a'; x.fillRect(Math.floor(r()*16), row*4 + Math.floor(r()*3), 2, 1); }
  }
  tileCanvases[TILES.OAKPLANK] = c;
}
{ // HAY side (banded straw)
  const r = mulberry(204);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  x.fillStyle = '#d9b84a'; x.fillRect(0, 0, 16, 16);
  for (let n = 0; n < 40; n++){ x.fillStyle = pick(r, ['#c9a53e','#e8ca64','#b89434']); x.fillRect(Math.floor(r()*16), Math.floor(r()*16), 3, 1); }
  x.fillStyle = '#8a6a2a'; x.fillRect(7, 0, 2, 16);
  tileCanvases[TILES.HAY_SIDE] = c;
}
{ // HAY top (spiral-ish rings)
  const r = mulberry(205);
  const c = document.createElement('canvas'); c.width = 16; c.height = 16; const x = c.getContext('2d');
  x.fillStyle = '#c9a53e'; x.fillRect(0, 0, 16, 16);
  for (const [m, col] of [[1,'#e8ca64'],[3,'#d9b84a'],[5,'#e8ca64'],[7,'#c9a53e']]){
    x.fillStyle = col; x.fillRect(m, m, 16-2*m, 16-2*m);
  }
  for (let n = 0; n < 14; n++){ x.fillStyle = '#b89434'; x.fillRect(Math.floor(r()*16), Math.floor(r()*16), 2, 1); }
  tileCanvases[TILES.HAY_TOP] = c;
}
const atlas = document.createElement('canvas'); atlas.width = 256; atlas.height = 16;
{ const ax = atlas.getContext('2d'); ax.clearRect(0, 0, 256, 16);
  tileCanvases.forEach((cv, i) => { if (cv) ax.drawImage(cv, i * 16, 0); }); }
const atlasTex = new THREE.CanvasTexture(atlas);
atlasTex.magFilter = THREE.NearestFilter; atlasTex.minFilter = THREE.NearestMipmapLinearFilter;
atlasTex.colorSpace = THREE.SRGBColorSpace;

// ---------- voxel world ----------
const GRASS = 1, DIRT = 2, LOG = 3, LEAVES = 4, MELON = 5, STONE = 6, PLANKS = 7, SAND = 8, FARMLAND = 9, COBBLE = 10, OAKPLANK = 11, HAY = 12;
const world = new Map();
const wk = (x, y, z) => x + ',' + y + ',' + z;
function setB(x, y, z, t){ world.set(wk(x, y, z), t); }
function getB(x, y, z){ return world.get(wk(x, y, z)) || 0; }
function topHeight(x, z){
  let h = 0;
  const r = hash2(x, z);
  if (z < -5 && r < 0.3) h = 1;
  if (Math.abs(x) > 9 && r < 0.35) h = 1;
  if (z > 7) h = -1;
  if (z > 10) h = -2;
  if (!VILLAGE && x >= 6 && x <= 9 && z >= 3 && z <= 5) h = -1; // pond dip
  return h;
}
const vines = [], cocoas = [];
function jungleTree(x, z, height, mega){
  const gy = topHeight(x, z) + 1;
  const trunkXZ = mega ? [[x,z],[x+1,z],[x,z+1],[x+1,z+1]] : [[x,z]];
  for (let y = gy; y < gy + height; y++) for (const [tx, tz] of trunkXZ) setB(tx, y, tz, LOG);
  // branches (mega trees): diagonal log steps near the crown
  if (mega){
    const dirs = [[1,0],[-1,0],[0,1],[0,-1]];
    for (const [dx, dz] of dirs){
      const by = gy + Math.floor(height * (0.62 + R() * 0.15));
      setB(x + dx * 1, by, z + dz * 1 + (dz !== 0 ? 0 : 0), LOG);
      setB(x + dx * 2, by + 1, z + dz * 2, LOG);
      if (R() < 0.7) setB(x + dx * 2, by + 2, z + dz * 2, LOG);
    }
  }
  // canopy layers
  const layers = [
    {dy: height - 2, rad: 2, corner: 0.55},
    {dy: height - 1, rad: 2, corner: 0.35},
    {dy: height, rad: 2, corner: 0.15},
    {dy: height + 1, rad: 1, corner: 0.0},
    {dy: height + 2, rad: 1, corner: 0.35},
  ];
  const cx = mega ? x + 0.5 : x, cz = mega ? z + 0.5 : z;
  for (const L of layers){
    for (let dx = -L.rad; dx <= L.rad; dx++) for (let dz = -L.rad; dz <= L.rad; dz++){
      const corner = Math.abs(dx) === L.rad && Math.abs(dz) === L.rad;
      if (corner && R() < L.corner) continue;
      if (!corner && R() < 0.06) continue;
      const bx = Math.round(cx + dx - (mega ? 0.5 : 0)), bz = Math.round(cz + dz - (mega ? 0.5 : 0));
      if (getB(bx, gy + L.dy, bz) !== LOG) setB(bx, gy + L.dy, bz, LEAVES);
    }
  }
  setB(Math.round(cx - (mega?0.5:0)), gy + height + 2, Math.round(cz - (mega?0.5:0)), LEAVES);
  // vines hanging from canopy edge + trunk
  for (let n = 0; n < (mega ? 7 : 4); n++){
    const ang = R() * Math.PI * 2;
    const vx = Math.round(cx + Math.cos(ang) * (1.5 + R() * 1.2));
    const vz = Math.round(cz + Math.sin(ang) * (1.5 + R() * 1.2));
    vines.push({x: vx, y: gy + height - 1 - R() * 2, z: vz, len: 1.6 + R() * 2.6, rot: R() * Math.PI});
  }
  // cocoa pods on trunk
  for (let n = 0; n < 3; n++){
    const s = trunkXZ[Math.floor(R() * trunkXZ.length)];
    const side = [[1,0],[-1,0],[0,1],[0,-1]][Math.floor(R() * 4)];
    cocoas.push({x: s[0] + side[0] * 0.62, y: gy + 2 + R() * (height - 5), z: s[1] + side[1] * 0.62});
  }
}
function groundTop(x, z){ return topHeight(x, z); }

for (let x = -16; x <= 16; x++) for (let z = -14; z <= 12; z++){
  const h = topHeight(x, z);
  const isPath = (Math.abs(x) <= 1 && z >= -5 && z <= 7) || (VILLAGE && z >= -1 && z <= 0 && x >= -8 && x <= 8);
  const isPond = !VILLAGE && x >= 6 && x <= 9 && z >= 3 && z <= 5;
  for (let y = h - 2; y < h; y++) setB(x, y, z, DIRT);
  setB(x, h, z, isPond ? SAND : (isPath ? DIRT : GRASS));
}
// village layout data (filled by the village builder when VILLAGE)
const DOORS = [], GLASS = [], LANTERNS = [], CROPS = [], WATERS = [], PROPS = [], SMOKEBASE = [], FENCERECTS = [];
let smokeGroup = null;
if (!VILLAGE) {
// jungle trees: big 2x2 mega trees + oaks (planks canopy = leaves blocks anyway)
jungleTree(-9, -7, 10, true);
jungleTree(6, -8, 12, true);
jungleTree(-14, -3, 9, true);
jungleTree(11, -4, 10, true);
jungleTree(-5, -11, 11, true);
jungleTree(1, -12, 10, true);
jungleTree(8, -5, 7, false);
jungleTree(-13, 3, 7, false);
jungleTree(-12, 2, 9, false);
jungleTree(12, 1, 10, false);
jungleTree(-7, -3, 8, false);
// melon patches + a stone + planks crate
for (const [mx, mz] of [[-5,-1],[-4,-2],[6,-3],[10,3],[-8,6]]){
  const gy = groundTop(mx, mz) + 1;
  if (!getB(mx, gy, mz)) setB(mx, gy, mz, MELON);
}
setB(5, groundTop(5, -5) + 1, -5, STONE);
setB(-6, groundTop(-6, -2) + 1, -2, PLANKS);
setB(-6, groundTop(-6, -2) + 2, -2, PLANKS);
// jungle bushes (single log + leaf blob)
for (const [bx, bz] of [[-10,3],[9,4],[-3,-6],[7,2],[-13,-6]]){
  const gy = groundTop(bx, bz) + 1;
  setB(bx, gy, bz, LOG);
  for (let dx = -1; dx <= 1; dx++) for (let dz = -1; dz <= 1; dz++){
    if (dx === 0 && dz === 0) continue;
    if (R() < 0.25) continue;
    setB(bx + dx, gy + 1, bz + dz, LEAVES);
  }
  setB(bx, gy + 2, bz, LEAVES);
  vines.push({x: bx + 1, y: gy + 1, z: bz, len: 1.4, rot: 0});
}

} else {
  // ---- plains village: houses, well, farms (block stage; meshes added later) ----
  function flattenRect(x1, z1, x2, z2){
    for (let x = x1; x <= x2; x++) for (let z = z1; z <= z2; z++){
      for (let y = 1; y <= 7; y++) world.delete(wk(x, y, z));
      setB(x, -1, z, DIRT); setB(x, -2, z, DIRT);
      if (!getB(x, 0, z)) setB(x, 0, z, GRASS);
    }
  }
  function buildHouse(x, z, w, d, wallH){
    flattenRect(x - 1, z - 1, x + w, z + d);
    for (let dx = 0; dx < w; dx++) for (let dz = 0; dz < d; dz++) setB(x + dx, 0, z + dz, COBBLE);
    const doorX = x + Math.floor(w / 2), frontZ = z + d - 1;
    for (let y = 1; y <= wallH; y++){
      for (let dx = 0; dx < w; dx++) for (let dz = 0; dz < d; dz++){
        const per = dx === 0 || dz === 0 || dx === w - 1 || dz === d - 1;
        if (!per) continue;
        const corner = (dx === 0 || dx === w - 1) && (dz === 0 || dz === d - 1);
        let t = corner ? LOG : OAKPLANK;
        if (dz === d - 1 && dx === doorX - x && y <= 2) continue;                    // door opening
        if (y === 2 && dz === d - 1 && (dx === 1 || dx === w - 2)){ GLASS.push({x: x+dx, y, z: frontZ, side:'f'}); continue; }
        if (y === 2 && dz === 1 && (dx === 1 || dx === w - 2)) continue;               // back windows (dark)
        if (y === 2 && dx === 0 && dz === 1){ GLASS.push({x: x+dx, y, z: z+dz, side:'w'}); continue; }
        if (y === 2 && dx === w - 1 && dz === 1){ GLASS.push({x: x+dx, y, z: z+dz, side:'e'}); continue; }
        setB(x + dx, y, z + dz, t);
      }
    }
    DOORS.push({x: doorX, z: frontZ});
    // stepped pyramid roof (oak planks)
    for (let i = 0; i <= 2; i++){
      const y = wallH + 1 + i, rx0 = x - 1 + i, rx1 = x + w - i, rz0 = z - 1 + i, rz1 = z + d - i;
      for (let rx = rx0; rx <= rx1; rx++) for (let rz = rz0; rz <= rz1; rz++){
        const per = rx === rx0 || rz === rz0 || rx === rx1 || rz === rz1;
        if (i < 2 && !per) continue;
        setB(rx, y, rz, OAKPLANK);
      }
    }
    // chimney + smoke origin
    const chx = x + w - 1, chz = z;
    for (let y = wallH + 1; y <= wallH + 4; y++) setB(chx, y, chz, COBBLE);
    SMOKEBASE.push({x: chx + 0.5, y: wallH + 4.4, z: chz + 0.5});
    // porch: posts, slab roof, lantern, barrel + composter props
    setB(doorX - 1, 1, frontZ + 1, LOG); setB(doorX - 1, 2, frontZ + 1, LOG);
    setB(doorX + 1, 1, frontZ + 1, LOG); setB(doorX + 1, 2, frontZ + 1, LOG);
    for (let dx = -1; dx <= 1; dx++) setB(doorX + dx, 3, frontZ + 1, PLANKS);
    LANTERNS.push({x: doorX + 0.5, y: 2.55, z: frontZ + 1.5});
    PROPS.push({t: 'barrel', x: doorX + 2, z: frontZ + 1});
    PROPS.push({t: 'composter', x: x - 1, z: frontZ + 1});
  }
  function buildWell(x, z){
    flattenRect(x - 1, z - 1, x + 3, z + 3);
    for (let dx = 0; dx <= 2; dx++) for (let dz = 0; dz <= 2; dz++){
      if (dx === 1 && dz === 1){ setB(x+dx, 0, z+dz, SAND); WATERS.push({x: x+dx, z: z+dz}); continue; }
      setB(x + dx, 0, z + dz, COBBLE);
      setB(x + dx, 1, z + dz, COBBLE);
    }
    setB(x, 2, z, LOG); setB(x, 3, z, LOG); setB(x + 2, 2, z, LOG); setB(x + 2, 3, z, LOG);
    for (let dx = 0; dx <= 2; dx++) for (let dz = 0; dz <= 1; dz++) setB(x + dx, 4, z + dz, PLANKS);
  }
  function buildFarm(x1, z1, x2, z2){
    flattenRect(x1, z1, x2, z2);
    const midZ = z1 + Math.floor((z2 - z1) / 2);
    for (let x = x1; x <= x2; x++) for (let z = z1; z <= z2; z++){
      if (z === midZ){ setB(x, 0, z, SAND); WATERS.push({x, z}); }
      else { setB(x, 0, z, FARMLAND); CROPS.push({x, z, k: Math.abs(z % 3)}); }
    }
    FENCERECTS.push({x1, z1, x2, z2});
    PROPS.push({t: 'composter', x: x1 - 1, z: z1 - 1});
  }
  buildHouse(4, -7, 5, 4, 3);      // house right behind the path (next to the villager)
  buildHouse(-9, -8, 6, 5, 3);     // big house back-left
  buildHouse(-13, -2, 5, 4, 3);    // house left-mid
  buildWell(-4, -5);
  buildFarm(-13, 3, -6, 8);        // front-left farm
  buildFarm(5, 2, 12, 7);          // front-right farm
  flattenRect(2, -4, 4, -1);
  setB(3, 1, -3, HAY); setB(3, 1, -2, HAY); setB(3, 2, -3, HAY);   // hay bale stack
  jungleTree(-15, -10, 6, false);
  jungleTree(13, -9, 6, false);
  jungleTree(14, 5, 5, false);
  PROPS.push({t: 'lamp', x: -3, z: 4});
  PROPS.push({t: 'lamp', x: 4, z: -5});
  PROPS.push({t: 'lamp', x: -3, z: -6});

}
// ---------- face-culled mesher with vanilla shading ----------
const FACES = [
  {dir:[-1,0,0], shade:0.62, kind:'side', corners:[[0,1,0,0,1],[0,0,0,0,0],[0,1,1,1,1],[0,0,1,1,0]]},
  {dir:[1,0,0], shade:0.62, kind:'side', corners:[[1,1,1,0,1],[1,0,1,0,0],[1,1,0,1,1],[1,0,0,1,0]]},
  {dir:[0,-1,0], shade:0.5, kind:'bottom', corners:[[1,0,1,1,0],[0,0,1,0,0],[1,0,0,1,1],[0,0,0,0,1]]},
  {dir:[0,1,0], shade:1.0, kind:'top', corners:[[0,1,1,1,1],[1,1,1,0,1],[0,1,0,1,0],[1,1,0,0,0]]},
  {dir:[0,0,-1], shade:0.8, kind:'side', corners:[[1,0,0,0,0],[0,0,0,1,0],[1,1,0,0,1],[0,1,0,1,1]]},
  {dir:[0,0,1], shade:0.8, kind:'side', corners:[[0,0,1,0,0],[1,0,1,1,0],[0,1,1,0,1],[1,1,1,1,1]]},
];
const TILE_FOR = {
  [GRASS]: {top:TILES.GRASS_TOP, bottom:TILES.DIRT, side:TILES.GRASS_SIDE},
  [DIRT]: {top:TILES.DIRT, bottom:TILES.DIRT, side:TILES.DIRT},
  [LOG]: {top:TILES.LOG_TOP, bottom:TILES.LOG_TOP, side:TILES.LOG_SIDE},
  [LEAVES]: {top:TILES.LEAVES, bottom:TILES.LEAVES, side:TILES.LEAVES},
  [MELON]: {top:TILES.MELON_TOP, bottom:TILES.MELON_TOP, side:TILES.MELON_SIDE},
  [STONE]: {top:TILES.STONE, bottom:TILES.STONE, side:TILES.STONE},
  [PLANKS]: {top:TILES.PLANKS, bottom:TILES.PLANKS, side:TILES.PLANKS},
  [SAND]: {top:TILES.SAND, bottom:TILES.SAND, side:TILES.SAND},
  [FARMLAND]: {top:TILES.FARMLAND, bottom:TILES.DIRT, side:TILES.FARMLAND},
  [COBBLE]: {top:TILES.COBBLE, bottom:TILES.COBBLE, side:TILES.COBBLE},
  [OAKPLANK]: {top:TILES.OAKPLANK, bottom:TILES.OAKPLANK, side:TILES.OAKPLANK},
  [HAY]: {top:TILES.HAY_TOP, bottom:TILES.HAY_TOP, side:TILES.HAY_SIDE},
};
function visible(cur, nb){
  if (nb === 0) return true;
  if (nb === LEAVES) return true;
  return false;
}
{
  const pos = [], nor = [], uv = [], col = [], idx = [];
  let vi = 0;
  const insetU = 0.6 / 256;
  for (const [k, type] of world){
    const [x, y, z] = k.split(',').map(Number);
    const tiles = TILE_FOR[type];
    for (const f of FACES){
      const nb = getB(x + f.dir[0], y + f.dir[1], z + f.dir[2]);
      if (!visible(type, nb)) continue;
      const tile = tiles[f.kind];
      const u0 = tile / NTILES + insetU, u1 = (tile + 1) / NTILES - insetU;
      const v0 = 0.03, v1 = 0.97;
      // per-vertex AO: side1/side2/corner neighbours in the face layer
      const axis = f.dir[0] !== 0 ? 0 : (f.dir[1] !== 0 ? 1 : 2);
      const others = [0, 1, 2].filter(a => a !== axis);
      const AO_B = [0.42, 0.6, 0.8, 1.0];
      const aos = [];
      for (const c of f.corners){
        const o1 = [0, 0, 0], o2 = [0, 0, 0], oc = [0, 0, 0];
        o1[axis] = f.dir[axis]; o1[others[0]] = c[others[0]] ? 1 : -1;
        o2[axis] = f.dir[axis]; o2[others[1]] = c[others[1]] ? 1 : -1;
        oc[axis] = f.dir[axis]; oc[others[0]] = c[others[0]] ? 1 : -1; oc[others[1]] = c[others[1]] ? 1 : -1;
        const s1 = getB(x + o1[0], y + o1[1], z + o1[2]) ? 1 : 0;
        const s2 = getB(x + o2[0], y + o2[1], z + o2[2]) ? 1 : 0;
        const cc = getB(x + oc[0], y + oc[1], z + oc[2]) ? 1 : 0;
        aos.push((s1 && s2) ? 0 : 3 - (s1 + s2 + cc));
      }
      for (let ci = 0; ci < 4; ci++){
        const c = f.corners[ci];
        pos.push(x + c[0], y + c[1], z + c[2]);
        nor.push(f.dir[0], f.dir[1], f.dir[2]);
        uv.push(c[3] ? u1 : u0, c[4] ? v1 : v0);
        const b = f.shade * AO_B[aos[ci]];
        col.push(b, b, b);
      }
      if (aos[0] + aos[3] > aos[1] + aos[2]) idx.push(vi, vi + 1, vi + 3, vi, vi + 3, vi + 2);
      else idx.push(vi, vi + 1, vi + 2, vi + 2, vi + 1, vi + 3);
      vi += 4;
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  geo.setIndex(idx);
  const worldMesh = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({map: atlasTex, vertexColors: true, alphaTest: 0.45}));
  worldMesh.castShadow = true; worldMesh.receiveShadow = true;
  scene.add(worldMesh);
}

// ---------- pond water ----------
if (!VILLAGE) {
  const w = new THREE.Mesh(new THREE.BoxGeometry(4, 0.25, 3),
    new THREE.MeshLambertMaterial({color: NIGHT ? 0x1d4e9e : 0x3f76e4, transparent: true, opacity: 0.78}));
  w.position.set(7.5, topHeight(7, 4) + 0.62, 4);
  scene.add(w);
}

// ---------- decoration textures (alpha planes) ----------
function alphaTex(w, h, draw){
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter;
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const vineTex = alphaTex(16, 32, (x) => {
  const r = mulberry(7); x.clearRect(0, 0, 16, 32);
  for (let strand = 0; strand < 4; strand++){
    let px = 2 + strand * 4 + Math.floor(r() * 2);
    for (let j = 0; j < 32; j += 2){
      x.fillStyle = pick(r, ['#2f7d1e','#3aa322','#256b14']);
      x.fillRect(px, j, 2, 2);
      if (r() < 0.4){ x.fillStyle = '#45b52c'; x.fillRect(px - 1, j, 1, 2); }
      if (r() < 0.25) px += (r() < 0.5 ? -1 : 1);
      px = Math.max(0, Math.min(14, px));
    }
  }
});
const grassTuftTex = alphaTex(16, 16, (x) => {
  const r = mulberry(8); x.clearRect(0, 0, 16, 16);
  for (let n = 0; n < 9; n++){
    const bx = 1 + Math.floor(r() * 14), hgt = 6 + Math.floor(r() * 9), lean = Math.floor(r() * 3) - 1;
    for (let j = 0; j < hgt; j++){
      x.fillStyle = pick(r, ['#4eb233','#65d44a','#3f9428']);
      x.fillRect(bx + Math.floor(j * lean / hgt), 15 - j, 1, 1);
    }
  }
});
function flowerTex(petal, center){
  return alphaTex(16, 16, (x) => {
    const r = mulberry(9); x.clearRect(0, 0, 16, 16);
    x.fillStyle = '#3f9428'; x.fillRect(7, 8, 2, 8);
    x.fillStyle = '#57c239'; x.fillRect(5, 12, 3, 2); x.fillRect(9, 10, 3, 2);
    x.fillStyle = petal;
    for (const [fx, fy] of [[6,3],[9,3],[4,6],[11,6],[6,8],[9,8]]){ x.fillRect(fx, fy, 3, 3); }
    x.fillStyle = center; x.fillRect(7, 5, 2, 3);
  });
}
const poppyTex = flowerTex('#c62f24', '#2b2b12');
const dandeTex = flowerTex('#f7d117', '#e0a81c');
const bambooTex = alphaTex(8, 32, (x) => {
  const r = mulberry(10);
  for (let j = 0; j < 32; j++){
    const seg = Math.floor(j / 8);
    x.fillStyle = (j % 8 === 7) ? '#8a9a4a' : pick(r, ['#7aa832','#86b83a','#6f9e2c']);
    if (j === 0 || j === 31) x.fillStyle = '#a8b878';
    x.fillRect(2, j, 4, 1);
    x.fillStyle = 'rgba(255,255,255,0.25)'; x.fillRect(2, j, 1, 1);
  }
});
const decoMat = (tex) => new THREE.MeshLambertMaterial({map: tex, alphaTest: 0.45, side: THREE.DoubleSide});
const crossGeo = new THREE.PlaneGeometry(0.85, 0.6);
function crossTuft(tex, x, y, z, s){
  const g = new THREE.Group();
  for (const ry of [0, Math.PI / 2]){
    const m = new THREE.Mesh(crossGeo, decoMat(tex));
    m.rotation.y = ry; m.position.y = 0.3;
    g.add(m);
  }
  g.position.set(x, y, z); g.scale.setScalar(s || 1);
  scene.add(g);
}
for (let n = 0; n < 46; n++){
  const x = -14 + Math.floor(R() * 29), z = -12 + Math.floor(R() * 23);
  if (Math.abs(x) <= 1 && z >= -5 && z <= 7) continue;
  if (x >= 6 && x <= 9 && z >= 3 && z <= 5) continue;
  if (getB(x, groundTop(x, z) + 1, z)) continue;
  crossTuft(grassTuftTex, x + 0.5, groundTop(x, z) + 1, z + 0.5, 0.8 + R() * 0.5);
}
for (let n = 0; n < 12; n++){
  const x = -13 + Math.floor(R() * 27), z = -11 + Math.floor(R() * 20);
  if (Math.abs(x) <= 1 && z >= -5 && z <= 7) continue;
  if (getB(x, groundTop(x, z) + 1, z)) continue;
  crossTuft(R() < 0.5 ? poppyTex : dandeTex, x + 0.5, groundTop(x, z) + 1, z + 0.5, 0.62);
}
// vines (hanging planes)
const vineMat = decoMat(vineTex);
for (const v of vines){
  const m = new THREE.Mesh(new THREE.PlaneGeometry(0.92, v.len), vineMat);
  m.position.set(v.x + 0.5, v.y - v.len / 2 + 0.5, v.z + 0.5);
  m.rotation.y = v.rot;
  scene.add(m);
}
// bamboo grove
for (const [bx, bz] of (VILLAGE ? [] : [[-11,-1],[-10.4,-1.6],[-11.5,-2.2],[13,-6],[12.4,-5.4],[13.6,-5.2]])){
  const gy = groundTop(Math.round(bx), Math.round(bz)) + 1;
  const hgt = 4.5 + R() * 3.5;
  const tex = bambooTex.clone(); tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(1, Math.max(1, Math.round(hgt)));
  tex.needsUpdate = true;
  const m = new THREE.Mesh(new THREE.BoxGeometry(0.17, hgt, 0.17), new THREE.MeshLambertMaterial({map: tex, transparent: true, alphaTest: 0.45}));
  m.position.set(bx, gy + hgt / 2, bz); m.castShadow = true;
  scene.add(m);
  const leaf = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 0.7), decoMat(grassTuftTex));
  leaf.position.set(bx, gy + hgt * 0.75, bz); leaf.rotation.set(0.5, R() * 3, 0.3);
  scene.add(leaf);
}
// cocoa pods
for (const c of cocoas){
  const m = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.44, 0.34),
    new THREE.MeshLambertMaterial({color: 0xc47b32}));
  m.position.set(c.x + 0.5, c.y, c.z + 0.5); m.castShadow = true;
  scene.add(m);
  const tip = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.12, 0.2),
    new THREE.MeshLambertMaterial({color: 0x8a5a24}));
  tip.position.set(c.x + 0.5, c.y + 0.28, c.z + 0.5);
  scene.add(tip);
}
// mushrooms
function mushroom(x, z, big){
  const gy = groundTop(x, z) + 1;
  const stem = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.5, 0.3), new THREE.MeshLambertMaterial({color: 0xe8e0cc}));
  stem.position.set(x + 0.5, gy + 0.25, z + 0.5); stem.castShadow = true; scene.add(stem);
  const capW = big ? 0.95 : 0.6;
  const cap = new THREE.Mesh(new THREE.BoxGeometry(capW, 0.28, capW), new THREE.MeshLambertMaterial({color: 0xb5392c}));
  cap.position.set(x + 0.5, gy + 0.64, z + 0.5); cap.castShadow = true; scene.add(cap);
  for (let n = 0; n < 4; n++){
    const d = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.06, 0.14), new THREE.MeshBasicMaterial({color: 0xf5efdd}));
    d.position.set(x + 0.5 + (R() - 0.5) * capW * 0.7, gy + 0.8, z + 0.5 + (R() - 0.5) * capW * 0.7);
    scene.add(d);
  }
}
if (!VILLAGE){ mushroom(-3, -2, true); mushroom(5, -4, false); mushroom(-9, 6, false); }

// ---------- village decoration meshes (doors, glass, crops, fences...) ----------
function decorateVillage(){
  if (!VILLAGE) return;
  const woodDark = new THREE.MeshLambertMaterial({color: 0x5d4630});
  const woodMid = new THREE.MeshLambertMaterial({color: 0x8a6a42});
  const glassMat = new THREE.MeshLambertMaterial({color: 0xbfe6f2, transparent: true, opacity: 0.55});
  const lanternMat = new THREE.MeshBasicMaterial({color: 0xffca55});
  const waterMat = new THREE.MeshLambertMaterial({color: 0x3f76e4, transparent: true, opacity: 0.8});
  function box(w, h, d, mat, x, y, z, shadow){
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z); if (shadow) m.castShadow = true;
    scene.add(m); return m;
  }
  for (const d of DOORS){
    box(0.92, 1.95, 0.1, woodDark, d.x + 0.5, 1.98, d.z + 1.06, true);
    box(0.14, 0.14, 0.08, new THREE.MeshBasicMaterial({color: 0x222222}), d.x + 0.82, 1.95, d.z + 1.14, false);
  }
  for (const g of GLASS){
    if (g.side === 'f') box(0.92, 0.92, 0.08, glassMat, g.x + 0.5, 2.5, g.z + 1.02, false);
    else if (g.side === 'w') box(0.08, 0.92, 0.92, glassMat, g.x - 0.02, 2.5, g.z + 0.5, false);
    else box(0.08, 0.92, 0.92, glassMat, g.x + 1.02, 2.5, g.z + 0.5, false);
  }
  for (const l of LANTERNS){
    box(0.3, 0.38, 0.3, lanternMat, l.x, l.y, l.z, false);
    box(0.38, 0.08, 0.38, woodDark, l.x, l.y + 0.24, l.z, false);
  }
  for (const p of PROPS){
    if (p.t === 'barrel'){
      box(0.62, 0.8, 0.62, woodMid, p.x + 0.5, 1.4, p.z + 0.5, true);
      box(0.66, 0.1, 0.66, woodDark, p.x + 0.5, 1.22, p.z + 0.5, false);
      box(0.66, 0.1, 0.66, woodDark, p.x + 0.5, 1.66, p.z + 0.5, false);
    } else if (p.t === 'composter'){
      box(0.72, 0.72, 0.72, woodMid, p.x + 0.5, 1.36, p.z + 0.5, true);
      box(0.6, 0.14, 0.6, new THREE.MeshLambertMaterial({color: 0x5c6e32}), p.x + 0.5, 1.78, p.z + 0.5, false);
    } else if (p.t === 'lamp'){
      const gy = groundTop(p.x, p.z) + 1;
      box(0.14, 2.3, 0.14, woodDark, p.x + 0.5, gy + 1.15, p.z + 0.5, true);
      box(0.34, 0.4, 0.34, lanternMat, p.x + 0.5, gy + 2.5, p.z + 0.5, false);
      box(0.44, 0.09, 0.44, woodDark, p.x + 0.5, gy + 2.74, p.z + 0.5, false);
    }
  }
  // fences around farm plots
  for (const f of FENCERECTS){
    const y0 = 1;
    for (let x = f.x1; x <= f.x2; x += 2){
      box(0.16, 1.05, 0.16, woodMid, x + 0.5, y0 + 0.52, f.z1 + 0.5, true);
      box(0.16, 1.05, 0.16, woodMid, x + 0.5, y0 + 0.52, f.z2 + 0.5, true);
    }
    for (let z = f.z1; z <= f.z2; z += 2){
      box(0.16, 1.05, 0.16, woodMid, f.x1 + 0.5, y0 + 0.52, z + 0.5, true);
      box(0.16, 1.05, 0.16, woodMid, f.x2 + 0.5, y0 + 0.52, z + 0.5, true);
    }
    const lenX = f.x2 - f.x1 + 1, lenZ = f.z2 - f.z1 + 1, midX = (f.x1 + f.x2) / 2 + 0.5, midZ = (f.z1 + f.z2) / 2 + 0.5;
    for (const ry of [0.55, 0.85]){
      box(lenX, 0.09, 0.12, woodMid, midX, y0 + ry, f.z1 + 0.5, false);
      box(lenX, 0.09, 0.12, woodMid, midX, y0 + ry, f.z2 + 0.5, false);
      box(0.12, 0.09, lenZ, woodMid, f.x1 + 0.5, y0 + ry, midZ, false);
      box(0.12, 0.09, lenZ, woodMid, f.x2 + 0.5, y0 + ry, midZ, false);
    }
  }
  // canal + well water
  for (const w of WATERS) box(0.95, 0.16, 0.95, waterMat, w.x + 0.5, 0.94, w.z + 0.5, false);
  // crops: wheat / carrot tops / potato leaves by row kind
  const wheatTex = alphaTex(16, 16, (x) => {
    const r = mulberry(31); x.clearRect(0, 0, 16, 16);
    for (let n = 0; n < 8; n++){
      const bx = 1 + Math.floor(r() * 14);
      for (let j = 8; j < 16; j++){ x.fillStyle = pick(r, ['#8a9a3a','#a8b84a']); x.fillRect(bx, 16 - j, 1, 1); }
      for (let j = 0; j < 6; j++){ x.fillStyle = pick(r, ['#d9b84a','#e8ca64','#c9a53e']); x.fillRect(bx + (r() < 0.5 ? -1 : 0), j, 2, 1); }
    }
  });
  const carrotTex = alphaTex(16, 16, (x) => {
    const r = mulberry(32); x.clearRect(0, 0, 16, 16);
    for (let n = 0; n < 7; n++){
      const bx = 1 + Math.floor(r() * 14);
      for (let j = 0; j < 8; j++){ x.fillStyle = pick(r, ['#3f9428','#52bd36']); x.fillRect(bx, 4 + j, 1, 1); }
      x.fillStyle = '#e07b24'; x.fillRect(bx, 13, 1, 3); x.fillStyle = '#c96218'; x.fillRect(bx, 15, 1, 1);
    }
  });
  const potatoTex = alphaTex(16, 16, (x) => {
    const r = mulberry(33); x.clearRect(0, 0, 16, 16);
    for (let n = 0; n < 26; n++){
      x.fillStyle = pick(r, ['#2f7d1e','#3aa322','#256b14']);
      x.fillRect(1 + Math.floor(r() * 14), 4 + Math.floor(r() * 9), 2, 2);
    }
  });
  const cropTexes = [wheatTex, carrotTex, potatoTex];
  for (const c of CROPS) crossTuft(cropTexes[c.k % 3], c.x + 0.5, 1, c.z + 0.5, 0.95);
  // chimney smoke
  smokeGroup = new THREE.Group();
  for (const sm of SMOKEBASE){
    for (let i = 0; i < 3; i++){
      const sz = 0.34 + i * 0.16;
      const m = new THREE.Mesh(new THREE.BoxGeometry(sz, sz, sz),
        new THREE.MeshBasicMaterial({color: 0xd8d8d8, transparent: true, opacity: 0.45}));
      m.position.set(sm.x + i * 0.22, sm.y + i * 0.5, sm.z);
      smokeGroup.add(m);
    }
  }
  scene.add(smokeGroup);
}
decorateVillage();

// square sun + blocky clouds
{
  const sunMesh = new THREE.Mesh(new THREE.PlaneGeometry(6, 6),
    new THREE.MeshBasicMaterial({color: NIGHT ? 0xd8dce8 : 0xfff3a0, fog: false}));
  sunMesh.position.set(-7, 16, -36);
  scene.add(sunMesh);
}
const clouds = new THREE.Group();
{
  const cm = new THREE.MeshBasicMaterial({color: NIGHT ? 0x33405e : 0xffffff, transparent: true, opacity: 0.82});
  for (let n = 0; n < 9; n++){
    const g = new THREE.Group();
    const puffs = 3 + Math.floor(R() * 4);
    for (let p = 0; p < puffs; p++){
      const w = 2 + R() * 4;
      const b = new THREE.Mesh(new THREE.BoxGeometry(w, 0.45, 1.6 + R() * 2), cm);
      b.position.set(p * 2.2 - puffs, R() * 0.2, (R() - 0.5) * 2);
      g.add(b);
    }
    g.position.set(-24 + R() * 48, 11 + R() * 2.5, -18 + R() * 22);
    clouds.add(g);
  }
  scene.add(clouds);
}

// ---------- Steve & Alex (real skin proportions, accurate pixel faces) ----------
function pxTex(w, h, draw){
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const x = c.getContext('2d');
  const px = (i, j, col) => { x.fillStyle = col; x.fillRect(i, j, 1, 1); };
  draw(px, w, h);
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter;
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
function buildCharacter(kind){
  const ALEX = kind === 'alex';
  const VILL = kind === 'villager';
  const BRAD = kind === 'brad';
  const MINI = kind === 'mini';
  const C = BRAD ? {
      skin:'#e8b98a', skinD:'#cf9a68', hair:'#241a15', hairL:'#38291f', hairD:'#150f0c',
      shirt:'#1d1d21', shirtD:'#141418', tee:'#f2f0ea', zip:'#c9ced6', pants:'#2c3e63', pantsD:'#233350', shoe:'#161618', shoeD:'#0e0e10',
      beard:'#241a15', beardL:'#2e2119', cuff:'#101013', apron:'#1d1d21', belt:'#c9ced6', buckle:'#e8c54a'
    } : MINI ? {
      skin:'#f4cd9c', skinD:'#e0a86e', hair:'#6b4423', hairL:'#7d5430', hairD:'#57371c',
      shirt:'#d94f3d', shirtD:'#bd3f2e', pants:'#3f6fb5', pantsD:'#34609f', shoe:'#f5f5f5', shoeD:'#cfcfcf',
      cheek:'#ef9a8a', beard:'#6b4423', beardL:'#7d5430', cuff:'#bd3f2e', apron:'#d94f3d', belt:'#8a5a33', buckle:'#e8c54a'
    } : VILL ? {
      skin:'#bd9668', skinD:'#a37f52', hair:'#8a7a68', hairL:'#9c8a76', hairD:'#6e5f4f',
      shirt:'#6e5133', shirtD:'#5d4429', apron:'#8a6a42', pants:'#5d5a43', pantsD:'#4c4a38', shoe:'#5a4632', shoeD:'#463626'
    } : ALEX ? {
      skin:'#eac39c', skinD:'#d3a276', hair:'#e86a17', hairL:'#f58426', hairD:'#c2520d',
      shirt:'#7ac74f', shirtD:'#679f3d', cuff:'#4e7a2e', pants:'#77532f', pantsD:'#66462a', shoe:'#8a8a80', shoeD:'#6e6e66'
    } : {
      skin:'#b0824f', skinD:'#96683c', hair:'#3b2817', hairL:'#4a3421', hairD:'#2e1e11',
      beard:'#6d4c2e', beardL:'#7d5a36',
      shirt:'#00a8a8', shirtD:'#008f8f', pants:'#4040c4', pantsD:'#34349e', shoe:'#6e6e6e', shoeD:'#555555'
    };
  const lam = (tex) => new THREE.MeshLambertMaterial({map: tex});
  const plain = (col) => pxTex(4, 4, (px) => { for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) px(i, j, col); });
  function partBox(w, h, d, front, back, top, bottom, sideL, sideR){
    const mats = [lam(sideR || front), lam(sideL || front), lam(top), lam(bottom), lam(front), lam(back)];
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mats);
    m.castShadow = true;
    return m;
  }
  // ---- head faces (exact 8x8 layouts) ----
  function faceFront(){
    return pxTex(8, 8, (px) => {
      const r = mulberry(ALEX ? 41 : VILL ? 61 : 4);
      for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.06 ? C.skinD : C.skin);
      if (VILL){
        // VILLAGER: bald crown, heavy unibrow row2, green eyes row3, clear mouth row6 under the big 3D nose
        for (const i of [1, 2, 3, 4, 5, 6]) px(i, 2, '#4a3826');
        px(0, 2, C.skinD); px(7, 2, C.skinD);
        px(1, 3, '#f5f0e6'); px(2, 3, '#2e7d32'); px(5, 3, '#2e7d32'); px(6, 3, '#f5f0e6');
        for (const i of [2, 3, 4, 5]) px(i, 5, C.skinD);
        for (const i of [2, 3, 4, 5]) px(i, 6, '#54381f');
        px(3, 7, '#6d4c2e'); px(4, 7, '#6d4c2e');
      } else if (BRAD){
        // BRAD (90s bad boy): slick black hair, dark shades band row3 with glints, smirk, stubble jaw
        for (let i = 0; i < 8; i++){ px(i, 0, r() < 0.2 ? C.hairL : C.hair); px(i, 1, r() < 0.15 ? C.hairL : C.hair); }
        px(1, 2, C.hairD); px(2, 2, C.hairD); px(5, 2, C.hairD); px(6, 2, C.hairD);
        px(0, 2, C.hair); px(7, 2, C.hair);
        for (let i = 0; i < 8; i++) px(i, 3, '#0c0c0e');
        px(1, 3, '#dfe9f2'); px(5, 3, '#39434f');
        px(2, 3, '#20242a'); px(6, 3, '#20242a');
        px(3, 4, C.skinD); px(4, 4, C.skinD);
        px(5, 5, '#4a2c17');
        px(2, 6, '#4a2c17'); px(3, 6, '#4a2c17'); px(4, 6, '#4a2c17');
        px(2, 7, '#9c7a55'); px(4, 7, '#9c7a55'); px(5, 7, '#9c7a55');
      } else if (MINI){
        // MINI buddy: fringe, big cute eyes with glints, smile, rosy cheeks
        for (let i = 0; i < 8; i++){ px(i, 0, r() < 0.25 ? C.hairL : C.hair); px(i, 1, r() < 0.2 ? C.hairL : C.hair); px(i, 2, r() < 0.2 ? C.hairL : C.hair); }
        px(1, 3, '#f5f5f5'); px(2, 3, '#26221f'); px(5, 3, '#26221f'); px(6, 3, '#f5f5f5');
        px(1, 4, '#26221f'); px(2, 4, '#26221f'); px(5, 4, '#26221f'); px(6, 4, '#26221f');
        px(2, 3, '#ffffff'); px(5, 3, '#ffffff');
        px(3, 5, C.skinD); px(4, 5, C.skinD);
        px(1, 5, C.cheek); px(6, 5, C.cheek);
        px(2, 5, '#7a3b26'); px(5, 5, '#7a3b26');
        px(3, 6, '#7a3b26'); px(4, 6, '#7a3b26');
      } else if (!ALEX){
        // STEVE: hair rows 0-1, sideburns row2 edges, eyes row3 (white outer, purple-blue iris inner),
        // nose row4, mustache row5 cols2-5, mouth row6 cols3-4, goatee jaw row7
        for (let i = 0; i < 8; i++){ px(i, 0, r() < 0.25 ? C.hairL : C.hair); px(i, 1, r() < 0.2 ? C.hairL : C.hair); }
        px(0, 2, C.hair); px(7, 2, C.hair);
        px(1, 3, '#f5f5f5'); px(2, 3, '#4635a8'); px(5, 3, '#4635a8'); px(6, 3, '#f5f5f5');
        px(3, 4, C.skinD); px(4, 4, C.skinD);
        for (const i of [2, 3, 4, 5]) px(i, 5, C.beard);
        px(2, 6, C.beardL); px(5, 6, C.beardL); px(3, 6, '#3d2817'); px(4, 6, '#3d2817');
        for (const i of [2, 3, 4, 5]) px(i, 7, C.beardL);
      } else {
        // ALEX: orange hair rows0-1 + side locks at edges down to row5, brows row2,
        // green-pupil eyes row3, nose row4, CLEAR wide pink lips row5 + lip line row6
        for (let i = 0; i < 8; i++){ px(i, 0, r() < 0.3 ? C.hairL : C.hair); px(i, 1, r() < 0.25 ? C.hairL : C.hair); }
        for (const i of [1, 2, 5, 6]) px(i, 2, C.hairD);
        px(0, 2, C.hair); px(7, 2, C.hair);
        px(1, 3, '#f5f5f5'); px(2, 3, '#1e7a2e'); px(5, 3, '#1e7a2e'); px(6, 3, '#f5f5f5');
        for (let j = 3; j <= 5; j++){ px(0, j, r() < 0.3 ? C.hairL : C.hair); px(7, j, r() < 0.3 ? C.hairL : C.hair); }
        px(3, 4, C.skinD); px(4, 4, C.skinD);
        for (const i of [2, 3, 4, 5]) px(i, 5, '#dd8296');
        px(3, 6, '#c26a7d'); px(4, 6, '#c26a7d');
      }
    });
  }
  function faceSide(){
    return pxTex(8, 8, (px) => {
      const r = mulberry(ALEX ? 42 : VILL ? 62 : 5);
      for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.06 ? C.skinD : C.skin);
      if (VILL){
        for (let j = 2; j <= 4; j++){ px(0, j, C.hair); px(7, j, C.hair); }
        px(0, 7, C.skinD); px(7, 7, C.skinD);
      } else if (BRAD){
        for (let i = 0; i < 8; i++){ px(i, 0, r() < 0.2 ? C.hairL : C.hair); px(i, 1, r() < 0.15 ? C.hairL : C.hair); }
        px(0, 2, C.hair); px(7, 2, C.hair);
        px(0, 3, '#0c0c0e'); px(7, 3, '#0c0c0e');
        px(0, 6, '#4a2c17'); px(7, 6, '#4a2c17');
      } else if (MINI){
        for (let i = 0; i < 8; i++){ px(i, 0, r() < 0.25 ? C.hairL : C.hair); px(i, 1, r() < 0.2 ? C.hairL : C.hair); px(i, 2, r() < 0.2 ? C.hairL : C.hair); }
        px(0, 3, '#26221f'); px(7, 3, '#26221f');
        px(0, 5, C.cheek); px(7, 5, C.cheek);
      } else if (!ALEX){
        for (let i = 0; i < 8; i++){ px(i, 0, r() < 0.25 ? C.hairL : C.hair); px(i, 1, r() < 0.2 ? C.hairL : C.hair); }
        px(0, 2, C.hair); px(7, 2, C.hair);
        px(0, 3, C.hair); px(7, 3, C.hair);
        px(0, 6, C.beardL); px(7, 6, C.beardL);
        px(0, 7, C.beardL); px(7, 7, C.beardL);
      } else {
        for (let i = 0; i < 8; i++){ px(i, 0, r() < 0.3 ? C.hairL : C.hair); px(i, 1, r() < 0.25 ? C.hairL : C.hair); px(i, 2, r() < 0.2 ? C.hairL : C.hair); }
        for (let j = 3; j <= 5; j++){ px(0, j, C.hair); px(7, j, C.hair); }
        px(0, 6, C.hair); px(7, 6, C.hair);
      }
    });
  }
  function faceBack(){
    return pxTex(8, 8, (px) => {
      const r = mulberry(ALEX ? 43 : VILL ? 63 : 6);
      for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.06 ? C.skinD : C.skin);
      if (VILL){
        for (let j = 2; j <= 5; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.25 ? C.hairL : C.hair);
        for (const i of [2, 3, 4, 5]) px(i, 6, C.hair);
      } else if (BRAD){
        for (let j = 0; j <= 4; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.18 ? C.hairL : C.hair);
      } else if (MINI){
        for (let j = 0; j <= 4; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.25 ? C.hairL : C.hair);
      } else if (!ALEX){
        for (let j = 0; j <= 4; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.22 ? C.hairL : C.hair);
        for (const i of [2, 3, 4, 5]) px(i, 5, C.hair);
      } else {
        for (let j = 0; j <= 6; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.28 ? C.hairL : C.hair);
        for (const i of [1, 2, 3, 4, 5, 6]) px(i, 7, C.hair);
      }
    });
  }
  function faceTop(){
    return pxTex(8, 8, (px) => {
      const r = mulberry(ALEX ? 44 : VILL ? 64 : 7);
      if (VILL){
        for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.08 ? C.skinD : C.skin);
        for (let i = 0; i < 8; i++) px(i, 7, C.hair);
        return;
      }
      if (BRAD){
        for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.18 ? C.hairL : C.hair);
        return;
      }
      if (MINI){
        for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.25 ? C.hairL : C.hair);
        return;
      }
      for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.25 ? C.hairL : C.hair);
      px(3, 3, C.hairD); px(4, 3, C.hairD); px(3, 4, C.hairD); px(4, 4, C.hairD);
    });
  }
  const skinBottom = pxTex(8, 8, (px) => { for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) px(i, j, C.skinD); });
  // ---- torso ----
  function torsoFace(w, isFront){
    return pxTex(w, 12, (px) => {
      const r = mulberry(8);
      for (let j = 0; j < 12; j++) for (let i = 0; i < w; i++){
        let col;
        if (VILL){
          if (j === 11) col = C.pants;
          else if (j === 10) col = C.shirtD;
          else if (isFront && i >= 2 && i <= w - 3 && j >= 2) col = r() < 0.25 ? C.apron : '#96754a';
          else col = r() < 0.3 ? C.shirtD : C.shirt;
          if (isFront && j === 8 && (i === 3 || i === 4)) col = '#3f2f1c';
        } else if (BRAD){
          if (isFront && w > 4 && (i === 3 || i === 4)) col = r() < 0.15 ? '#e2ded2' : C.tee;   // white tee under open jacket
          else if (isFront && w > 4 && (i === 2 || i === 5)) col = (j % 2 === 0) ? C.zip : C.shirtD; // silver zipper teeth
          else col = r() < 0.3 ? C.shirtD : C.shirt;                                     // black leather jacket
          if (j === 0) col = '#101013';                                                  // jacket collar
          if (j === 11) col = C.shirtD;                                                  // jacket hem
        } else if (MINI){
          const band = Math.floor(j / 3) % 2 === 0;
          col = band ? C.shirt : '#f5efe2';                                              // red/white striped tee
          if (j === 11) col = C.pants;                                                   // shorts
        } else if (!ALEX){
          col = j === 11 ? (isFront && i >= w - 2 ? C.shirt : C.shirtD) : (r() < 0.3 ? C.shirtD : C.shirt);
          if (j === 10 && isFront && i >= w - 2) col = C.shirt; // untucked flap, his left side
        } else {
          if (j >= 10) col = '#232b1c';                                   // dark belt
          else col = (j === 9) ? C.shirtD : (r() < 0.3 ? C.shirtD : C.shirt);
          if (isFront && j === 10 && (i === 3 || i === 4)) col = '#9a9a86'; // buckle
          if (isFront && j === 11 && (i === 3 || i === 4)) col = '#7d7d6e';
        }
        px(i, j, col);
      }
    });
  }
  // ---- limbs ----
  function limbTex(w, sleeveRows, sleeveCol, cuffCol, midCol, mid2Col, botRows, botCol){
    return pxTex(w, 12, (px) => {
      const r = mulberry(9);
      for (let j = 0; j < 12; j++) for (let i = 0; i < w; i++){
        let col;
        if (j < sleeveRows) col = (j === sleeveRows - 1 && cuffCol) ? cuffCol : (r() < 0.25 ? sleeveCol : sleeveCol);
        else if (j >= 12 - botRows) col = botCol;
        else col = r() < 0.2 ? mid2Col : midCol;
        px(i, j, col);
      }
    });
  }
  const armFront = BRAD ? limbTex(4, 9, C.shirt, null, C.skin, C.skinD, 0, C.skin)
               : MINI ? limbTex(4, 3, C.shirt, null, C.skin, C.skinD, 0, C.skin)
               : VILL ? limbTex(4, 9, C.shirt, null, C.skin, C.skinD, 0, C.skin)
               : ALEX ? limbTex(3, 4, C.shirt, C.cuff, C.skin, C.skinD, 0, C.skin)
                        : limbTex(4, 4, C.shirt, null, C.skin, C.skinD, 0, C.skin);
  const armBack = BRAD ? limbTex(4, 9, C.shirtD, null, C.skinD, C.skin, 0, C.skinD)
               : MINI ? limbTex(4, 3, C.shirtD, null, C.skinD, C.skin, 0, C.skinD)
               : VILL ? limbTex(4, 9, C.shirtD, null, C.skinD, C.skin, 0, C.skinD)
               : ALEX ? limbTex(3, 4, C.shirtD, C.cuff, C.skinD, C.skin, 0, C.skinD)
                       : limbTex(4, 4, C.shirtD, null, C.skinD, C.skin, 0, C.skinD);
  const armSide = BRAD ? limbTex(4, 9, C.shirt, null, C.skin, C.skinD, 0, C.skin)
               : MINI ? limbTex(4, 3, C.shirt, null, C.skin, C.skinD, 0, C.skin)
               : ALEX ? limbTex(4, 4, C.shirt, C.cuff, C.skin, C.skinD, 0, C.skin)
                       : limbTex(4, 4, C.shirt, null, C.skin, C.skinD, 0, C.skin);
  const legFront = MINI ? limbTex(4, 3, C.pants, null, C.skin, C.skinD, 3, C.shoe)
               : VILL ? limbTex(4, 6, C.pants, null, C.pants, C.pantsD, 6, C.shoe)
               : limbTex(4, 9, C.pants, null, C.pants, C.pantsD, ALEX ? 3 : 2, C.shoe);
  const legBack = MINI ? limbTex(4, 3, C.pantsD, null, C.skinD, C.skin, 3, C.shoe)
               : VILL ? limbTex(4, 6, C.pantsD, null, C.pantsD, C.pants, 6, C.shoe)
               : limbTex(4, 9, C.pantsD, null, C.pantsD, C.pants, ALEX ? 3 : 2, C.shoe);
  const legSide = MINI ? limbTex(4, 3, C.pants, null, C.skin, C.skinD, 3, C.shoe)
               : VILL ? limbTex(4, 6, C.pants, null, C.pants, C.pantsD, 6, C.shoe)
               : limbTex(4, 9, C.pants, null, C.pants, C.pantsD, ALEX ? 3 : 2, C.shoe);

  const g = new THREE.Group();
  const body = new THREE.Group(); body.position.y = 0.75; g.add(body);
  const legL = new THREE.Group(), legR = new THREE.Group();
  const mkLeg = (piv, x) => {
    piv.position.set(x, 0.75, 0);
    const leg = partBox(0.25, 0.75, 0.25, legFront, legBack, plain(C.pants), plain(C.shoeD), legSide, legSide);
    leg.position.y = -0.375;
    piv.add(leg); g.add(piv);
  };
  mkLeg(legR, -0.125); mkLeg(legL, 0.125);
  const torso = partBox(VILL ? 0.56 : 0.5, VILL ? 1.0 : 0.75, VILL ? 0.34 : 0.25, torsoFace(8, true), torsoFace(8, false), plain(C.shirtD), plain(C.shirtD),
                        torsoFace(4, false), torsoFace(4, false));
  torso.position.y = VILL ? 0.25 : 0.375;
  body.add(torso);
  const armL = new THREE.Group(), armR = new THREE.Group();
  const armW = ALEX ? 3 / 16 : 0.25;
  const armDX = (VILL ? 0.28 : 0.25) + armW / 2;
  const mkArm = (piv, x) => {
    piv.position.set(x, 0.69, 0);
    const arm = partBox(armW, 0.75, 0.25, armFront, armBack, plain(C.shirt), plain(C.skinD), armSide, armSide);
    arm.position.y = -0.375;
    piv.add(arm); body.add(piv);
  };
  mkArm(armR, -armDX); mkArm(armL, armDX);
  const headPiv = new THREE.Group();
  headPiv.position.y = 0.75;
  const head = partBox(VILL ? 0.58 : 0.5, VILL ? 0.55 : 0.5, VILL ? 0.55 : 0.5, faceFront(), faceBack(), faceTop(), skinBottom, faceSide(), faceSide());
  head.position.y = VILL ? 0.275 : 0.25;
  headPiv.add(head);
  let prop = null;
  if (VILL){
    const nose = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.27, 0.3), lam(plain('#a87f52')));
    nose.position.set(0, 0.30, 0.40); nose.rotation.x = 0.16; nose.castShadow = true;
    headPiv.add(nose);
    const brow = new THREE.Mesh(new THREE.BoxGeometry(0.58, 0.1, 0.07), lam(plain(C.skinD)));
    brow.position.set(0, 0.44, 0.29); brow.castShadow = true;
    headPiv.add(brow);
    const fringeMat = lam(plain(C.hair));
    for (const sx of [-1, 1]){
      const sideHair = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.3, 0.44), fringeMat);
      sideHair.position.set(sx * 0.325, 0.20, 0); sideHair.castShadow = true;
      headPiv.add(sideHair);
    }
    const backFr = new THREE.Mesh(new THREE.BoxGeometry(0.58, 0.3, 0.07), fringeMat);
    backFr.position.set(0, 0.20, -0.30); backFr.castShadow = true;
    headPiv.add(backFr);
    const strawTex = pxTex(8, 8, (px) => {
      const r = mulberry(51);
      for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) px(i, j, r() < 0.35 ? '#c9a53e' : '#dcb84e');
    });
    const bandTex = pxTex(8, 8, (px) => {
      const r = mulberry(52);
      for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++){
        const band = j >= 5 && j <= 6;
        px(i, j, band ? '#7a5a34' : (r() < 0.35 ? '#c9a53e' : '#dcb84e'));
      }
    });
    const hatG = new THREE.Group(); hatG.position.y = 0.55; hatG.rotation.z = 0.04; hatG.rotation.x = -0.03;
    const brim = new THREE.Mesh(new THREE.BoxGeometry(0.98, 0.07, 0.98), lam(strawTex));
    brim.position.y = 0.035; brim.castShadow = true;
    const crownMats = [lam(bandTex), lam(bandTex), lam(strawTex), lam(strawTex), lam(bandTex), lam(bandTex)];
    const crown = new THREE.Mesh(new THREE.BoxGeometry(0.48, 0.2, 0.48), crownMats);
    crown.position.y = 0.17; crown.castShadow = true;
    hatG.add(brim); hatG.add(crown);
    headPiv.add(hatG);
  }
  if (ALEX){
    // long hair down the back + strand over her left shoulder (character's left = +x)
    const hairTexV = pxTex(8, 8, (px) => {
      const r = mulberry(21);
      for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++){
        let col = r() < 0.3 ? C.hairL : C.hair;
        if (i === 2 || i === 5) col = C.hairD;
        px(i, j, col);
      }
    });
    const hairMat = lam(hairTexV);
    const backHair = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.78, 0.1), hairMat);
    backHair.position.set(0, 0.1, -0.30); backHair.castShadow = true;
    headPiv.add(backHair);
    const strand = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.58, 0.09), hairMat);
    strand.position.set(0.30, 0.46, 0.17); strand.rotation.z = 0.05; strand.castShadow = true;
    body.add(strand);
  }
  if (BRAD){
    // slicked-back quiff + 3D shades band over the eyes
    const quiff = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.13, 0.34), lam(plain(C.hair)));
    quiff.position.set(0, 0.52, 0.10); quiff.rotation.x = -0.18; quiff.castShadow = true;
    headPiv.add(quiff);
    const shades = new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.12, 0.06), lam(plain('#0c0c0e')));
    shades.position.set(0, 0.28, 0.27); shades.castShadow = true;
    headPiv.add(shades);
  }
  if (MINI){
    // red propeller beanie: dome + front brim + stem + spinning fan blades
    const hatG2 = new THREE.Group(); hatG2.position.y = 0.50;
    const dome = new THREE.Mesh(new THREE.BoxGeometry(0.48, 0.18, 0.48), lam(plain('#d23b2e')));
    dome.position.y = 0.09; dome.castShadow = true;
    const brimF = new THREE.Mesh(new THREE.BoxGeometry(0.48, 0.05, 0.22), lam(plain('#b92f24')));
    brimF.position.set(0, 0.02, 0.33); brimF.castShadow = true;
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.12, 8), lam(plain('#f2f2f2')));
    stem.position.y = 0.23;
    prop = new THREE.Group(); prop.position.y = 0.30;
    const bladeGeo = new THREE.BoxGeometry(0.62, 0.03, 0.13);
    const b1 = new THREE.Mesh(bladeGeo, lam(plain('#ffb020'))); b1.castShadow = true;
    const b2 = new THREE.Mesh(bladeGeo, lam(plain('#3f8fe0'))); b2.rotation.y = Math.PI / 2; b2.castShadow = true;
    const hub = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.07, 0.12), lam(plain('#d23b2e')));
    prop.add(b1); prop.add(b2); prop.add(hub);
    hatG2.add(dome); hatG2.add(brimF); hatG2.add(stem); hatG2.add(prop);
    headPiv.add(hatG2);
    // lollipop held in his right hand: white stick + swirly pink candy disc
    const swirlTex = pxTex(24, 24, (px) => {
      for (let j = 0; j < 24; j++) for (let i = 0; i < 24; i++){
        const dx = i - 11.5, dy = j - 11.5, rr = Math.sqrt(dx * dx + dy * dy), aa = Math.atan2(dy, dx);
        const v = Math.sin(aa * 3 + rr * 1.9);
        px(i, j, rr > 11.5 ? '#f06292' : (v > 0 ? '#f06292' : '#fdf2f5'));
      }
    });
    const stick = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.34, 0.045), lam(plain('#f5f0e6')));
    stick.position.y = -0.17;
    const candyMats = [lam(plain('#f06292')), lam(swirlTex), lam(swirlTex)];
    const candy = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.055, 20), candyMats);
    candy.rotation.x = Math.PI / 2; candy.position.y = -0.42; candy.castShadow = true;
    const lolli = new THREE.Group(); lolli.position.set(0, -0.70, 0.05);
    lolli.add(stick); lolli.add(candy);
    armL.add(lolli);
  }
  body.add(headPiv);
  return {g, body, legL, legR, armL, armR, headPiv, prop};
}
const CH = buildCharacter(CFG.character);
const steve = CH.g, body = CH.body, legL = CH.legL, legR = CH.legR, armL = CH.armL, armR = CH.armR, headPiv = CH.headPiv;
scene.add(steve);
let miniCh = null;
if (CFG.character === 'brad' || CFG.buddy){
  miniCh = buildCharacter('mini');
  miniCh.g.scale.setScalar(0.58);
  miniCh.g.position.set(1.06, 0, 0.42);
  steve.add(miniCh.g);
}

// ---------- camera + animation ----------
const camera = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.1, 140);
const capDiv = document.getElementById('cap');
function wordAt(t){
  const ws = CFG.words || []; if (!ws.length) return '';
  const seg = (CFG.dur || 6) / ws.length;
  return ws[Math.min(ws.length - 1, Math.floor(t / seg))].toUpperCase();
}
const clamp01 = v => Math.max(0, Math.min(1, v));
const sstep = v => { v = clamp01(v); return v * v * (3 - 2 * v); };
const lerp = (a, b, u) => a + (b - a) * u;
const WALK_END = Math.max(1.2, (CFG.dur || 6) * 0.63);
window.__setTime = (t) => {
  const action = CFG.action || 'walk';
  const walkU = clamp01(t / WALK_END);
  const speed = action === 'run' ? 1.7 : 1;
  const phase = t * 6.4 * speed;
  const walking = t < WALK_END;
  const sz = lerp(-2.4, 1.3, walking ? walkU : 1);
  const sx = Math.sin(t * 0.5) * 0.12 * (walking ? 1 : 0);
  steve.position.set(sx, 1 + (walking ? (1 - Math.abs(Math.sin(phase))) * 0.07 : Math.sin(t * 1.6) * 0.015), sz);
  const camX0 = -4.8, camZ0 = 9.4, camY0 = 4.6;
  const camX1 = 1.6, camZ1 = sz + 4.0, camY1 = 3.1;
  const u = sstep(t / (CFG.dur || 6));
  const camX = lerp(camX0, camX1, u), camY = lerp(camY0, camY1, u), camZ = lerp(camZ0, camZ1, u);
  camera.position.set(camX, camY, camZ);
  const lookY = lerp(3.3, 2.7, u);
  camera.lookAt(lerp(0, sx, u), lookY, lerp(-1.5, sz, u));
  const faceYaw = Math.atan2(camX - sx, camZ - sz);
  steve.rotation.y = faceYaw * 0.55 + Math.sin(t * 0.4) * 0.05;
  if (walking){
    const sw = Math.sin(phase) * (CFG.character === 'villager' ? 0.45 : action === 'run' ? 0.95 : 0.72);
    legL.rotation.x = sw; legR.rotation.x = -sw;
    armL.rotation.x = -sw * 0.75; armR.rotation.x = sw * 0.75;
    armL.rotation.z = 0.06; armR.rotation.z = -0.06;
    body.rotation.x = 0.07 + 0.025 * Math.sin(phase * 2);
    body.rotation.z = 0.035 * Math.sin(phase);
    headPiv.rotation.x = -0.05 + 0.03 * Math.sin(phase * 2);
    headPiv.rotation.y = 0;
  } else {
    const settle = sstep((t - WALK_END) / 0.45);
    body.rotation.x = 0.07 * (1 - settle);
    body.rotation.z = 0.035 * Math.sin(phase) * (1 - settle);
    legL.rotation.x = 0; legR.rotation.x = 0;
    armL.rotation.x = 0; armR.rotation.x = 0;
    if (action === 'dance'){
      const b = Math.sin(t * 7);
      steve.position.y = 1 + Math.abs(b) * 0.14;
      armL.rotation.z = 2.5 + 0.3 * Math.sin(t * 7 + 1);
      armR.rotation.z = -2.5 - 0.3 * Math.sin(t * 7);
      legL.rotation.x = 0.25 * b; legR.rotation.x = -0.25 * b;
      headPiv.rotation.y = 0.3 * Math.sin(t * 3.5);
    } else if (action === 'run'){
      // keeps jogging in place after arriving
      const sw2 = Math.sin(t * 11) * 0.9;
      legL.rotation.x = sw2; legR.rotation.x = -sw2;
      armL.rotation.x = -sw2 * 0.8; armR.rotation.x = sw2 * 0.8;
      steve.position.y = 1 + Math.abs(Math.sin(t * 11)) * 0.09;
      headPiv.rotation.x = 0.08;
    } else {
      // friendly wave with the screen-right arm
      armL.rotation.z = lerp(0.06, 0.18, settle);
      armR.rotation.z = lerp(-0.06, -2.55, settle) + (action === 'wave' || action === 'walk' ? Math.sin(t * 9) * 0.28 * settle : 0);
      if (action === 'point'){
        armR.rotation.z = lerp(-0.06, -1.45, settle);
        armR.rotation.x = -0.15;
        armR.rotation.z += Math.sin(t * 9) * 0.28 * settle * 0; // no wave wiggle when pointing
      }
      headPiv.rotation.x = -0.05 * settle;
      headPiv.rotation.y = 0.12 * Math.sin(t * 0.8) * settle;
    }
  }
  if (action === 'wave' && walking){
    // early wave while walking in
    armR.rotation.z = -2.3 + Math.sin(t * 9) * 0.25;
    armR.rotation.x = 0;
  }
  if (CFG.character === 'villager' && action !== 'wave'){
    // classic villager arm-fold: forearms near-horizontal across the chest, one over the other
    armL.rotation.set(-0.62, 0, -1.12);
    armR.rotation.set(-0.78, 0, 1.05);
  }
  if (miniCh){
    const mph = Math.sin(phase * 1.7);
    miniCh.legL.rotation.x = mph * 0.7;
    miniCh.legR.rotation.x = -mph * 0.7;
    miniCh.armL.rotation.set(-0.50, 0, 2.30); // lollipop held up high on the outer side
    miniCh.armR.rotation.set(-mph * 0.55, 0, -0.08);
    miniCh.body.position.y = 0.75 + Math.abs(Math.sin(phase * 1.7)) * 0.06;
    miniCh.headPiv.rotation.z = Math.sin(t * 2.4) * 0.08;
    if (miniCh.prop) miniCh.prop.rotation.y = t * 15;
  }
  clouds.position.x = (t * 0.55) % 8;
  if (smokeGroup){ smokeGroup.position.y = Math.sin(t * 1.4) * 0.07; smokeGroup.position.x = Math.sin(t * 0.9) * 0.05; }
  capDiv.textContent = wordAt(t);
  renderer.render(scene, camera);
};
window.__setTime(0);
window.__ready = true;
</script></body></html>
"""


def main():
    job_dir = sys.argv[1]
    prompt = sys.argv[2] if len(sys.argv) > 2 else "Steve walks in the Minecraft jungle"
    P = parse_prompt(prompt)
    frames_dir = os.path.join(job_dir, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    cfg = dict(
        character=("brad" if any(w in prompt.lower() for w in ("brad", "bad boy", "badboy"))
                     else ("villager" if ("villager" in prompt.lower() or "farmer" in prompt.lower())
                     else ("alex" if "alex" in prompt.lower() else "steve"))),
        buddy=("brad" in prompt.lower() or "bad boy" in prompt.lower() or "lollipop" in prompt.lower() or "little buddy" in prompt.lower() or "mini" in prompt.lower()),
        scene=("village" if any(w in prompt.lower() for w in ("villager", "village", "farmer")) else "jungle"),
        night=bool(P["night"]),
        action=P["action"],
        words=P["caption_words"],
        dur=DUR,
    )
    page_path = os.path.join(ASSETS, "page7.html")
    with open(page_path, "w") as f:
        f.write(PAGE)

    from playwright.sync_api import sync_playwright
    import imageio_ffmpeg

    t0 = time.time()
    launch_kw = dict(args=["--no-sandbox", "--disable-dev-shm-usage",
                           "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    if CHROMIUM and os.path.exists(CHROMIUM):
        launch_kw["executable_path"] = CHROMIUM
    frames = int(DUR * FPS)
    import functools
    import threading
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ASSETS))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    port = httpd.server_address[1]
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(**launch_kw)
            page = browser.new_page(viewport={"width": 960, "height": 540})
            page.on("pageerror", lambda e: print("PAGEERROR", str(e)[:400], flush=True))
            page.on("console", lambda m: print("CONSOLE", m.type, m.text[:300], flush=True) if m.type == "error" else None)
            page.add_init_script(f"window.__CFG = {json.dumps(cfg)};")
            page.goto(f"http://127.0.0.1:{port}/page7.html")
            page.wait_for_function("window.__ready === true", timeout=45000)
            for i in range(frames):
                t = i / FPS
                page.evaluate(f"window.__setTime({t})")
                page.screenshot(path=os.path.join(frames_dir, f"f_{i + 1:05d}.png"))
            browser.close()
    finally:
        httpd.shutdown()
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.check_call([ff, "-y", "-loglevel", "error", "-f", "image2", "-framerate", str(FPS),
                           "-i", os.path.join(frames_dir, "f_%05d.png"),
                           "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "23",
                           "-preset", "medium", "-movflags", "+faststart",
                           os.path.join(job_dir, "video.mp4")])
    print(f"v7 done {time.time() - t0:.0f}s action={P['action']} night={P['night']} char={cfg['character']}", flush=True)


if __name__ == "__main__":
    main()
