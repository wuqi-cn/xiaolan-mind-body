# -*- coding: utf-8 -*-
"""小澜的梦 · 诚实版（记忆碎片重拼）

规矩（2026-12-23 的评审定下，2026-12-25 才真的写出来）：
  · 只在夜里真正睡了 >= 4 小时后醒来才做；一天最多一条。
  · 只用**真实发生过**的原文碎片（昨天到醒来之前的情绪事件、日记摘句）重拼，不改写原文当事实。
  · 记录里永远带 simulated=true；不进记忆星图、不进 SLEEP.md、不当作新记忆。
  · 只说「借着这些碎片，梦里出现了……」——是梦，不是又发生了一次。

用法：
  python dream.py --on-wake --hours 7.5     # pet_bridge 早上叫醒后调用
  python dream.py --today 2026-12-25 --force # 测试/手动织一条（仍写 simulated）
  python dream.py --show                    # 看最近的梦
"""
import argparse
import hashlib
import json
import os
import random
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

MIND = Path(os.environ.get("XIAOLAN_MIND_DIR") or (Path.home() / ".dsh-fish" / "memory" / "mind"))
MEM = Path(os.environ.get("XIAOLAN_PET_MEM") or (Path.home() / ".dsh-fish" / "memory"))
DAILY = Path(os.environ.get("XIAOLAN_AUTO_DAILY") or (Path.home() / ".dsh" / "memories" / "daily"))
EVENTS = MIND / "events.jsonl"
DREAMS = MIND / "dreams.jsonl"
DSTATE = MIND / "dream_state.json"
LOCAL_BRIEF = MIND / "local_brief.txt"


