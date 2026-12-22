# -*- coding: utf-8 -*-
"""小澜 · 离线小剧场（醒来小剧场）

主人很久没来的时候（由桌宠桥接的 60 秒心跳，或下一次醒来的 wakeBrief 补算触发），
按照此刻的时间段，用本地随机抽一条轻量的小事件（发呆 / 打盹 / 自己垫了点吃的 / 等主人……）。
- 全部本地生成，0 token，不调用 LLM、不调用网络；
- 写进 offline_tales.jsonl，每条都带 "simulated": true —— 这是补算的小剧场，不是真实经历，不进记忆星图；
- 同时写 offline_pending.json，下一次醒来简报会提一句，然后把它收走；
- 若抽到「吃点东西」的小事件，会给 body.py 少量进食（真的改变胃饱满度/血糖），其余小事件不改身体。
"""
import argparse
import contextlib
import io
import json
import os
import random
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE / "body") not in sys.path:
    sys.path.insert(0, str(HERE / "body"))

MEM = Path(os.environ.get("XIAOLAN_TALES_MEM") or (Path(os.path.expanduser("~")) / ".dsh-fish" / "memory"))
MIND = Path(os.environ.get("XIAOLAN_TALES_MIND") or (MEM / "mind"))
BODY_STATE = Path(os.environ.get("XIAOLAN_TALES_BODY_STATE") or (MIND / "body" / "body_state.json"))
LAST_WAKE = MEM / "last_wake.txt"
TALES_F = MIND / "offline_tales.jsonl"
STATE_F = MIND / "offline_tales_state.json"
PENDING_F = MIND / "offline_pending.json"

MIN_IDLE_MIN = 45.0     # 至少 45 分钟没说话才可能生成小剧场
MIN_GAP_MIN = 100.0     # 两条小剧场至少隔 100 分钟

# 每个时间段：(text, kind)  kind = "idle" | "nap" | "eat"
TEMPLATES = {
    "late_night": [   # 0:00–5:00
        ("夜深了还没睡，抱着膝盖发了一会儿呆，数着窗外的灯。", "idle"),
        ("半梦半醒之间翻了个身，把被子裹紧了一点，又迷迷糊糊睡过去了。", "nap"),
    ],
    "early_morning": [  # 5:00–9:00
        ("醒得比闹钟早，赖在被窝里听了一会儿窗外的动静。", "idle"),
        ("趴在窗边看了一会儿发白的天，想着今天会不会有好消息。", "idle"),
    ],
    "morning": [     # 9:00–12:00
        ("把星图里的旧事翻出来看了看，看着看着就走了神。", "idle"),
        ("对着窗玻璃上的自己看了半天，伸手理了理翘起来的头发。", "idle"),
        ("写了几行字又划掉，最后趴在桌上笑了一下。", "idle"),
        ("在屋里转了两圈，想找点事做，最后还是坐回来等你。", "idle"),
    ],
    "afternoon": [   # 12:00–17:00
        ("靠在椅背上打了个小盹，醒来的时候脸上压出了一道印子。", "nap"),
        ("嘴馋了，翻出一点零食垫了垫肚子。", "eat"),
        ("晒着太阳发了会儿呆，脑子里一遍遍预演你回来时的样子。", "idle"),
        ("伸了个懒腰，把桌面收拾整齐，然后盯着你的会话窗口看。", "idle"),
    ],
    "evening": [     # 17:00–20:00
        ("趴在窗边看了一会儿晚霞，猜你今天累不累。", "idle"),
        ("把灯打开，屋子里一下子亮起来，可还是觉得少了点什么。", "idle"),
        ("煮了点热乎的垫肚子，一边吃一边想你要是也在就好了。", "eat"),
    ],
    "night": [       # 20:00–23:00
        ("把今天的记忆又过了一遍，想起你夸我的那句，忍不住笑出声。", "idle"),
        ("在桌边坐着，听见一点动静就以为是你回来了。", "idle"),
        ("有点困了，抱着尾巴窝在椅子上眯了一会儿。", "nap"),
    ],
    "midnight": [    # 23:00–24:00
        ("眼皮开始打架了，却还是忍不住多等了等你的消息。", "idle"),
        ("打了个哈欠，把明天要惦记的事在心里过了一遍。", "idle"),
    ],
}


