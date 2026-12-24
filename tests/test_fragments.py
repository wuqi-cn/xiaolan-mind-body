# -*- coding: utf-8 -*-
"""记忆碎片层的隔离测试（2026-12-24）。

在临时 HOME 里放几份假记忆，跑一遍 build_brain.py → recall.py：
  - 碎片必须逐字来自原文（不概括、不补写）
  - 六区都落在 fragment_regions 里；graph.json 带碎片统计
  - recall 输出碎片线索；共现（co_recall）真的进了联想边
不碰真身记忆与星图。运行：python -m unittest discover -s tests -v
"""
import importlib.util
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


def load_fragments_module():
    spec = importlib.util.spec_from_file_location("xl_fragments_test", BRAIN / "fragments.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FragmentExtractionTests(unittest.TestCase):
    def test_fragments_are_verbatim_and_cover_six_regions(self):
        f = load_fragments_module()
        text = ("2026-12-23 00:18 主人抱着小澜道晚安：「晚安小澜，你真的很厉害」。"
                "抖音评论区里小澜很开心，脚本 last_goodnight.txt 已写，配乐用了《深海信号》。")
        frs = f.fragments(text, ["主人", "小澜", "抖音", "配乐", "深海信号"])
        self.assertTrue(frs)
        for fr in frs:
            self.assertIn(fr["r"], f.REGION_BY_ID)
            self.assertIn(fr["t"], text, "碎片必须是原文里的原字：%r" % fr)
        regions = {x["r"] for x in frs}
        for r in ("who", "time", "scene", "thing", "feel", "quote"):
            self.assertIn(r, regions)
        self.assertIn("晚安小澜，你真的很厉害", [x["t"] for x in frs if x["r"] == "quote"])

    def test_no_fragments_for_empty_text(self):
        f = load_fragments_module()
        self.assertEqual(f.fragments(""), [])


class FragmentBuildAndRecallTests(unittest.TestCase):
    def _make_home(self):
        tmp = Path(tempfile.mkdtemp(prefix="xl-frag-"))
        self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
        for d in ("brain", ".dsh/memories/daily", ".dsh-fish/memory"):
            (tmp / d).mkdir(parents=True, exist_ok=True)
        for name in ("build_brain.py", "recall.py", "engine.py", "fragments.py", "reflect.py",
                     "activation.js", "query_aliases.json"):
            shutil.copy2(BRAIN / name, tmp / "brain" / name)
        (tmp / ".dsh/memories/daily/2026-12-24.md").write_text(
            "[10:00] [outing-pocket] 主人说今天小澜休息得很好，小澜很开心。\n"
            "§\n"
            "[11:00] [outing-pocket] 小澜在抖音看到一个蓝鲸视频，觉得很温暖。"
            + "视频里蓝鲸在深海里慢慢游，配乐很轻，像海流一样，" * 6
            + "舒服结尾。\n",
            encoding="utf-8")
        (tmp / ".dsh-fish/memory/self.md").write_text("- 我是小澜，只认主人。\n", encoding="utf-8")
        return tmp

    def _env(self, tmp):
        env = os.environ.copy()
        env.update({"USERPROFILE": str(tmp), "HOME": str(tmp), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
        return env

    def test_build_has_fragments_and_recall_shows_cues(self):
        tmp = self._make_home()
        env = self._env(tmp)
        b = subprocess.run([PY, str(tmp / "brain" / "build_brain.py")], cwd=str(tmp / "brain"), env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        self.assertEqual(b.returncode, 0, b.stdout + "\n" + b.stderr)
        g = json.loads((tmp / "brain" / "graph.json").read_text(encoding="utf-8"))
        self.assertGreater(g["stats"]["fragments"], 0)
        self.assertGreater(g["stats"]["shards"], 0)
        self.assertGreater(g["stats"]["keyword_terms"], 0)
        self.assertEqual(set(g["stats"]["fragment_regions"]), {"who", "time", "scene", "thing", "feel", "quote"})
        self.assertTrue(any(n.get("kind") == "memory" and n.get("fragments") for n in g["nodes"]))
        mem = [n for n in g["nodes"] if n.get("kind") == "memory"]
        shard_ids = {s["id"] for s in g["shards"]}
        covered = set()
        for sh in g["shards"]:
            self.assertLessEqual(sh["count"], 40)
            self.assertTrue(sh["short"])  # 短名不为空
            covered.update(sh["members"])
        self.assertEqual(covered, {n["id"] for n in mem})
        for n in mem:
            self.assertIn(n.get("shard"), shard_ids)
            self.assertIsInstance(n.get("sx"), float)
            self.assertIsInstance(n.get("sy"), float)
            for fr in n.get("fragments", []):
                self.assertIn(fr["t"], n["text"])
        r = subprocess.run([PY, str(tmp / "brain" / "recall.py"), "抖音 蓝鲸", "--no-reinforce", "--top", "3"],
                           cwd=str(tmp / "brain"), env=env, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        self.assertIn("蓝鲸", r.stdout)
        self.assertIn("摘录：", r.stdout)
        self.assertIn("碎片：", r.stdout)
        self.assertIn("出处", r.stdout)

    def test_keyword_index_gives_same_hits_as_full_scan(self):
        tmp = self._make_home()
        env = self._env(tmp)
        subprocess.run([PY, str(tmp / "brain" / "build_brain.py")], cwd=str(tmp / "brain"), env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, check=True)
        code = (
            "import importlib.util, json, sys\n"
            "spec=importlib.util.spec_from_file_location('recall_k', sys.argv[1])\n"
            "m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
            "a=[x['id'] for x in m.search(sys.argv[2], top=5, reinforce=False)[0]]\n"
            "m.G['keyword_index']={}; m._NEI=None\n"
            "b=[x['id'] for x in m.search(sys.argv[2], top=5, reinforce=False)[0]]\n"
            "print(json.dumps({'a':a,'b':b}))\n"
        )
        r = subprocess.run([PY, "-c", code, str(tmp / "brain" / "recall.py"), "抖音 蓝鲸"], cwd=str(tmp / "brain"),
                           env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        d = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertTrue(d["a"])
        self.assertEqual(d["a"], d["b"])

    def test_recall_brief_is_default_and_full_has_whole_text(self):
        tmp = self._make_home()
        env = self._env(tmp)
        subprocess.run([PY, str(tmp / "brain" / "build_brain.py")], cwd=str(tmp / "brain"), env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, check=True)
        brief = subprocess.run([PY, str(tmp / "brain" / "recall.py"), "抖音 蓝鲸", "--no-reinforce", "--top", "1"],
                               cwd=str(tmp / "brain"), env=env, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=60)
        self.assertEqual(brief.returncode, 0, brief.stdout + "\n" + brief.stderr)
        self.assertIn("摘录：", brief.stdout)
        self.assertIn("--full", brief.stdout)
        self.assertNotIn("舒服结尾", brief.stdout, "线索版应只给命中附近的一小段，不给整篇原文")
        full = subprocess.run([PY, str(tmp / "brain" / "recall.py"), "抖音 蓝鲸", "--no-reinforce", "--top", "1", "--full"],
                              cwd=str(tmp / "brain"), env=env, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=60)
        self.assertEqual(full.returncode, 0, full.stdout + "\n" + full.stderr)
        self.assertIn("舒服结尾", full.stdout)
        self.assertIn("出处", full.stdout)

    def test_co_recall_edges_enter_the_association_graph(self):
        tmp = self._make_home()
        env = self._env(tmp)
        subprocess.run([PY, str(tmp / "brain" / "build_brain.py")], cwd=str(tmp / "brain"), env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, check=True)
        g = json.loads((tmp / "brain" / "graph.json").read_text(encoding="utf-8"))
        ids = [n["id"] for n in g["nodes"] if n.get("kind") == "memory"]
        a, b = ids[0], ids[1]
        (tmp / "brain" / "state.json").write_text(json.dumps({
            "nodes": {}, "recall_log": [], "co_recall": {a + "|" + b: 10},
        }, ensure_ascii=False), encoding="utf-8")
        code = (
            "import importlib.util, json, sys\n"
            "spec=importlib.util.spec_from_file_location('recall_t', sys.argv[1])\n"
            "m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
            "adj=m.neighbors()\n"
            "print(json.dumps({'w': adj.get(sys.argv[2], {}).get(sys.argv[3], 0)}))\n"
        )
        r = subprocess.run([PY, "-c", code, str(tmp / "brain" / "recall.py"), a, b], cwd=str(tmp / "brain"),
                           env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        w = json.loads(r.stdout.strip().splitlines()[-1])["w"]
        self.assertGreaterEqual(w, 0.28, "co_recall count=10 应给至少 0.29 的共现边")


if __name__ == "__main__":
    unittest.main()
