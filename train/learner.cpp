// Transformation-based rule learner. The rule semantics are those of names.py:
// one rule at a time over each line, left to right, changes visible to later tokens.
// Templates reaching further than `window` are left out; 4 is only for measuring (train.limits).
//
//   learner max_rules window min_score states.bin out_prefix [start.rules]
//
// With start.rules (the form of out_prefix.rules), those rules are applied first, in their order,
// and count among max_rules; learning goes on from the flags they leave. out_prefix.rules then
// holds them too.
//
// states.bin: int32 parts, then per part int32 n and n bytes each of kind, shape, flag, gold.
// Part 0 is training (with padding), later parts are only applied (development sets).
// Writes out_prefix.rules, and out_prefix.flags<N> (flags of the later parts) at checkpoints.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <queue>
#include <string>
#include <vector>

using std::vector;
typedef uint64_t u64;
typedef uint8_t u8;

enum { A_KIND, A_SHAPE, A_FLAG, A_KIND_SHAPE, A_SHAPE_FLAG };
static const int BOS = 64;

struct Part { int n; vector<u8> k, s, f, g; };

struct Template { int self; int tests; int off[3]; int att[3]; };  // self: bit0 class, bit1 shape

static inline int value(const Part &d, int q, int att) {
  switch (att) {
    case A_KIND: return d.k[q];
    case A_SHAPE: return d.s[q];
    case A_FLAG: return d.f[q];
    case A_KIND_SHAPE: return d.k[q] * 8 + d.s[q];
    default: return d.s[q] * 2 + d.f[q];
  }
}

static vector<Template> make_templates(int window) {
  vector<Template> out;
  auto add = [&](int self, vector<std::pair<int, int>> tests) {
    Template t{self, (int)tests.size(), {0, 0, 0}, {0, 0, 0}};
    for (size_t i = 0; i < tests.size(); i++) {
      if (std::abs(tests[i].first) > window) return;
      t.off[i] = tests[i].first;
      t.att[i] = tests[i].second;
    }
    out.push_back(t);
  };
  for (int self = 1; self < 4; self++) add(self, {});
  for (int o = -4; o <= 4; o++) {
    if (!o) continue;
    for (int a = 0; a < 5; a++)
      for (int self = 0; self < 4; self++) add(self, {{o, a}});
  }
  const int pairs[][2] = {{-1, 1}, {-2, -1}, {1, 2}, {-2, 1}, {-1, 2}, {-3, -1}, {1, 3}, {-4, -1}, {-4, -3}};
  const int atts2[][2] = {{A_KIND, A_KIND}, {A_KIND, A_FLAG}, {A_FLAG, A_KIND},
                          {A_KIND_SHAPE, A_KIND}, {A_KIND, A_KIND_SHAPE}, {A_SHAPE_FLAG, A_SHAPE_FLAG}};
  for (auto &p : pairs)
    for (auto &a : atts2)
      for (int self = 0; self < 3; self++) add(self, {{p[0], a[0]}, {p[1], a[1]}});
  const int triples[][3] = {{-2, -1, 1}, {-1, 1, 2}, {-3, -2, -1}, {1, 2, 3}, {-4, -2, -1}};
  const int atts3[][3] = {{A_KIND, A_KIND, A_KIND}, {A_FLAG, A_KIND, A_KIND},
                          {A_KIND, A_KIND, A_FLAG}};
  for (auto &p : triples)
    for (auto &a : atts3)
      for (int self = 0; self < 2; self++) add(self, {{p[0], a[0]}, {p[1], a[1]}, {p[2], a[2]}});
  return out;
}

// key: template(10) | from(1) | class(6) | shape(3) | three values of 10 bits
static inline u64 key_of(const vector<Template> &ts, int t, const Part &d, int p) {
  const Template &m = ts[t];
  u64 key = (u64)(t + 1) << 40 | (u64)d.f[p] << 39;
  if (m.self & 1) key |= (u64)d.k[p] << 33;
  if (m.self & 2) key |= (u64)d.s[p] << 30;
  for (int i = 0; i < m.tests; i++) key |= (u64)value(d, p + m.off[i], m.att[i]) << (20 - 10 * i);
  return key;
}

static inline u64 mix(u64 x) {
  x ^= x >> 31; x *= 0x7fb5d329728ea185ULL;
  x ^= x >> 27; x *= 0x81dadef4bc2dd44dULL;
  return x ^ (x >> 33);
}

struct Entry { u64 key; int good; int bad; int pushed; int cached; };

struct Table {
  vector<Entry> slot; size_t used = 0, mask;
  Table() : slot(1 << 22, Entry{0, 0, 0, 0, 0}), mask((1 << 22) - 1) {}
  Entry *find(u64 key) {
    for (size_t i = mix(key) & mask;; i = (i + 1) & mask) {
      if (slot[i].key == key) return &slot[i];
      if (!slot[i].key) return nullptr;
    }
  }
  Entry *insert(u64 key) {
    if (used * 10 > slot.size() * 7) grow();
    for (size_t i = mix(key) & mask;; i = (i + 1) & mask) {
      if (slot[i].key == key) return &slot[i];
      if (!slot[i].key) { slot[i].key = key; used++; return &slot[i]; }
    }
  }
  void grow() {
    vector<Entry> old; old.swap(slot);
    slot.assign(old.size() * 2, Entry{0, 0, 0, 0, 0});
    mask = slot.size() - 1; used = 0;
    for (auto &e : old) if (e.key) *insert(e.key) = e;
  }
};

