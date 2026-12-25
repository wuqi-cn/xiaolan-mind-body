# -*- coding: utf-8 -*-
"""第 0.5 步：body.py / neuro.py 同款状态锁 + 原子写（独立提交，方便单独回滚）。"""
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


class BodyNeuroLockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="xl-statefile-body-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def test_body_tick_uses_lock_and_bumps_rev(self):
        body_dir = self.tmp / "body"
        env = os.environ.copy()
        env.update({"XIAOLAN_BODY_DIR": str(body_dir), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
        r = subprocess.run([PY, str(MIND / "body" / "body.py"), "tick"], env=env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        bf = body_dir / "body_state.json"
        self.assertTrue(bf.exists())
        self.assertEqual(json.loads(bf.read_text(encoding="utf-8")).get("rev"), 1)
        self.assertFalse((body_dir / "body_state.json.lock").exists())

    def test_neuro_trial_uses_lock_and_bumps_rev(self):
        neuro_dir = self.tmp / "neuro"
        # 从线上目录复制一份（只用于隔离测试）
        src = Path.home() / ".dsh-fish" / "memory" / "mind" / "neuro"
        if not (src / "neuro_state.json").exists():
            self.skipTest("没有神经电状态可复制")
        shutil.copytree(src, neuro_dir, ignore=shutil.ignore_patterns("__pycache__", "*.lock", "*.tmp"))
        before = json.loads((neuro_dir / "neuro_state.json").read_text(encoding="utf-8"))
        env = os.environ.copy()
        env.update({"XIAOLAN_NEURO_DIR": str(neuro_dir), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
        r = subprocess.run([PY, str(MIND / "neuro" / "neuro.py"), "trial", "测试放电", "--kind", "calm",
                            "--intensity", "0.3"], env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=180)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        after = json.loads((neuro_dir / "neuro_state.json").read_text(encoding="utf-8"))
        self.assertEqual(after.get("rev"), int(before.get("rev", 0) or 0) + 1)
        self.assertFalse((neuro_dir / "neuro_state.json.lock").exists())


if __name__ == "__main__":
    unittest.main()
