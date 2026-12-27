// The heavy sums behind the sky and the gas giants. worlds_lib.py compiles this and calls it with numpy arrays.
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define SIMD _Pragma("omp simd")
#define IN static inline __attribute__((always_inline))

IN float grad(int32_t x, int32_t y, int32_t z, uint32_t s, float a, float b, float c) {
  uint32_t h = (uint32_t)x * 0x8da6b343u ^ (uint32_t)y * 0xd8163841u ^ (uint32_t)z * 0xcb1ab31fu ^ s * 0x9e3779b9u;
  h ^= h >> 15; h *= 0x2c1b3c6du; h ^= h >> 13; h *= 0x297a2d39u; h ^= h >> 16;
  return ((float)(int32_t)(h & 1023) - 511.5f) * a + ((float)(int32_t)((h >> 10) & 1023) - 511.5f) * b + ((float)(int32_t)((h >> 20) & 1023) - 511.5f) * c;
}
IN float ease(float t) { return t * t * t * (t * (t * 6 - 15) + 10); }
IN float mix(float a, float b, float t) { return a + (b - a) * t; }
IN float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
IN float step2(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
// Gradient noise, about -1 to 1.
IN float noise(float x, float y, float z, uint32_t s) {
  float fx = floorf(x), fy = floorf(y), fz = floorf(z); int32_t i = (int32_t)fx, j = (int32_t)fy, k = (int32_t)fz;
  x -= fx; y -= fy; z -= fz; float u = ease(x), v = ease(y), w = ease(z);
  float a = mix(mix(grad(i, j, k, s, x, y, z), grad(i + 1, j, k, s, x - 1, y, z), u), mix(grad(i, j + 1, k, s, x, y - 1, z), grad(i + 1, j + 1, k, s, x - 1, y - 1, z), u), v);
  float b = mix(mix(grad(i, j, k + 1, s, x, y, z - 1), grad(i + 1, j, k + 1, s, x - 1, y, z - 1), u), mix(grad(i, j + 1, k + 1, s, x, y - 1, z - 1), grad(i + 1, j + 1, k + 1, s, x - 1, y - 1, z - 1), u), v);
  return mix(a, b, w) * (1.f / 420.f);
}
#define FBM(out, X, Y, Z, F, OCT, ROUGH, SEED) { float a_ = 1, f_ = F; out = 0; for (int o_ = 0; o_ < OCT; o_++) { out += a_ * noise(X * f_ + o_ * 7.13f, Y * f_ - o_ * 3.7f, Z * f_ + o_ * 1.9f, SEED + o_); a_ *= ROUGH; f_ *= 2.03f; } }
// Sharp crests where the noise crosses zero: threads and sheets.
#define RIDGE(out, X, Y, Z, F, OCT, ROUGH, SEED) { float a_ = 1, f_ = F, g_ = 1; out = 0; for (int o_ = 0; o_ < OCT; o_++) { float n_ = 1 - fabsf(noise(X * f_ + o_ * 5.3f, Y * f_ + o_ * 2.7f, Z * f_ - o_ * 6.1f, SEED + o_)) * 1.9f; n_ *= n_; out += a_ * n_ * g_; g_ = clampf(n_ * 1.4f, 0, 1); a_ *= ROUGH; f_ *= 2.07f; } }

void fbm3(const float *p, float *out, long n, float f, int oct, float rough, uint32_t seed, int ridged) {
#pragma omp parallel for schedule(static)
  for (long b = 0; b < n; b += 1024) {
    long e = b + 1024 < n ? b + 1024 : n;
    memset(out + b, 0, (e - b) * 4);
    float a = 1, g = f;
    for (int o = 0; o < oct; o++) {
      if (ridged) SIMD for (long i = b; i < e; i++) { float v = 1 - fabsf(noise(p[i * 3] * g + o * 5.3f, p[i * 3 + 1] * g, p[i * 3 + 2] * g - o * 6.1f, seed + o)) * 1.9f; out[i] += a * v * v; }
      else SIMD for (long i = b; i < e; i++) out[i] += a * noise(p[i * 3] * g + o * 5.3f, p[i * 3 + 1] * g, p[i * 3 + 2] * g - o * 6.1f, seed + o);
      a *= rough; g *= 2.03f;
    }
  }
}

IN void facing(int face, float u, float v, float *d) {
  float x, y, z;
  switch (face) { case 0: x = 1; y = -v; z = -u; break; case 1: x = -1; y = -v; z = u; break; case 2: x = u; y = 1; z = v; break; case 3: x = u; y = -1; z = -v; break; case 4: x = u; y = -v; z = 1; break; default: x = -u; y = -v; z = -1; }
  float q = 1 / sqrtf(x * x + y * y + z * z); d[0] = x * q; d[1] = y * q; d[2] = z * q;
}

// ---- Nebulae: a cloud of gas round the eye, lit and eaten away by a few hot stars inside it ----
typedef struct {
  float freq, warp, contrast, thresh, top, ridge, finger, near, far, reach; // the cloud
  float kr, kg, kb, fine;                                        // how much light it swallows; how strongly small lumps shade each other
  float c3[3], ca[3], cs[3], cd[3];                              // glow of the hottest gas, of hydrogen, of the cool rim; light scattered by dust
  float u0, u1, amb, haze;                                       // where the hot glow gives way; faint light everywhere; thin glow of the open gas
  int nstar, nblob; float star[6][5]; float blob[24][5];         // x y z power falloff; x y z radius weight
  uint32_t seed;
} Neb;

// Thickness of the cloud at a point, and (LEAD > 0) a little nearer to the main star, for the shade that small lumps throw.
#define LUMP(out, QX, QY, QZ, OCT) { float base, thread; FBM(base, QX, QY, QZ, N->freq, OCT, .56f, N->seed) RIDGE(thread, QX, QY, QZ, N->freq * 1.3f, OCT, .60f, N->seed + 20) \
  out = expf(N->contrast * clampf(base * (1 - N->ridge) * 1.25f + (thread - .95f) * N->ridge * 1.15f + env - N->thresh, -4, N->top)); }
