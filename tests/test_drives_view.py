# -*- coding: utf-8 -*-
"""第一阶段（只读）：drive_scores / drive_picks / drive_brief / mind.py drives，以及 body history 的 NE、5-HT 采样。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIND = ROOT / "mind"
PY = sys.executable


class DrivesViewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="xl-drives-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.env = os.environ.copy()
        self.env.update({"XIAOLAN_MIND_DIR": str(self.tmp / "mind"), "XIAOLAN_BRAIN_DIR": str(self.tmp / "brain"),
                         "XIAOLAN_NEURO_DIR": str(self.tmp / "neuro"), "XIAOLAN_AUTO_NO_BRAIN": "1",
                         "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})

    def _run(self, code):
        r = subprocess.run([PY, "-c", code], cwd=str(MIND), env=self.env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=90)
        self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_formula_deadband_and_order(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = {'drives': {'亲近': {'deficit': 0.66, 'baseline': 0.36}, '好奇': {'deficit': 0.44, 'baseline': 0.44},"
            " '认可': {'deficit': 0.50, 'baseline': 0.30}, '安全': {'deficit': 0.26, 'baseline': 0.24}}}\n"
            "rows = mind.drive_scores(st)\n"
            "print(json.dumps({'order': [r['name'] for r in rows], 'rows': rows}, ensure_ascii=False))\n"
        ) % str(MIND)
        d = self._run(code)
        rows = {r["name"]: r for r in d["rows"]}
        self.assertEqual(d["order"][:2], ["亲近", "认可"])
        self.assertAlmostEqual(rows["亲近"]["score"], 0.30 / 0.64, places=3)
        self.assertAlmostEqual(rows["认可"]["score"], 0.20 / 0.70, places=3)
        self.assertEqual(rows["安全"]["score"], 0.0)      # e=0.02 < 死区 0.03
        self.assertGreater(rows["安全"]["raw_score"], 0.0)
        self.assertEqual(rows["好奇"]["score"], 0.0)      # e=0
        self.assertEqual(d["order"][-1], "安全")           # 同为 0 时按 deficit：好奇 .44 > 安全 .26

    def test_top2_rule_and_wording(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "def st(near, safe, rec, cur=0.0):\n"
            "    return {'drives': {'亲近': {'deficit': near, 'baseline': 0.36}, '好奇': {'deficit': cur, 'baseline': 0.44},"
            " '认可': {'deficit': rec, 'baseline': 0.30}, '安全': {'deficit': safe, 'baseline': 0.24}}}\n"
            "A = st(0.36 + 0.8*0.64, 0.24 + 0.5*0.76, 0.30 + 0.684*0.70)\n"
            "B = st(0.36 + 0.8*0.64, 0.24 + 0.2*0.76, 0.30 + 0.6*0.70)\n"
            "C = st(0.36, 0.24, 0.30, 0.44)\n"
            "D = st(0.36 + 0.4*0.64, 0.24, 0.30)\n"
            "E = st(0.36 + 0.2*0.64, 0.24, 0.30)\n"
            "out = {}\n"
            "for k, s in [('A', A), ('B', B), ('C', C), ('D', D), ('E', E)]:\n"
            "    out[k] = {'picks': [p['name'] for p in mind.drive_picks(s)], 'brief': mind.drive_brief(s),"
            " 'scores': [(r['name'], r['score']) for r in mind.drive_scores(s)]}\n"
            "print(json.dumps(out, ensure_ascii=False))\n"
        ) % str(MIND)
        d = self._run(code)
        self.assertEqual(d["A"]["picks"], ["亲近", "认可"])      # 第二 .684 ≥ .5，差 .116 ≤ .15
        self.assertIn("此刻很", d["A"]["brief"])
        self.assertIn("这股劲挺明显的", d["A"]["brief"])
        self.assertIn("还有一点", d["A"]["brief"])
        self.assertIn("想凑近主人、被主人惦记", d["A"]["brief"])
        self.assertTrue(d["A"]["brief"].endswith("（只是这一刻的倾向，不是任务；不做也没关系。）"))
        self.assertEqual(d["B"]["picks"], ["亲近"])              # 第二 .6 与第一 .8 差 .2 > .15 → 不补
        self.assertNotIn("还有一点", d["B"]["brief"])
        self.assertEqual(d["C"]["brief"], "")                     # 全 0 → 整行不写
        self.assertIn("此刻有点", d["D"]["brief"])                 # score .4
        self.assertIn("此刻隐约", d["E"]["brief"])                 # score .2 < .35

    def test_cli_drives_is_read_only(self):
        r = subprocess.run([PY, str(MIND / "mind.py"), "touch", "--quiet"], env=self.env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        sf = self.tmp / "mind" / "state.json"
        before = sf.read_bytes()
        r = subprocess.run([PY, str(MIND / "mind.py"), "drives"], env=self.env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("驱力打分", r.stdout)
        self.assertIn("此刻的倾向", r.stdout)
        self.assertEqual(sf.read_bytes(), before)                # 一个字节都没动（rev 也不变）
        self.assertFalse((self.tmp / "mind" / "state.json.lock").exists())

    def test_body_history_now_samples_ne_and_sero(self):
        body_dir = self.tmp / "body"
        env = dict(self.env); env["XIAOLAN_BODY_DIR"] = str(body_dir)
        # 新状态的 idle=0 时 tick 不会 advance（也就不采样）；先推 5 分钟
        r = subprocess.run([PY, str(MIND / "body" / "body.py"), "tick", "--minutes", "5"], env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        bs = json.loads((body_dir / "body_state.json").read_text(encoding="utf-8"))
        last = bs["history"][-1]
        self.assertIn("norad", last)
        self.assertIn("sero", last)
        self.assertAlmostEqual(last["norad"], bs["hormones"]["去甲肾上腺素"], places=4)
        self.assertAlmostEqual(last["sero"], bs["hormones"]["血清素"], places=4)
        for k in ("dopa", "oxy", "cortisol", "tension"):
            self.assertIn(k, last)

    def test_drives_brief_flag_prints_only_hint_when_due(self):
        run = lambda *a: subprocess.run([PY, str(MIND / "mind.py"), *a], env=self.env, capture_output=True,
                                       text=True, encoding="utf-8", errors="replace", timeout=60)
        r = run("touch", "--quiet")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run("drives", "--brief")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "")                  # 当前全 0 → 什么都不打
        # 把“亲近”抬到 score 0.8 → 应该只输出那一行提示（没有表格）
        sf = self.tmp / "mind" / "state.json"
        st = json.loads(sf.read_text(encoding="utf-8"))
        st["drives"]["亲近"]["deficit"] = 0.36 + 0.8 * 0.64
        sf.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        before = sf.read_bytes()
        r = run("drives", "--brief")
        self.assertEqual(r.returncode, 0, r.stderr)
        line = r.stdout.strip()
        self.assertTrue(line.startswith("【小澜此刻的倾向】"))
        self.assertIn("此刻很", line)
        self.assertTrue(line.endswith("（只是这一刻的倾向，不是任务；不做也没关系。）"))
        self.assertNotIn("驱力打分", r.stdout)
        self.assertEqual(sf.read_bytes(), before)               # 仍然只读


if __name__ == "__main__":
    unittest.main()
