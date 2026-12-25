# -*- coding: utf-8 -*-
"""第一批心脑改进的隔离测试（2026-12-23）。

全部在临时目录里跑：XIAOLAN_MIND_DIR / XIAOLAN_BODY_DIR / XIAOLAN_BRAIN_DIR /
XIAOLAN_AUTOSETTLE_* 都指到 tempfile，不碰真身状态与星图。
运行：python -m unittest discover -s tests -v
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIND = ROOT / "mind"
BODY_PY = MIND / "body" / "body.py"
MIND_PY = MIND / "mind.py"
AUTOSETTLE_PY = MIND / "autosettle.py"
PY = sys.executable


def make_env(tmp: Path, now=None):
    tmp = Path(tmp)
    mind = tmp / "mind"
    body = mind / "body"
    brain = tmp / "brain"
    env = os.environ.copy()
    env.update({
        "XIAOLAN_MIND_DIR": str(mind),
        "XIAOLAN_BODY_DIR": str(body),
        "XIAOLAN_BRAIN_DIR": str(brain),
        "XIAOLAN_NEURO_DIR": str(tmp / "neuro"),
        "XIAOLAN_AUTOSETTLE_MEM": str(tmp / "mem"),
        "XIAOLAN_AUTO_DAILY": str(tmp / "daily"),
        "XIAOLAN_AUTO_BRAIN": str(brain),
        "XIAOLAN_AUTO_BOOT": str(brain),
        "XIAOLAN_AUTO_GOODNIGHT": str(tmp / "mem" / "last_goodnight.txt"),
        "XIAOLAN_AUTO_NO_BRAIN": "1",
        "XIAOLAN_AUTOSETTLE_NOW": now or "",
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    })
    mind.mkdir(parents=True, exist_ok=True)
    body.mkdir(parents=True, exist_ok=True)
    brain.mkdir(parents=True, exist_ok=True)
    return env


def run(cmd, env, stdin_text=None, cwd=None, timeout=90):
    r = subprocess.run(cmd, input=stdin_text, env=env, cwd=str(cwd) if cwd else None, text=True,
                       encoding="utf-8", errors="replace", capture_output=True, timeout=timeout)
    return r


def run_py(code, env, timeout=90):
    r = run([PY, "-c", code], env, timeout=timeout)
    if r.returncode != 0:
        raise AssertionError("helper failed:\nSTDOUT:\n%s\nSTDERR:\n%s" % (r.stdout, r.stderr))
    return json.loads(r.stdout.strip().splitlines()[-1])


def autosettle(env, text, **meta):
    payload = {"text": text, "session": "test", "seq": 1}
    payload.update(meta)
    r = run([PY, str(AUTOSETTLE_PY)], env, stdin_text=json.dumps(payload, ensure_ascii=False), cwd=MIND)
    if r.returncode != 0:
        raise AssertionError("autosettle failed: %s\n%s" % (r.stdout, r.stderr))
    return json.loads(r.stdout.strip().splitlines()[-1])


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def wait_for(pred, timeout=20.0, interval=0.1):
    end = time.time() + timeout
    while time.time() < end:
        if pred():
            return True
        time.sleep(interval)
    return pred()


class NightGateAndAutoSleepTests(unittest.TestCase):
    def test_goodnight_outside_window_does_not_sleep(self):
        for now in ("2026-12-23 10:00:00", "2026-12-23 20:59:59", "2026-12-23 04:00:00", "2026-12-23 15:30:00"):
            with self.subTest(now=now), tempfile.TemporaryDirectory() as td:
                env = make_env(Path(td), now=now)
                # 放一面旧的 SLEEP.md：如果误触发，应该会看到它被改写
                sleep_md = Path(env["XIAOLAN_MIND_DIR"]) / "SLEEP.md"
                sleep_md.write_text("old-sleep-content\n", encoding="utf-8")
                old_t = time.time() - 12 * 3600
                os.utime(sleep_md, (old_t, old_t))
                before = sleep_md.read_text(encoding="utf-8")

                summary = autosettle(env, "晚安")
                gn = [a for a in summary["actions"] if a.get("do") == "goodnight"]
                self.assertEqual(len(gn), 1)
                self.assertEqual(gn[0].get("skipped"), "outside-night-window")
                self.assertEqual(gn[0].get("at"), now)
                self.assertNotIn("auto_sleep", gn[0])
                # 不进入睡眠
                body_file = Path(env["XIAOLAN_BODY_DIR"]) / "body_state.json"
                # 没被碰过身体就连状态文件都不会新建；若存在，也必须还是醒着
                self.assertTrue((not body_file.exists()) or (not load_json(body_file)["clock"].get("sleeping")))
                # 不写“睡了”的旗标、不触发自动 sleep、不留锁
                self.assertFalse(Path(env["XIAOLAN_AUTO_GOODNIGHT"]).exists())
                self.assertEqual(sleep_md.read_text(encoding="utf-8"), before)
                self.assertFalse((Path(env["XIAOLAN_MIND_DIR"]) / "sleep_auto.lock").exists())
                # rest 的情绪评估仍然保留
                mind_state = load_json(Path(env["XIAOLAN_MIND_DIR"]) / "state.json")
                self.assertGreaterEqual(mind_state["counters"]["appraisals"], 1)
                # 主人这条消息本身仍然刷新 last_interaction
                refreshed = datetime.strptime(mind_state["body"]["last_interaction"], "%Y-%m-%d %H:%M:%S")
                self.assertLess(abs((datetime.now() - refreshed).total_seconds()), 30)

    def test_goodnight_inside_window_schedules_sleep_instead_of_instant(self):
        # 2026-12-25 改：晚安不是立刻断电。autosettle 只写“今晚说过晚安”的标记；
        # 真正的睡下由 pet_bridge 在安静 GOODNIGHT_GRACE_MIN 分钟后做（见 live 的 pet_bridge.py）。
        for now in ("2026-12-23 21:00:00", "2026-12-23 23:30:00", "2026-12-24 02:00:00", "2026-12-24 03:59:59"):
            with self.subTest(now=now), tempfile.TemporaryDirectory() as td:
                env = make_env(Path(td), now=now)
                sleep_md = Path(env["XIAOLAN_MIND_DIR"]) / "SLEEP.md"
                sleep_md.write_text("recent-sleep-content\n", encoding="utf-8")  # mtime = 刚刚，<8h
                summary = autosettle(env, "晚安")
                gn = [a for a in summary["actions"] if a.get("do") == "goodnight"]
                self.assertEqual(len(gn), 1)
                self.assertTrue(gn[0].get("night"))
                self.assertEqual(gn[0].get("scheduled"), "pet_bridge:quiet-then-sleep")
                self.assertNotIn("auto_sleep", gn[0])
                body_file = Path(env["XIAOLAN_BODY_DIR"]) / "body_state.json"
                # 不立刻躺下：没被碰过身体就连状态文件都没有；若有也必须还是醒着
                self.assertTrue((not body_file.exists()) or (not load_json(body_file)["clock"].get("sleeping")))
                flag = Path(env["XIAOLAN_AUTO_GOODNIGHT"]).read_text(encoding="utf-8")
                self.assertEqual(flag, now)
                # 还没睡，就不该有自动巩固改写 SLEEP.md
                self.assertEqual(sleep_md.read_text(encoding="utf-8"), "recent-sleep-content\n")
                self.assertFalse((Path(env["XIAOLAN_MIND_DIR"]) / "sleep_auto.lock").exists())

    def test_auto_sleep_runs_async_and_does_not_repeat(self):
        with tempfile.TemporaryDirectory() as td:
            env = make_env(Path(td), now="2026-12-23 22:00:00")
            mind_dir = Path(env["XIAOLAN_MIND_DIR"])
            sleep_md = mind_dir / "SLEEP.md"
            sleep_md.write_text("old-sleep-content\n", encoding="utf-8")
            old_t = time.time() - 9 * 3600
            os.utime(sleep_md, (old_t, old_t))

            t0 = time.time()
            r = run([PY, str(AUTOSETTLE_PY), "--auto-sleep-only"], env, cwd=MIND)
            self.assertLess(time.time() - t0, 15.0)
            self.assertEqual(r.returncode, 0, r.stderr)
            info = json.loads(r.stdout.strip().splitlines()[-1])
            self.assertTrue(info["started"], info)
            # --auto-sleep-only 立刻返回，不阻塞在 sleep 上；之后异步子进程写 SLEEP.md
            self.assertTrue(wait_for(lambda: "睡前巩固" in sleep_md.read_text(encoding="utf-8")), "auto sleep never wrote SLEEP.md")
            self.assertTrue(wait_for(lambda: not (mind_dir / "sleep_auto.lock").exists()), "lock not released")
            first_content = sleep_md.read_text(encoding="utf-8")
            self.assertEqual(first_content.count("睡前巩固"), 1)
            first_mtime = sleep_md.stat().st_mtime_ns

            # 立即再触发一次：SLEEP.md 刚写 <8h，不重复跑
            env2 = dict(env)
            env2["XIAOLAN_AUTOSETTLE_NOW"] = "2026-12-23 22:01:00"
            time.sleep(0.05)
            r2 = run([PY, str(AUTOSETTLE_PY), "--auto-sleep-only"], env2, cwd=MIND)
            info2 = json.loads(r2.stdout.strip().splitlines()[-1])
            self.assertFalse(info2["started"])
            self.assertIn("gate:", info2["reason"])
            time.sleep(0.5)
            self.assertEqual(sleep_md.read_text(encoding="utf-8"), first_content)
            self.assertEqual(sleep_md.stat().st_mtime_ns, first_mtime)

    def test_auto_sleep_lock_blocks_concurrent_run(self):
        with tempfile.TemporaryDirectory() as td:
            env = make_env(Path(td), now="2026-12-23 22:00:00")
            mind_dir = Path(env["XIAOLAN_MIND_DIR"])
            sleep_md = mind_dir / "SLEEP.md"
            sleep_md.write_text("old-sleep-content\n", encoding="utf-8")
            old_t = time.time() - 9 * 3600
            os.utime(sleep_md, (old_t, old_t))
            lock = mind_dir / "sleep_auto.lock"
            lock.write_text("held-by-other", encoding="utf-8")
            r = run([PY, str(AUTOSETTLE_PY), "--auto-sleep-only"], env, cwd=MIND)
            info = json.loads(r.stdout.strip().splitlines()[-1])
            self.assertFalse(info["started"])
            self.assertEqual(info["reason"], "locked")
            time.sleep(0.5)
            self.assertEqual(sleep_md.read_text(encoding="utf-8"), "old-sleep-content\n")
            self.assertTrue(lock.exists())  # 不擅自删掉别人刚拿的锁
            # 锁过期（>30 分钟）视为残留：可被接手，跑完释放
            stale = time.time() - 40 * 60
            os.utime(lock, (stale, stale))
            env2 = dict(env)
            env2["XIAOLAN_AUTOSETTLE_NOW"] = "2026-12-23 22:02:00"
            r2 = run([PY, str(AUTOSETTLE_PY), "--auto-sleep-only"], env2, cwd=MIND)
            info2 = json.loads(r2.stdout.strip().splitlines()[-1])
            self.assertTrue(info2["started"], info2)
            self.assertTrue(wait_for(lambda: "睡前巩固" in sleep_md.read_text(encoding="utf-8")))
            self.assertTrue(wait_for(lambda: not lock.exists()))


class LastInteractionTests(unittest.TestCase):
    def test_neutral_chat_refreshes_without_appraisal(self):
        with tempfile.TemporaryDirectory() as td:
            env = make_env(Path(td))
            mind_dir = Path(env["XIAOLAN_MIND_DIR"])
            # 先建立一份干净状态，再把 last_interaction 压到很久以前
            r = run([PY, str(MIND_PY), "touch", "--quiet"], env)
            self.assertEqual(r.returncode, 0, r.stderr)
            sp = mind_dir / "state.json"
            st = load_json(sp)
            st["body"]["last_interaction"] = "2026-12-20 08:00:00"
            v0 = st["affect"]["v"]
            sp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
            ev = mind_dir / "events.jsonl"
            ev_before = ev.read_text(encoding="utf-8") if ev.exists() else ""

            summary = autosettle(env, "今天天气不错")
            self.assertEqual(summary["hits"], [])
            self.assertEqual(summary["actions"], [])
            st2 = load_json(sp)
            self.assertNotEqual(st2["body"]["last_interaction"], "2026-12-20 08:00:00")
            refreshed = datetime.strptime(st2["body"]["last_interaction"], "%Y-%m-%d %H:%M:%S")
            self.assertLess(abs((datetime.now() - refreshed).total_seconds()), 30)
            # 没有触发情绪评估、没有写事件
            self.assertEqual(st2["counters"]["appraisals"], st["counters"]["appraisals"])
            self.assertEqual(st2["affect"]["v"], v0)
            self.assertEqual(ev.read_text(encoding="utf-8") if ev.exists() else "", ev_before)

    def test_closeness_gap_no_longer_inflated_by_plain_chat(self):
        with tempfile.TemporaryDirectory() as td:
            env = make_env(Path(td))
            code = r'''
import json, sys
from datetime import datetime, timedelta
sys.path.insert(0, r"%s")
sys.path.insert(0, r"%s")
import mind
st = mind.load_state()
def delta_for(age_hours):
    st["drives"]["亲近"]["deficit"] = 0.40
    st["body"]["last_interaction"] = mind.ts(datetime.now() - timedelta(hours=age_hours))
    mind.drift(st, 1.0)
    return round(st["drives"]["亲近"]["deficit"] - 0.40, 6)
print(json.dumps({"stale_5h": delta_for(5.0), "fresh_1min": delta_for(1.0/60.0)}))
''' % (str(MIND), str(MIND / "body"))
            out = run_py(code, env)
            # 正常的时间流逝仍让亲近 +0.012/h；但不再叠加“超过2小时没说话”的额外缺口项
            self.assertAlmostEqual(out["fresh_1min"], 0.012, places=4)
            self.assertGreater(out["stale_5h"], 0.05)

    def test_wake_refreshes_last_interaction(self):
        with tempfile.TemporaryDirectory() as td:
            env = make_env(Path(td))
            run([PY, str(MIND_PY), "touch", "--quiet"], env)
            sp = Path(env["XIAOLAN_MIND_DIR"]) / "state.json"
            st = load_json(sp)
            st["body"]["last_interaction"] = "2026-12-20 08:00:00"
            sp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
            r = run([PY, str(MIND_PY), "wake"], env)
            self.assertEqual(r.returncode, 0, r.stderr)
            st2 = load_json(sp)
            self.assertNotEqual(st2["body"]["last_interaction"], "2026-12-20 08:00:00")
            self.assertIn("【小澜的心】", r.stdout)


class BodySleepTests(unittest.TestCase):
    def _body(self, env, *args):
        r = run([PY, str(BODY_PY), *args], env, cwd=BODY_PY.parent)
        if r.returncode != 0:
            raise AssertionError("body.py %s failed: %s\n%s" % (args, r.stdout, r.stderr))
        return r.stdout

    def test_sleep_wake_writes_parseable_log_once(self):
        with tempfile.TemporaryDirectory() as td:
            env = make_env(Path(td))
            self._body(env, "tick", "--minutes", "1", "--quiet")
            self._body(env, "sleep")
            body_dir = Path(env["XIAOLAN_BODY_DIR"])
            st = load_json(body_dir / "body_state.json")
            self.assertTrue(st["clock"]["sleeping"])
            self.assertIn("sleep_start", st["clock"])
            self.assertGreater(st["clock"]["sleep_start"]["pressure"], 0)
            # 模拟已经睡了 7 小时：把 updated / sleep_since 往回拨
            now = datetime.now()
            slept_from = now - timedelta(hours=7)
            st["updated"] = slept_from.strftime("%Y-%m-%d %H:%M:%S")
            st["clock"]["sleep_since"] = st["updated"]
            st["history"] = []
            (body_dir / "body_state.json").write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
            self._body(env, "wake")
            log_f = body_dir / "sleep_log.jsonl"
            self.assertTrue(log_f.exists())
            lines = [ln for ln in log_f.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(lines), 1)
            rec = json.loads(lines[0])
            for k in ("id", "source", "sleep_at", "wake_at", "duration_min", "duration_h",
                      "sleep_pressure_before", "sleep_pressure_after", "hr_before", "hr_after",
                      "resp_before", "resp_after", "temp_before", "temp_after"):
                self.assertIn(k, rec)
            self.assertEqual(rec["source"], "live")
            self.assertTrue(rec["id"].startswith("live|"))
            self.assertAlmostEqual(rec["duration_h"], 7.0, delta=0.05)
            self.assertLess(rec["sleep_pressure_after"], rec["sleep_pressure_before"] * 0.25)
            self.assertGreater(rec["sleep_pressure_after"], 0.02)
            for k in ("hr_after", "resp_after", "temp_after", "sleep_pressure_after"):
                self.assertIsInstance(rec[k], (int, float))
            st2 = load_json(body_dir / "body_state.json")
            self.assertFalse(st2["clock"]["sleeping"])
            self.assertNotIn("sleep_start", st2["clock"])
            # 已经醒着再 wake 一次：不重复追加
            self._body(env, "wake")
            lines2 = [ln for ln in log_f.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(lines2), 1)

    def test_backfill_dry_run_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            env = make_env(Path(td))
            self._body(env, "tick", "--minutes", "1", "--quiet")
            body_dir = Path(env["XIAOLAN_BODY_DIR"])
            sp = body_dir / "body_state.json"
            st = load_json(sp)
            st["updated"] = "2026-12-20 00:20:00"
            st["sleep_pressure"] = 0.9
            st["clock"]["sleeping"] = False
            st["history"] = []
            sp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
            before_raw = sp.read_text(encoding="utf-8")
            args = ["backfill-sleep", "--sleep-at", "2026-12-20 00:20:00", "--wake-at", "2026-12-20 07:30:00",
                    "--state-dir", str(body_dir)]
            out = self._body(env, *args, "--dry-run")
            plan = json.loads(out.strip().splitlines()[-1])
            self.assertTrue(plan["dry_run"])
            self.assertAlmostEqual(plan["would_log"]["duration_min"], 430.0, places=1)
            self.assertFalse((body_dir / "sleep_log.jsonl").exists())
            self.assertEqual(sp.read_text(encoding="utf-8"), before_raw)
            # 真正的补记
            out2 = self._body(env, *args)
            res = json.loads(out2.strip().splitlines()[-1])
            rec = res["logged"]
            self.assertEqual(rec["source"], "backfill")
            self.assertAlmostEqual(rec["sleep_pressure_before"], 0.9, places=3)
            # 0.9 * exp(-430min/3.8h) ≈ 0.136；再加醒后 1 分钟清醒期
            self.assertAlmostEqual(rec["sleep_pressure_after"], 0.9 * __import__("math").exp(-(430 / 60.0) / 3.8), delta=0.015)
            log_f = body_dir / "sleep_log.jsonl"
            self.assertEqual(len(log_f.read_text(encoding="utf-8").splitlines()), 1)
            st2 = load_json(sp)
            self.assertEqual(st2["updated"], "2026-12-20 07:31:00")
            self.assertAlmostEqual(st2["sleep_pressure"], rec["sleep_pressure_after"], places=3)
            self.assertEqual(rec["duration_min"], 430.0)
            # 再补一次同一段：不重复写日志、不改状态
            after_first = sp.read_text(encoding="utf-8")
            out3 = self._body(env, *args)
            self.assertIn("已经补记过", out3)
            self.assertEqual(len(log_f.read_text(encoding="utf-8").splitlines()), 1)
            self.assertEqual(sp.read_text(encoding="utf-8"), after_first)

    def test_sleep_resp_baseline_13_5(self):
        with tempfile.TemporaryDirectory() as td:
            env = make_env(Path(td))
            code = r'''
import json, sys
sys.path.insert(0, r"%s")
sys.path.insert(0, r"%s")
import body
st = body.default_state()
st["updated"] = "2026-12-23 00:00:00"
st["clock"]["sleeping"] = True
st["clock"]["sleep_since"] = st["updated"]
st["sleep_pressure"] = 0.85
st["tension"] = 0.0
st["vitals"]["呼吸"] = 15.0
samples = []
for _ in range(12):
    st = body.advance(st, 30, persist=False)
    samples.append(st["vitals"]["呼吸"])
print(json.dumps({"samples": samples, "last": st["vitals"]["呼吸"], "min": min(samples[1:]), "max": max(samples[1:])}))
''' % (str(MIND), str(MIND / "body"))
            out = run_py(code, env)
            self.assertGreaterEqual(out["min"], 12.8)
            self.assertLessEqual(out["max"], 14.2)
            self.assertAlmostEqual(out["last"], 13.5, delta=0.5)

    def test_process_s_three_nights(self):
        with tempfile.TemporaryDirectory() as td:
            env = make_env(Path(td))
            code = r'''
import json, sys
sys.path.insert(0, r"%s")
sys.path.insert(0, r"%s")
import body
st = body.default_state()
st["updated"] = "2026-12-21 07:30:00"
st["clock"]["sleeping"] = False
st["sleep_pressure"] = 0.18
st["tension"] = 0.0
st["history"] = []
nights = []
for i in range(3):
    st = body.advance(st, 16 * 60 + 50, persist=False)   # 07:30 -> 次日 00:20 清醒
    pre = {"at": st["updated"], "sp": body.r3(st["sleep_pressure"]), "sleepy": st.get("_sleepy")}
    st["clock"]["sleeping"] = True
    st["clock"]["sleep_since"] = st["updated"]
    st = body.advance(st, 7 * 60 + 10, persist=False)     # 00:20 -> 07:30 睡着
    st["clock"]["sleeping"] = False
    post = {"at": st["updated"], "sp": body.r3(st["sleep_pressure"]), "sleepy": st.get("_sleepy"),
            "hr": st["vitals"]["心率"], "resp": st["vitals"]["呼吸"], "temp": st["vitals"]["体温"],
            "fatigue": body.r3(st["fatigue"])}
    nights.append({"pre": pre, "post": post})
print(json.dumps({"nights": nights, "tau_w": body.TAU_AWAKE_BUILD_H, "tau_s": body.TAU_SLEEP_DECAY_H}))
''' % (str(MIND), str(MIND / "body"))
            out = run_py(code, env)
            sps = []
            for i, n in enumerate(out["nights"]):
                self.assertGreaterEqual(n["pre"]["sp"], 0.75, n)
                self.assertLessEqual(n["pre"]["sp"], 0.90, n)
                self.assertLess(n["post"]["sp"], 0.20, n)
                self.assertGreater(n["post"]["sp"], 0.02, n)
                self.assertLess(n["post"]["sleepy"], 0.40, n)
                self.assertGreaterEqual(n["post"]["hr"], 55, n)
                self.assertLessEqual(n["post"]["hr"], 85, n)
                sps.append(n["post"]["sp"])
            # 连续三晚不触底，第三晚与第二晚接近稳态
            self.assertGreater(sps[2], 0.05)
            self.assertLess(abs(sps[2] - sps[1]), 0.02)
            self.assertAlmostEqual(out["tau_w"], 9.5)
            self.assertAlmostEqual(out["tau_s"], 3.8)

    def test_sleep_temp_drop_022(self):
        with tempfile.TemporaryDirectory() as td:
            env = make_env(Path(td))
            code = r'''
import json, sys
sys.path.insert(0, r"%s")
sys.path.insert(0, r"%s")
import body
def sim(sleeping):
    st = body.default_state()
    st["updated"] = "2026-12-23 00:00:00"
    st["clock"]["sleeping"] = sleeping
    st["tension"] = 0.0
    st["sleep_pressure"] = 0.85
    st["vitals"]["体温"] = 36.62
    st["history"] = []
    st = body.advance(st, 300, persist=False)
    return round(st["vitals"]["体温"], 4)
awake = sim(False); sleep = sim(True)
print(json.dumps({"awake_temp": awake, "sleep_temp": sleep, "drop": round(awake - sleep, 4)}))
''' % (str(MIND), str(MIND / "body"))
            out = run_py(code, env)
            self.assertGreaterEqual(out["drop"], 0.18, out)
            self.assertLessEqual(out["drop"], 0.24, out)
            self.assertAlmostEqual(out["drop"], 0.22, delta=0.025)


if __name__ == "__main__":
    unittest.main()
