// Small negotiated-congestion maze router for Puck: 0.1 mm grid, 2 layers, 45 degree moves.
// Input on stdin (see route.py), one item per line; output: "T net layer x0 y0 x1 y1 w" and "V net x y".
#include <cmath>
#include <cstdio>
#include <iostream>
#include <map>
#include <queue>
#include <set>
#include <string>
#include <vector>
using namespace std;
const double G = 0.1, X0 = -17, Y0 = -17, CL = 0.15, VR = 0.3;
const int N = 341, NN = N * N;
struct Shape { int net, layer; double a, b, c, d, r; };          // rectangle (r = 0) or a capsule from (a,b) to (c,d)
struct Net { string name; double hw; bool gnd; vector<vector<int>> pads; };
vector<Shape> shapes; vector<Net> nets; map<string, int> id;
double gx(int i) { return X0 + (i % N) * G; } double gy(int i) { return Y0 + (i / N) * G; }
double dist(const Shape& s, double x, double y) {
  if (s.r == 0) { double dx = max({s.a - x, x - s.c, 0.0}), dy = max({s.b - y, y - s.d, 0.0}); return hypot(dx, dy); }
  double ux = s.c - s.a, uy = s.d - s.b, L = ux * ux + uy * uy, t = L ? ((x - s.a) * ux + (y - s.b) * uy) / L : 0;
  t = min(1.0, max(0.0, t)); return max(0.0, hypot(x - s.a - t * ux, y - s.b - t * uy) - s.r);
}
struct Path { vector<int> cells; vector<int> vias; vector<vector<int>> runs; };
int main(int argc, char** argv) {
  const double HSTEP = argc > 1 ? atof(argv[1]) : 1.5, HMAX = argc > 2 ? atof(argv[2]) : 4;   // history step, clash price cap
  string k; vector<array<double, 5>> bans;                       // mask (1 F, 2 B, 4 via, 8 back and vias unless ground or the clip's own net) and rectangle
  vector<array<double, 4>> discs; vector<array<double, 5>> costs;
  while (cin >> k) {
    if (k == "NET") { Net n; int g; cin >> n.name >> n.hw >> g; n.gnd = g; id[n.name] = nets.size(); nets.push_back(n); }
    else if (k == "S") { string n; Shape s; cin >> n >> s.layer >> s.a >> s.b >> s.c >> s.d >> s.r; s.net = id.count(n) ? id[n] : -1; shapes.push_back(s); }
    else if (k == "PAD" || k == "MORE") {                         // MORE: copper already joined to the last pad
      string n; int l; double a, b, c, d; cin >> n >> l >> a >> b >> c >> d; vector<int> v;
      for (int i = 0; i < NN; i++) if (gx(i) >= a - 1e-6 && gx(i) <= c + 1e-6 && gy(i) >= b - 1e-6 && gy(i) <= d + 1e-6) v.push_back(i + l * NN);
      if (v.empty()) { cerr << "pad off grid " << n << "\n"; return 1; } auto& ps = nets[id[n]].pads; if (k == "PAD") ps.push_back(v); else ps.back().insert(ps.back().end(), v.begin(), v.end()); }
    else if (k == "BAN") { array<double, 5> b; for (auto& q : b) cin >> q; bans.push_back(b); }
    else if (k == "DISC") { array<double, 4> b; for (auto& q : b) cin >> q; discs.push_back(b); }
    else if (k == "COST") { array<double, 5> b; for (auto& q : b) cin >> q; costs.push_back(b); }
  }
  int M = nets.size();
  vector<vector<char>> hard(M, vector<char>(2 * NN)), vhard(M, vector<char>(NN)); vector<float> base(2 * NN, 1);
  for (int i = 0; i < 2 * NN; i++) { if (i >= NN) base[i] = 1.6; for (auto& c : costs) if (int(c[0]) == i / NN && gx(i % NN) >= c[1] && gx(i % NN) <= c[3] && gy(i % NN) >= c[2] && gy(i % NN) <= c[4]) base[i] = 5; }
  for (int n = 0; n < M; n++) for (int i = 0; i < NN; i++) {
    double x = gx(i), y = gy(i), hw = nets[n].hw; bool out = hypot(x, y) > 16.5 - hw, vo = hypot(x, y) > 16.5 - VR;
    hard[n][i] = hard[n][i + NN] = out; vhard[n][i] = vo;
    for (auto& b : bans) { double d = hypot(max({b[1] - x, x - b[3], 0.0}), max({b[2] - y, y - b[4], 0.0})); int m = b[0];
      if ((m & 1) && d < hw) hard[n][i] = 1; if ((m & 2) && d < hw) hard[n][i + NN] = 1; if ((m & 4) && d < VR) vhard[n][i] = 1;
      if ((m & 8) && !nets[n].gnd && nets[n].name != "Net-(BT1-+)") { if (d < hw) hard[n][i + NN] = 1; if (d < VR) vhard[n][i] = 1; } }
    for (auto& c : discs) { if (int(c[0]) == 1 && nets[n].gnd) continue; double d = hypot(x - c[1], y - c[2]);   // kind 0: every net, kind 1: not ground
      if (d < c[3] + VR) vhard[n][i] = 1; if (d < c[3] + hw) { hard[n][i + NN] = 1; if (int(c[0]) == 0) hard[n][i] = 1; } }
    for (auto& s : shapes) { double d = dist(s, x, y); bool same = s.net == n || (s.net >= 0 && nets[s.net].gnd && nets[n].gnd);
      if (!same) { if (d < CL + hw - 1e-6) hard[n][i + s.layer * NN] = 1; if (d < CL + VR - 1e-6) vhard[n][i] = 1; }
      else if (d < VR) vhard[n][i] = 1; }                          // no via in a pad: it would steal solder
  }
  vector<Path> P(M); vector<float> hist(2 * NN, 0); vector<int> stampv(2 * NN);
  auto disc = [&](int c, double r, auto f) { int R = ceil(r / G), cx = c % N, cy = c / N; for (int dy = -R; dy <= R; dy++) for (int dx = -R; dx <= R; dx++) if (hypot(dx, dy) * G < r - 1e-6 && cx + dx >= 0 && cx + dx < N && cy + dy >= 0 && cy + dy < N) f((cy + dy) * N + cx + dx); };
  int tidy = 0;                                                  // once legal: re-route each net four times by its shortest legal path
  for (int it = 0; it < 60 || tidy; it++) {
    double pres = tidy ? 1e4 : min(HMAX, 0.6 * pow(1.12, it)); int bad = 0;
    for (int n = 0; n < M; n++) {
      vector<float> pen(2 * NN, 0), vpen(NN, 0); double hw = nets[n].hw;
      for (int m = 0; m < M; m++) if (m != n) { bool gg = nets[m].gnd && nets[n].gnd;
        if (!gg) for (int c : P[m].cells) { int l = c / NN; disc(c % NN, CL + hw + nets[m].hw, [&](int q) { pen[q + l * NN] = 1; }); disc(c % NN, CL + VR + nets[m].hw, [&](int q) { vpen[q] = 1; }); }
        for (int v : P[m].vias) { if (!gg) disc(v, CL + VR + hw, [&](int q) { pen[q] = pen[q + NN] = 1; }); disc(v, gg ? 0.8 : 0.8, [&](int q) { vpen[q] = 1; }); } }
      Path np; set<int> tree(nets[n].pads[0].begin(), nets[n].pads[0].end()); vector<char> done(nets[n].pads.size()); done[0] = 1; int left = nets[n].gnd ? 1 : nets[n].pads.size() - 1;
      while (left--) {
        vector<float> D(2 * NN, 1e9); vector<int> from(2 * NN, -1); vector<int> target(2 * NN, -1);
        if (!nets[n].gnd) for (size_t p = 0; p < done.size(); p++) if (!done[p]) for (int c : nets[n].pads[p]) target[c] = p;
        priority_queue<pair<float, int>, vector<pair<float, int>>, greater<>> q; for (int c : tree) { D[c] = 0; q.push({0, c}); }
        vector<char> own(NN, 0); for (int v : np.vias) disc(v, 0.8, [&](int c) { own[c] = 1; });
        int hit = -1;
        while (!q.empty()) { auto [d, c] = q.top(); q.pop(); if (d > D[c]) continue; int l = c / NN, i = c % NN;
          if (nets[n].gnd ? l == 1 : target[c] >= 0) { hit = c; break; }
          for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) if (dx || dy) { int xx = i % N + dx, yy = i / N + dy; if (xx < 0 || yy < 0 || xx >= N || yy >= N) continue; int e = yy * N + xx + l * NN; if (hard[n][e]) continue;
            float w = (dx && dy ? 1.4142 : 1) * (base[e] + hist[e]) + pen[e] * pres * 4; if (from[c] >= 0 && from[c] / NN == l) { int pd = (i - from[c] % NN); if (pd != dy * N + dx) w += 0.35; }
            if (d + w < D[e]) { D[e] = d + w; from[e] = c; q.push({D[e], e}); } }
          int e = i + (1 - l) * NN; if (!vhard[n][i] && !own[i] && !hard[n][e]) { float w = 14 + vpen[i] * pres * 12; if (d + w < D[e]) { D[e] = d + w; from[e] = c; q.push({D[e], e}); } } }
        if (hit < 0) { cerr << "no path at all for " << nets[n].name << "\n"; return 2; }
        if (!nets[n].gnd) done[target[hit]] = 1; vector<int> run; for (int c = hit; c >= 0; c = from[c]) { run.push_back(c); if (from[c] >= 0 && from[c] / NN != c / NN) np.vias.push_back(c % NN); }
        for (int c : run) { np.cells.push_back(c); tree.insert(c); if (pen[c]) hist[c] += HSTEP; } for (int v : np.vias) if (vpen[v]) { hist[v] += HSTEP; hist[v + NN] += HSTEP; }
        if (!nets[n].gnd) for (int c : nets[n].pads[target[hit]]) tree.insert(c); np.runs.push_back(run);
      }
      P[n] = np; for (int c : np.cells) bad += pen[c] > 0; for (int v : np.vias) bad += vpen[v] > 0;
    }
    // a fresh count with every net in its final place
    int clash = 0; string who; for (int n = 0; n < M; n++) for (int m = 0; m < n; m++) { bool gg = nets[m].gnd && nets[n].gnd; int before = clash;
      if (!gg) { fill(stampv.begin(), stampv.end(), 0); for (int c : P[m].cells) disc(c % NN, CL + nets[n].hw + nets[m].hw, [&](int q) { stampv[q + c / NN * NN] = 1; }); for (int v : P[m].vias) disc(v, CL + VR + nets[n].hw, [&](int q) { stampv[q] = stampv[q + NN] = 1; }); for (int c : P[n].cells) clash += stampv[c];
        fill(stampv.begin(), stampv.end(), 0); for (int c : P[m].cells) disc(c % NN, CL + VR + nets[m].hw, [&](int q) { stampv[q] = 1; }); for (int v : P[n].vias) clash += stampv[v]; }
      for (int v : P[n].vias) for (int u : P[m].vias) clash += hypot(gx(v) - gx(u), gy(v) - gy(u)) < 0.8 - 1e-6;
      if (clash > before) who += " " + nets[n].name + "/" + nets[m].name; }
    if (it % 10 == 0 || !clash) cerr << "pass " << it << ": " << clash << " clashes" << who << "\n";
    if (!clash) { if (++tidy > 4) break; fill(hist.begin(), hist.end(), 0); } else if (it >= 59) { cerr << "gave up\n"; break; }
  }
  for (int n = 0; n < M; n++) { for (auto& r : P[n].runs) for (size_t i = 0; i + 1 < r.size();) { if (r[i] / NN != r[i + 1] / NN) { i++; continue; } size_t j = i + 1; int d = r[j] - r[i]; while (j + 1 < r.size() && r[j + 1] - r[j] == d) j++;
      printf("T %s %d %.2f %.2f %.2f %.2f %.3f\n", nets[n].name.c_str(), r[i] / NN, gx(r[i] % NN), gy(r[i] % NN), gx(r[j] % NN), gy(r[j] % NN), nets[n].hw * 2); i = j; }
    set<int> vs(P[n].vias.begin(), P[n].vias.end()); for (int v : vs) printf("V %s %.2f %.2f\n", nets[n].name.c_str(), gx(v), gy(v)); }
}
