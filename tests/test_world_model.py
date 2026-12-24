# -*- coding: utf-8 -*-
"""心的小世界模型（2026-12-24）：先预测这件事会把 v/a 推到哪里，再看实际误差并在线校准。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIND_DIR = ROOT / "mind"
PY = sys.executable


class WorldModelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="xl-world-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        (self.tmp / "mind").mkdir(parents=True, exist_ok=True)
        (self.tmp / "brain").mkdir(parents=True, exist_ok=True)
        (self.tmp / "neuro").mkdir(parents=True, exist_ok=True)
        self.env = os.environ.copy()
        self.env.update({"XIAOLAN_MIND_DIR": str(self.tmp / "mind"), "XIAOLAN_BRAIN_DIR": str(self.tmp / "brain"),
                         "XIAOLAN_NEURO_DIR": str(self.tmp / "neuro"), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})

    def _run(self, code):
        r = subprocess.run([PY, "-c", code], cwd=str(MIND_DIR), env=self.env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=90)
        self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_first_forecast_matches_actual(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = mind.load_state()\n"
            "mind.do_appraise(st, '主人夸小澜真棒', 'praise', 0.8)\n"
            "wm = st['world_model']\n"
            "ev = [json.loads(x) for x in mind.EVENTS_F.read_text(encoding='utf-8').splitlines() if x.strip()][-1]\n"
            "print(json.dumps({'n': wm['n'], 'err_v': ev['pred_err_v'], 'err_a': ev['pred_err_a'], "
            "'pred_v': ev['pred_v'], 'v_after': ev['v_after'], 'mae_v': wm['mae_v'], 'mae_a': wm['mae_a']}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertEqual(d["n"], 1)
        self.assertLess(abs(d["err_v"]), 0.005)
        self.assertLess(abs(d["err_a"]), 0.005)
        self.assertAlmostEqual(d["pred_v"], d["v_after"], places=3)
        self.assertLess(d["mae_v"], 0.01)

    def test_model_keeps_learning_and_stays_bounded(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = mind.load_state()\n"
            "for k, t, I in [('praise','夸',.8), ('scold','凶',.7), ('shy','害羞',.6), ('care','关心',.7)]:\n"
            "    mind.do_appraise(st, t, k, I)\n"
            "wm = st['world_model']\n"
            "print(json.dumps({'n': wm['n'], 'wv': wm['w_v'], 'wa': wm['w_a'], 'mae_v': wm['mae_v'], 'mae_a': wm['mae_a']}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertEqual(d["n"], 4)
        self.assertTrue(all(-3.0 <= x <= 3.0 for x in d["wv"] + d["wa"]))
        self.assertLess(d["mae_v"], 0.05)
        self.assertLess(d["mae_a"], 0.05)

    def test_world_cli(self):
        code = (
            "import sys, json, io, contextlib\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = mind.load_state(); mind.do_appraise(st, '夸', 'praise', .6); mind.save_state(st)\n"
            "buf = io.StringIO()\n"
            "with contextlib.redirect_stdout(buf): mind.main(['world'])\n"
            "print(json.dumps({'out': buf.getvalue()}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertIn("心的小世界模型", d["out"])
        self.assertIn("学过 1 次", d["out"])


if __name__ == "__main__":
    unittest.main()
