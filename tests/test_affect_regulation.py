# -*- coding: utf-8 -*-
"""心 · 身体→心底味 不再按调用次数累积的回归测试（2026-12-24）。

旧 bug：cmd_body 里 `v += body_mood * 0.25`，而保活每分钟调一次 cmd_body，
没睡好/饿/渴时身体底味为负，v 会被一路推到 -0.98，变成假的「生气」。
现在按「距上次身体同步的时间」做时间加权回拉，快速重复调用不会积累。

在临时 HOME 里跑：不碰真身状态。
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
MIND_PY = ROOT / "mind" / "mind.py"
PY = sys.executable


class BodyMoodDoesNotAccumulateTests(unittest.TestCase):
    def _env(self, tmp):
        env = os.environ.copy()
        for k in list(env):
            if k.startswith("XIAOLAN_"):
                env.pop(k)
        env.update({"USERPROFILE": str(tmp), "HOME": str(tmp), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
        return env

    def _make_home(self):
        tmp = Path(tempfile.mkdtemp(prefix="xl-affect-"))
        self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
        body_dir = tmp / ".dsh-fish" / "memory" / "mind" / "body"
        body_dir.mkdir(parents=True, exist_ok=True)
        # 一个「很糟」的身体：困、饿、渴、皮质醇高——旧写法每次都往 v 上扣一大口
        (body_dir / "body_state.json").write_text(json.dumps({
            "vitals": {"心率": 70},
            "hormones": {"血清素": 0.30, "多巴胺": 0.20, "催产素": 0.20, "内啡肽": 0.20, "皮质醇": 0.90},
            "_sleepy": 0.95, "stomach": 0.05, "water": 0.20, "tension": 0.50, "fatigue": 0.80,
            "feeling": "又困又饿，胸口发紧",
        }, ensure_ascii=False), encoding="utf-8")
        return tmp

    def test_rapid_body_sync_does_not_drag_affect_down(self):
        tmp = self._make_home()
        env = self._env(tmp)
        cmd = [PY, str(MIND_PY), "body", "--quiet"]
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        state_f = tmp / ".dsh-fish" / "memory" / "mind" / "state.json"
        st0 = json.loads(state_f.read_text(encoding="utf-8"))
        v0 = float(st0["affect"]["v"])
        a0 = float(st0["affect"]["a"])
        # 旧写法：body_mood ≈ -0.48 → 每次 -0.12，连调 8 次会到 -0.4 以下
        for _ in range(8):
            r = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        st1 = json.loads(state_f.read_text(encoding="utf-8"))
        self.assertLess(abs(float(st1["affect"]["v"]) - v0), 0.015, "快速重复同步不应累积改变 v")
        self.assertLess(abs(float(st1["affect"]["a"]) - a0), 0.015)
        self.assertNotEqual(st1["affect"]["label"], "生气")


if __name__ == "__main__":
    unittest.main()
