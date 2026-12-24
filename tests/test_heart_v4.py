# -*- coding: utf-8 -*-
"""心 v4 的隔离测试：多条情绪片段 + 慢心境 + 复合标签（2026-12-24）。"""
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


class HeartV4Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="xl-heart-v4-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        (self.tmp / "mind").mkdir(parents=True, exist_ok=True)
        (self.tmp / "brain").mkdir(parents=True, exist_ok=True)
        self.env = os.environ.copy()
        self.env.update({"XIAOLAN_MIND_DIR": str(self.tmp / "mind"), "XIAOLAN_BRAIN_DIR": str(self.tmp / "brain"),
                         "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})

    def _run(self, code):
        r = subprocess.run([PY, "-c", code], cwd=str(MIND_DIR), env=self.env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_mixed_label_from_concurrent_episodes(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = mind.load_state()\n"
            "mind.do_appraise(st, '主人夸小澜真棒', 'praise', 0.8)\n"
            "mind.do_appraise(st, '小澜有点害羞', 'shy', 0.8)\n"
            "print(json.dumps({'label': st['affect']['label'], 'n': len(st['episodes']), "
            "'shades': st['affect'].get('shades', []), 'v': round(st['affect']['v'], 3)}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertGreaterEqual(d["n"], 2)
        self.assertIn("里掺着", d["label"])
        self.assertIn("害羞", d["label"])
        self.assertGreaterEqual(len(d["shades"]), 2)

    def test_repeated_praise_habituates(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = mind.load_state()\n"
            "for _ in range(3): mind.do_appraise(st, '主人夸小澜真棒', 'praise', 0.8)\n"
            "peaks = [e['v_peak'] for e in st['episodes']]\n"
            "print(json.dumps({'peaks': peaks, 'label': st['affect']['label']}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        peaks = d["peaks"]
        self.assertGreaterEqual(len(peaks), 3)
        self.assertGreater(peaks[0], peaks[1])
        self.assertGreater(peaks[1], peaks[2])

    def test_empty_time_does_not_swing_mood(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = mind.load_state(); st['affect']['v'] = 0.23; st['affect']['a'] = 0.40\n"
            "mind._ensure_emotion(st); mind._sync_affect(st)\n"
            "v0 = st['affect']['v']; mind.drift(st, 2.0); v1 = st['affect']['v']\n"
            "print(json.dumps({'v0': round(v0, 3), 'v1': round(v1, 3), 'label': st['affect']['label']}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertLess(abs(d["v1"] - d["v0"]), 0.02, "没有新事件时慢心境不应在两小时内大起大落")


if __name__ == "__main__":
    unittest.main()
