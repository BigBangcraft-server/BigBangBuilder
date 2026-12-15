// Region-local rasterizer. Integer centers, inclusive endpoints, last operation
// wins.
#include <cstdint>
#include <iostream>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
#include <algorithm>
#include <cmath>
using namespace std;
int main() {
#ifdef _WIN32
  _setmode(_fileno(stdout), _O_BINARY);
#endif
  ios::sync_with_stdio(false);
  int v, x0, y0, z0, w, h, d, count;
  if (!(cin >> v >> x0 >> y0 >> z0 >> w >> h >> d >> count) || v != 1 ||
      count < 0 || count > 100000 || min({w, h, d}) <= 0 ||
      max({w, h, d}) > 32767 || int64_t(w) * h * d > 16777216)
    return 2;
  for (int c : {x0, y0, z0})
    if (c < -32000000 || c > 32000000)
      return 2;
  vector<int32_t> grid(w * h * d, 0);
  long long budget = 60000000;
  for (int i = 0; i < count; i++) {
    int k, x, y, z, a, b, c, mat, t;
    if (!(cin >> k >> x >> y >> z >> a >> b >> c >> mat >> t) || k < 0 ||
        k > 3 || mat < 1 || t < 0 || t > 32767)
      return 3;
    for (int q : {x, y, z, a, b, c})
      if (q < -32000000 || q > 32000000)
        return 3;
    int r = k == 1 ? max(a, c) : 0;
    if (k == 1 && (min(a, c) < 0 || r > 32767 || y > b))
      return 3;
    int l = max(x0, k == 1 ? x - r : min(x, a)),
        u = min(x0 + w - 1, k == 1 ? x + r : max(x, a));
    int f = max(z0, k == 1 ? z - r : min(z, c)),
        g = min(z0 + d - 1, k == 1 ? z + r : max(z, c));
    int j = max(y0, min(y, b)), q = min(y0 + h - 1, max(y, b));
    if (l > u || j > q || f > g)
      continue;
    budget -= int64_t(u - l + 1) * (q - j + 1) * (g - f + 1);
    if (budget < 0)
      return 4;
    for (int Y = j; Y <= q; Y++) {
      double R = k == 1 ? a + double(Y - y) * (c - a) / max(1, b - y) : 0;
      for (int Z = f; Z <= g; Z++)
        for (int X = l; X <= u; X++) {
          if (k == 1) {
            double s = hypot(X - x, Z - z);
            if (s >= R + .5 || (t && s < R + .5 - t))
              continue;
          }
          auto &e = grid[X - x0 + w * (Z - z0 + d * (Y - y0))];
          if (k == 2 && e == 0)
            continue;
          if (k == 3 && e != 0)
            continue;
          e = mat;
        }
    }
  }
  cout.write(reinterpret_cast<char *>(grid.data()),
             grid.size() * sizeof(int32_t));
  return cout.good() ? 0 : 5;
}