struct Rule { int from, cls, shape, tests; int off[3], att[3], val[3]; };

static Rule decode(const vector<Template> &ts, u64 key) {
  const Template &m = ts[(key >> 40) - 1];
  Rule r{(int)(key >> 39 & 1), (m.self & 1) ? (int)(key >> 33 & 63) : -1,
         (m.self & 2) ? (int)(key >> 30 & 7) : -1, m.tests, {0}, {0}, {0}};
  for (int i = 0; i < m.tests; i++) {
    r.off[i] = m.off[i]; r.att[i] = m.att[i]; r.val[i] = key >> (20 - 10 * i) & 1023;
  }
  return r;
}

static inline bool matches(const Rule &r, const Part &d, int p) {
  if (d.k[p] >= BOS || d.f[p] != r.from) return false;
  if (r.cls >= 0 && d.k[p] != r.cls) return false;
  if (r.shape >= 0 && d.s[p] != r.shape) return false;
  for (int i = 0; i < r.tests; i++)
    if (value(d, p + r.off[i], r.att[i]) != r.val[i]) return false;
  return true;
}

// Applies one rule from left to right and returns the changed positions.
static vector<int> apply(const Rule &r, Part &d) {
  vector<int> changed;
  for (int p = 0; p < d.n; p++)
    if (matches(r, d, p)) { d.f[p] ^= 1; changed.push_back(p); }
  return changed;
}

