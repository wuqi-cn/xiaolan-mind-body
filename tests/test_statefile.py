# -*- coding: utf-8 -*-
"""第 0 步：状态文件地基测试 —— 跨进程锁、唯一临时文件、schema/rev 迁移、world 落盘。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIND = ROOT / "mind"
MIND_PY = MIND / "mind.py"
PY = sys.executable
sys.path.insert(0, str(MIND))
import statefile  # noqa: E402


def make_env(tmp: Path):
    mind = tmp / "mind"
    brain = tmp / "brain"
    neuro = tmp / "neuro"
    for d in (mind, brain, neuro):
        d.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update({"XIAOLAN_MIND_DIR": str(mind), "XIAOLAN_BRAIN_DIR": str(brain), "XIAOLAN_NEURO_DIR": str(neuro),
                "XIAOLAN_AUTO_NO_BRAIN": "1", "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
    return env, mind


def run_mind(env, *args, timeout=90):
    return subprocess.run([PY, str(MIND_PY), *args], env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


class LockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="xl-statefile-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.target = self.tmp / "state.json"

    def test_lock_blocks_other_thread_and_is_reentrant(self):
        with statefile.file_lock(self.target, timeout=1):
            with statefile.file_lock(self.target, timeout=1):   # 同线程可重入
                self.assertTrue((self.tmp / "state.json.lock").exists())
            got = {}
            def other():
                try:
                    with statefile.file_lock(self.target, timeout=0.25):
                        got["ok"] = True
                except TimeoutError as e:
                    got["timeout"] = str(e)
            t = threading.Thread(target=other); t.start(); t.join()
            self.assertIn("timeout", got)
        self.assertFalse((self.tmp / "state.json.lock").exists())  # 释放

    def test_dead_pid_stale_lock_is_reclaimed(self):
        lock = self.target.with_name("state.json.lock")
        lock.write_text(json.dumps({"pid": 999999, "at": "x"}), encoding="utf-8")
        old = time.time() - 3600
        os.utime(lock, (old, old))
        with statefile.file_lock(self.target, timeout=1, stale=10):
            pass
        self.assertFalse(lock.exists())

    def test_live_pid_lock_is_not_stolen(self):
        lock = self.target.with_name("state.json.lock")
        lock.write_text(json.dumps({"pid": os.getpid()}), encoding="utf-8")
        old = time.time() - 3600
        os.utime(lock, (old, old))
        with self.assertRaises(TimeoutError):
            with statefile.file_lock(self.target, timeout=0.2, stale=10):
                pass

    def test_atomic_save_leaves_valid_json_and_no_tmp(self):
        statefile.atomic_save(self.target, {"a": 1, "中文": "好"})
        self.assertEqual(json.loads(self.target.read_text(encoding="utf-8"))["中文"], "好")
        self.assertEqual(list(self.tmp.glob("*.tmp")), [])


class MindStateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="xl-statefile-mind-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.env, self.mind = make_env(self.tmp)
        self.state = self.mind / "state.json"

    def _load(self):
        return json.loads(self.state.read_text(encoding="utf-8"))

    def test_concurrent_touch_does_not_lose_updates(self):
        r = run_mind(self.env, "touch", "--quiet")
        self.assertEqual(r.returncode, 0, r.stderr)
        r0 = self._load()["rev"]
        n = 8
        procs = [subprocess.Popen([PY, str(MIND_PY), "touch", "--quiet"], env=self.env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                  encoding="utf-8", errors="replace") for _ in range(n)]
        outs = [p.communicate(timeout=120) for p in procs]
        self.assertTrue(all(p.returncode == 0 for p in procs), outs)
        st = self._load()
        self.assertEqual(st["rev"], r0 + n)        # rev 一次都没丢
        self.assertEqual(st["schema_version"], 2)
        self.assertEqual(st.get("saved_by"), "touch")
        self.assertFalse((self.mind / "state.json.lock").exists())

    def test_old_state_migrates_and_world_model_v1_rebuilds_v2(self):
        run_mind(self.env, "touch", "--quiet")
        st = self._load()
        st.pop("schema_version", None); st.pop("rev", None)
        st["world_model"] = {"version": 1, "n": 27, "lr": 0.12, "w_v": [0, 1, 0, 0, 0], "w_a": [0, 1, 0, 0, 0],
                             "mae_v": 0.0, "mae_a": 0.0, "last": None}
        self.state.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        r = run_mind(self.env, "world")
        self.assertEqual(r.returncode, 0, r.stderr)
        st2 = self._load()
        self.assertEqual(st2["schema_version"], 2)
        self.assertGreaterEqual(st2["rev"], 1)
        self.assertEqual(st2["saved_by"], "world")
        wm = st2["world_model"]
        self.assertEqual(wm["version"], 2)          # 旧 v1 丢掉，干净重建
        self.assertEqual(wm["n"], 0)
        self.assertEqual(wm["queued"], [])

    def test_world_settle_is_saved_to_disk(self):
        run_mind(self.env, "touch", "--quiet")
        r = run_mind(self.env, "appraise", "测试：主人夸小澜", "--kind", "praise", "--intensity", "0.6")
        self.assertEqual(r.returncode, 0, r.stderr)
        st = self._load()
        self.assertEqual(len(st["world_model"]["queued"]), 1)
        st["world_model"]["queued"][0]["due"] = "2000-01-01 00:00:00"
        self.state.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        r = run_mind(self.env, "world")
        self.assertEqual(r.returncode, 0, r.stderr)
        wm = self._load()["world_model"]
        self.assertEqual(wm["n"], 1)               # 验算结果真的落盘了
        self.assertEqual(wm["queued"], [])

    def test_unknown_newer_schema_is_refused_not_overwritten(self):
        run_mind(self.env, "touch", "--quiet")
        st = self._load()
        st["schema_version"] = 99
        self.state.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        before = self.state.read_text(encoding="utf-8")
        r = run_mind(self.env, "touch", "--quiet")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("schema_version", (r.stderr + r.stdout))
        self.assertEqual(self.state.read_text(encoding="utf-8"), before)

if __name__ == "__main__":
    unittest.main()