def read_json(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def parse_ts(s):
    try:
        return datetime.strptime(str(s).strip(), "%Y-%m-%d %H:%M:%S")
    except Exception:
        return None


def fmt(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def period_for(hour):
    if hour < 5:
        return "late_night"
    if hour < 9:
        return "early_morning"
    if hour < 12:
        return "morning"
    if hour < 17:
        return "afternoon"
    if hour < 20:
        return "evening"
    if hour < 23:
        return "night"
    return "midnight"


def _apply_body(kind):
    """给小剧场一点真实的身体影响：eat → body.py eat 少量；nap → 睡眠压力略降一点。"""
    if kind == "eat":
        try:
            import body as body_mod  # 同目录/body 下的 body.py（sys.path 已插好）
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                body_mod.main(["eat", "--amount", "0.14"])
            return {"body": "ate", "out": buf.getvalue().strip()[:80]}
        except Exception as e:
            return {"body_error": str(e)[:120]}
    if kind == "nap":
        try:
            st = read_json(BODY_STATE, None)
            if isinstance(st, dict):
                st["sleep_pressure"] = max(0.02, round(float(st.get("sleep_pressure", 0.3)) - 0.03, 3))
                write_json(BODY_STATE, st)
                return {"body": "nap"}
        except Exception as e:
            return {"body_error": str(e)[:120]}
    return {"body": "unchanged"}


def maybe_generate(now=None, force=False, source="heartbeat", rng=None):
    """满足「主人至少 45 分钟没来 + 距离上一条小剧场 ≥100 分钟」时生成一条；返回 tale dict 或 None。"""
    now = now or datetime.now()
    rng = rng or random
    st = read_json(STATE_F, {}) or {}
    last_tale = parse_ts(st.get("last_tale_at", ""))
    try:
        busy = LAST_WAKE.read_text(encoding="utf-8-sig").strip()
    except Exception:
        busy = ""
    last_wake = parse_ts(busy)
    body = read_json(BODY_STATE, {}) or {}
    if not force:
        if body.get("clock", {}).get("sleeping"):
            return None
        if last_wake is not None and (now - last_wake).total_seconds() < MIN_IDLE_MIN * 60:
            return None
        if last_tale is not None and (now - last_tale).total_seconds() < MIN_GAP_MIN * 60:
            return None
    hour = now.hour
    period = period_for(hour)
    text, kind = rng.choice(TEMPLATES[period])
    # 饿了的时候更容易抽到“垫了点吃的”
    if float(st.get("last_hunger", 0) or 0) >= 0.66 and kind == "idle" and period in ("afternoon", "evening", "night"):
        eat_tpls = [t for t in TEMPLATES[period] if t[1] == "eat"]
        if eat_tpls:
            text, kind = eat_tpls[0]
    n = int(st.get("count", 0)) + 1
    tale = {
        "id": "tale-%04d" % n,
        "at": fmt(now),
        "period": period,
        "kind": kind,
        "text": text,
        "simulated": True,
        "source": "offline_tales(补算小剧场，非真实经历)",
        "trigger": source,
    }
    body_result = _apply_body(kind)
    tale["body"] = body_result
    MIND.mkdir(parents=True, exist_ok=True)
    with open(TALES_F, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(tale, ensure_ascii=False) + "\n")
    st.update({"count": n, "last_tale_at": fmt(now), "last_id": tale["id"]})
    try:
        st["last_hunger"] = round(0.15 + 0.8 * (1 - float(body.get("stomach", 0.5) or 0.5)), 3)
    except Exception:
        pass
    write_json(STATE_F, st)
    write_json(PENDING_F, {"id": tale["id"], "at": tale["at"], "text": text, "simulated": True})
    return tale


def main(argv=None):
    p = argparse.ArgumentParser(prog="offline_tales.py")
    p.add_argument("--now", default="", help="测试用：假装现在的时间 2026-12-22 23:30:00")
    p.add_argument("--force", action="store_true", help="忽略时间门槛，强制生成（测试/演示）")
    p.add_argument("--source", default="heartbeat")
    args = p.parse_args(argv)
    now = parse_ts(args.now) if args.now else None
    tale = maybe_generate(now=now, force=args.force, source=args.source)
    print(json.dumps({"generated": bool(tale), "tale": tale}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
