#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <cstdint>
#include <cstring>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif
using namespace std;
struct V {
  float x, y, z;
  float& operator[](int i) { return i==0?x:(i==1?y:z); }
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(float t) const { return {x * t, y * t, z * t}; }
  V operator*(V t) const { return {x * t.x, y * t.y, z * t.z}; }
  float dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V norm() { return *this * (1 / sqrt(dot(*this))); }
};
struct Box {
  V a, b;
  int t, top, lit, id;
};
struct Node {
  V a, b;
  int l, r;
};
vector<Node> nd;
int cnt;
vector<Box> B;
unsigned char tx[8192][256][4];
int tree(int l, int r) {
  int id = ++cnt;
  auto& q = nd[id];
  q.a = {1e8, 1e8, 1e8};
  q.b = {-1e8, -1e8, -1e8};
  for (int i = l; i < r; i++)
    for (int k = 0; k < 3; k++) {
      q.a[k] = min(q.a[k], B[i].a[k]);
      q.b[k] = max(q.b[k], B[i].b[k]);
    }
  if (r - l <= 4) {
    q.l = -l;
    q.r = r;
    return id;
  }
  V s = q.b - q.a;
  int k = s.x > s.y ? 0 : 1;
  if (s[k] < s.z) k = 2;
  int m = (l + r) / 2;
  nth_element(B.begin() + l, B.begin() + m, B.begin() + r,
              [k](Box x, Box y) { return x.a[k] + x.b[k] < y.a[k] + y.b[k]; });
  q.l = tree(l, m);
  q.r = tree(m, r);
  return id;
}
struct Ray {
  V p, d, inv;
  float dist = 500000;
  int hit = -1, axis;
  Ray(V pos, V dir, float t = 500000)
      : p(pos), d(dir), inv({1 / dir.x, 1 / dir.y, 1 / dir.z}), dist(t) {}
  inline float test(V l, V h, int& side) {
    V a = (l - p) * inv, b = (h - p) * inv;
    float x = min(a.x, b.x), y = min(a.y, b.y), z = min(a.z, b.z),
          t = max(x, max(y, z));
    if (t > dist || t < 0 && max(a.x, b.x) < 0 ||
        min(max(a.x, b.x), min(max(a.y, b.y), max(a.z, b.z))) < max(t, 0.f))
      return 1e6;
    side = x == t ? 0 : y == t ? 1 : 2;
    return t;
  }
  void cast(int id = 1) {
    auto q = nd[id];
    int side;
    if (test(q.a, q.b, side) > dist) return;
    if (q.l > 0) {
      cast(q.l);
      cast(q.r);
      return;
    }
    for (int i = -q.l; i < q.r; ++i) {
      auto& b = B[i];
      float t = test(b.a, b.b, side);
      if (t <= 0 || t >= dist) continue;
      hit = i;
      axis = side;
      dist = t;
    }
  }
};
thread_local unsigned seed;
float rnd() {
  seed ^= seed << 13;
  seed ^= seed >> 17;
  seed ^= seed << 5;
  return seed * 2.3283064e-10f;
}
V scatter() {
  float x, y, z, w;
  do {
    x = 2 * rnd() - 1;
    y = 2 * rnd() - 1;
    z = 2 * rnd() - 1;
    w = x * x + y * y + z * z;
  } while (w > 1 || w < .0001);
  return V{x, y, z} * (1 / sqrt(w));
}
V sun = V{.63f, .88f, -.54f}.norm();
bool night=false, quick=false, detailed=false;
const unsigned char* texel(const Ray& ray, V q) {
  const auto& b = B[ray.hit];
  const float u = ray.axis == 0 ? q.z : q.x;
  const float v = ray.axis == 1 ? q.z : -q.y;
  return tx[ray.axis == 1 ? b.top : b.t]
           [(int(floor(u * 16)) & 15) + 16 * (int(floor(v * 16)) & 15)];
}