#define CLOUD(out, lit, X, Y, Z, OCT, LEAD) { \
  float env = 0; for (int b_ = 0; b_ < N->nblob; b_++) { float dx = X - N->blob[b_][0], dy = Y - N->blob[b_][1], dz = Z - N->blob[b_][2]; env += N->blob[b_][4] * expf(-(dx * dx + dy * dy + dz * dz) / (N->blob[b_][3] * N->blob[b_][3])); } \
  float sx = X - N->star[0][0], sy = Y - N->star[0][1], sz = Z - N->star[0][2], sr = sqrtf(sx * sx + sy * sy + sz * sz) + 1e-4f, sq = expf((N->finger - 1) * logf(sr + .12f)); \
  float qx = N->star[0][0] + sx * sq, qy = N->star[0][1] + sy * sq, qz = N->star[0][2] + sz * sq, wx, wy, wz; \
  FBM(wx, qx, qy, qz, N->freq * .8f, 3, .5f, N->seed + 40) FBM(wy, qx, qy, qz, N->freq * .8f, 3, .5f, N->seed + 60) FBM(wz, qx, qy, qz, N->freq * .8f, 3, .5f, N->seed + 80) \
  qx += wx * N->warp; qy += wy * N->warp; qz += wz * N->warp; LUMP(out, qx, qy, qz, OCT) \
  if (LEAD) { float to = -N->reach * sq / sr; qx += sx * to; qy += sy * to; qz += sz * to; LUMP(lit, qx, qy, qz, OCT - 2) } }

IN float look3(const float *g, int n, float lo, float inv, float x, float y, float z) {
  x = clampf((x - lo) * inv, 0, n - 1.001f); y = clampf((y - lo) * inv, 0, n - 1.001f); z = clampf((z - lo) * inv, 0, n - 1.001f);
  int i = (int)x, j = (int)y, k = (int)z; x -= i; y -= j; z -= k; const float *p = g + ((long)k * n + j) * n + i; long a = n, b = (long)n * n;
  return mix(mix(mix(p[0], p[1], x), mix(p[a], p[a + 1], x), y), mix(mix(p[b], p[b + 1], x), mix(p[a + b], p[a + b + 1], x), y), z);
}

