// Small software renderer for blocky scenes: sun shadows, ambient occlusion,
// point lights, water reflections, bloom, depth of field and billboard sprites.
#include <cstdint>
#include <cmath>
#include <cstring>
#include <vector>
#include <algorithm>

#define API extern "C"
static const float PI_F = 3.14159265358979f;

struct V3 { float x, y, z; };
static inline V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V3 operator-(V3 a) { return {-a.x, -a.y, -a.z}; }
static inline V3 operator*(V3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static inline V3 operator*(V3 a, V3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static inline float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline V3 normalize(V3 a) { float l = std::sqrt(dot(a, a)); return l > 1e-12f ? a * (1.f / l) : V3{0, 1, 0}; }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline V3 lerp3(V3 a, V3 b, float t) { return a + (b - a) * t; }
static inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
static inline float fractf(float x) { return x - std::floor(x); }
static inline float hashf(int x, int y) {
    uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return ((h ^ (h >> 16)) & 0xffffff) / 16777216.0f;
}
static float vnoise(float x, float y) {
    int ix = (int)std::floor(x), iy = (int)std::floor(y);
    float fx = x - ix, fy = y - iy;
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
    return lerpf(lerpf(hashf(ix, iy), hashf(ix + 1, iy), fx), lerpf(hashf(ix, iy + 1), hashf(ix + 1, iy + 1), fx), fy);
}

enum { NOSHADOW = 1, UNLIT = 2, WATER = 4, TEXTURED = 8, BRICK = 16, GRID = 32, CHAR = 64,
       TWOSIDED = 128, GRASS = 256, NOAO = 512, WOOD = 1024, NOISE = 2048, STUD = 4096 };

// ---------------- textures ----------------
struct Level { int w, h; std::vector<float> px; };
static std::vector<Level> g_lin[2048], g_srgb[2048];

static float s2l(float c) { return c <= 0.04045f ? c / 12.92f : std::pow((c + 0.055f) / 1.055f, 2.4f); }

static void build_mips(std::vector<Level>& m) {
    while (m.back().w > 1 || m.back().h > 1) {
        const Level a = m.back();
        Level b; b.w = std::max(1, a.w / 2); b.h = std::max(1, a.h / 2);
        b.px.assign((size_t)b.w * b.h * 4, 0.f);
        for (int y = 0; y < b.h; y++) for (int x = 0; x < b.w; x++) {
            int x0 = std::min(2 * x, a.w - 1), x1 = std::min(2 * x + 1, a.w - 1);
            int y0 = std::min(2 * y, a.h - 1), y1 = std::min(2 * y + 1, a.h - 1);
            for (int c = 0; c < 4; c++)
                b.px[(y * b.w + x) * 4 + c] = 0.25f * (a.px[(y0 * a.w + x0) * 4 + c] + a.px[(y0 * a.w + x1) * 4 + c] +
                                                      a.px[(y1 * a.w + x0) * 4 + c] + a.px[(y1 * a.w + x1) * 4 + c]);
        }
        m.push_back(std::move(b));
    }
}

API void set_texture(int id, int w, int h, const uint8_t* rgba) {
    Level L, S;
    L.w = S.w = w; L.h = S.h = h;
    L.px.resize((size_t)w * h * 4); S.px.resize((size_t)w * h * 4);
    for (int i = 0; i < w * h; i++) {
        float a = rgba[i * 4 + 3] / 255.f;
        for (int c = 0; c < 3; c++) {
            float s = rgba[i * 4 + c] / 255.f;
            S.px[i * 4 + c] = s * a;
            L.px[i * 4 + c] = s2l(s) * a;
        }
        S.px[i * 4 + 3] = L.px[i * 4 + 3] = a;
    }
    g_lin[id].clear(); g_lin[id].push_back(L); build_mips(g_lin[id]);
    g_srgb[id].clear(); g_srgb[id].push_back(S); build_mips(g_srgb[id]);
}

static inline void bilin(const Level& L, float u, float v, float* o) {
    float x = clampf(u, 0, 1) * L.w - 0.5f, y = clampf(v, 0, 1) * L.h - 0.5f;
    int x0 = (int)std::floor(x), y0 = (int)std::floor(y);
    float fx = x - x0, fy = y - y0;
    int x1 = std::min(x0 + 1, L.w - 1), y1 = std::min(y0 + 1, L.h - 1);
    x0 = std::max(x0, 0); y0 = std::max(y0, 0);
    const float* p00 = &L.px[(y0 * L.w + x0) * 4];
    const float* p10 = &L.px[(y0 * L.w + x1) * 4];
    const float* p01 = &L.px[(y1 * L.w + x0) * 4];
    const float* p11 = &L.px[(y1 * L.w + x1) * 4];
    for (int c = 0; c < 4; c++)
        o[c] = (p00[c] * (1 - fx) + p10[c] * fx) * (1 - fy) + (p01[c] * (1 - fx) + p11[c] * fx) * fy;
}

struct Scene {
    const float *pos, *nrm, *uv, *col;
    const int32_t *mat, *tex;
    const float* emis;
    int n;
};
struct Cam { V3 o, r, u, f; float tx, ty; };
struct Env {
    V3 sundir, suncol, zenith, horizon, ambsky, ambgnd, fog;
    float fogd, fogs, exposure, sat, stars, time, bloom, thresh, vig, sext;
    V3 scen;
    float sundisc, moon, ao, aor, water, refl, focus, dofmax;
    V3 tint;
    float shstr, clouds;
};

static Cam make_cam(const float* c, float aspect) {
    Cam k;
    k.o = {c[0], c[1], c[2]};
    V3 t = {c[3], c[4], c[5]};
    k.f = normalize(t - k.o);
    V3 r = normalize(cross(k.f, {0, 1, 0}));
    V3 u = cross(r, k.f);
    float cs = std::cos(c[7]), sn = std::sin(c[7]);
    k.r = r * cs + u * sn;
    k.u = u * cs - r * sn;
    k.ty = std::tan(c[6] * PI_F / 360.f);
    k.tx = k.ty * aspect;
    return k;
}

struct Clip { float x, y, z, b1, b2; };
static const float NEARZ = 0.08f;

static void raster(const Scene& s, const Cam& c, int W, int H, float* zb, int32_t* tb, float* bb,
                   V3* tnv, uint8_t* tlv, bool mirror, float wl) {
    float kx = 0.5f * W / c.tx, ky = 0.5f * H / c.ty;
    for (int i = 0; i < s.n; i++) {
        int m = s.mat[i];
        if (mirror && (m & WATER)) continue;
        const float* p = s.pos + (size_t)i * 9;
        V3 p0 = {p[0], p[1], p[2]}, p1 = {p[3], p[4], p[5]}, p2 = {p[6], p[7], p[8]};
        const float* nn = s.nrm + (size_t)i * 9;
        V3 na = {nn[0] + nn[3] + nn[6], nn[1] + nn[4] + nn[7], nn[2] + nn[5] + nn[8]};
        if (mirror) {
            if (p0.y < wl + 0.01f && p1.y < wl + 0.01f && p2.y < wl + 0.01f) continue;
            p0.y = 2 * wl - p0.y; p1.y = 2 * wl - p1.y; p2.y = 2 * wl - p2.y; na.y = -na.y;
        }
        V3 ng = cross(p1 - p0, p2 - p0);
        if (dot(ng, na) < 0) ng = -ng;
        if (!(m & TWOSIDED) && dot(ng, c.o - p0) <= 0) continue;

        V3 q[3] = {p0 - c.o, p1 - c.o, p2 - c.o};
        Clip in[3], out[6];
        for (int k = 0; k < 3; k++)
            in[k] = {dot(q[k], c.r), dot(q[k], c.u), dot(q[k], c.f), k == 1 ? 1.f : 0.f, k == 2 ? 1.f : 0.f};
        int no = 0;
        for (int k = 0; k < 3; k++) {
            Clip A = in[k], B = in[(k + 1) % 3];
            bool ia = A.z >= NEARZ, ib = B.z >= NEARZ;
            if (ia) out[no++] = A;
            if (ia != ib) {
                float t = (NEARZ - A.z) / (B.z - A.z);
                out[no++] = {lerpf(A.x, B.x, t), lerpf(A.y, B.y, t), NEARZ, lerpf(A.b1, B.b1, t), lerpf(A.b2, B.b2, t)};
            }
        }
        if (no < 3) continue;
        float sx[6], sy[6], iz[6], b1z[6], b2z[6];
        float mnx = 1e30f, mxx = -1e30f, mny = 1e30f, mxy = -1e30f;
        for (int k = 0; k < no; k++) {
            iz[k] = 1.f / out[k].z;
            sx[k] = 0.5f * W + out[k].x * iz[k] * kx;
            sy[k] = 0.5f * H - out[k].y * iz[k] * ky;
            b1z[k] = out[k].b1 * iz[k];
            b2z[k] = out[k].b2 * iz[k];
            mnx = std::min(mnx, sx[k]); mxx = std::max(mxx, sx[k]);
            mny = std::min(mny, sy[k]); mxy = std::max(mxy, sy[k]);
        }
        if (mxx < 0 || mnx > W || mxy < 0 || mny > H) continue;
        if (tnv) tnv[i] = normalize({dot(ng, c.r), dot(ng, c.u), dot(ng, c.f)});

        const Level* TL = nullptr;
        const float* uvp = s.uv + (size_t)i * 6;
        if ((m & TEXTURED) && s.tex[i] >= 0 && !g_lin[s.tex[i]].empty()) {
            const std::vector<Level>& mm = g_lin[s.tex[i]];
            float area = 0;
            for (int k = 1; k + 1 < no; k++)
                area += std::fabs((sx[k] - sx[0]) * (sy[k + 1] - sy[0]) - (sy[k] - sy[0]) * (sx[k + 1] - sx[0]));
            float tarea = std::fabs((uvp[2] - uvp[0]) * (uvp[5] - uvp[1]) - (uvp[3] - uvp[1]) * (uvp[4] - uvp[0])) *
                          mm[0].w * mm[0].h;
            float lod = 0.5f * std::log2(std::max(tarea / std::max(area, 1e-3f), 1e-6f));
            int lvl = (int)clampf(std::floor(lod + 0.3f), 0, (float)mm.size() - 1);
            if (tlv) tlv[i] = (uint8_t)lvl;
            TL = &mm[lvl];
        }

        for (int k = 1; k + 1 < no; k++) {
            int a = 0, b = k, d = k + 1;
            float area = (sx[b] - sx[a]) * (sy[d] - sy[a]) - (sy[b] - sy[a]) * (sx[d] - sx[a]);
            if (std::fabs(area) < 1e-7f) continue;
            if (area < 0) { std::swap(b, d); area = -area; }
            float x0 = sx[a], y0 = sy[a], x1 = sx[b], y1 = sy[b], x2 = sx[d], y2 = sy[d];
            int minx = std::max(0, (int)std::floor(std::max(-10.f, std::min({x0, x1, x2}))));
            int maxx = std::min(W - 1, (int)std::ceil(std::min((float)W + 10, std::max({x0, x1, x2}))));
            int miny = std::max(0, (int)std::floor(std::max(-10.f, std::min({y0, y1, y2}))));
            int maxy = std::min(H - 1, (int)std::ceil(std::min((float)H + 10, std::max({y0, y1, y2}))));
            if (minx > maxx || miny > maxy) continue;
            float inv = 1.f / area;
            float d12 = -(y2 - y1), d20 = -(y0 - y2), d01 = -(y1 - y0);
            for (int y = miny; y <= maxy; y++) {
                float py = y + 0.5f, px = minx + 0.5f;
                float e12 = (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1);
                float e20 = (x0 - x2) * (py - y2) - (y0 - y2) * (px - x2);
                float e01 = (x1 - x0) * (py - y0) - (y1 - y0) * (px - x0);
                float lo = 0, hi = (float)(maxx - minx);
                const float es[3] = {e12, e20, e01}, ds[3] = {d12, d20, d01};
                bool empty = false;
                for (int e = 0; e < 3; e++) {
                    if (ds[e] > 0) lo = std::max(lo, -es[e] / ds[e]);
                    else if (ds[e] < 0) hi = std::min(hi, -es[e] / ds[e]);
                    else if (es[e] < 0) empty = true;
                }
                if (empty || lo > hi + 1) continue;
                int xa = minx + std::max(0, (int)std::floor(lo) - 1);
                int xb = std::min(maxx, minx + (int)std::ceil(hi) + 1);
                float off = (float)(xa - minx);
                e12 += d12 * off; e20 += d20 * off; e01 += d01 * off;
                size_t idx = (size_t)y * W + xa;
                for (int x = xa; x <= xb; x++, idx++, e12 += d12, e20 += d20, e01 += d01) {
                    if (e12 < 0 || e20 < 0 || e01 < 0) continue;
                    float w0 = e12 * inv, w1 = e20 * inv, w2 = e01 * inv;
                    float z = 1.f / (w0 * iz[a] + w1 * iz[b] + w2 * iz[d]);
                    if (z >= zb[idx]) continue;
                    float B1 = (w0 * b1z[a] + w1 * b1z[b] + w2 * b1z[d]) * z;
                    float B2 = (w0 * b2z[a] + w1 * b2z[b] + w2 * b2z[d]) * z;
                    if (TL) {
                        float B0 = 1 - B1 - B2, o[4];
                        bilin(*TL, B0 * uvp[0] + B1 * uvp[2] + B2 * uvp[4], B0 * uvp[1] + B1 * uvp[3] + B2 * uvp[5], o);
                        if (o[3] < 0.45f) continue;
                    }
                    zb[idx] = z; tb[idx] = i; bb[idx * 2] = B1; bb[idx * 2 + 1] = B2;
                }
            }
        }
    }
}

// ---------------- shadow map ----------------
struct Light { V3 R, U, D, center; float ext; int S; };

static void shadow_raster(const Scene& s, const Light& L, float* sm) {
    int S = L.S;
    for (int i = 0; i < s.n; i++) {
        if (s.mat[i] & (NOSHADOW | UNLIT | WATER)) continue;
        const float* p = s.pos + (size_t)i * 9;
        float sx[3], sy[3], sz[3];
        for (int k = 0; k < 3; k++) {
            V3 q = V3{p[k * 3], p[k * 3 + 1], p[k * 3 + 2]} - L.center;
            sx[k] = (dot(q, L.R) / L.ext * 0.5f + 0.5f) * S;
            sy[k] = (dot(q, L.U) / L.ext * 0.5f + 0.5f) * S;
            sz[k] = dot(q, L.D);
        }
        float area = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sy[1] - sy[0]) * (sx[2] - sx[0]);
        if (std::fabs(area) < 1e-7f) continue;
        int b = 1, d = 2;
        if (area < 0) { b = 2; d = 1; area = -area; }
        float x0 = sx[0], y0 = sy[0], x1 = sx[b], y1 = sy[b], x2 = sx[d], y2 = sy[d];
        int minx = std::max(0, (int)std::floor(std::max(-10.f, std::min({x0, x1, x2}))));
        int maxx = std::min(S - 1, (int)std::ceil(std::min((float)S + 10, std::max({x0, x1, x2}))));
        int miny = std::max(0, (int)std::floor(std::max(-10.f, std::min({y0, y1, y2}))));
        int maxy = std::min(S - 1, (int)std::ceil(std::min((float)S + 10, std::max({y0, y1, y2}))));
        float inv = 1.f / area;
        for (int y = miny; y <= maxy; y++) {
            float py = y + 0.5f, px = minx + 0.5f;
            float e12 = (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1);
            float e20 = (x0 - x2) * (py - y2) - (y0 - y2) * (px - x2);
            float e01 = (x1 - x0) * (py - y0) - (y1 - y0) * (px - x0);
            for (int x = minx; x <= maxx; x++, e12 -= (y2 - y1), e20 -= (y0 - y2), e01 -= (y1 - y0)) {
                if (e12 < 0 || e20 < 0 || e01 < 0) continue;
                float z = (e12 * sz[0] + e20 * sz[b] + e01 * sz[d]) * inv;
                size_t idx = (size_t)y * S + x;
                if (z < sm[idx]) sm[idx] = z;
            }
        }
    }
}

static inline float shadow_lookup(const float* sm, const Light& L, V3 p) {
    V3 q = p - L.center;
    float sx = (dot(q, L.R) / L.ext * 0.5f + 0.5f) * L.S - 0.5f;
    float sy = (dot(q, L.U) / L.ext * 0.5f + 0.5f) * L.S - 0.5f;
    float z = dot(q, L.D) - 0.06f;
    float ffx = std::floor(sx), ffy = std::floor(sy);
    int x0 = (int)ffx - 1, y0 = (int)ffy - 1;
    if (x0 < 0 || y0 < 0 || x0 + 3 >= L.S || y0 + 3 >= L.S) return 1.f;
    float fx = sx - ffx, fy = sy - ffy;
    float wx[4] = {1 - fx, 1, 1, fx}, wy[4] = {1 - fy, 1, 1, fy};
    float sum = 0;
    for (int j = 0; j < 4; j++) {
        const float* row = sm + (size_t)(y0 + j) * L.S + x0;
        for (int i = 0; i < 4; i++) sum += wx[i] * wy[j] * (z <= row[i] ? 1.f : 0.f);
    }
    return sum / 9.f;
}

// ---------------- ambient occlusion (half resolution) ----------------
static void ssao(const float* zb, const int32_t* tb, const V3* tnv, int W, int H, const Cam& c, float radius,
                 float strength, std::vector<float>& ao) {
    int hw = W / 2, hh = H / 2;
    ao.assign((size_t)hw * hh, 1.f);
    const int NS = 9;
    float ox[16][NS], oy[16][NS];
    for (int r = 0; r < 16; r++) for (int k = 0; k < NS; k++) {
        float a = k * 2.39996f + r * 0.3927f * 7.f;
        float rr = std::sqrt((k + 0.6f) / NS);
        ox[r][k] = std::cos(a) * rr; oy[r][k] = std::sin(a) * rr;
    }
    float pix = 0.5f * H / c.ty;
    float ax = c.tx * 2.f / W, ay = c.ty * 2.f / H;
    float maxd2 = radius * radius * 2.f;
    for (int y = 0; y < hh; y++) for (int x = 0; x < hw; x++) {
        int ix = 2 * x, iy = 2 * y;
        size_t id0 = (size_t)iy * W + ix;
        int id = tb[id0];
        if (id < 0) continue;
        float z = zb[id0];
        if (z > 160.f) continue;
        V3 P = {((ix + 0.5f) * ax - c.tx) * z, (c.ty - (iy + 0.5f) * ay) * z, z};
        V3 n = tnv[id];
        if (dot(n, P) > 0) n = -n;
        float rpx = clampf(radius * pix / z, 3.f, 90.f);
        int rot = ((x & 3) << 2) | (y & 3);
        float occ = 0;
        for (int k = 0; k < NS; k++) {
            int px = ix + (int)(ox[rot][k] * rpx), py = iy + (int)(oy[rot][k] * rpx);
            if (px < 0 || py < 0 || px >= W || py >= H) continue;
            float pz = zb[(size_t)py * W + px];
            if (pz > 1e20f) continue;
            V3 v = V3{((px + 0.5f) * ax - c.tx) * pz, (c.ty - (py + 0.5f) * ay) * pz, pz} - P;
            float d2 = dot(v, v);
            if (d2 > maxd2) continue;
            float cosv = dot(v, n) / (std::sqrt(d2) + 1e-4f) - 0.12f;
            if (cosv > 0) occ += cosv * (1 - d2 / maxd2);
        }
        ao[(size_t)y * hw + x] = clampf(1 - strength * occ * 2.4f / NS, 0.3f, 1.f);
    }
    std::vector<float> tmp = ao;
    for (int y = 0; y < hh; y++) for (int x = 0; x < hw; x++) {
        float z = zb[(size_t)(2 * y) * W + 2 * x];
        float sum = 0; int n = 0;
        for (int j = -2; j < 2; j++) for (int i = -2; i < 2; i++) {
            int xx = x + i, yy = y + j;
            if (xx < 0 || yy < 0 || xx >= hw || yy >= hh) continue;
            float zz = zb[(size_t)(2 * yy) * W + 2 * xx];
            if (std::fabs(zz - z) < 0.3f + z * 0.02f) { sum += tmp[(size_t)yy * hw + xx]; n++; }
        }
        if (n) ao[(size_t)y * hw + x] = sum / n;
    }
}

// ---------------- sky ----------------
static inline V3 sky_color(V3 d, const Env& e) {
    float t = clampf(d.y, 0, 1);
    V3 c = lerp3(e.horizon, e.zenith, std::sqrt(t));
    if (d.y < 0) c = lerp3(e.horizon, e.fog, clampf(-d.y * 6.f, 0, 1));
    float sd = dot(d, e.sundir);
    if (sd > 0) {
        float s2 = sd * sd, s4 = s2 * s2, s8 = s4 * s4, s16 = s8 * s8, s64 = s16 * s16 * s16 * s16;
        c = c + e.suncol * (s64 * 0.18f + s8 * 0.05f);
    }
    if (e.sundisc > 0 && sd > e.sundisc) {
        float k = clampf((sd - e.sundisc) / (1 - e.sundisc) * 6.f, 0, 1);
        if (e.moon > 0.5f) c = lerp3(c, V3{1.5f, 1.6f, 1.9f}, k);
        else c = c + e.suncol * (3.f * k);
    }
    if (e.clouds > 0 && d.y > 0.0f) {
        float k = 1.f / (d.y + 0.16f);
        float u = d.x * k * 1.25f + e.time * 0.012f, v = d.z * k * 1.25f;
        float n = vnoise(u, v) * 0.52f + vnoise(u * 2.1f + 7.3f, v * 2.1f) * 0.28f + vnoise(u * 4.3f, v * 4.3f + 3.1f) * 0.14f +
                  vnoise(u * 9.1f, v * 9.1f) * 0.06f;
        float cov = clampf((n - 0.50f) / 0.17f, 0, 1);
        cov = cov * cov * (3 - 2 * cov) * clampf(d.y * 7.f, 0, 1);
        V3 lit = lerp3(e.horizon, V3{1.f, 1.f, 1.f}, 0.72f) * 1.04f + e.suncol * 0.03f;
        V3 shade = lerp3(e.horizon, e.zenith, 0.3f);
        V3 cc = lerp3(lit, shade, clampf((n - 0.68f) * 3.f, 0, 1));
        c = lerp3(c, cc, cov * e.clouds);
    }
    if (e.stars > 0 && d.y > 0.02f) {
        float th = std::atan2(d.x, d.z) * 90.f, ph = std::asin(clampf(d.y, -1, 1)) * 90.f;
        int ix = (int)std::floor(th), iy = (int)std::floor(ph);
        float h = hashf(ix, iy);
        if (h > 0.93f) {
            float cx = fractf(th) - 0.5f - (hashf(ix + 17, iy) - 0.5f) * 0.6f;
            float cy = fractf(ph) - 0.5f - (hashf(ix, iy + 31) - 0.5f) * 0.6f;
            float r = std::sqrt(cx * cx + cy * cy);
            float tw = 0.7f + 0.3f * std::sin(e.time * 3.f + h * 300.f);
            float b = clampf(1 - r / (0.07f + (h - 0.93f) * 1.2f), 0, 1);
            c = c + V3{1.f, 0.97f, 0.9f} * (b * b * 2.2f * e.stars * tw * clampf(d.y * 4.f, 0, 1));
        }
    }
    return c;
}

// ---------------- procedural surface detail ----------------
static inline void surface_detail(int m, V3 P, float dist, V3& a) {
    if (m & BRICK) {
        float bw = 0.55f, bh = 0.28f;
        int row = (int)std::floor(P.z / bh);
        float ox = (row & 1) ? bw * 0.5f : 0.f;
        int bx = (int)std::floor((P.x + ox) / bw);
        bool mortar = fractf((P.x + ox) / bw) < 0.07f || fractf(P.z / bh) < 0.12f;
        float fade = clampf(1 - (dist - 14.f) / 26.f, 0, 1);
        float v = mortar ? 0.62f : 0.84f + 0.32f * hashf(bx, row);
        a = a * lerpf(0.95f, v, fade);
    } else if (m & GRID) {
        float cell = 1.6f;
        float fx = fractf(P.x / cell), fz = fractf(P.z / cell);
        float fade = clampf(1 - (dist - 18.f) / 30.f, 0, 1);
        int cx = (int)std::floor(P.x / cell), cz = (int)std::floor(P.z / cell);
        float v = ((cx + cz) & 1) ? 0.93f : 1.04f;
        v *= 0.96f + 0.08f * hashf(cx, cz);
        if (fx < 0.035f || fz < 0.035f) v = 1.38f;
        a = a * lerpf(1.0f, v, fade);
    } else if (m & GRASS) {
        float n = vnoise(P.x * 1.3f, P.z * 1.3f) * 0.6f + vnoise(P.x * 6.f, P.z * 6.f) * 0.4f;
        float fade = clampf(1 - (dist - 16.f) / 30.f, 0, 1);
        a = a * (1.f + (n - 0.5f) * 0.42f * fade);
    } else if (m & WOOD) {
        float plank = 0.34f;
        int k = (int)std::floor((P.x) / plank);
        float v = 0.86f + 0.28f * hashf(k, 3);
        v *= 0.93f + 0.14f * vnoise(P.x * 14.f, P.z * 1.6f + k);
        if (fractf(P.x / plank) < 0.06f) v = 0.55f;
        a = a * lerpf(1.f, v, clampf(1 - (dist - 14.f) / 24.f, 0, 1));
    } else if (m & NOISE) {
        float n = vnoise(P.x * 9.f, (P.z + P.y) * 9.f);
        a = a * (1.f + (n - 0.5f) * 0.24f * clampf(1 - (dist - 8.f) / 20.f, 0, 1));
    }
}

// Classic studs: a round bump on every 1x1 cell of an upward face. Returns the shading normal.
static inline V3 stud_detail(V3 P, V3 N, V3 sun, float dist, V3& a) {
    float fade = clampf(1 - (dist - 55.f) / 70.f, 0, 1);
    if (fade <= 0 || N.y < 0.9f) return N;
    float fx = fractf(P.x) - 0.5f, fz = fractf(P.z) - 0.5f;
    float r = std::sqrt(fx * fx + fz * fz);
    float sl = std::sqrt(sun.x * sun.x + sun.z * sun.z) + 1e-4f;
    float away = -(fx * sun.x + fz * sun.z) / (sl * (r + 1e-4f));
    if (r < 0.30f) {
        float edge = clampf((r - 0.21f) / 0.07f, 0, 1);
        V3 n = normalize(V3{fx / (r + 1e-4f) * edge * 1.1f * fade, 1.f, fz / (r + 1e-4f) * edge * 1.1f * fade});
        a = a * (1.f + (0.085f - edge * 0.02f) * fade);
        return n;
    }
    if (r < 0.42f) {
        float k = clampf((0.42f - r) / 0.10f, 0, 1) * clampf(away * 0.8f + 0.35f, 0, 1);
        a = a * (1.f - 0.30f * k * fade);
    }
    return N;
}

static void blur_sep(std::vector<V3>& img, int w, int h, float sigma) {
    int r = (int)std::ceil(sigma * 2.2f);
    std::vector<float> k(2 * r + 1);
    float s = 0;
    for (int i = -r; i <= r; i++) { k[i + r] = std::exp(-0.5f * i * i / (sigma * sigma)); s += k[i + r]; }
    for (float& v : k) v /= s;
    std::vector<V3> tmp(img.size());
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        V3 a = {0, 0, 0};
        for (int i = -r; i <= r; i++) a = a + img[(size_t)y * w + std::min(w - 1, std::max(0, x + i))] * k[i + r];
        tmp[(size_t)y * w + x] = a;
    }
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        V3 a = {0, 0, 0};
        for (int i = -r; i <= r; i++) a = a + tmp[(size_t)std::min(h - 1, std::max(0, y + i)) * w + x] * k[i + r];
        img[(size_t)y * w + x] = a;
    }
}

