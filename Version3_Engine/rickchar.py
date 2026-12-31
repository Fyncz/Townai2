"""VERSION 3 character — the user's design pic (Dec 30): 2D doodle over a 3D world.

Rick-clip style, drawn flat with PIL and composited over the 3D render.
OLD head returned (user request 2026-12-31): smaller 0.8x head, thin outline,
old-style simple faces (no brow system; blink/look/talk kept); SAME chunky body:
pear pill torso with painted clothes, brown limbs, dark hands, shoe ovals,
named pose library with blending. Accessories/outfits still changeable.
- white cap dome with RED band/brim + red piping + top button, brown hair tufts under it
- teal rounded torso with sheen highlight + tiny red pocket tag
- thin black stick arms/legs, black blob shoes
Acts like the clips: procedural walk cycle (feet IK + lift arcs), arm swing opposite
the legs, bend-over ground poses, blinking, captions. NOT a standing statue.

Usage:
    tile, ox, oy = draw_rick_tile(height_px, ss=2, phase=1.2, walk_amt=1.0, bend=0.0, t=3.1)
    frame_rgba.alpha_composite(tile_resized, (cx - ox, gy - oy))
    draw_caption(frame, "plant", cx=360, cy=1000, size=110, pop=1.0)
    draw_dirt_sprout(frame, x, gy, u_px, grow=0.7)
"""
import math

from PIL import Image, ImageChops, ImageDraw, ImageFont

INK = (24, 16, 12, 255)
WHITE = (255, 255, 255, 255)
TEAL = (20, 178, 166, 255)
TEAL_HI = (104, 230, 214, 255)
RED = (217, 32, 38, 255)
CAPWHITE = (247, 243, 232, 255)
SEAM = (176, 166, 148, 255)
HAIR = (124, 74, 38, 255)
BROWN = (116, 79, 47, 255)      # chunky kit limbs
BROWN_D = (84, 56, 33, 255)
HAND_C = (46, 32, 20, 255)      # small dark hands
FONT_PATH = "/home/user/roblox_chess/fonts/LuckiestGuy.ttf"


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, k):
    return a + (b - a) * k


def smooth(a, b, x):
    k = clamp((x - a) / (b - a))
    return k * k * (3 - 2 * k)