void nebula(const Neb *N, int size, int steps, int grid, float *out) { // out: 6 faces of rgb + how much shines through
  float lo = -N->far * 1.02f, inv = (grid - 1) / (-2 * lo); long g3 = (long)grid * grid * grid;
  float *D = malloc(g3 * 4), *S = malloc(g3 * 4 * N->nstar);
#pragma omp parallel for schedule(dynamic)
  for (int k = 0; k < grid; k++) for (int j = 0; j < grid; j++) SIMD for (int i = 0; i < grid; i++) {
    float x = lo + i / inv, y = lo + j / inv, z = lo + k / inv, d, no; CLOUD(d, no, x, y, z, 4, 0) D[((long)k * grid + j) * grid + i] = d; }
#pragma omp parallel for schedule(dynamic)
  for (int k = 0; k < grid; k++) for (int j = 0; j < grid; j++) for (int s = 0; s < N->nstar; s++) SIMD for (int i = 0; i < grid; i++) {
    float x = lo + i / inv, y = lo + j / inv, z = lo + k / inv, dx = N->star[s][0] - x, dy = N->star[s][1] - y, dz = N->star[s][2] - z, L = sqrtf(dx * dx + dy * dy + dz * dz), t = 0;
    for (int q = 0; q < 56; q++) { float w = (q + .5f) / 56; t += look3(D, grid, lo, inv, x + dx * w, y + dy * w, z + dz * w); }
    S[g3 * s + ((long)k * grid + j) * grid + i] = t * L / 56; }
#pragma omp parallel for collapse(2) schedule(dynamic)
  for (int face = 0; face < 6; face++) for (int row = 0; row < size; row++) {
    float dx[size], dy[size], dz[size], R[size], G[size], B[size], TR[size], TG[size], TB[size], off[size], den[size], lead[size];
    for (int i = 0; i < size; i++) { float d[3]; facing(face, (i + .5f) * 2 / size - 1, (row + .5f) * 2 / size - 1, d); dx[i] = d[0]; dy[i] = d[1]; dz[i] = d[2]; R[i] = G[i] = B[i] = 0; TR[i] = TG[i] = TB[i] = 1;
      uint32_t h = (face * 73856093u) ^ (row * 19349663u) ^ (i * 83492791u); h ^= h >> 13; h *= 0x5bd1e995u; h ^= h >> 15; off[i] = (h & 0xffff) / 65536.f; }
    float ratio = powf(N->far / N->near, 1.f / steps);
    for (int s = 0; s < steps; s++) {
      float seen = 0; for (int i = 0; i < size; i++) seen = fmaxf(seen, TR[i]); if (seen < .004f) break;
      SIMD for (int i = 0; i < size; i++) { float r = N->near * expf(logf(ratio) * (s + off[i])), x = dx[i] * r, y = dy[i] * r, z = dz[i] * r, d, l; CLOUD(d, l, x, y, z, 8, 1) den[i] = d; lead[i] = l; }
      SIMD for (int i = 0; i < size; i++) {
        float r = N->near * expf(logf(ratio) * (s + off[i])), len = r * (ratio - 1), x = dx[i] * r, y = dy[i] * r, z = dz[i] * r, d = den[i], er = 0, eg = 0, eb = 0;
        float rim = expf(-N->fine * lead[i] * N->reach);
        for (int k = 0; k < N->nstar; k++) {
          float ax = N->star[k][0] - x, ay = N->star[k][1] - y, az = N->star[k][2] - z, r2 = ax * ax + ay * ay + az * az + N->star[k][4];
          float F = N->star[k][3] / r2 * expf(-look3(S + g3 * k, grid, lo, inv, x, y, z) * N->fine * .16f) * rim;
          float U = F / (d + .15f), hot = step2(N->u0, N->u1, U), cool = 1 - step2(N->u0 * .05f, N->u0 * .6f, U), e = F * d / (1 + d * .06f);
          float a = e * hot, b = e * (1 - hot) * (1 - cool), c = e * cool, sc = e * .35f;
          er += a * N->c3[0] + b * N->ca[0] + c * N->cs[0] + sc * N->cd[0]; eg += a * N->c3[1] + b * N->ca[1] + c * N->cs[1] + sc * N->cd[1]; eb += a * N->c3[2] + b * N->ca[2] + c * N->cs[2] + sc * N->cd[2];
          er += F * N->haze * N->c3[0]; eg += F * N->haze * N->c3[1]; eb += F * N->haze * N->c3[2];
        }
        er += N->amb * d * N->cd[0]; eg += N->amb * d * N->cd[1]; eb += N->amb * d * N->cd[2];
        R[i] += TR[i] * er * len; G[i] += TG[i] * eg * len; B[i] += TB[i] * eb * len;
        TR[i] *= expf(-d * N->kr * len); TG[i] *= expf(-d * N->kg * len); TB[i] *= expf(-d * N->kb * len);
      }
    }
    float *o = out + ((long)face * size + row) * size * 4; for (int i = 0; i < size; i++) { o[i * 4] = R[i]; o[i * 4 + 1] = G[i]; o[i * 4 + 2] = B[i]; o[i * 4 + 3] = TG[i]; }
  }
  free(D); free(S);
}