static inline V3 bil3(const std::vector<V3>& img, int w, int h, float x, float y) {
    x = clampf(x, 0, (float)w - 1.001f); y = clampf(y, 0, (float)h - 1.001f);
    int x0 = (int)x, y0 = (int)y;
    float fx = x - x0, fy = y - y0;
    int x1 = std::min(x0 + 1, w - 1), y1 = std::min(y0 + 1, h - 1);
    return lerp3(lerp3(img[(size_t)y0 * w + x0], img[(size_t)y0 * w + x1], fx),
                 lerp3(img[(size_t)y1 * w + x0], img[(size_t)y1 * w + x1], fx), fy);
}

// Variable-radius box blur used for depth of field.
static void varblur(std::vector<V3>& img, int W, int H, const std::vector<float>& coc) {
    std::vector<V3> tmp(img.size());
    std::vector<V3> pre(std::max(W, H) + 1);
    for (int y = 0; y < H; y++) {
        pre[0] = {0, 0, 0};
        for (int x = 0; x < W; x++) pre[x + 1] = pre[x] + img[(size_t)y * W + x];
        for (int x = 0; x < W; x++) {
            int r = (int)(coc[(size_t)y * W + x] + 0.5f);
            int a = std::max(0, x - r), b = std::min(W - 1, x + r);
            tmp[(size_t)y * W + x] = r ? (pre[b + 1] - pre[a]) * (1.f / (b - a + 1)) : img[(size_t)y * W + x];
        }
    }
    for (int x = 0; x < W; x++) {
        pre[0] = {0, 0, 0};
        for (int y = 0; y < H; y++) pre[y + 1] = pre[y] + tmp[(size_t)y * W + x];
        for (int y = 0; y < H; y++) {
            int r = (int)(coc[(size_t)y * W + x] + 0.5f);
            int a = std::max(0, y - r), b = std::min(H - 1, y + r);
            img[(size_t)y * W + x] = r ? (pre[b + 1] - pre[a]) * (1.f / (b - a + 1)) : tmp[(size_t)y * W + x];
        }
    }
}