def ease_out_back(x, s=1.9):
    x = clamp(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def ik(H, F, L1, L2, forward=True):
    """2-bone IK in tile coords (x right, y down). forward=True: joint bulges +x (knees)."""
    hx, hy = H
    fx, fy = F
    dx, dy = fx - hx, fy - hy
    d = math.hypot(dx, dy)
    d = max(1e-6, min(d, L1 + L2 - 0.01))
    a = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
    h = math.sqrt(max(L1 * L1 - a * a, 0.0))
    ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    px, py = hx + ux * a, hy + uy * a
    # perpendicular candidates
    ox, oy = -uy * h, ux * h
    c1 = (px + ox, py + oy)
    c2 = (px - ox, py - oy)
    if forward:
        return c1 if c1[0] >= c2[0] else c2
    return c1 if c1[0] <= c2[0] else c2


def _limb(d, p1, p2, w, col=INK):
    d.line([p1, p2], fill=col, width=max(1, int(round(w))), joint="curve")
    r = w / 2
    d.ellipse([p2[0] - r, p2[1] - r, p2[0] + r, p2[1] + r], fill=col)


def draw_rick_tile(height_px, ss=2, phase=0.0, walk_amt=0.0, bend=0.0, t=0.0,
                   expr="smug", shirt=(20, 178, 166), cap_dome=(247, 243, 232),
                   cap_band=(217, 32, 38), hair_col=(124, 74, 38), glasses=False,
                   freckles=False, wave=0.0, panic=0.0, laugh=0.0, head_scale=0.8, outfit="classic",
                   accent=None, number=None, flip=False,
                   blink=0.0, look=0.0, talk=0.0, head_tilt=0.0, weight=1.0, squash_amt=0.0,
                   pose_n="hang", pose_f="hang", pose_n2=None, pose_f2=None,
                   pose_nt=0.0, pose_ft=0.0):
    """Draw the character on a transparent tile. Returns (tile, ox, oy):
    paste at (cx-ox, gy-oy) so (cx, gy) is the ground point under the hips."""
    u = height_px * ss / 100.0
    W = int(84 * u)
    H = int(112 * u)
    ox, oy = 40 * u, 104 * u
    tile = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    shirt = tuple(shirt[:3]) + (255,)
    shirt_hi = tuple(int(c + (255 - c) * 0.45) for c in shirt[:3]) + (255,)
    cap_dome = tuple(cap_dome[:3]) + (255,)
    cap_band = tuple(cap_band[:3]) + (255,)
    hair_c = tuple(hair_col[:3]) + (255,)
    hs = head_scale
    hu = u * hs
    accent = tuple(int(c * 0.72) for c in shirt[:3]) + (255,) if accent is None else tuple(accent[:3]) + (255,)
    band_dark = tuple(int(c * 0.75) for c in cap_band[:3]) + (255,)

    def P(x, y):
        return (ox + x * u, oy + y * u)  # local units: x right, y UP from ground -> screen y down

    def Pt(p):  # local (x, y-up) point -> tile px
        return (ox + p[0] * u, oy - p[1] * u)

    walk_amt = clamp(walk_amt)
    bend = clamp(bend)
    sway = math.sin(t * 1.6) * 0.5 * (1 - walk_amt) * (1 - bend) * clamp(weight, 0.2, 2.0)
    bob = walk_amt * 1.7 * abs(math.sin(phase)) + bend * -1.0 + clamp(laugh) * 1.1 * abs(math.sin(t * 6.3))
    lean = 0.05 + 0.16 * walk_amt + 0.80 * bend + sway * 0.02 + 0.14 * math.sin(t * 12.5) * clamp(laugh)
    hip = (sway * 1.2, 40.0 * (1 - 0.10 * clamp(squash_amt)) + bob)
    tdir = (math.sin(lean), math.cos(lean))          # up the torso (y-up space)
    perp = (tdir[1], -tdir[0])                        # front side (+x when upright)
    _nlen = 25 * (1 - 0.08 * clamp(squash_amt))
    neck = (hip[0] + tdir[0] * _nlen, hip[1] + tdir[1] * _nlen)
    hip_torso = (hip[0] + tdir[0] * 3.5, hip[1] + tdir[1] * 3.5)
    head_c = (neck[0] + (tdir[0] * 3 + 1.5) * hs, neck[1] + 13.5 * hs)

    sh_n = (neck[0] + perp[0] * 9 + tdir[0] * 1, neck[1] + perp[1] * 9 + tdir[1] * 1)
    sh_f = (neck[0] - perp[0] * 9 + tdir[0] * 1, neck[1] - perp[1] * 9 + tdir[1] * 1)
    hip_n = (hip[0] + perp[0] * 4.5, hip[1] + perp[1] * 4.5)
    hip_f = (hip[0] - perp[0] * 4.5, hip[1] - perp[1] * 4.5)

    # ---- feet targets
    def walk_foot(p):
        fx = 13.0 * math.sin(p)
        fy = 6.5 * (max(0.0, math.cos(p)) ** 1.3)
        return (fx, fy)

    stance_n = (6.5 + 3.0 * bend, 0.0)
    stance_f = (-7.5 - 3.0 * bend, 0.0)
    wn, wf = walk_foot(phase), walk_foot(phase + math.pi)
    foot_n = (lerp(stance_n[0], wn[0], walk_amt), lerp(0.0, wn[1], walk_amt))
    foot_f = (lerp(stance_f[0], wf[0], walk_amt), lerp(0.0, wf[1], walk_amt))

    # ---- hand targets: kit pose library (hang/hip/wave/up/point/hold/holdup/
    # staff/chin/mouth/cross/thumb, blendable) + legacy walk/bend/wave/panic
    POSES = {  # offsets from shoulder in y-up units; raised hands sit OUTSIDE the head silhouette
        "hang": ((2, -13), (3, -25)), "hip": ((8, -9), (-4, -16)),
        "wave": ((13, 3), (16, 19)), "up": ((15, 13), (13, 26)),
        "point": ((11, 0), (19, 1)), "hold": ((7, -10), (2, -14)),
        "holdup": ((8, -6), (5, -3)), "staff": ((6, -9), (11, -20)),
        "chin": ((9, -10), (-4, -6)), "mouth": ((9, -9), (-5, 2)),
        "cross": ((7, -11), (-2, -14)), "thumb": ((9, -9), (8, 2)),
    }
    def _poff(name):
        return POSES.get(str(name).lower(), POSES["hang"])
    def _pblend(a, b, tt):
        ea, ha = _poff(a)
        eb, hb = _poff(b) if b else _poff(a)
        return ((lerp(ea[0], eb[0], tt), lerp(ea[1], eb[1], tt)),
                (lerp(ha[0], hb[0], tt), lerp(ha[1], hb[1], tt)))
    off_n = _pblend(pose_n, pose_n2, clamp(pose_nt))
    off_f = _pblend(pose_f, pose_f2, clamp(pose_ft))
    pose_active_n = str(pose_n).lower() != "hang" or bool(pose_n2)
    pose_active_f = str(pose_f).lower() != "hang" or bool(pose_f2)
    swing = math.sin(phase)
    hand_n_walk = (sh_n[0] - 10 * swing * walk_amt + 2, sh_n[1] - 23 - 1.5 * abs(swing) * walk_amt)
    hand_f_walk = (sh_f[0] + 10 * swing * walk_amt - 2, sh_f[1] - 23 - 1.5 * abs(swing) * walk_amt)
    hand_n = (sh_n[0] + off_n[1][0], sh_n[1] + off_n[1][1]) if pose_active_n else hand_n_walk
    hand_f = (sh_f[0] + off_f[1][0], sh_f[1] + off_f[1][1]) if pose_active_f else hand_f_walk
    elb_n_pose = (sh_n[0] + off_n[0][0], sh_n[1] + off_n[0][1])
    elb_f_pose = (sh_f[0] + off_f[0][0], sh_f[1] + off_f[0][1])
    hand_n_bend = (26.0, 2.0)
    hand_f_bend = (hip_f[0] - 17, 5.0)
    hand_n = (lerp(hand_n[0], hand_n_bend[0], bend), lerp(hand_n[1], hand_n_bend[1], bend))
    hand_f = (lerp(hand_f[0], hand_f_bend[0], bend), lerp(hand_f[1], hand_f_bend[1], bend))
    if bend > 0.03:
        pose_active_n = pose_active_f = False
    wv = clamp(wave) * (1 - bend)
    if wv > 0.01:
        wt = (head_c[0] + 26 * hs + 2.5 * math.sin(t * 10) * wv, head_c[1] + 15 * hs)
        hand_n = (lerp(hand_n[0], wt[0], wv), lerp(hand_n[1], wt[1], wv))
        pose_active_n = False
    pv = clamp(panic) * (1 - bend) * (1 - wv)
    if pv > 0.01:
        fl = math.sin(t * 13) * 3 * pv
        tn = (sh_n[0] + 12 + fl, sh_n[1] + 21 + abs(fl) * 0.6)
        tf = (sh_f[0] - 12 - fl, sh_f[1] + 21 - abs(fl) * 0.6)
        hand_n = (lerp(hand_n[0], tn[0], pv), lerp(hand_n[1], tn[1], pv))
        hand_f = (lerp(hand_f[0], tf[0], pv), lerp(hand_f[1], tf[1], pv))
        pose_active_n = pose_active_f = False

    # ---- joints
    legL = 21.0
    knee_n = ik(hip_n, foot_n, legL, legL, forward=True)
    knee_f = ik(hip_f, foot_f, legL, legL, forward=True)
    armL = 13.5
    elb_n = elb_n_pose if pose_active_n else ik(sh_n, hand_n, armL, armL, forward=False)
    elb_f = elb_f_pose if pose_active_f else ik(sh_f, hand_f, armL, armL, forward=False)

    lw_arm = 4.1 * u
    lw_leg = 4.6 * u
    BROWN_F = tuple(int(c * 0.78) for c in BROWN[:3]) + (255,)
    # far arm, far leg, near leg (behind torso) — chunky brown limbs, dark hands
    _limb(d, Pt(sh_f), Pt(elb_f), lw_arm * 0.92, BROWN_F)
    _limb(d, Pt(elb_f), Pt(hand_f), lw_arm * 0.92, BROWN_F)
    _hcf = Pt(hand_f)
    d.ellipse([_hcf[0] - 2.5 * u, _hcf[1] - 2.5 * u, _hcf[0] + 2.5 * u, _hcf[1] + 2.5 * u], fill=HAND_C)
    _limb(d, Pt(hip_f), Pt(knee_f), lw_leg * 0.94, BROWN_F)
    _limb(d, Pt(knee_f), Pt(foot_f), lw_leg * 0.94, BROWN_F)
    _limb(d, Pt(hip_n), Pt(knee_n), lw_leg, BROWN)
    _limb(d, Pt(knee_n), Pt(foot_n), lw_leg, BROWN)
    for fpt in (foot_f, foot_n):  # shoes: dark ovals
        c = Pt((fpt[0] + 2.4, fpt[1] + 1.2))
        d.ellipse([c[0] - 5.8 * u, c[1] - 2.9 * u, c[0] + 5.8 * u, c[1] + 2.9 * u], fill=INK)

    # torso: pear-shaped pill body, clothes painted on (kit-locked)
    hip_t, neck_t = Pt(hip_torso), Pt(neck)
    def _pear(side_scale=0.0, k_off=0.0):
        pts2 = [(-9.5, 0.5), (9.5, 0.5), (11.2, 8), (10.2, 16), (8.6, 22), (6.0, 25.5),
                (-6.0, 25.5), (-8.6, 22), (-10.2, 16), (-11.2, 8)]
        out = []
        for (sd, kk) in pts2:
            s2 = sd + (1.3 if sd > 0 else -1.3) * side_scale + (0.8 if kk > 24 else 0) * side_scale
            out.append(Pt((hip_torso[0] + tdir[0] * (kk + k_off) + perp[0] * s2,
                           hip_torso[1] + tdir[1] * (kk + k_off) + perp[1] * s2)))
        return out
    d.polygon(_pear(1.0, -0.6), fill=INK)
    d.polygon(_pear(0.0, 0.0), fill=shirt)
    hi1 = Pt((hip_torso[0] + perp[0] * 4.5 + tdir[0] * 3, hip_torso[1] + perp[1] * 4.5 + tdir[1] * 3))
    hi2 = Pt((hip_torso[0] + perp[0] * 4.0 + tdir[0] * 20, hip_torso[1] + perp[1] * 4.0 + tdir[1] * 20))
    d.line([hi1, hi2], fill=shirt_hi, width=int(round(4.5 * u)), joint="curve")
    for (s1, s2, kk) in ((-5.5, 5.5, 24.6), (-8.2, 8.2, 1.8)):   # collar + hem stitching
        for fx in range(7):
            xa = s1 + (s2 - s1) * fx / 7
            xb = s1 + (s2 - s1) * (fx + 0.55) / 7
            d.line([Pt((hip_torso[0] + tdir[0] * kk + perp[0] * xa, hip_torso[1] + tdir[1] * kk + perp[1] * xa)),
                    Pt((hip_torso[0] + tdir[0] * kk + perp[0] * xb, hip_torso[1] + tdir[1] * kk + perp[1] * xb))],
                   fill=accent, width=max(1, int(0.55 * u)))
    pkc = Pt((hip_torso[0] + perp[0] * 4.2 + tdir[0] * 7.5, hip_torso[1] + perp[1] * 4.2 + tdir[1] * 7.5))
    d.rounded_rectangle([pkc[0] - 3.2 * u, pkc[1] - 3.6 * u, pkc[0] + 3.2 * u, pkc[1] + 3.6 * u],
                        radius=1.2 * u, fill=accent, outline=INK, width=max(1, int(0.7 * u)))
    d.line([(pkc[0] - 3.2 * u, pkc[1] - 1.2 * u), (pkc[0] + 3.2 * u, pkc[1] - 1.2 * u)], fill=INK,
           width=max(1, int(0.6 * u)))
    for shpt in (sh_f, sh_n):   # puffy sleeves
        sp = Pt(shpt)
        d.ellipse([sp[0] - 4.8 * u, sp[1] - 4.8 * u, sp[0] + 4.8 * u, sp[1] + 4.8 * u],
                  fill=shirt, outline=INK, width=max(1, int(0.8 * u)))

    # ---- outfit designs (each person: different design + colors)
    def TP(k, side):
        return Pt((hip_torso[0] + tdir[0] * 22 * k + perp[0] * side,
                   hip_torso[1] + tdir[1] * 22 * k + perp[1] * side))
    if outfit == "stripes":
        deco = Image.new("RGBA", tile.size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(deco)
        for frac in (0.28, 0.52, 0.76):
            dd.line([TP(frac, -13), TP(frac, 13)], fill=accent, width=int(round(4.2 * u)), joint="curve")
        mask = Image.new("L", tile.size, 0)
        md = ImageDraw.Draw(mask)
        md.polygon(_pear(0.0, 0.0), fill=255)
        deco.putalpha(ImageChops.multiply(deco.split()[3], mask))
        tile.alpha_composite(deco)
        d = ImageDraw.Draw(tile)
    elif outfit == "vest":
        for sgn in (-1, 1):
            d.polygon([TP(0.04, sgn * 9.0), TP(0.96, sgn * 9.0), TP(0.96, sgn * 4.5), TP(0.04, sgn * 4.5)],
                      fill=accent, outline=INK, width=max(1, int(0.8 * u)))
    elif outfit == "overalls":
        d.polygon([TP(0.06, -6.5), TP(0.06, 6.5), TP(0.52, 6.5), TP(0.52, -6.5)],
                  fill=accent, outline=INK, width=max(1, int(0.9 * u)))
        for sgn in (-1, 1):
            d.line([TP(0.52, sgn * 4.5), TP(0.97, sgn * 8.0)], fill=accent, width=int(round(3.2 * u)))
            bp = TP(0.48, sgn * 4.5)
            d.ellipse([bp[0] - 1.1 * u, bp[1] - 1.1 * u, bp[0] + 1.1 * u, bp[1] + 1.1 * u],
                      fill=cap_band, outline=INK, width=max(1, int(0.6 * u)))
    elif outfit == "jacket":
        d.line([TP(0.03, 0), TP(0.97, 0)], fill=INK, width=max(1, int(0.9 * u)))
        for sgn in (-1, 1):
            d.polygon([TP(0.88, sgn * 8.0), TP(1.04, sgn * 2.5), TP(0.96, 0)],
                      fill=accent, outline=INK, width=max(1, int(0.8 * u)))
        zp = TP(0.9, 0)
        d.rounded_rectangle([zp[0] - 1.1 * u, zp[1] - 1.8 * u, zp[0] + 1.1 * u, zp[1] + 1.8 * u],
                            radius=0.8 * u, fill=INK)
    elif outfit == "hoodie":
        d.polygon([TP(0.06, -7.5), TP(0.06, 7.5), TP(0.34, 5.5), TP(0.34, -5.5)],
                  fill=accent, outline=INK, width=max(1, int(0.9 * u)))
        for sgn in (-1, 1):
            d.line([TP(0.94, sgn * 2.2), TP(0.72, sgn * 3.4)], fill=WHITE, width=max(1, int(0.7 * u)))
            ep = TP(0.72, sgn * 3.4)
            d.ellipse([ep[0] - 0.9 * u, ep[1] - 0.9 * u, ep[0] + 0.9 * u, ep[1] + 0.9 * u], fill=WHITE, outline=INK,
                      width=max(1, int(0.5 * u)))
    elif outfit == "turtleneck":
        d.polygon([TP(0.93, -8.5), TP(0.93, 8.5), TP(1.10, 8.5), TP(1.10, -8.5)],
                  fill=accent, outline=INK, width=max(1, int(0.9 * u)))
        d.line([TP(0.985, -10.5), TP(0.985, 10.5)], fill=INK, width=max(1, int(0.7 * u)))
    elif outfit == "dress":
        wl, wr = TP(0.10, -9.5), TP(0.10, 9.5)
        bl, br = TP(-0.62, -16.5), TP(-0.62, 16.5)
        d.polygon([wl, wr, br, bl], fill=shirt, outline=INK, width=max(1, int(1.0 * u)))
        bc = TP(-0.62, 0)
        d.ellipse([bc[0] - 16.5 * u, bc[1] - 3.2 * u, bc[0] + 16.5 * u, bc[1] + 3.2 * u],
                  fill=shirt, outline=INK, width=max(1, int(1.0 * u)))
        d.line([wl, wr], fill=cap_band, width=max(1, int(1.6 * u)))
    elif outfit == "sporty" and number:
        nt = Image.new("RGBA", (int(16 * u), int(16 * u)), (0, 0, 0, 0))
        nd = ImageDraw.Draw(nt)
        nfont = ImageFont.truetype(FONT_PATH, int(11 * u))
        nd.text((8 * u, 8 * u), str(number), font=nfont, fill=accent, anchor="mm",
                stroke_width=max(1, int(1.2 * u)), stroke_fill=INK)
        nt = nt.rotate(-math.degrees(lean), resample=Image.BICUBIC, expand=True)
        nc = TP(0.42, 0)
        tile.alpha_composite(nt, (int(nc[0] - nt.size[0] / 2), int(nc[1] - nt.size[1] / 2)))
        d = ImageDraw.Draw(tile)

    # near arm (over torso) + dark hand; staff prop when posed
    _limb(d, Pt(sh_n), Pt(elb_n), lw_arm, BROWN)
    _limb(d, Pt(elb_n), Pt(hand_n), lw_arm, BROWN)
    _hcn = Pt(hand_n)
    d.ellipse([_hcn[0] - 2.6 * u, _hcn[1] - 2.6 * u, _hcn[0] + 2.6 * u, _hcn[1] + 2.6 * u],
              fill=HAND_C, outline=INK, width=max(1, int(0.5 * u)))
    if str(pose_n).lower() == "staff":
        d.line([Pt((hand_n[0] - 2, hand_n[1] + 16)), Pt((hand_n[0] + 3, hand_n[1] - 26))],
               fill=BROWN_D, width=max(2, int(2.0 * u)), joint="curve")

    # ---- head
    hc = Pt(head_c)
    rx, ry = 21.5 * hu, 19.5 * hu
    if outfit == "hoodie":
        d.ellipse([hc[0] - rx * 1.30, hc[1] - ry * 1.34, hc[0] + rx * 1.30, hc[1] + ry * 1.34],
                  fill=shirt, outline=INK, width=max(1, int(round(1.4 * hu))))
        d.ellipse([hc[0] - rx * 1.08, hc[1] - ry * 1.10, hc[0] + rx * 1.08, hc[1] + ry * 1.12],
                  fill=accent, outline=INK, width=max(1, int(round(1.0 * hu))))
    d.ellipse([hc[0] - rx, hc[1] - ry, hc[0] + rx, hc[1] + ry], fill=WHITE,
              outline=INK, width=max(1, int(round(1.5 * hu))))
    # hair tufts under cap (over head sides, under cap)
    for sgn, big in ((-1, 1.0), (1, 0.62)):
        hx = hc[0] + sgn * 16.5 * hu
        hy = hc[1] + 0.5 * hu
        pts = [(hx - 4.2 * hu * big, hy - 7 * hu), (hx + 2.0 * hu, hy - 8.5 * hu),
               (hx + 4.2 * hu, hy - 1 * hu), (hx + 2.2 * hu, hy + 8.5 * hu * big),
               (hx - 1.8 * hu, hy + 3.5 * hu), (hx - 3.8 * hu, hy - 1 * hu)]
        d.polygon([(x, y) for x, y in pts], fill=hair_c, outline=INK, width=max(1, int(0.8 * hu)))

    if outfit == "dress":
        for sgn in (-1, 1):
            hx = hc[0] + sgn * rx * 0.92
            d.polygon([(hx - 3.4 * hu, hc[1] - 6 * hu), (hx + 3.0 * hu, hc[1] - 5 * hu),
                       (hx + 3.6 * hu, hc[1] + 15 * hu), (hx + 0.5 * hu, hc[1] + 17 * hu),
                       (hx - 2.8 * hu, hc[1] + 15 * hu)],
                      fill=hair_c, outline=INK, width=max(1, int(0.8 * hu)))

    # ---- face: OLD Dec-30 style (user-requested revert of the head only):
    # no brow system; simple oval / half-lidded smug eyes + small mouths.
    # blink / look / talk channels kept. Body stays the current chunky kit body.
    _alias = {"happy": "beam", "surprised": "shock", "smug": "smugsmile"}
    expr_k = _alias.get(expr, expr)
    if clamp(laugh) > 0.5:
        expr_k = "laugh"
    if clamp(panic) > 0.5:
        expr_k = "shock"
    face_dy = 3.5 * hu + 1.6 * bend * hu
    _blink_v = blink if blink > 0.01 else (1.0 if (t % 3.4) < 0.12 else 0.0)
    _lk = clamp(look, -1, 1) * 2.2
    _ct, _st = math.cos(head_tilt), math.sin(head_tilt)
    def FP(ux, uy):
        return (hc[0] + (ux * _ct - uy * _st) * hu,
                hc[1] + face_dy + (ux * _st + uy * _ct) * hu)
    def _bb(ux, uy, hw, hh):
        c = FP(ux, uy)
        return [c[0] - hw * hu, c[1] - hh * hu, c[0] + hw * hu, c[1] + hh * hu]
    def _thick(pts, w_hu):
        pp = [FP(x, y) for (x, y) in pts]
        d.line(pp, fill=INK, width=max(1, int(round(w_hu * hu))), joint="curve")
        for (px2, py2) in (pp[0], pp[-1]):
            r2 = w_hu * hu / 2
            d.ellipse([px2 - r2, py2 - r2, px2 + r2, py2 + r2], fill=INK)
    _HALF = ("smugsmile", "smirk", "sly", "stern", "angry")
    def _eye_old(sgn):
        ex = sgn * 7.0
        if _blink_v > 0.4:
            d.arc(_bb(ex, 0, 3.0, 2.2), 20, 160, fill=INK, width=max(1, int(round(1.7 * hu))))
            return
        if expr_k == "laugh" or expr_k == "beam":
            d.arc(_bb(ex, 0.4, 2.6, 2.6), 180, 360, fill=INK, width=max(1, int(round(2.0 * hu))))
        elif expr_k in ("bored",):
            _thick([(ex - 3.0, 0), (ex + 3.0, 0)], 2.2)
        elif expr_k == "sleepy":
            d.arc(_bb(ex, 0.3, 2.6, 2.2), 0, 180, fill=INK, width=max(1, int(round(1.9 * hu))))
        elif expr_k == "shock":
            d.ellipse(_bb(ex, 0, 2.9, 3.3), outline=INK, width=max(1, int(round(1.3 * hu))))
            pp2 = FP(ex + _lk, 0.4)
            d.ellipse([pp2[0] - 1.4 * hu, pp2[1] - 1.4 * hu, pp2[0] + 1.4 * hu, pp2[1] + 1.4 * hu], fill=INK)
        elif expr_k == "wink" and sgn > 0:
            d.arc(_bb(ex, 0, 2.6, 2.0), 0, 180, fill=INK, width=max(1, int(round(2.0 * hu))))
        elif expr_k in _HALF:
            d.ellipse(_bb(ex + _lk * 0.4, 0, 1.8, 2.7), fill=INK)
            d.polygon([FP(ex - 2.0, -2.9), FP(ex + 2.0, -2.9), FP(ex + 2.0, -0.7), FP(ex - 2.0, -0.7)], fill=WHITE)
            _thick([(ex - 2.1, -0.7), (ex + 2.1, -0.7)], 1.6)
        else:
            d.ellipse(_bb(ex + _lk * 0.4, 0, 1.7, 2.7), fill=INK)
    for sgn in (-1, 1):
        _eye_old(sgn)
    # mouth (old-style small mouths; eye line uy=0, mouth uy=+6.5)
    mx, my = 1.0 + (1.5 if expr_k == "think" else 0.0), 6.5
    _flap = 0.5 + 0.5 * math.sin(t * 17.0)
    _open = _flap if talk > 0.01 else 1.0
    if expr_k in ("grin", "wink"):
        hw, hh = 5.5, 4.5 * (0.3 + 0.7 * _open)
        d.pieslice(_bb(mx, my, hw, hh), 0, 180, fill=INK)
        d.polygon([FP(mx - hw * 0.72, my - 0.2), FP(mx + hw * 0.72, my - 0.2),
                   FP(mx + hw * 0.55, my + hh * 0.38), FP(mx - hw * 0.55, my + hh * 0.38)], fill=WHITE)
    elif expr_k in ("beam", "laugh"):
        hw, hh = 6.8, 6.0 * (0.35 + 0.65 * _open)
        d.pieslice(_bb(mx, my, hw, hh), 0, 180, fill=INK)
        d.polygon([FP(mx - hw * 0.72, my - 0.2), FP(mx + hw * 0.72, my - 0.2),
                   FP(mx + hw * 0.55, my + hh * 0.38), FP(mx - hw * 0.55, my + hh * 0.38)], fill=WHITE)
    elif expr_k == "smile":
        d.arc(_bb(mx, my - 1.0, 5.0, 3.4), 20, 160, fill=INK, width=max(1, int(round(1.7 * hu))))
    elif expr_k in ("smugsmile", "smirk", "sly"):
        d.arc(_bb(mx + 1.0, my - 1.5, 4.6, 3.0), 15, 150, fill=INK, width=max(1, int(round(1.7 * hu))))
        _thick([(mx + 4.4, my + 1.6), (mx + 5.4, my + 0.2)], 1.5)
    elif expr_k == "angry":
        d.arc(_bb(mx, my + 1.5, 5.0, 3.4), 180, 360, fill=INK, width=max(1, int(round(2.0 * hu))))
    elif expr_k == "shock":
        d.ellipse(_bb(mx, my + 1.5, 2.8, 3.8), fill=INK)
    elif expr_k == "sleepy":
        d.ellipse(_bb(mx, my + 1.0, 2.1, 2.6 * (0.6 + 0.5 * _open)), fill=INK)
    elif expr_k == "nervous":
        d.rounded_rectangle(_bb(mx, my + 0.5, 4.6, 2.2), radius=1.0 * hu, outline=INK,
                            width=max(1, int(round(1.3 * hu))))
        for gx in (-1.5, 0.0, 1.5):
            _thick([(mx + gx, my - 1.4), (mx + gx, my + 2.4)], 0.9)
    else:  # neutral / bored / stern / think: small flat line
        _thick([(mx - 3.2, my), (mx + 3.2, my)], 1.5)

    if freckles:
        for sgn in (-1, 1):
            for dx, dy in ((4.6, 4.2), (5.6, 5.4), (3.8, 5.6)):
                fx2 = hc[0] + sgn * dx * hu
                fy2 = hc[1] + dy * hu + face_dy
                r2 = 0.85 * hu
                d.ellipse([fx2 - r2, fy2 - r2, fx2 + r2, fy2 + r2], fill=INK)
    if glasses:
        for sgn in (-1, 1):
            ex2 = hc[0] + sgn * 7.0 * hu
            ey2 = hc[1] + face_dy
            r2 = 4.6 * hu
            d.ellipse([ex2 - r2, ey2 - r2, ex2 + r2, ey2 + r2], outline=INK,
                      width=max(1, int(0.7 * hu)))
        d.line([(hc[0] - 2.4 * hu, hc[1] + 3.0 * hu + face_dy),
                (hc[0] + 2.4 * hu, hc[1] + 3.0 * hu + face_dy)], fill=INK,
               width=max(1, int(0.7 * hu)))

    # ---- headwear by outfit
    if outfit == "beanie":
        cc = (hc[0] + 1 * hu, hc[1] - 12 * hu)
        crx, cry = 22.5 * hu, 16.5 * hu
        band_y = cc[1] + 2.0 * hu
        dome = []
        for i in range(25):
            th = math.pi * i / 24
            dome.append((cc[0] - crx * math.cos(th), cc[1] - cry * math.sin(th)))
        dome += [(cc[0] + crx, band_y), (cc[0] - crx, band_y)]
        d.polygon(dome, fill=cap_band, outline=INK, width=max(1, int(round(1.4 * hu))))
        d.rounded_rectangle([hc[0] - 22.5 * hu, band_y - 1 * hu, hc[0] + 23.5 * hu, band_y + 5.0 * hu],
                            radius=2.2 * hu, fill=band_dark, outline=INK, width=max(1, int(round(1.3 * hu))))
        for i in range(9):
            lx = hc[0] - 19 * hu + i * 4.7 * hu
            d.line([(lx, band_y - 0.4 * hu), (lx, band_y + 4.4 * hu)], fill=INK, width=max(1, int(0.55 * hu)))
        pom = (cc[0] + 3 * hu, cc[1] - cry - 1.5 * hu)
        d.ellipse([pom[0] - 3.4 * hu, pom[1] - 3.4 * hu, pom[0] + 3.4 * hu, pom[1] + 3.4 * hu],
                  fill=WHITE, outline=INK, width=max(1, int(1.0 * hu)))
    elif outfit == "sporty":
        d.rounded_rectangle([hc[0] - rx - 1.5 * hu, hc[1] - 10.0 * hu, hc[0] + rx + 1.5 * hu, hc[1] - 5.2 * hu],
                            radius=2.0 * hu, fill=cap_band, outline=INK, width=max(1, int(round(1.2 * hu))))
        for k in range(2):
            tx = hc[0] - rx + (1.5 + k * 3.2) * hu
            d.polygon([(tx, hc[1] - 4 * hu), (tx + 2.6 * hu, hc[1] - 3.2 * hu),
                       (tx + 1.2 * hu, hc[1] + 5.5 * hu), (tx - 1.2 * hu, hc[1] + 4.2 * hu)],
                      fill=cap_band, outline=INK, width=max(1, int(0.8 * hu)))
    elif outfit in ("dress", "turtleneck"):
        cc = (hc[0] + 1 * hu, hc[1] - 10 * hu)
        crx, cry = 21.0 * hu, 15.0 * hu
        swoop = []
        for i in range(25):
            th = math.pi * i / 24
            swoop.append((cc[0] - crx * math.cos(th), cc[1] - cry * math.sin(th)))
        for i in range(24, -1, -1):
            th = math.pi * i / 24
            swoop.append((cc[0] - crx * math.cos(th), cc[1] + (2.0 + 1.6 * math.sin(i * 1.7)) * hu))
        d.polygon(swoop, fill=hair_c, outline=INK, width=max(1, int(round(1.3 * hu))))
        if outfit == "dress":
            bx, by = hc[0] + 10 * hu, hc[1] - 15 * hu
            d.polygon([(bx, by), (bx - 7.5 * hu, by - 4.5 * hu), (bx - 7.5 * hu, by + 4.5 * hu)],
                      fill=cap_band, outline=INK, width=max(1, int(0.9 * hu)))
            d.polygon([(bx, by), (bx + 7.5 * hu, by - 4.5 * hu), (bx + 7.5 * hu, by + 4.5 * hu)],
                      fill=cap_band, outline=INK, width=max(1, int(0.9 * hu)))
            d.ellipse([bx - 2.0 * hu, by - 2.0 * hu, bx + 2.0 * hu, by + 2.0 * hu],
                      fill=cap_band, outline=INK, width=max(1, int(0.9 * hu)))
    elif outfit == "hoodie":
        pass  # hood drawn around the head above
    else:
        # ---- cap: dome, piping, seam, button, red band
        cc = (hc[0] + 1 * hu, hc[1] - 13 * hu)
        crx, cry = 22.0 * hu, 15.5 * hu
        band_y = cc[1] + 3.5 * hu
        dome = []
        for i in range(25):
            th = math.pi * i / 24
            dome.append((cc[0] - crx * math.cos(th), cc[1] - cry * math.sin(th)))
        dome += [(cc[0] + crx, band_y), (cc[0] - crx, band_y)]
        d.polygon(dome, fill=cap_dome, outline=INK, width=max(1, int(round(1.4 * hu))))
        pipe = []
        for i in range(21):
            th = math.pi * (0.08 + 0.84 * i / 20)
            pipe.append((cc[0] - 19.0 * hu * math.cos(th), cc[1] - 0.5 * hu - 13 * hu * math.sin(th)))
        d.line(pipe, fill=cap_band, width=max(1, int(1.0 * hu)), joint="curve")
        d.line([(cc[0] + 1 * hu, cc[1] - cry + 1 * hu), (cc[0] + 1.5 * hu, band_y)], fill=SEAM,
               width=max(1, int(0.55 * hu)))
        d.rounded_rectangle([hc[0] - 22.0 * hu, band_y - 0.5 * hu, hc[0] + 23.0 * hu, band_y + 5.5 * hu],
                            radius=2.6 * hu, fill=cap_band, outline=INK, width=max(1, int(round(1.3 * hu))))
        d.line([(hc[0] - 19 * hu, band_y + 2.6 * hu), (hc[0] + 20 * hu, band_y + 2.6 * hu)], fill=INK,
               width=max(1, int(0.7 * hu)))
        btn = (cc[0] + 4 * hu, cc[1] - cry + 1.5 * hu)
        d.ellipse([btn[0] - 1.9 * hu, btn[1] - 1.9 * hu, btn[0] + 1.9 * hu, btn[1] + 1.9 * hu],
                  fill=cap_band, outline=INK, width=max(1, int(0.8 * hu)))
        if outfit == "jacket":  # backwards cap brim
            d.polygon([(hc[0] - rx - 1 * hu, band_y + 0.5 * hu), (hc[0] - rx - 10 * hu, band_y - 3.5 * hu),
                       (hc[0] - rx - 10.5 * hu, band_y + 1.5 * hu), (hc[0] - rx - 1 * hu, band_y + 5 * hu)],
                      fill=cap_band, outline=INK, width=max(1, int(1.1 * hu)))

    if wv > 0.05 or pv > 0.05 or pose_active_n:  # raised arms redrawn over the cap so hands stay visible
        _limb(d, Pt(sh_n), Pt(elb_n), lw_arm, BROWN)
        _limb(d, Pt(elb_n), Pt(hand_n), lw_arm, BROWN)
        _hcn2 = Pt(hand_n)
        d.ellipse([_hcn2[0] - 2.6 * u, _hcn2[1] - 2.6 * u, _hcn2[0] + 2.6 * u, _hcn2[1] + 2.6 * u],
                  fill=HAND_C, outline=INK, width=max(1, int(0.5 * u)))
    if flip:
        tile = tile.transpose(Image.FLIP_LEFT_RIGHT)
        ox = W - ox
    return tile, ox, oy


def draw_caption(img, text, cx, cy, size, pop=1.0):
    """Big bold rick-clip word: white Luckiest Guy, thick black outline, pop-in scale."""
    if pop <= 0.01:
        return
    sc = min(1.02, 0.88 + 0.14 * ease_out_back(clamp(pop, 0, 1.0))) if pop < 1.0 else 1.0
    fs = max(8, int(size * max(sc, 0.01)))
    font = ImageFont.truetype(FONT_PATH, fs)
    tile = Image.new("RGBA", (img.size[0], int(fs * 2.2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.text((cx, fs * 0.55), text, font=font, fill=(255, 255, 255, 255), anchor="mm",
           stroke_width=max(2, int(fs * 0.17)), stroke_fill=(10, 8, 8, 255))
    tile = tile.rotate(-2, resample=Image.BICUBIC, expand=False)
    img.alpha_composite(tile, (0, int(cy - fs * 1.1)))


def draw_dirt_sprout(img, x, gy, u_px, grow=0.0):
    """Little dirt mound + sprout at the planting spot."""
    d = ImageDraw.Draw(img)
    mud = (110, 78, 48, 255)
    mud2 = (86, 58, 36, 255)
    d.ellipse([x - 9 * hu_px, gy - 2.6 * hu_px, x + 9 * hu_px, gy + 2.2 * hu_px], fill=mud)
    for dx, dy, r in ((-5, -1.5, 1.6), (3.5, -2.2, 1.3), (6.5, -0.8, 1.0), (-1, -3.0, 1.1)):
        d.ellipse([x + (dx - r) * hu_px, gy + (dy - r) * hu_px, x + (dx + r) * hu_px, gy + (dy + r) * hu_px],
                  fill=mud2)
    if grow > 0.01:
        g = ease_out_back(clamp(grow))
        top = gy - 2 * hu_px - 11 * hu_px * g
        d.line([(x, gy - 1.5 * hu_px), (x + 1.2 * hu_px * g, top)], fill=(46, 160, 60, 255),
               width=max(2, int(0.7 * hu_px)), joint="curve")
        for sgn, ang in ((-1, -0.7), (1, 0.7)):
            ex = x + 1.2 * hu_px * g + sgn * 4.6 * hu_px * g
            ey = top + 1.6 * hu_px * g
            d.ellipse([ex - 3.4 * hu_px * g, ey - 1.7 * hu_px * g, ex + 3.4 * hu_px * g, ey + 1.7 * hu_px * g],
                      fill=(74, 198, 86, 255), outline=(30, 110, 40, 255), width=1)