int main(int argc, char **argv) {
  if (argc != 6 && argc != 7) { fprintf(stderr, "usage\n"); return 2; }
  int max_rules = atoi(argv[1]), window = atoi(argv[2]), min_score = atoi(argv[3]);
  FILE *in = fopen(argv[4], "rb");
  int parts = 0;
  if (!in || fread(&parts, 4, 1, in) != 1) return 2;
  vector<Part> data(parts);
  for (auto &d : data) {
    if (fread(&d.n, 4, 1, in) != 1) return 2;
    for (auto *v : {&d.k, &d.s, &d.f, &d.g}) {
      v->resize(d.n);
      if (fread(v->data(), 1, d.n, in) != (size_t)d.n) return 2;
    }
  }
  fclose(in);
  Part &d = data[0];
  std::string prefix = argv[5];
  FILE *out = fopen((prefix + ".rules").c_str(), "w");
  auto checkpoint = [&](int n) {
    FILE *f = fopen((prefix + ".flags" + std::to_string(n)).c_str(), "wb");
    for (int i = 1; i < parts; i++) fwrite(data[i].f.data(), 1, data[i].n, f);
    fclose(f);
  };
  auto write_rule = [&](const Rule &r, int gain) {
    fprintf(out, "%d %d %d %d", r.from, r.cls, r.shape, r.tests);
    for (int i = 0; i < r.tests; i++) fprintf(out, " %d %d %d", r.off[i], r.att[i], r.val[i]);
    fprintf(out, " # gain %d\n", gain);
    fflush(out);
  };
  checkpoint(0);
  int learned = 0;
  if (argc == 7) {
    FILE *start = fopen(argv[6], "r");
    if (!start) return 2;
    char line[512];
    while (learned < max_rules && fgets(line, sizeof line, start)) {
      Rule r{0, -1, -1, 0, {0}, {0}, {0}};
      int used = 0, more = 0;
      if (sscanf(line, "%d %d %d %d%n", &r.from, &r.cls, &r.shape, &r.tests, &used) != 4 || r.tests > 3) return 2;
      for (int i = 0; i < r.tests; i++, used += more)
        if (sscanf(line + used, "%d %d %d%n", &r.off[i], &r.att[i], &r.val[i], &more) != 3) return 2;
      int gain = 0;
      for (int p : apply(r, d)) gain += d.f[p] == d.g[p] ? 1 : -1;
      for (int i = 1; i < parts; i++) apply(r, data[i]);
      write_rule(r, gain);
      if (++learned % 100 == 0) checkpoint(learned);
    }
    fclose(start);
  }
  vector<Template> ts = make_templates(window);
  time_t began = time(nullptr);

  // Positions by class and by kind, both static.
  vector<vector<int>> by_kind(256);
  long errors = 0, words = 0;
  for (int p = 0; p < d.n; p++) {
    by_kind[d.k[p]].push_back(p);
    if (d.k[p] < BOS) { words++; errors += d.f[p] != d.g[p]; }
  }
  vector<int> all_words;
  for (int p = 0; p < d.n; p++) if (d.k[p] < BOS) all_words.push_back(p);
  fprintf(stderr, "templates %zu, word tokens %ld, errors %ld\n", ts.size(), words, errors);

  // A counting sketch keeps rules that fix fewer than min_score tokens out of the table.
  const size_t sketch_size = 1 << 28;
  vector<u8> sketch(sketch_size, 0);
  for (int p : all_words)
    if (d.f[p] != d.g[p])
      for (size_t t = 0; t < ts.size(); t++) {
        u8 &c = sketch[mix(key_of(ts, t, d, p)) & (sketch_size - 1)];
        if (c < 255) c++;
      }
  Table table;
  for (int p : all_words)
    if (d.f[p] != d.g[p])
      for (size_t t = 0; t < ts.size(); t++) {
        u64 key = key_of(ts, t, d, p);
        if (sketch[mix(key) & (sketch_size - 1)] >= min_score) table.insert(key)->good++;
      }
  vector<u8>().swap(sketch);
  std::priority_queue<std::pair<int, u64>> heap;
  auto offer = [&](Entry &e) {
    int score = e.good - (e.cached ? e.bad : 0);
    if (score >= min_score && score > e.pushed) { e.pushed = score; heap.push({score, e.key}); }
  };
  for (auto &e : table.slot) if (e.key) offer(e);
  fprintf(stderr, "candidates %zu, %ld s\n", table.used, (long)(time(nullptr) - began));

  vector<int> stamp(d.n, -1);
  int stamp_no = 0;
  while (learned < max_rules && !heap.empty()) {
    auto top = heap.top(); heap.pop();
    Entry *e = table.find(top.second);
    if (!e || e->pushed != top.first) continue;
    int score = e->good - (e->cached ? e->bad : 0);
    if (score < top.first) { e->pushed = 0; offer(*e); continue; }
    Rule r = decode(ts, e->key);
    if (!e->cached) {
      // Count the tokens this rule would break, scanning the shortest position list.
      const vector<int> *list = r.cls >= 0 ? &by_kind[r.cls] : &all_words;
      int shift = 0;
      for (int i = 0; i < r.tests; i++) {
        if (r.att[i] != A_KIND && r.att[i] != A_KIND_SHAPE) continue;
        const vector<int> &other = by_kind[r.att[i] == A_KIND ? r.val[i] : r.val[i] / 8];
        if (other.size() < list->size()) { list = &other; shift = r.off[i]; }
      }
      int good = 0, bad = 0;
      for (int q : *list) {
        int p = q - shift;
        if (p < 0 || p >= d.n || !matches(r, d, p)) continue;
        if (d.f[p] != d.g[p]) good++; else bad++;
      }
      e->good = good; e->bad = bad; e->cached = 1; e->pushed = 0;
      offer(*e);
      continue;
    }
    vector<int> changed = apply(r, d);
    int gain = 0;
    for (int p : changed) gain += d.f[p] == d.g[p] ? 1 : -1;
    if (gain < min_score) {  // the left-to-right effect spoiled it: undo and drop the rule
      for (int p : changed) d.f[p] ^= 1;
      e->pushed = 1 << 30;
      continue;
    }
    // Recount around the changed tokens: remove the old contributions, then add the new.
    stamp_no++;
    vector<int> affected;
    for (int c : changed)
      for (int p = c - window; p <= c + window; p++)
        if (p >= 0 && p < d.n && d.k[p] < BOS && stamp[p] != stamp_no) {
          stamp[p] = stamp_no; affected.push_back(p);
        }
    for (int p : changed) d.f[p] ^= 1;
    for (int p : affected) {
      bool wrong = d.f[p] != d.g[p];
      for (size_t t = 0; t < ts.size(); t++) {
        Entry *x = table.find(key_of(ts, t, d, p));
        if (!x) continue;
        if (wrong) x->good--; else if (x->cached) x->bad--;
      }
    }
    for (int p : changed) d.f[p] ^= 1;
    vector<u64> touched;
    for (int p : affected) {
      bool wrong = d.f[p] != d.g[p];
      for (size_t t = 0; t < ts.size(); t++) {
        u64 key = key_of(ts, t, d, p);
        Entry *x = wrong ? table.insert(key) : table.find(key);
        if (!x) continue;
        if (wrong) x->good++; else if (x->cached) x->bad++;
        touched.push_back(key);
      }
    }
    // Keys that only lost contributions may have risen as well.
    for (int p : changed) d.f[p] ^= 1;
    for (int p : affected)
      for (size_t t = 0; t < ts.size(); t++) touched.push_back(key_of(ts, t, d, p));
    for (int p : changed) d.f[p] ^= 1;
    for (u64 key : touched)
      if (Entry *x = table.find(key)) offer(*x);
    for (int i = 1; i < parts; i++) apply(r, data[i]);
    errors -= gain;
    learned++;
    write_rule(r, gain);
    if (learned % 100 == 0) {
      checkpoint(learned);
      fprintf(stderr, "rules %d, gain %d, errors %ld, %ld s\n", learned, gain, errors,
              (long)(time(nullptr) - began));
    }
  }
  checkpoint(learned);
  fclose(out);
  fprintf(stderr, "done: rules %d, errors %ld, %ld s\n", learned, errors, (long)(time(nullptr) - began));
  return 0;
}
