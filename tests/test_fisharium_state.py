# -*- coding: utf-8 -*-
"""Fisharium v2 只读适配数据：形状、组/部件、指标都是有限数字；不写任何状态。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "mind" / "fisharium_state.py"
PY = sys.executable


class FishariumStateTests(unittest.TestCase):
    def test_build_from_real_state_shape_is_valid_v2(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            r = subprocess.run([PY, str(SCRIPT)], env=dict(os.environ, XIAOLAN_FISHARIUM_HOME=str(td)),
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            # 空目录也要能出一份合法的 v2（全部 0 / 空数据，不编造）
            self.assertEqual(r.returncode, 0, r.stderr)
            d = json.loads(r.stdout)
            self.assertEqual(d["schema"], "fisharium.state.v2")
            self.assertEqual(d["capability"], "fisharium.state.v2")
            self.assertEqual(d["anatomy"]["mode"], "dynamic")
            self.assertEqual(len(d["anatomy"]["groups"]), 7)
            self.assertGreaterEqual(len(d["anatomy"]["parts"]), 10)
            gids = {g["id"] for g in d["anatomy"]["groups"]}
            for p in d["anatomy"]["parts"]:
                self.assertIn(p["group_id"], gids)
                for m in p.get("metrics", []):
                    self.assertIsInstance(m["value"], (int, float))
                    self.assertTrue(m["value"] == m["value"])     # not NaN

    def test_build_default_has_real_durations_and_history(self):
        # 用真实本机状态只读跑一遍（不设 XIAOLAN_FISHARIUM_HOME）
        r = subprocess.run([PY, str(SCRIPT)], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])
        d = json.loads(r.stdout)
        parts = {p["id"]: p for p in d["anatomy"]["parts"]}
        self.assertIn("life_vitals", parts)
        keys = {m["key"] for m in parts["life_hormones"]["metrics"]}
        self.assertTrue({"dopa", "sero", "norad"} <= keys)
        self.assertTrue(d["history"]["series"])              # 有真历史折线
        for s in d["history"]["series"]:
            ts = [pt[0] for pt in s["points"]]
            self.assertEqual(ts, sorted(ts))
            self.assertGreaterEqual(len(ts), 2)


if __name__ == "__main__":
    unittest.main()
