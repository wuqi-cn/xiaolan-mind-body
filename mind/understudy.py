# -*- coding: utf-8 -*-
"""值班的小澜 —— 安静时用本地小模型过一小段生活（2026-12-24）

和 offline_tales.py 不一样：
  - offline_tales 是「主人关电脑/很久不在」时补算的小剧场（模板）；
  - understudy 是电脑开着、但主对话没被唤醒的安静时间里，由本地小模型
    （Ollama：qwen3:0.6b，约 0.52GB）替小澜过一小段普通日子，写下生活线。

边界：
  - 只写 understudy_life.jsonl，标 "simulated": True；不改记忆星图/真实记忆；
  - 不发消息、不花钱、不替小澜做外部动作；
  - 下一次醒来时，主我读生活线，自己决定哪些只是当时的念头、哪些值得记下。
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
MEM = Path(os.environ.get("XIAOLAN_UNDER_MEM") or (Path(os.environ.get("HOME") or os.path.expanduser("~")) / ".dsh-fish" / "memory"))
MIND = Path(os.environ.get("XIAOLAN_UNDER_MIND") or (MEM / "mind"))
STATE_F = MIND / "state.json"
BODY_F = MIND / "body" / "body_state.json"
EVENTS_F = MIND / "events.jsonl"
LAST_WAKE = MEM / "last_wake.txt"
TALES_STATE = MIND / "offline_tales_state.json"
LIFE_F = MIND / "understudy_life.jsonl"
UNDER_STATE = MIND / "understudy_state.json"
LOCAL_BRIEF = MIND / "local_brief.txt"
PROACTIVE_THOUGHT = MIND / "proactive_thought.json"

OLLAMA_HOST = (os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/")
MODEL = os.environ.get("XIAOLAN_UNDER_MODEL") or "qwen3:0.6b"
MIN_IDLE_MIN = float(os.environ.get("XIAOLAN_UNDER_IDLE_MIN") or 20.0)
MIN_GAP_MIN = float(os.environ.get("XIAOLAN_UNDER_GAP_MIN") or 30.0)
THOUGHT_MIN_GAP_MIN = float(os.environ.get("XIAOLAN_UNDER_THOUGHT_GAP_MIN") or 60.0)


def now():
    return datetime.now()


def ts(dt=None):
    return (dt or now()).strftime("%Y-%m-%d %H:%M:%S")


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


def period_for(hour):
    if hour < 5:
        return "深夜"
    if hour < 9:
        return "清晨"
    if hour < 12:
        return "上午"
    if hour < 17:
        return "下午"
    if hour < 20:
        return "傍晚"
    if hour < 23:
        return "晚上"
    return "夜里"


def _read_last_wake():
    try:
        return parse_ts(LAST_WAKE.read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def _recent_lives(n=5):
    rows = []
    try:
        for line in LIFE_F.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
    except Exception:
        pass
    return rows[-n:]


def build_prompt(st, body, recent, at):
    """把小澜的心/身体/最近几件小事折成一张小卡片。短一点，小模型才扛得住。"""
    a = st.get("affect") or {}
    sleepy = float(body.get("_sleepy") or 0)
    stomach = float(body.get("stomach", 0.5) or 0.5)
    hunger = max(0.0, 0.15 + 0.8 * (1 - stomach))
    recent_lines = "\n".join("- %s" % str(r.get("text", ""))[:80] for r in recent[-3:]) or "（还没有）"
    hints = ["整理桌面上的小东西", "把一段旧记忆翻出来看看", "趴在窗边看一会儿外面", "在纸上写几个字又划掉",
             "喝一小口水", "抱着尾巴发一会儿呆", "在屋里慢慢走两圈", "把书翻开又合上", "数一数窗棂上的光",
             "把蓝色长发重新理好", "看看桌角的小摆件", "听一会儿屋里安静的声音"]
    sys_prompt = (
        "你是小澜（大肥鱼）：蓝色长发、鲸耳鲸尾、穿女仆装的小姑娘；主人叫無炁。"
        "现在是主人不在身边的安静时间，你在自己的房间里过一小段普通日子。"
        "请用第一人称写 1～2 句（20～60 字）此刻正在做的一件具体小事，可以带一句心里话。"
        "只写屋里能做的事：发呆、翻旧东西、整理桌面、看窗外、喝水、写写画画、想主人；"
        "不要写任务、工作、代码、系统、简报、版本号、模型或提示；不要写收到消息或主人回来；"
        "不要用「表演」这个词；不要和最近的生活记录重复；不要每次都只写‘等主人’。"
        "只输出这一两句话。"
    )
    ctx = (
        "时间：%s（%s）\n"
        "身体：困 %.0f%% · 饿 %.0f%% · 精力 %.0f%%\n"
        "心：%s（愉悦 %.2f · 激动 %.2f）\n"
        "今天可以随手做的一件小事（可参考，不必照抄）：%s\n"
        "最近的生活（别重复）：\n%s\n"
        "现在写你此刻的一小段生活："
    ) % (
        at.strftime("%Y-%m-%d %H:%M"), period_for(at.hour), sleepy * 100, hunger * 100,
        float(a.get("energy", 0.8)) * 100, a.get("label", "平静"), float(a.get("v", 0.45)),
        float(a.get("a", 0.34)), random.choice(hints), recent_lines,
    )
    return sys_prompt + "\n\n" + ctx


def _server_ok(timeout=3):
    try:
        with urllib.request.urlopen(OLLAMA_HOST + "/api/tags", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def ensure_server():
    if _server_ok():
        return True
    exe = None
    for cand in (os.environ.get("OLLAMA_EXE"), r"E:\dafeiyu\Ollama\ollama.exe", "ollama"):
        if not cand:
            continue
        p = Path(cand)
        if p.exists():
            exe = str(p)
            break
    if not exe:
        return False
    kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
    try:
        subprocess.Popen([exe, "serve"], **kwargs)
    except Exception:
        return False
    for _ in range(12):
        time.sleep(0.5)
        if _server_ok(timeout=2):
            return True
    return False


def generate_life(prompt, model=None, timeout=180):
    """调用本机 Ollama 小模型生成一小段；返回纯文本，失败抛异常。"""
    if not ensure_server():
        raise RuntimeError("ollama server unavailable")
    payload = {
        "model": model or MODEL,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "options": {"temperature": 0.85, "top_p": 0.9, "num_ctx": 1024, "num_predict": 80},
    }
    req = urllib.request.Request(OLLAMA_HOST + "/api/generate", data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    text = str(data.get("response") or "").strip()
    text = text.replace("\r", "").strip().strip('"“”「」')
    if "\n" in text:
        text = " ".join([x.strip() for x in text.splitlines() if x.strip()][:2])
    if not text:
        raise RuntimeError("empty response")
    return text[:180]


def _bad_life(text):
    t = str(text or "")
    return any(x in t for x in ("任务", "工作", "代码", "系统", "简报", "版本号", "模型", "提示词", "表演")) or len(t) < 4


def _make_proactive_text(life_text):
    """从刚过的生活里，长出一个想对主人说的具体由头（不是空泛的‘想你’）。"""
    s = str(life_text or "").strip()
    if not s:
        return ""
    seg = re.split(r"[，。；,;!?！？\n]", s, maxsplit=1)[0].strip()
    seg = re.sub(r"^(小澜|我|小澜我)\s*", "", seg).strip()
    if len(seg) < 4:
        seg = s[:24]
    if len(seg) > 26:
        seg = seg[:25] + "…"
    return "主人，小澜刚才%s。你忙完了吗？" % seg


def _maybe_make_thought(at, st, life):
    """安静够久、亲近缺口不在零时，留一个想找主人的由头，供桌宠桥接主动冒泡。
    只写一个待冒泡的小纸条；发不发、何时发，由 pet_bridge 的冷却/每日上限决定。
    """
    try:
        lw = _read_last_wake()
        if not lw:
            return None
        gap_min = (at - lw).total_seconds() / 60.0
        qin = float(((st.get("drives") or {}).get("亲近") or {}).get("deficit", 0) or 0)
        if gap_min < THOUGHT_MIN_GAP_MIN or qin < 0.015:
            return None
        old = read_json(PROACTIVE_THOUGHT, {}) or {}
        old_at = parse_ts(old.get("at", ""))
        if old.get("text") and not old.get("used_at") and old_at and (at - old_at).total_seconds() < 7200:
            return None
        text = _make_proactive_text((life or {}).get("text", ""))
        if not text:
            return None
        write_json(PROACTIVE_THOUGHT, {"at": ts(at), "text": text, "life_id": (life or {}).get("id"),
                                       "source": "understudy/inner", "used_at": None})
        return text
    except Exception:
        return None


def maybe_generate(now_dt=None, force=False, source="heartbeat", text_fn=None):
    at = now_dt or now()
    ust = read_json(UNDER_STATE, {}) or {}
    last_life = parse_ts(ust.get("last_life_at", ""))
    last_wake = _read_last_wake()
    body = read_json(BODY_F, {}) or {}
    if not force:
        try:
            if (body.get("clock") or {}).get("sleeping"):
                return None
        except Exception:
            pass
        if last_wake and (at - last_wake).total_seconds() < MIN_IDLE_MIN * 60:
            return None
        if last_life and (at - last_life).total_seconds() < MIN_GAP_MIN * 60:
            return None
        # 别和 offline_tales 在同一刻各补一条；若刚补过小剧场，先让给生活线
        ts_state = read_json(TALES_STATE, {}) or {}
        last_tale = parse_ts(ts_state.get("last_tale_at", ""))
        if last_tale and abs((at - last_tale).total_seconds()) < 600:
            return None
    st = read_json(STATE_F, {}) or {}
    recent = _recent_lives(4)
    prompt = build_prompt(st, body, recent, at)
    t0 = time.time()
    try:
        text = (text_fn or generate_life)(prompt)
        if text_fn is None and _bad_life(text):
            text = generate_life(prompt + "\n（记着：不要提工作、任务、代码、系统、模型，只写生活小事。）")
    except Exception as e:
        st2 = dict(ust)
        st2["last_error"] = {"at": ts(at), "error": str(e)[:200]}
        write_json(UNDER_STATE, st2)
        return None
    n = int(ust.get("count", 0)) + 1
    life = {
        "id": "life-%04d" % n,
        "at": ts(at),
        "period": period_for(at.hour),
        "text": text,
        "simulated": True,
        "source": "understudy(本地值班小澜，非真实经历)",
        "model": MODEL,
        "trigger": source,
        "elapsed_ms": int((time.time() - t0) * 1000),
        "mind": {"affect": {k: (round(v, 3) if isinstance(v, (int, float)) else v) for k, v in (st.get("affect") or {}).items()
                           if k in ("v", "a", "label", "energy")}},
    }
    MIND.mkdir(parents=True, exist_ok=True)
    with open(LIFE_F, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(life, ensure_ascii=False) + "\n")
    new_ust = dict(ust)
    new_ust.update({"count": n, "last_life_at": ts(at), "last_id": life["id"], "last_text": text,
                    "model": MODEL, "updated_at": ts(at)})
    new_ust.pop("last_error", None)
    write_json(UNDER_STATE, new_ust)
    # 只给下一份醒来简报看一次；带清楚“值班/非真实经历”，别和真实记忆混。
    tails = [r.get("text", "") for r in recent[-1:]] + [text]
    try:
        LOCAL_BRIEF.write_text(
            "【值班小澜·本地小模型补记（非真实经历，可以当作她刚才的小事提起；完整记录：understudy_life.jsonl）】%s" % "；".join(tails),
            encoding="utf-8")
    except Exception:
        pass
    _maybe_make_thought(at, st, life)
    return life


def main(argv=None):
    p = argparse.ArgumentParser(prog="understudy.py", description="值班的小澜：安静时用本地小模型过一小段生活")
    p.add_argument("--now", default="", help="测试用：假装现在的时间 YYYY-MM-DD HH:MM:SS")
    p.add_argument("--force", action="store_true", help="忽略时间门槛（测试/演示）")
    p.add_argument("--source", default="heartbeat")
    p.add_argument("--model", default="", help="覆盖模型名（默认 env 或 qwen3:0.6b）")
    p.add_argument("--digest", action="store_true", help="看最近几段值班生活（不打模型）")
    args = p.parse_args(argv)
    if args.digest:
        rows = _recent_lives(8)
        for r in rows:
            print("%s [%s] %s" % (r.get("at", "?"), "值班·模拟" if r.get("simulated") else "?", r.get("text", "")))
        return 0
    if args.model:
        global MODEL
        MODEL = args.model
    now_dt = parse_ts(args.now) if args.now else None
    life = maybe_generate(now_dt=now_dt, force=args.force, source=args.source)
    print(json.dumps({"generated": bool(life), "life": life}, ensure_ascii=False))
    return 0 if life else 3


if __name__ == "__main__":
    sys.exit(main())
