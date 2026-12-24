/* 小澜（大肥鱼）· 唤起轨迹引擎 — 2026-12-24
 *
 * 星图里输入一句话，就能看见：
 *   直接命中的「引子」 → 沿着 相似 / 同团 / 同主题 / 共现 的边扩散两步
 *   → 哪些记忆被唤起、从哪条路来、相关多少。
 *
 * 规则与 recall.py 的 search() 是同一套：同样的词元、同义/近似扩展、
 * 强度与日期加成、边的权重、两步扩散、feedback 净分。
 * 只读星图数据，纯本地计算：不调模型、不写 state、不改任何记忆、不发请求。
 * 浏览器 <script> 与 Node require() 两用（Node 端用来和 recall.py 做对照测试）。
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Activation = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var HAS = Object.prototype.hasOwnProperty;

  function edit1(a, b) {
    if (a === b) return true;
    if (Math.abs(a.length - b.length) > 1) return false;
    if (a.length === b.length) {
      var diff = 0;
      for (var i = 0; i < a.length; i++) if (a[i] !== b[i]) diff++;
      return diff === 1;
    }
    if (a.length > b.length) { var t = a; a = b; b = t; }
    var i = 0, j = 0, d = 0;
    while (i < a.length && j < b.length) {
      if (a[i] === b[j]) { i++; j++; }
      else { d++; if (d > 1) return false; j++; }
    }
    return true;
  }

  function cjkBigrams(s) {
    s = String(s || '').replace(/[^\u4e00-\u9fff]/g, '');
    if (!s) return [];
    if (s.length === 1) return [s];
    var out = [];
    for (var i = 0; i < s.length - 1; i++) out.push(s.slice(i, i + 2));
    return out;
  }

  // 和 recall.query_tokens 一样：CJK 整段权重 2.4 + 二元词 1.0；英文词 2.0；同词取最大权重。
  function queryTokens(q) {
    q = String(q || '').trim().toLowerCase();
    var toks = [];
    var parts = q.split(/[\s,，。；;、/|]+/).filter(Boolean);
    for (var i = 0; i < parts.length; i++) {
      var part = parts[i];
      if (/[\u4e00-\u9fff]/.test(part)) {
        toks.push([part, 2.4]);
        var bgs = cjkBigrams(part);
        for (var j = 0; j < bgs.length; j++) toks.push([bgs[j], 1.0]);
      } else {
        toks.push([part, 2.0]);
      }
    }
    var d = new Map();
    for (var k = 0; k < toks.length; k++) {
      var tk = toks[k][0], tw = toks[k][1];
      if (!d.has(tk) || d.get(tk) < tw) d.set(tk, tw);
    }
    return Array.from(d.entries());
  }

  // 和 recall.expand_tokens 一样：同义词 ×0.45；没命中的 2–4 字词找编辑距离≤1 的近词 ×0.35（最多 3 个）。
  function expandTokens(toks, kw, aliasMap) {
    var out = new Map();
    var expansions = [];
    for (var i = 0; i < toks.length; i++) out.set(toks[i][0], toks[i][1]);
    if (aliasMap) {
      for (var a = 0; a < toks.length; a++) {
        var t = toks[a][0], w = toks[a][1];
        var al = aliasMap[t] || [];
        for (var b = 0; b < al.length; b++) {
          var s = al[b];
          if (!out.has(s)) { out.set(s, w * 0.45); expansions.push(t + '→' + s + '（同义）'); }
        }
      }
    }
    if (kw) {
      var missing = [];
      for (var m = 0; m < toks.length; m++) {
        var tt = toks[m][0];
        if (!HAS.call(kw, tt) && tt.length >= 2 && tt.length <= 4) missing.push(toks[m]);
      }
      if (missing.length) {
        var byLen = new Map();
        var keys = Object.keys(kw);
        for (var x = 0; x < keys.length; x++) {
          var kk = keys[x], L = kk.length;
          if (L < 1 || L > 5) continue;
          if (!byLen.has(L)) byLen.set(L, []);
          byLen.get(L).push(kk);
        }
        for (var n = 0; n < missing.length; n++) {
          var t2 = missing[n][0], w2 = missing[n][1];
          var cand = [];
          var lens = [t2.length - 1, t2.length, t2.length + 1];
          for (var li = 0; li < lens.length; li++) {
            var arr = byLen.get(lens[li]) || [];
            for (var ci = 0; ci < arr.length; ci++) if (edit1(t2, arr[ci])) cand.push(arr[ci]);
          }
          cand.sort(function (p, q) {
            return (kw[q].length - kw[p].length) || (p < q ? -1 : p > q ? 1 : 0);
          });
          for (var c = 0; c < cand.length && c < 3; c++) {
            var kc = cand[c];
            if (!out.has(kc)) { out.set(kc, w2 * 0.35); expansions.push(t2 + '→' + kc + '（近似）'); }
          }
        }
      }
    }
    return { toks: Array.from(out.entries()), expansions: expansions };
  }

  function countSub(text, sub) {
    if (!sub) return 0;
    var c = 0, i = 0;
    while ((i = text.indexOf(sub, i)) >= 0) { c++; i += sub.length; }
    return c;
  }

  function makeEngine(G) {
    var nodes = G.nodes || [];
    var mem = nodes.filter(function (n) { return n.kind === 'memory'; });
    var byId = new Map();
    nodes.forEach(function (n) { byId.set(n.id, n); });
    var kw = G.keyword_index || {};
    var fb = G.feedback || {};
    var coRecall = G.co_recall || {};
    var aliasMap = {};
    (G.aliases || []).forEach(function (g) {
      var ts = g.map(function (x) { return String(x).trim().toLowerCase(); }).filter(Boolean);
      ts.forEach(function (t) {
        if (!aliasMap[t]) aliasMap[t] = [];
        ts.forEach(function (o) { if (o !== t && aliasMap[t].indexOf(o) < 0) aliasMap[t].push(o); });
      });
    });

    var adj = null;
    // 与 recall.neighbors() 同一张联想网：sim 边→同团→同主题（≤40 条、df≤60）→共现。只算一次，懒加载。
    function buildAdj() {
      if (adj) return adj;
      adj = new Map();
      mem.forEach(function (n) { adj.set(n.id, new Map()); });
      function up(a, b, w) {
        var m = adj.get(a);
        if (m && (!m.has(b) || m.get(b) < w)) m.set(b, w);
      }
      (G.edges || []).forEach(function (e) {
        if (e.kind !== 'sim') return;
        if (!adj.has(e.s) || !adj.has(e.t)) return;
        var w = Math.max(0.05, Math.min(1.0, e.w * 1.4));
        up(e.s, e.t, w); up(e.t, e.s, w);
      });
      (G.schemas || []).forEach(function (sc) {
        var ms = sc.members || [];
        for (var a = 0; a < ms.length; a++) for (var b = 0; b < ms.length; b++) {
          if (ms[a] !== ms[b] && adj.has(ms[a]) && adj.has(ms[b])) up(ms[a], ms[b], 0.18);
        }
      });
      var df = new Map();
      mem.forEach(function (n) {
        new Set(n.terms || []).forEach(function (t) { df.set(t, (df.get(t) || 0) + 1); });
      });
      var byTerm = new Map();
      mem.forEach(function (n) {
        new Set(n.terms || []).forEach(function (t) {
          if ((df.get(t) || 0) > 60) return;
          if (!byTerm.has(t)) byTerm.set(t, []);
          byTerm.get(t).push(n.id);
        });
      });
      byTerm.forEach(function (ids) {
        if (ids.length > 40) return;
        for (var x = 0; x < ids.length; x++) for (var y = x + 1; y < ids.length; y++) {
          var a = ids[x], b = ids[y];
          var w = 0.22 / Math.sqrt(adj.get(a).size + 3);
          up(a, b, w); up(b, a, w);
        }
      });
      Object.keys(coRecall).forEach(function (k) {
        var p = k.split('|');
        var a = p[0], b = p[1];
        if (adj.has(a) && adj.has(b)) {
          var c = Number(coRecall[k]) || 0;
          var w = Math.min(0.50, 0.04 + 0.025 * Math.min(c, 10));
          up(a, b, w); up(b, a, w);
        }
      });
      return adj;
    }

    // 返回一次「唤起」的完整轨迹：results 按相关度排序（前 top 条），每条带
    // direct/hits（直接命中的词）、via（从哪条/第几步传来）、contribs（所有来路）。
    function activate(q, top) {
      top = top || 12;
      var qq = String(q || '');
      var base = queryTokens(qq);
      if (!base.length) return { q: qq, tokens: [], expansions: [], results: [], total: 0, seeds: 0, edges: [] };
      var ex = expandTokens(base, kw, aliasMap);
      var toks = ex.toks;
      var adjacency = buildAdj();

      // 1) 直接命中（引子）：候选来自倒排索引，没有候选才退回全量。
      var cand = new Set();
      for (var i = 0; i < toks.length; i++) {
        var post = kw[toks[i][0]] || [];
        for (var j = 0; j < post.length; j++) if (post[j] >= 0 && post[j] < mem.length) cand.add(post[j]);
      }
      var pool = cand.size ? Array.from(cand).map(function (idx) { return mem[idx]; }) : mem;
      var direct = new Map();
      for (var p = 0; p < pool.length; p++) {
        var n = pool[p];
        var text = ((n.text || '') + ' ' + (n.label || '')).toLowerCase();
        if (!text.trim()) continue;
        var lab = (n.label || '').toLowerCase();
        var sc = 0;
        var hit = [];
        for (var k = 0; k < toks.length; k++) {
          var tk = toks[k][0], tw = toks[k][1];
          var c = countSub(text, tk);
          if (!c) continue;
          sc += tk.length >= 2 ? tw * (1 + Math.log(1 + c)) : tw * c;
          var inLab = lab.indexOf(tk) >= 0;
          if (inLab) sc += tw * 1.5;
          hit.push({ t: tk, n: c, inLabel: inLab });
        }
        if (sc > 0) {
          sc *= 0.8 + 0.5 * (n.strength == null ? 0.8 : n.strength);
          if ((n.date || '') >= '2026-12-01') sc *= 1.05;
          direct.set(n.id, { sc: sc, hit: hit });
        }
      }
      if (!direct.size) {
        return { q: qq, tokens: toks.map(function (x) { return { t: x[0], w: x[1] }; }), expansions: ex.expansions, results: [], total: 0, seeds: 0, edges: [] };
      }
      var mx = 0;
      direct.forEach(function (v) { if (v.sc > mx) mx = v.sc; });
      var seeds = new Map();
      direct.forEach(function (v, k) { seeds.set(k, v.sc / mx); });

      // 2) 扩散激活：从引子沿联想边荡开两步；同时记下每一分的来路。
      var act = new Map(seeds);
      var contribs = new Map();
      var frontier = new Map(seeds);
      for (var step = 1; step <= 2; step++) {
        var raw = new Map();
        var byv = new Map();
        frontier.forEach(function (a, u) {
          var nu = byId.get(u);
          var su = nu && nu.strength != null ? nu.strength : 0.8;
          var nb = adjacency.get(u);
          if (!nb) return;
          nb.forEach(function (w, v) {
            var inc = a * w * (0.55 + 0.45 * su);
            if (inc <= 0.015) return;
            raw.set(v, (raw.get(v) || 0) + inc);
            if (!byv.has(v)) byv.set(v, []);
            byv.get(v).push({ from: u, amt: inc, step: step });
          });
        });
        var nf = new Map();
        raw.forEach(function (r, v) {
          var capped = Math.min(r, 0.85);
          act.set(v, (act.get(v) || 0) + capped);
          nf.set(v, capped);
          var f = r ? capped / r : 0;
          if (!contribs.has(v)) contribs.set(v, []);
          byv.get(v).forEach(function (c) { contribs.get(v).push({ from: c.from, amt: c.amt * f, step: c.step }); });
        });
        frontier = nf;
      }

      // 3) 相关度：直中 ×1.0，联想部分 ×0.55；feedback 净分把有用/不对的条目挪前挪后。
      var scored = [];
      act.forEach(function (a, nid) {
        var nn = byId.get(nid);
        if (!nn) return;
        var dnorm = seeds.get(nid) || 0;
        var assoc = Math.max(0, a - dnorm);
        var total = dnorm * 1.0 + assoc * 0.55;
        if (fb[nid]) total *= Math.max(0.3, 1 + 0.12 * Math.max(-2, Math.min(2, fb[nid])));
        if (total <= 0.02) return;
        var cs = (contribs.get(nid) || []).slice().sort(function (x, y) { return y.amt - x.amt; });
        var si = direct.get(nid);
        scored.push({
          id: nid, score: total, direct: dnorm > 0, seed: dnorm, assoc: assoc,
          via: cs.length ? { id: cs[0].from, label: (byId.get(cs[0].from) || {}).label || '', step: cs[0].step, amt: cs[0].amt } : null,
          contribs: cs.slice(0, 4),
          hits: si ? si.hit : [],
          fb: fb[nid] || 0
        });
      });
      scored.sort(function (a, b) {
        return (b.score - a.score) || ((byId.get(b.id).text || '').length - (byId.get(a.id).text || '').length);
      });
      var total = scored.length;
      var seedsN = scored.filter(function (r) { return r.direct; }).length;
      var res = scored.slice(0, top);
      var edges = [];
      res.forEach(function (r) { if (!r.direct && r.via) edges.push({ s: r.via.id, t: r.id, amt: r.via.amt, step: r.via.step }); });
      return {
        q: qq, tokens: toks.map(function (x) { return { t: x[0], w: x[1] }; }),
        expansions: ex.expansions, results: res, total: total, seeds: seedsN, edges: edges
      };
    }

    return { activate: activate, buildAdj: buildAdj, queryTokens: queryTokens, expandTokens: function (t) { return expandTokens(t, kw, aliasMap); } };
  }

  return { edit1: edit1, cjkBigrams: cjkBigrams, queryTokens: queryTokens, expandTokens: expandTokens, makeEngine: makeEngine };
});
