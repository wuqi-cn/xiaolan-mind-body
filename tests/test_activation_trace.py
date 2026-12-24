# -*- coding: utf-8 -*-
"""唤起轨迹（2026-12-24）：星图里打字提问 → 看哪些记忆被唤起、从哪条路来。

测试的是 repo 的 brain/（先跑过 build_brain.py）：
  - activation.js 是纯本地函数，不联网、不写 state、不改记忆；
  - 它和 recall.py 的 search() 是同一套规则：同样的查询，top 8 的 id 与分数对得上；
  - 图里真的写进了 aliases / feedback / co_recall，index.html 里也真的内联了引擎。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRAIN = ROOT / "brain"
PY = sys.executable

NODE_PROBE = r"""
const fs = require('fs'), path = require('path');
const brain = process.argv[2];
const { makeEngine } = require(path.join(brain, 'activation.js'));
const G = JSON.parse(fs.readFileSync(path.join(brain, 'graph.json'), 'utf8'));
const eng = makeEngine(G);
const qs = JSON.parse(process.argv[3] || '[]');
const out = {};
for (const q of qs) {
  const t0 = Date.now();
  const r = eng.activate(q, 8);
  out[q] = {
    ids: r.results.map(x => x.id),
    scores: r.results.map(x => x.score),
    direct: r.results.map(x => x.direct),
    total: r.total, seeds: r.seeds, ms: Date.now() - t0,
    expansions: r.expansions || []
  };
}
console.log(JSON.stringify(out));
"""


def run_js(queries):
    node = shutil.which("node")
    if not node:
        raise unittest.SkipTest("node is not installed")
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "probe.cjs"
        p.write_text(NODE_PROBE, encoding="utf-8")
        r = subprocess.run([node, str(p), str(BRAIN), json.dumps(queries, ensure_ascii=False)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        if r.returncode != 0:
            raise AssertionError("node probe failed:\n" + r.stdout[-2000:] + "\n" + r.stderr[-2000:])
        return json.loads(r.stdout.strip().splitlines()[-1])


class ActivationTraceTests(unittest.TestCase):
    def test_graph_carries_readonly_trace_inputs(self):
        G = json.loads((BRAIN / "graph.json").read_text(encoding="utf-8"))
        for k in ("aliases", "feedback", "co_recall"):
            self.assertIn(k, G)
        self.assertIsInstance(G["aliases"], list)
        aliases = json.loads((BRAIN / "query_aliases.json").read_text(encoding="utf-8")).get("groups", [])
        self.assertEqual(len(G["aliases"]), len(aliases))
        self.assertGreater(len(G["aliases"]), 0)
        h = (BRAIN / "index.html").read_text(encoding="utf-8")
        self.assertIn("被唤起的记忆", h)
        self.assertIn("Activation.makeEngine", h)
        self.assertNotIn("__ACT__", h)
        self.assertNotIn("__DATA__", h)
        # 纯本地：引擎里没有任何联网 / 写状态的调用
        js = (BRAIN / "activation.js").read_text(encoding="utf-8")
        for bad in ("fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "state.json"):
            self.assertNotIn(bad, js)

    def test_matches_recall_search_top8(self):
        if not (BRAIN / "graph.json").exists():
            self.skipTest("graph.json missing; run build_brain.py first")
        sys.path.insert(0, str(BRAIN))
        import recall
        qs = ["深海信号", "开心", "午修", "会遗忘的大脑"]
        js = run_js(qs)
        for q in qs:
            py_res, _ = recall.search(q, top=8, reinforce=False)
            pids = [r["id"] for r in py_res]
            ps = [r["score"] for r in py_res]
            j = js[q]
            overlap = len(set(pids) & set(j["ids"]))
            self.assertGreaterEqual(overlap, max(1, len(pids) - 1),
                                    "JS 与 recall 的 top8 差太多: %s\npy=%s\njs=%s" % (q, pids, j["ids"]))
            for pid, s in zip(pids, ps):
                if pid in j["ids"]:
                    self.assertAlmostEqual(j["scores"][j["ids"].index(pid)], s, delta=0.01,
                                           msg="分数不一致: %s %s" % (q, pid))

    def test_trace_has_direct_and_associative_paths_and_is_readonly(self):
        st = BRAIN / "state.json"
        before = st.read_bytes() if st.exists() else None
        js = run_js(["午修"])
        r = js["午修"]
        self.assertGreaterEqual(r["total"], len(r["ids"]))
        self.assertTrue(any(r["direct"]), "应有直接命中的引子")
        self.assertTrue(any(not d for d in r["direct"]), "「午修」应牵出联想的记忆")
        after = st.read_bytes() if st.exists() else None
        self.assertEqual(before, after, "唤起轨迹只是读，不能写 state")

    def test_associative_step_and_via(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        js = (
            "const fs=require('fs');const A=require(%s);"
            "const G=JSON.parse(fs.readFileSync(%s,'utf8'));"
            "const r=A.makeEngine(G).activate('午修',8);"
            "console.log(JSON.stringify(r.results.filter(x=>!x.direct).map(x=>({id:x.id,score:x.score,"
            "via:x.via,step:x.via&&x.via.step,label:x.via&&x.via.label}))));"
        ) % (json.dumps(str(BRAIN / "activation.js")), json.dumps(str(BRAIN / "graph.json")))
        r = subprocess.run([node, "-e", js], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        rows = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertTrue(rows, "应至少有一条联想记忆")
        for row in rows:
            self.assertIn(row["step"], (1, 2))
            self.assertTrue(row["via"]["id"])
            self.assertGreater(row["score"], 0)
            self.assertLessEqual(row["score"], 1.0 + 1e-6)


if __name__ == "__main__":
    unittest.main()
