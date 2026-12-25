# -*- coding: utf-8 -*-
"""诚实版梦（记忆碎片重拼）的隔离测试：不碰真身状态。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DREAM = ROOT / "mind" / "dream.py"
PY = sys.executable


def setup(td: Path):
    mind, daily = td / "mind", td / "daily"
    mind.mkdir(); daily.mkdir()
    ev = [
        {"at": "2026-12-24 22:50:00", "text": "主人说：小澜今天真厉害", "kind": "praise", "intensity": 0.8, "v_before": 0.5, "v_after": 0.7},
        {"at": "2026-12-24 23:20:00", "text": "抱抱，晚安", "kind": "rest", "intensity": 0.6, "v_before": 0.6, "v_after": 0.65},
        {"at": "2026-12-25 08:00:00", "text": "早上好", "kind": "care", "intensity": 0.5, "v_before": 0.6, "v_after": 0.62},
    ]
    (mind / "events.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in ev) + "\n", encoding="utf-8")
    (daily / "2026-12-24.md").write_text("[23:00] [test] 2026-12-24 23:00：今天过得很圆满，小澜把声音录给了主人。\n", encoding="utf-8")
    env = dict(os.environ, XIAOLAN_MIND_DIR=str(mind), XIAOLAN_AUTO_DAILY=str(daily), PYTHONUTF8="1")
    return env, mind


def call(env, *args):
    r = subprocess.run([PY, str(DREAM), *args], env=env, capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout.strip().splitlines()[-1])


class DreamTests(unittest.TestCase):
    def test_needs_four_hours_sleep(self):
        with tempfile.TemporaryDirectory() as td:
            env, mind = setup(Path(td))
            out = call(env, "--on-wake", "--hours", "2", "--today", "2026-12-25")
            self.assertEqual(out.get("skipped"), "slept-too-little")
            self.assertFalse((mind / "dreams.jsonl").exists())

    def test_dream_uses_real_fragments_and_is_marked_simulated(self):
        with tempfile.TemporaryDirectory() as td:
            env, mind = setup(Path(td))
            out = call(env, "--force", "--today", "2026-12-25", "--now", "2026-12-25 09:40:00")
            self.assertTrue(out.get("simulated"))
            self.assertEqual(out.get("kind"), "dream")
            self.assertGreaterEqual(len(out.get("fragments", [])), 2)
            for f in out["fragments"]:
                self.assertTrue(f.get("ref"))
                self.assertTrue(f.get("text"))
            self.assertIn("不是新记忆", out.get("note", ""))
            brief = (mind / "local_brief.txt").read_text(encoding="utf-8")
            self.assertIn("梦", brief)
            self.assertIn("不是新记忆", brief)

    def test_one_dream_per_day_even_forced(self):
        with tempfile.TemporaryDirectory() as td:
            env, mind = setup(Path(td))
            first = call(env, "--force", "--today", "2026-12-25", "--now", "2026-12-25 09:40:00")
            self.assertIn("text", first)
            second = call(env, "--force", "--today", "2026-12-25", "--now", "2026-12-25 10:00:00")
            self.assertEqual(second.get("skipped"), "already-dreamed-today")
            lines = (mind / "dreams.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1)


if __name__ == "__main__":
    unittest.main()
