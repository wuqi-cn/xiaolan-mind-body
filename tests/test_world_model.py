# -*- coding: utf-8 -*-
"""心的小世界模型 v2「直觉」（2026-12-25）：事前猜「过约半小时心会停在哪」，到点再和真实的心对照、在线校准。"""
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

    def test_intuition_is_queued_not_judged_immediately(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = mind.load_state()\n"
            "mind.do_appraise(st, '主人夸小澜真棒', 'praise', 0.8)\n"
            "wm = st['world_model']\n"
            "print(json.dumps({'n': wm['n'], 'queued': len(wm['queued']), 'pred_v': wm['queued'][0]['pred_v'], "
            "'pred_a': wm['queued'][0]['pred_a'], 'has_due': bool(wm['queued'][0].get('due')), 'xlen': len(wm['queued'][0]['x'])}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertEqual(d["n"], 0)            # 还没到点，不算验算
        self.assertEqual(d["queued"], 1)
        self.assertTrue(d["has_due"])
        self.assertEqual(d["xlen"], 6)
        self.assertTrue(-1.0 <= d["pred_v"] <= 1.0)
        self.assertTrue(0.0 <= d["pred_a"] <= 1.0)

    def test_intuition_settles_after_due_and_learns(self):
        code = (
            "import sys, json\n"
            "from datetime import datetime, timedelta\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = mind.load_state()\n"
            "w0 = list(st.get('world_model', {}).get('w_v', []))\n"
            "mind.do_appraise(st, '主人夸小澜真棒', 'praise', 0.8)\n"
            "wm = st['world_model']; w1 = list(wm['w_v'])\n"
            "due = mind._parse_dt(wm['queued'][0]['due'])\n"
            "done = mind._world_settle(st, due + timedelta(minutes=1))\n"
            "print(json.dumps({'done': done, 'n': wm['n'], 'queued': len(wm['queued']), 'mae_v': wm['mae_v'], "
            "'mae_a': wm['mae_a'], 'w_before': w0, 'w_after': w1, 'w_learned': wm['w_v'], "
            "'bounded': all(-3.0 <= x <= 3.0 for x in wm['w_v'] + wm['w_a']), 'last': wm['last']}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertEqual(d["done"], 1)
        self.assertEqual(d["n"], 1)
        self.assertEqual(d["queued"], 0)
        self.assertTrue(d["bounded"])
        self.assertIsNotNone(d["last"])
        self.assertGreater(d["mae_v"] + d["mae_a"], 0.0)   # 真的对过答案，有非零误差

    def test_world_cli_shows_waiting_and_settled(self):
        code = (
            "import sys, json, io, contextlib\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = mind.load_state(); mind.do_appraise(st, '夸', 'praise', .6); mind.save_state(st)\n"
            "buf = io.StringIO()\n"
            "with contextlib.redirect_stdout(buf): mind.main(['world'])\n"
            "first = buf.getvalue()\n"
            "st = mind.load_state(); st['world_model']['queued'][0]['due'] = '2000-01-01 00:00:00'; mind.save_state(st)\n"
            "buf2 = io.StringIO()\n"
            "with contextlib.redirect_stdout(buf2): mind.main(['world'])\n"
            "print(json.dumps({'first': first, 'second': buf2.getvalue()}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertIn("心的小世界模型", d["first"])
        self.assertIn("等结果", d["first"])
        self.assertIn("验算过 1 次", d["second"])
        self.assertIn("上一次验算", d["second"])


if __name__ == "__main__":
    unittest.main()