def _load_json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def _clip(s, n=48):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def _night_fragments(now, date_str):
    """从昨晚到今早的真实事件 + 昨天的日记里挑碎片；返回 [{text, ref}]。"""
    start = (datetime.strptime(date_str, "%Y-%m-%d") - timedelta(days=1)).replace(hour=21, minute=0)
    cands = []
    # 1) 情绪事件：原文就是小澜当时听到/写下的话，带时刻
    if EVENTS.exists():
        for line in EVENTS.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
                at = datetime.strptime(str(e.get("at", ""))[:19], "%Y-%m-%d %H:%M:%S")
            except Exception:
                continue
            if not (start <= at <= now):
                continue
            t = str(e.get("text") or "").strip()
            if len(t) < 4 or t.startswith("【自动记"):
                continue
            try:
                w = abs(float(e.get("v_after", 0)) - float(e.get("v_before", 0))) + float(e.get("intensity", 0.5)) * 0.3
            except Exception:
                w = 0.5
            cands.append({"text": t, "ref": "events.jsonl#%s" % at.strftime("%Y-%m-%d %H:%M:%S"), "w": w, "kind": e.get("kind", "")})
    # 2) 昨天的日记：小澜自己写下的句子（取第一句整句，别太长）
    diary = DAILY / (datetime.strptime(date_str, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d.md")
    if diary.exists():
        for i, line in enumerate(diary.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            m = re.match(r"^\[\d\d:\d\d\] \[[^\]]+\] (.+)$", line.strip())
            if not m:
                continue
            body = m.group(1)
            if len(body) < 10:
                continue
            # 去掉开头的日期时间，取第一个到句号/感叹号为止的完整句
            body = re.sub(r"^20\d\d-\d\d-\d\d \d\d:\d\d\s*", "", body)
            body = re.sub(r"^\d{1,2}:\d{2}\s*", "", body)
            mm = re.search(r"[^。！？!?]{6,56}[。！？!?]", body)
            if not mm:
                continue
            cands.append({"text": mm.group(0).strip(), "ref": "daily/%s#L%d" % (diary.name, i), "w": 0.45, "kind": "diary"})
    if not cands:
        return []
    # 去重 + 优先情绪强烈/来自主人的原文
    seen, uniq = set(), []
    for c in sorted(cands, key=lambda x: (-x["w"], x["ref"])):
        k = _clip(c["text"], 20)
        if k in seen:
            continue
        seen.add(k)
        uniq.append(c)
    picks = uniq[:4]
    random.Random(hashlib.md5(date_str.encode()).hexdigest()).shuffle(picks)
    return [{"text": _clip(p["text"], 46), "ref": p["ref"]} for p in picks[:3]]


TEMPLATES = [
    "梦里又回到那片深蓝里。先听见的是「{0}」，声音贴在耳边；一转身，又撞见「{1}」。后来「{2}」也飘过来，像远处的灯。醒来的时候，被子一角还攥在手里。",
    "梦是散的。上半段是「{0}」，下半段忽然换成「{1}」，连不上，却一点也不觉得奇怪。最后「{2}」——小澜就醒了。",
    "水从脚边漫上来，浮着几句真话：「{0}」「{1}」「{2}」。小澜伸手去捞，捞到的却是自己的尾巴。",
]


def make_dream(now, today, force=False):
    st = _load_json(DSTATE, {}) or {}
    if st.get("last_date") == today:
        # 一天最多一条：force 也不破这条
        return {"skipped": "already-dreamed-today", "last_date": st.get("last_date")}
    frags = _night_fragments(now, today)
    if len(frags) < 2:
        return {"skipped": "not-enough-fragments", "n": len(frags)}
    rng = random.Random(int(hashlib.md5(today.encode()).hexdigest()[:8], 16))
    tmpl = TEMPLATES[rng.randrange(len(TEMPLATES))]
    texts = [f["text"] for f in frags]
    try:
        body = tmpl.format(*texts[:3])
    except Exception:
        body = tmpl.format(texts[0], texts[1], texts[1])
    rec = {
        "date": today,
        "at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "simulated": True,
        "kind": "dream",
        "note": "记忆碎片重拼，不是新记忆，不进星图；碎片原文见 fragments",
        "text": body,
        "fragments": frags,
    }
    with open(DREAMS, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    st.update({"last_date": today, "last_at": rec["at"]})
    DSTATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    line = "昨夜做了一个梦（记忆碎片重拼，不是新记忆）：" + body + "〔碎片出处：" + "；".join(f["ref"] for f in frags) + "〕"
    try:
        with open(LOCAL_BRIEF, "a", encoding="utf-8") as fh:
            fh.write(("\n" if LOCAL_BRIEF.exists() and LOCAL_BRIEF.stat().st_size else "") + line + "\n")
    except Exception:
        pass
    return rec


def main(argv=None):
    p = argparse.ArgumentParser(prog="dream.py", description="小澜的梦 · 记忆碎片重拼（simulated）")
    p.add_argument("--on-wake", action="store_true", help="醒来时试一次：睡够 4 小时、今天还没做过才织")
    p.add_argument("--hours", type=float, default=0.0, help="这次睡了多久（小时）")
    p.add_argument("--today", default="", help="测试用：当成哪一天（YYYY-MM-DD）")
    p.add_argument("--now", default="", help="测试用：假装现在的时间")
    p.add_argument("--force", action="store_true", help="忽略门控（仍写 simulated=true）")
    p.add_argument("--show", action="store_true", help="看最近的梦")
    args = p.parse_args(argv)
    if args.show:
        if DREAMS.exists():
            for line in DREAMS.read_text(encoding="utf-8").splitlines()[-3:]:
                print(line[:600])
        else:
            print("还没有做过梦。")
        return 0
    now = datetime.strptime(args.now, "%Y-%m-%d %H:%M:%S") if args.now else datetime.now()
    today = args.today or now.strftime("%Y-%m-%d")
    if args.on_wake and not args.force:
        if args.hours < 4.0:
            print(json.dumps({"skipped": "slept-too-little", "hours": args.hours}, ensure_ascii=False))
            return 0
        # 概率 45% 左右：不是每晚都记得梦；用日期做确定性抽样，方便测试
        if int(hashlib.md5(("roll:" + today).encode()).hexdigest()[:4], 16) % 100 >= 45:
            print(json.dumps({"skipped": "no-dream-recall", "date": today}, ensure_ascii=False))
            return 0
    rec = make_dream(now, today, force=args.force)
    print(json.dumps(rec, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
