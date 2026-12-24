# -*- coding: utf-8 -*-
"""值班小澜（2026-12-24）：安静时的本地小模型生活线——门槛、模拟标记、不碰心/星图。"""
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


class UnderstudyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="xl-under-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        (self.tmp / "mind" / "body").mkdir(parents=True, exist_ok=True)
        (self.tmp / "mind" / "state.json").write_text(json.dumps({
            "affect": {"v": 0.37, "a": 0.36, "energy": 0.87, "label": "平静"},
            "drives": {"亲近": {"deficit": 0.1}, "好奇": {"deficit": 0.4}},
            "working_memory": [{"text": "主人说下午要忙"}],
        }, ensure_ascii=False), encoding="utf-8")
        (self.tmp / "mind" / "body" / "body_state.json").write_text(json.dumps({
            "_sleepy": 0.24, "stomach": 0.43, "water": 0.77, "clock": {"sleeping": False},
        }), encoding="utf-8")
        self.env = os.environ.copy()
        self.env.update({"XIAOLAN_UNDER_MEM": str(self.tmp), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})

    def _run(self, code):
        r = subprocess.run([PY, "-c", code], cwd=str(MIND_DIR), env=self.env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_gates_idle_and_gap_with_fake_text(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import understudy as u\n"
            "u.LAST_WAKE.write_text('2026-12-24 14:55:00', encoding='utf-8')\n"
            "a = u.maybe_generate(u.parse_ts('2026-12-24 15:05:00'), text_fn=lambda p: '我在窗边发呆。')\n"
            "u.LAST_WAKE.write_text('2026-12-24 14:30:00', encoding='utf-8')\n"
            "b = u.maybe_generate(u.parse_ts('2026-12-24 15:00:00'), text_fn=lambda p: '我在窗边发呆。')\n"
            "c = u.maybe_generate(u.parse_ts('2026-12-24 15:10:00'), text_fn=lambda p: '我正在整理旧物。')\n"
            "d = u.maybe_generate(u.parse_ts('2026-12-24 15:40:00'), text_fn=lambda p: '我翻到一段旧话。')\n"
            "life = [json.loads(x) for x in u.LIFE_F.read_text(encoding='utf-8').splitlines() if x.strip()]\n"
            "thought = u.read_json(u.PROACTIVE_THOUGHT, {}) or {}\n"
            "print(json.dumps({'a': a is not None, 'b': b is not None, 'c': c is not None, 'd': d is not None, "
            "'n': len(life), 'all_sim': all(x.get('simulated') for x in life), "
            "'brief': u.LOCAL_BRIEF.read_text(encoding='utf-8'), 'thought': thought.get('text', '')}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertFalse(d["a"])
        self.assertTrue(d["b"])
        self.assertFalse(d["c"])
        self.assertTrue(d["d"])
        self.assertEqual(d["n"], 2)
        self.assertTrue(d["all_sim"])
        self.assertIn("非真实经历", d["brief"])
        self.assertTrue(d["thought"].startswith("主人，小澜刚才"))
        self.assertIn("你忙完了吗", d["thought"])
        self.assertIn("翻到一段旧话", d["thought"])
        # 不该改真实的 state / 记忆
        self.assertFalse((self.tmp / "mind" / "state.json").read_text(encoding="utf-8").find("life-") >= 0)

    def test_prompt_contains_time_body_mood(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import understudy as u\n"
            "st = u.read_json(u.STATE_F, {}); body = u.read_json(u.BODY_F, {})\n"
            "p = u.build_prompt(st, body, [], u.parse_ts('2026-12-24 15:33:00'))\n"
            "print(json.dumps({'has_time': '15:33' in p, 'has_mood': '平静' in p, 'has_body': '困 24%%' in p}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertTrue(d["has_time"])
        self.assertTrue(d["has_mood"])
        self.assertTrue(d["has_body"])


if __name__ == "__main__":
    unittest.main()