// ---- Our own galaxy from the inside: starlight of disc and bulge seen through drifting dust. m: room to galactic (x to the centre, z north) ----
void galaxy(const float *m, int size, int steps, float *out, uint32_t seed) {
#pragma omp parallel for collapse(2) schedule(dynamic)
  for (int face = 0; face < 6; face++) for (int row = 0; row < size; row++) {
    float X[size], Y[size], Z[size], R[size], G[size], B[size], T[size], off[size];
    for (int i = 0; i < size; i++) { float d[3]; facing(face, (i + .5f) * 2 / size - 1, (row + .5f) * 2 / size - 1, d);
      X[i] = m[0] * d[0] + m[1] * d[1] + m[2] * d[2]; Y[i] = m[3] * d[0] + m[4] * d[1] + m[5] * d[2]; Z[i] = m[6] * d[0] + m[7] * d[1] + m[8] * d[2]; R[i] = G[i] = B[i] = 0; T[i] = 0;
      uint32_t h = (face * 73856093u) ^ (row * 19349663u) ^ (i * 83492791u); h ^= h >> 13; h *= 0x5bd1e995u; h ^= h >> 15; off[i] = (h & 0xffff) / 65536.f; }
    float near = .06f, far = 22, lr = logf(far / near) / steps;
    for (int s = 0; s < steps; s++) SIMD for (int i = 0; i < size; i++) {
      float r = near * expf(lr * (s + off[i])), len = r * lr, x = X[i] * r, y = Y[i] * r, z = Z[i] * r + .015f, gx = 8.2f - x, R2 = sqrtf(gx * gx + y * y);
      // Stars: thin disc, thick disc, a flattened bulge, gathered a little in clouds.
      float lump; FBM(lump, x, y, z, 1.1f, 4, .55f, seed + 9)
      float disc = expf(-(R2 - 8.2f) / 2.9f - fabsf(z) / .26f) * (1 + 1.1f * lump) + .10f * expf(-(R2 - 8.2f) / 3.4f - fabsf(z) / .85f);
      float b2 = gx * gx / 3.4f + y * y / 2.2f + z * z / 1.0f, bulge = 26.f * expf(-sqrtf(b2) * 2.2f);
      disc = disc < 0 ? 0 : disc; disc /= 1 + disc * .06f;
      // Dust: a much thinner sheet, torn into threads whose size grows a little with distance.
      float wx, wy, wz; FBM(wx, x, y, z, 2.4f, 5, .55f, seed + 40) FBM(wy, x, y, z, 2.4f, 5, .55f, seed + 50) FBM(wz, x, y, z, 2.4f, 5, .55f, seed + 60)
      float px = x + wx * .20f, py = y + wy * .20f, pz = z * 1.5f + wz * .15f, th, ba; RIDGE(th, px, py, pz, 4.2f, 7, .62f, seed) FBM(ba, px, py, pz, 3.1f, 8, .60f, seed + 20)
      float zz = z + .045f * wz, dust = expf(-fabsf(zz) / .075f) * expf(-(R2 - 8.2f) / 4.5f) * expf(4.6f * clampf(ba * 1.05f + (th - .95f) * .55f - .10f, -2.2f, .95f)); dust *= step2(1.2f, 3.4f, R2);
      dust *= step2(.05f, .35f, r) * .62f;
      // Young stars and glowing hydrogen, where the dust is thick.
      float knot; FBM(knot, x, y, z, 2.3f, 6, .6f, seed + 80) float pink = expf(6.5f * clampf(knot - .60f, -2, .5f)) * expf(-fabsf(z) / .10f) * 5.5f * expf(-(R2 - 8.2f) / 6.f);
      float e = expf(-T[i]), eg = expf(-T[i] * 1.32f), eb = expf(-T[i] * 1.72f);
      R[i] += len * e * (disc * .92f + bulge * 1.10f + pink * 1.15f + dust * .012f); G[i] += len * eg * (disc * .90f + bulge * .86f + pink * .22f + dust * .009f); B[i] += len * eb * (disc * 1.08f + bulge * .50f + pink * .42f + dust * .009f);
      T[i] += dust * len;
    }
    float *o = out + ((long)face * size + row) * size * 4; for (int i = 0; i < size; i++) { o[i * 4] = R[i]; o[i * 4 + 1] = G[i]; o[i * 4 + 2] = B[i]; o[i * 4 + 3] = expf(-T[i]); }
  }
}