// ---------------- frame ----------------
static std::vector<float> g_z, g_b, g_sm, g_rz, g_rb, g_ao;
static std::vector<int32_t> g_t, g_rt;
static std::vector<V3> g_hdr, g_refl;
static std::vector<V3> g_tnv;
static std::vector<uint8_t> g_tlv;

API void render_frame(const float* pos, const float* nrm, const float* uv, const float* col, const int32_t* mat,
                      const int32_t* tex, const float* emis, int ntri, const float* lights, int nlights,
                      const float* camv, const float* ev, int W, int H, float ss, const float* sprites,
                      int nsprites, uint8_t* out) {
    Scene s = {pos, nrm, uv, col, mat, tex, emis, ntri};
    Env e;
    auto g3 = [&](int i) { return V3{ev[i], ev[i + 1], ev[i + 2]}; };
    e.sundir = normalize(g3(0)); e.suncol = g3(3); e.zenith = g3(6); e.horizon = g3(9);
    e.ambsky = g3(12); e.ambgnd = g3(15); e.fog = g3(18);
    e.fogd = ev[21]; e.fogs = ev[22]; e.exposure = ev[23]; e.sat = ev[24]; e.stars = ev[25]; e.time = ev[26];
    e.bloom = ev[27]; e.thresh = ev[28]; e.vig = ev[29]; e.sext = ev[30]; e.scen = g3(31);
    e.sundisc = ev[34]; e.moon = ev[35]; e.ao = ev[36]; e.aor = ev[37]; e.water = ev[38]; e.refl = ev[39];
    e.focus = ev[40]; e.dofmax = ev[41]; e.tint = g3(42); e.shstr = ev[45]; e.clouds = ev[46];

    int IW = (int)std::lround(W * ss), IH = (int)std::lround(H * ss);
    size_t N = (size_t)IW * IH;
    Cam cam = make_cam(camv, (float)W / H);
    g_z.assign(N, 1e30f); g_t.assign(N, -1); g_b.resize(N * 2);
    g_tnv.resize(ntri + 1); g_tlv.assign(ntri + 1, 0);
    raster(s, cam, IW, IH, g_z.data(), g_t.data(), g_b.data(), g_tnv.data(), g_tlv.data(), false, 0);

    Light L;
    L.S = 1536;
    L.D = -e.sundir;
    V3 upv = std::fabs(L.D.y) > 0.98f ? V3{1, 0, 0} : V3{0, 1, 0};
    L.R = normalize(cross(L.D, upv));
    L.U = cross(L.R, L.D);
    L.center = e.scen;
    L.ext = e.sext;
    bool use_sh = e.shstr > 0.001f;
    if (use_sh) {
        g_sm.assign((size_t)L.S * L.S, 1e30f);
        shadow_raster(s, L, g_sm.data());
    }
    bool use_ao = e.ao > 0.001f;
    if (use_ao) ssao(g_z.data(), g_t.data(), g_tnv.data(), IW, IH, cam, e.aor, e.ao, g_ao);

    bool has_water = false;
    for (int i = 0; i < ntri; i++) if (mat[i] & WATER) { has_water = true; break; }
    int RW = IW / 3, RH = IH / 3;
    if (has_water && e.refl > 0.5f) {
        size_t RN = (size_t)RW * RH;
        g_rz.assign(RN, 1e30f); g_rt.assign(RN, -1); g_rb.resize(RN * 2);
        std::vector<uint8_t> rlv(ntri + 1, 0);
        raster(s, cam, RW, RH, g_rz.data(), g_rt.data(), g_rb.data(), nullptr, rlv.data(), true, e.water);
        g_refl.resize(RN);
        for (int y = 0; y < RH; y++) for (int x = 0; x < RW; x++) {
            size_t idx = (size_t)y * RW + x;
            int id = g_rt[idx];
            float ndcx = (x + 0.5f) / RW * 2 - 1, ndcy = 1 - (y + 0.5f) / RH * 2;
            V3 ray = cam.f + cam.r * (ndcx * cam.tx) + cam.u * (ndcy * cam.ty);
            if (id < 0) { g_refl[idx] = sky_color(normalize(V3{ray.x, -ray.y, ray.z}), e); continue; }
            float b1 = g_rb[idx * 2], b2 = g_rb[idx * 2 + 1], b0 = 1 - b1 - b2;
            const float* nn = nrm + (size_t)id * 9;
            V3 Nn = normalize(V3{nn[0], nn[1], nn[2]} * b0 + V3{nn[3], nn[4], nn[5]} * b1 + V3{nn[6], nn[7], nn[8]} * b2);
            V3 a = {col[id * 3], col[id * 3 + 1], col[id * 3 + 2]};
            int m = mat[id];
            if ((m & TEXTURED) && tex[id] >= 0) {
                const float* u = uv + (size_t)id * 6;
                float o[4];
                bilin(g_lin[tex[id]][rlv[id]], b0 * u[0] + b1 * u[2] + b2 * u[4], b0 * u[1] + b1 * u[3] + b2 * u[5], o);
                float ia = 1.f / std::max(o[3], 1e-3f);
                a = a * V3{o[0] * ia, o[1] * ia, o[2] * ia};
            }
            V3 cc;
            if (m & UNLIT) cc = a * emis[id];
            else {
                float ndl = std::max(dot(Nn, e.sundir), 0.f);
                cc = a * (e.suncol * ndl + lerp3(e.ambgnd, e.ambsky, Nn.y * 0.5f + 0.5f)) + a * emis[id];
            }
            float z = g_rz[idx];
            float fg = 1 - std::exp(-std::max(0.f, z - e.fogs) * e.fogd);
            g_refl[idx] = lerp3(cc, e.fog, fg);
        }
    } else g_refl.clear();

    // tile light lists
    const int TS = 48;
    int ntx = (IW + TS - 1) / TS, nty = (IH + TS - 1) / TS;
    std::vector<std::vector<int>> tiles((size_t)ntx * nty);
    for (int l = 0; l < nlights; l++) {
        const float* lp = lights + l * 7;
        V3 q = V3{lp[0], lp[1], lp[2]} - cam.o;
        float vx = dot(q, cam.r), vy = dot(q, cam.u), vz = dot(q, cam.f), R = lp[6];
        if (vz + R < NEARZ) continue;
        int x0 = 0, x1 = IW - 1, y0 = 0, y1 = IH - 1;
        if (vz - R > 0.2f) {
            float zn = vz - R, zf = vz + R;
            float xa = vx - R, xb = vx + R, ya = vy - R, yb = vy + R;
            float sxa = xa < 0 ? xa / zn : xa / zf, sxb = xb > 0 ? xb / zn : xb / zf;
            float sya = ya < 0 ? ya / zn : ya / zf, syb = yb > 0 ? yb / zn : yb / zf;
            x0 = std::max(0, (int)((sxa / cam.tx * 0.5f + 0.5f) * IW));
            x1 = std::min(IW - 1, (int)((sxb / cam.tx * 0.5f + 0.5f) * IW));
            y0 = std::max(0, (int)((0.5f - syb / cam.ty * 0.5f) * IH));
            y1 = std::min(IH - 1, (int)((0.5f - sya / cam.ty * 0.5f) * IH));
        }
        if (x0 > x1 || y0 > y1) continue;
        for (int ty = y0 / TS; ty <= y1 / TS; ty++)
            for (int tx = x0 / TS; tx <= x1 / TS; tx++) tiles[(size_t)ty * ntx + tx].push_back(l);
    }

    // deferred shading
    g_hdr.resize(N);
    int hw = IW / 2, hh = IH / 2;
    V3 Lsun = e.sundir;
    for (int y = 0; y < IH; y++) {
        float ndcy = 1 - (y + 0.5f) / IH * 2;
        for (int x = 0; x < IW; x++) {
            size_t idx = (size_t)y * IW + x;
            float ndcx = (x + 0.5f) / IW * 2 - 1;
            V3 ray = cam.f + cam.r * (ndcx * cam.tx) + cam.u * (ndcy * cam.ty);
            int id = g_t[idx];
            if (id < 0) { g_hdr[idx] = sky_color(normalize(ray), e); continue; }
            float z = g_z[idx];
            V3 P = cam.o + ray * z;
            float b1 = g_b[idx * 2], b2 = g_b[idx * 2 + 1], b0 = 1 - b1 - b2;
            const float* nn = nrm + (size_t)id * 9;
            V3 Nn = normalize(V3{nn[0], nn[1], nn[2]} * b0 + V3{nn[3], nn[4], nn[5]} * b1 + V3{nn[6], nn[7], nn[8]} * b2);
            V3 V = normalize(-ray);
            int m = mat[id];
            if ((m & TWOSIDED) && dot(Nn, V) < 0) Nn = -Nn;
            V3 a = {col[id * 3], col[id * 3 + 1], col[id * 3 + 2]};
            if ((m & TEXTURED) && tex[id] >= 0) {
                const float* u = uv + (size_t)id * 6;
                float o[4];
                bilin(g_lin[tex[id]][g_tlv[id]], b0 * u[0] + b1 * u[2] + b2 * u[4], b0 * u[1] + b1 * u[3] + b2 * u[5], o);
                float ia = 1.f / std::max(o[3], 1e-3f);
                a = a * V3{o[0] * ia, o[1] * ia, o[2] * ia};
            }
            float fg = 1 - std::exp(-std::max(0.f, z - e.fogs) * e.fogd);
            V3 c;
            if (m & WATER) {
                float t = e.time;
                float nx = 0.030f * std::cos(P.x * 1.7f + P.z * 0.9f + t * 1.4f) + 0.018f * std::cos(P.z * 3.3f - P.x * 1.1f + t * 2.2f) +
                           (vnoise(P.x * 2.3f + t * 0.35f, P.z * 2.3f) - 0.5f) * 0.05f;
                float nz = 0.030f * std::sin(P.z * 1.9f + t * 1.1f) + 0.018f * std::sin(P.x * 2.9f + P.z * 1.3f - t * 1.9f) +
                           (vnoise(P.x * 2.3f, P.z * 2.3f - t * 0.35f) - 0.5f) * 0.05f;
                V3 wn = normalize(V3{nx, 1.f, nz});
                V3 R = wn * (2 * dot(wn, V)) - V;
                if (R.y < 0.01f) R.y = 0.01f;
                V3 rc;
                if (!g_refl.empty()) {
                    float k = IH * 0.22f / std::max(z * cam.ty, 0.5f);
                    rc = bil3(g_refl, RW, RH, (x + nx * k * 8) / 3.f - 0.5f, (y + std::fabs(nz) * k * 14) / 3.f - 0.5f);
                } else rc = sky_color(normalize(R), e);
                float cv = 1 - std::max(dot(wn, V), 0.f);
                float fres = 0.22f + 0.78f * cv * cv * cv;
                V3 deep = a * (e.ambsky + e.suncol * 0.25f);
                c = lerp3(deep, rc, clampf(fres * 1.15f, 0, 0.92f));
                float rs = std::max(dot(R, Lsun), 0.f);
                float g = std::pow(rs, 160.f);
                c = c + e.suncol * (g * 2.5f);
            } else if (m & UNLIT) {
                c = a * emis[id];
                fg *= 0.6f;
            } else {
                surface_detail(m, P, z, a);
                if (m & STUD) Nn = stud_detail(P, Nn, Lsun, z, a);
                float ndl = std::max(dot(Nn, Lsun), 0.f);
                float sh = 1;
                if (use_sh && ndl > 0) sh = shadow_lookup(g_sm.data(), L, P + Nn * 0.05f);
                sh = 1 - e.shstr * (1 - sh);
                float ao = 1;
                if (use_ao && !(m & NOAO)) {
                    float fx = clampf(x * 0.5f - 0.25f, 0, hw - 1.001f), fy = clampf(y * 0.5f - 0.25f, 0, hh - 1.001f);
                    int ax0 = (int)fx, ay0 = (int)fy;
                    float tfx = fx - ax0, tfy = fy - ay0;
                    const float* r0 = &g_ao[(size_t)ay0 * hw + ax0];
                    const float* r1 = &g_ao[(size_t)std::min(ay0 + 1, hh - 1) * hw + ax0];
                    ao = lerpf(lerpf(r0[0], r0[1], tfx), lerpf(r1[0], r1[1], tfx), tfy);
                }
                V3 light = e.suncol * (ndl * sh) + lerp3(e.ambgnd, e.ambsky, Nn.y * 0.5f + 0.5f) * ao;
                float aol = 0.45f + 0.55f * ao;
                for (int li : tiles[(size_t)(y / TS) * ntx + (x / TS)]) {
                    const float* lp = lights + li * 7;
                    V3 d = V3{lp[0], lp[1], lp[2]} - P;
                    float d2 = dot(d, d), r2 = lp[6] * lp[6];
                    if (d2 >= r2) continue;
                    float at = 1 - d2 / r2;
                    at *= at;
                    float nd = dot(Nn, d) / (std::sqrt(d2) + 1e-4f);
                    nd = std::max(nd * 0.65f + 0.35f, 0.f);
                    light = light + V3{lp[3], lp[4], lp[5]} * (at * nd * aol);
                }
                c = a * light + a * emis[id];
                if (ndl > 0) {
                    V3 Hh = normalize(Lsun + V);
                    float nh = std::max(dot(Nn, Hh), 0.f);
                    float n2 = nh * nh, n4 = n2 * n2, n8 = n4 * n4, n16 = n8 * n8, n32 = n16 * n16;
                    c = c + e.suncol * (n32 * sh * 0.06f);
                }
                if (m & CHAR) {
                    float rv = 1 - std::max(dot(Nn, V), 0.f);
                    float rim = rv * rv * rv;
                    c = c + (e.ambsky * 0.55f + e.suncol * 0.2f) * (rim * ao * 0.55f);
                }
            }
            if (fg > 0) {
                V3 fc = e.fog;
                float sd = dot(-V, Lsun);
                if (sd > 0) { float s2 = sd * sd; fc = fc + e.suncol * (s2 * s2 * s2 * 0.05f); }
                c = lerp3(c, fc, fg);
            }
            g_hdr[idx] = c;
        }
    }

    // bloom
    int bw = IW / 6, bh = IH / 6;
    std::vector<V3> b1img((size_t)bw * bh), b2img;
    if (e.bloom > 0) {
        for (int y = 0; y < bh; y++) for (int x = 0; x < bw; x++) {
            V3 a = {0, 0, 0};
            for (int j = 0; j < 6; j++) for (int i = 0; i < 6; i++) {
                V3 c = g_hdr[(size_t)(y * 6 + j) * IW + x * 6 + i] * e.exposure;
                float l = std::max({c.x, c.y, c.z});
                if (l > e.thresh) a = a + c * (std::min(l - e.thresh, 2.5f) / l);
            }
            b1img[(size_t)y * bw + x] = a * (1.f / 36.f);
        }
        b2img = b1img;
        blur_sep(b1img, bw, bh, 1.6f);
        int sw = bw / 3, sh2 = bh / 3;
        std::vector<V3> small((size_t)sw * sh2);
        for (int y = 0; y < sh2; y++) for (int x = 0; x < sw; x++) {
            V3 a = {0, 0, 0};
            for (int j = 0; j < 3; j++) for (int i = 0; i < 3; i++) a = a + b2img[(size_t)(y * 3 + j) * bw + x * 3 + i];
            small[(size_t)y * sw + x] = a * (1.f / 9.f);
        }
        blur_sep(small, sw, sh2, 3.2f);
        for (int y = 0; y < bh; y++) for (int x = 0; x < bw; x++)
            b1img[(size_t)y * bw + x] = b1img[(size_t)y * bw + x] * 0.7f + bil3(small, sw, sh2, (x + 0.5f) / 3.f - 0.5f, (y + 0.5f) / 3.f - 0.5f) * 0.8f;
    }

    // tonemap at internal resolution
    float invw = 2.f / IW, invh = 2.f / IH;
    for (int y = 0; y < IH; y++) {
        float vy = (y + 0.5f) * invh - 1;
        for (int x = 0; x < IW; x++) {
            size_t idx = (size_t)y * IW + x;
            V3 c = g_hdr[idx] * e.exposure;
            if (e.bloom > 0) c = c + bil3(b1img, bw, bh, (x + 0.5f) / 6.f - 0.5f, (y + 0.5f) / 6.f - 0.5f) * e.bloom;
            auto aces = [](float v) { return clampf((v * (2.51f * v + 0.03f)) / (v * (2.43f * v + 0.59f) + 0.14f), 0.f, 1.f); };
            c = {aces(c.x), aces(c.y), aces(c.z)};
            float lum = c.x * 0.2126f + c.y * 0.7152f + c.z * 0.0722f;
            c = V3{lum, lum, lum} + (c - V3{lum, lum, lum}) * e.sat;
            c = c * e.tint;
            float vx = (x + 0.5f) * invw - 1;
            float rr = vx * vx * 0.6f + vy * vy * 0.8f;
            c = c * (1 - e.vig * rr * rr * 0.6f - e.vig * rr * 0.12f);
            g_hdr[idx] = c;
        }
    }

    // downsample to output size (area filter)
    struct Tap { int i0, n; float w[4]; };
    auto taps = [](int dst, int src) {
        std::vector<Tap> t(dst);
        float sc = (float)src / dst;
        for (int d = 0; d < dst; d++) {
            float a = d * sc, b = (d + 1) * sc;
            int i0 = (int)a, i1 = std::min(src, (int)std::ceil(b - 1e-4f));
            t[d].i0 = i0; t[d].n = std::min(4, i1 - i0);
            for (int k = 0; k < t[d].n; k++) t[d].w[k] = (std::min(b, (float)(i0 + k + 1)) - std::max(a, (float)(i0 + k))) / sc;
        }
        return t;
    };
    std::vector<Tap> tx = taps(W, IW), ty = taps(H, IH);
    std::vector<V3> tmp((size_t)W * IH), img((size_t)W * H);
    for (int y = 0; y < IH; y++) for (int x = 0; x < W; x++) {
        V3 a = {0, 0, 0};
        const Tap& t = tx[x];
        for (int k = 0; k < t.n; k++) a = a + g_hdr[(size_t)y * IW + t.i0 + k] * t.w[k];
        tmp[(size_t)y * W + x] = a;
    }
    for (int y = 0; y < H; y++) {
        const Tap& t = ty[y];
        for (int x = 0; x < W; x++) {
            V3 a = {0, 0, 0};
            for (int k = 0; k < t.n; k++) a = a + tmp[(size_t)(t.i0 + k) * W + x] * t.w[k];
            img[(size_t)y * W + x] = a;
        }
    }
    std::vector<float> od((size_t)W * H);
    for (int y = 0; y < H; y++) {
        int iy = std::min(IH - 1, (int)((y + 0.5f) * IH / H));
        for (int x = 0; x < W; x++) od[(size_t)y * W + x] = g_z[(size_t)iy * IW + std::min(IW - 1, (int)((x + 0.5f) * IW / W))];
    }
    if (e.focus > 0 && e.dofmax > 0.5f) {
        std::vector<float> coc((size_t)W * H);
        float scale = H / 1920.f;
        for (size_t i = 0; i < coc.size(); i++) {
            float z = std::min(od[i], 1000.f);
            coc[i] = std::min(e.dofmax, std::max(0.f, std::fabs(1 - e.focus / z) - 0.12f) * e.dofmax * 1.5f) * scale;
        }
        varblur(img, W, H, coc);
        for (size_t i = 0; i < coc.size(); i++) coc[i] *= 0.6f;
        varblur(img, W, H, coc);
    }

    // gamma
    static float lut[4097];
    static bool lut_ok = false;
    if (!lut_ok) {
        for (int i = 0; i <= 4096; i++) { float c = i / 4096.f; lut[i] = c <= 0.0031308f ? c * 12.92f : 1.055f * std::pow(c, 1 / 2.4f) - 0.055f; }
        lut_ok = true;
    }
    for (V3& c : img) {
        c.x = lut[(int)(clampf(c.x, 0, 1) * 4096)];
        c.y = lut[(int)(clampf(c.y, 0, 1) * 4096)];
        c.z = lut[(int)(clampf(c.z, 0, 1) * 4096)];
    }

    // billboard sprites, far to near; screen-space ones last in given order
    std::vector<std::pair<float, int>> order;
    for (int k = 0; k < nsprites; k++) {
        const float* sp = sprites + k * 12;
        int fl = (int)sp[7];
        float d = (fl & 8) ? -1e6f - k * 0.001f : dot(V3{sp[0], sp[1], sp[2]} - cam.o, cam.f);
        order.push_back({-d, k});
    }
    std::stable_sort(order.begin(), order.end(), [](const std::pair<float, int>& a, const std::pair<float, int>& b) { return a.first < b.first; });
    for (auto& pr : order) {
        const float* sp = sprites + pr.second * 12;
        int fl = (int)sp[7];
        float cx, cy, z = 0, wpx, hpx;
        if (fl & 8) { cx = sp[0] * W; cy = sp[1] * H; }
        else {
            V3 q = V3{sp[0], sp[1], sp[2]} - cam.o;
            z = dot(q, cam.f);
            if (z < 0.15f) continue;
            cx = 0.5f * W + dot(q, cam.r) / z * 0.5f * W / cam.tx;
            cy = 0.5f * H - dot(q, cam.u) / z * 0.5f * H / cam.ty;
        }
        if (fl & 4) { wpx = sp[3] * H / 1920.f; hpx = sp[4] * H / 1920.f; }
        else { float k = 0.5f * H / (z * cam.ty); wpx = sp[3] * k; hpx = sp[4] * k; }
        int tid = (int)sp[5];
        float alpha = sp[6], rot = sp[8];
        V3 tint = {sp[9], sp[10], sp[11]};
        if (wpx < 0.7f || hpx < 0.7f || alpha <= 0.003f || g_srgb[tid].empty()) continue;
        const std::vector<Level>& mm = g_srgb[tid];
        float lod = std::log2(std::max(mm[0].w / wpx, 1.f));
        const Level& T = mm[(int)clampf(std::floor(lod + 0.25f), 0, (float)mm.size() - 1)];
        float cs = std::cos(rot), sn = std::sin(rot);
        float ex = (std::fabs(cs) * wpx + std::fabs(sn) * hpx) * 0.5f, ey = (std::fabs(sn) * wpx + std::fabs(cs) * hpx) * 0.5f;
        int x0 = std::max(0, (int)std::floor(cx - ex)), x1 = std::min(W - 1, (int)std::ceil(cx + ex));
        int y0 = std::max(0, (int)std::floor(cy - ey)), y1 = std::min(H - 1, (int)std::ceil(cy + ey));
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            float dx = x + 0.5f - cx, dy = y + 0.5f - cy;
            float lx = dx * cs + dy * sn, ly = -dx * sn + dy * cs;
            float u = lx / wpx + 0.5f, v = ly / hpx + 0.5f;
            if (u < 0 || u > 1 || v < 0 || v > 1) continue;
            size_t idx = (size_t)y * W + x;
            if ((fl & 1) && od[idx] < z - 0.45f) continue;
            float o[4];
            bilin(T, u, v, o);
            V3 src = V3{o[0], o[1], o[2]} * tint * alpha;
            if (fl & 2) img[idx] = img[idx] + src;
            else img[idx] = src + img[idx] * (1 - o[3] * alpha);
        }
    }

    // quantize with a little dithering to avoid banding in skies
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        size_t idx = (size_t)y * W + x;
        float d = (hashf(x, y) - 0.5f) * 0.9f;
        V3 c = img[idx];
        out[idx * 3] = (uint8_t)clampf(c.x * 255.f + 0.5f + d, 0, 255);
        out[idx * 3 + 1] = (uint8_t)clampf(c.y * 255.f + 0.5f + d, 0, 255);
        out[idx * 3 + 2] = (uint8_t)clampf(c.z * 255.f + 0.5f + d, 0, 255);
    }
}