// Legacy RGB, object and depth frames remain byte-compatible. Clients opting
// into --pick also get outward faces and the first solid layer behind glass.
struct Surface {
  int32_t behind = -1;
  float depth = 0;
  uint8_t face = 0, alpha = 255, backFace = 0, layers = 0;
};
static_assert(sizeof(Surface) == 12);
uint8_t faceOf(Ray r) {
  return 1 + 2 * r.axis + (r.d[r.axis] < 0);
}
Surface inspect(Ray ray) {
  Surface s;
  s.face = faceOf(ray);
  if (!detailed) return s;
  float distance = 0;
  for (;;) {
    V q = ray.p + ray.d * ray.dist;
    distance += ray.dist;
    uint8_t alpha = texel(ray, q)[3];
    if (!s.layers) s.alpha = alpha;
    if (alpha >= 250) {
      if (s.layers) {
        s.behind = B[ray.hit].id;
        s.depth = distance;
        s.backFace = faceOf(ray);
      }
      break;
    }
    if (s.layers == 4) {
      s.behind = -2;  // Compositing budget reached, never infer sky here.
      break;
    }
    ++s.layers;
    distance += .003f;
    ray = Ray(q + ray.d * .003f, ray.d);
    ray.cast();
    if (ray.hit < 0) break;
  }
  return s;
}
V shade(V p, V d, float sy, int layer=0) {
  Ray ray(p, d);
  ray.cast();
  if (ray.hit < 0) {
    float k = exp(-sy * sy * .033f);
    return V{.002, .004, .031} + V{.014, .029, .063} * k;
  }
  auto b = B[ray.hit];
  V N = {};
  N[ray.axis] = d[ray.axis] > 0 ? -1 : 1;
  V q = p + d * ray.dist;
  auto color = texel(ray, q);
  V albedo = V{float(color[0]), float(color[1]), float(color[2])} * (1 / 255.f);
  if(quick) return albedo*albedo*(.48f+.34f*N.y+.18f*N.x);
  if(detailed && color[3]<250 && layer<4) {
    float alpha=color[3]/255.f;
    V back=shade(q+d*.003f,d,sy,layer+1);
    return back*(1-alpha)+albedo*albedo*alpha;
  }
  if (!color[3]) albedo = {.15, .32, .13};
  albedo = albedo * albedo;
  q = q + N * .001f;
  Ray amb(q, (N + scatter()).norm(), 4);
  amb.cast();
  float occ = amb.hit < 0 ? 1 : .16 + .84 * amb.dist / 4;
  V L = (sun + scatter() * .072).norm();
  Ray shadow(q, L);
  float ndl = max(0.f, N.dot(L));
  if (ndl > 0) shadow.cast();
  float direct = shadow.hit < 0 ? ndl : 0;
  V result = albedo * (V{.46, .55, .73} * (occ * (.88 + .31 * N.y)) +
                       V{1.6, 1.18, .79} * direct);
  if(night)result=result*V{.12,.18,.34};
  if (b.lit == 2) {
    float glow = .4 + .6 * min(1.f, abs(sin(q.y * 3.1415926f)) * 3 + 0.1f);
    return V{1.95, .84, .16} * glow + albedo * .7;
  }
  if (b.lit >= 3) return albedo * 3 + V{1.8, .84, .18};
  if (amb.hit >= 0 && B[amb.hit].lit)
    result = result + albedo * V{1.9, .8, .18} * occ;
  return result;
}
int main(int argc, char** argv) {
#ifdef _WIN32
  _setmode(_fileno(stdout), _O_BINARY);
#endif
  if(argc<10)return 2;
  const bool pick = !strcmp(argv[argc-1], "--pick");
  if (pick && --argc < 10) return 2;
  quick=argc>10 && atoi(argv[10])==1;
  detailed=argc>10 && atoi(argv[10])==2;
  night=argc>11 && atoi(argv[11]);
  FILE* file = fopen("model.dat", "rb");
  int n, b;
  if (!file || !fread(&n, 4, 1, file) || !fread(&b, 4, 1, file)) return 2;
  if (b < 1 || b > 10000000 || n > 8192 || n < 1) return 2;
  nd.resize(2 * b + 8);
  B.resize(b);
  if (fread(tx, 1024, n, file) != n ||
      fread(B.data(), sizeof(Box), b, file) != b)
    return 2;
  fclose(file);
  tree(0, b);
  int W = atoi(argv[1]), H = atoi(argv[2]), samples = atoi(argv[3]);
  float a = atof(argv[4]), e = atof(argv[5]), scale = atof(argv[6]),
        yc = atof(argv[7]);
  V View = {sin(a) * cos(e), sin(e), -cos(a) * cos(e)},
    right = {-cos(a), 0, -sin(a)},
    up = {-sin(a) * sin(e), cos(e), cos(a) * sin(e)};
  if(W<1||W>2048||H<1||H>2048||samples<1||samples>24)return 2;
  vector<V> out(W * H);
  vector<int> hit(W * H, -1);
  vector<float> depth(W * H);
  vector<Surface> surfaces(pick ? W * H : 0);
  V center =
      View * float(atof(argv[9])) + right * float(atof(argv[8])) + up * yc;
  bool perspective=argc==16;
  if(perspective)center=V{float(atof(argv[12])),float(atof(argv[13])),float(atof(argv[14]))};
  if(perspective)scale=2*tan(atof(argv[15])*.5);
  auto rayAt=[&](float u,float v){
    V offset=right*u+up*v;
    return perspective?Ray(center,(offset-View).norm()):Ray(center+offset,View*(-1));
  };
#pragma omp parallel for schedule(dynamic, 2)
  for (int y = 0; y < H; y++)
    for (int x = 0; x < W; x++) {
      seed = 52384 + x * 17561 + y * 5693;
      V rgb = {};
      for (int i = 0; i < samples; i++) {
        float u = (x + rnd() - .5f * W) * scale / H,
              v = (H * .5f - y - rnd()) * scale / H;
        Ray r=rayAt(u,v);
        rgb = rgb + shade(r.p, r.d, v / scale * 2);
      }
      Ray probe=rayAt((x+.5f-W*.5f)*scale/H,(H*.5f-y-.5f)*scale/H);
      probe.cast();
      if (probe.hit >= 0) {
        hit[y * W + x] = B[probe.hit].id;
        depth[y * W + x] = probe.dist;
        if (pick) surfaces[y * W + x] = inspect(probe);
      }
      out[y * W + x] = rgb * (1.f / samples);
    }
  fwrite(out.data(), 12, out.size(), stdout);
  fwrite(hit.data(), 4, hit.size(), stdout);
  fwrite(depth.data(), 4, depth.size(), stdout);
  if (pick) fwrite(surfaces.data(), sizeof(Surface), surfaces.size(), stdout);
}