// ---- Gas giants ----
IN float cubic(const float *f, int w, int h, float x, float y) { // Catmull-Rom, round the world in x
  float fx = floorf(x), fy = floorf(y); int i = (int)fx, j = (int)fy; x -= fx; y -= fy;
  float wx[4] = { x * (-.5f + x * (1 - .5f * x)), 1 + x * x * (1.5f * x - 2.5f), x * (.5f + x * (2 - 1.5f * x)), x * x * (.5f * x - .5f) }, wy[4] = { y * (-.5f + y * (1 - .5f * y)), 1 + y * y * (1.5f * y - 2.5f), y * (.5f + y * (2 - 1.5f * y)), y * y * (.5f * y - .5f) }, s = 0;
  for (int b = 0; b < 4; b++) { int q = j + b - 1; q = q < 0 ? 0 : q >= h ? h - 1 : q; const float *p = f + (long)q * w; float t = 0; for (int a = 0; a < 4; a++) t += wx[a] * p[(i + a - 1 + 2 * w) % w]; s += t * wy[b]; }
  return s;
}
IN float line2(const float *f, int w, int h, float x, float y) {
  x -= floorf(x / w) * w; y = clampf(y, 0, h - 1.001f); int i = (int)x, j = (int)y, k = i + 1; x -= i; y -= j; i = i >= w ? i - w : i; k = k >= w ? k - w : k;
  const float *p = f + (long)j * w, *q = p + w; return mix(mix(p[i], p[k], x), mix(q[i], q[k], x), y);
}
// One step of the weather: carry `f` along the wind (cells per step).
void carry(const float *f, const float *u, const float *v, float *out, int w, int h) {
#pragma omp parallel for schedule(static)
  for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) { long k = (long)j * w + i;
    float x = i - u[k] * .5f, y = j - v[k] * .5f, a = line2(u, w, h, x, y), b = line2(v, w, h, x, y); out[k] = cubic(f, w, h, i - a, j - b); }
}
// Where did the air at each of m points come from? Walks px, py back through n stored winds (each w x h, in cells of that grid per step).
void trace(const float *u, const float *v, int n, int w, int h, long m, float *px, float *py) {
#pragma omp parallel for schedule(dynamic, 4)
  for (long b = 0; b < m; b += 4096) { long e = b + 4096 < m ? b + 4096 : m;
    for (int t = n - 1; t >= 0; t--) { const float *U = u + (long)t * w * h, *V = v + (long)t * w * h;
      SIMD for (long i = b; i < e; i++) { float x = px[i], y = py[i], a = line2(U, w, h, x, y), c = line2(V, w, h, x, y), q = x - a * .5f, r = y - c * .5f; px[i] = x - line2(U, w, h, q, r); py[i] = y - line2(V, w, h, q, r); } } }
}
