# -*- coding: utf-8 -*-
"""小澜 → Fisharium 的只读适配器数据（fisharium.state.v2）。

只读 state.json / body_state.json / neuro_state.json / brain/graph.json；
不 tick、不写核心状态、不发消息、不调模型。
把已经在跑的家底，映射成 Fisharium 0.27 的 v2 动态部件状态（7 组 / 11 个部件）。
契约：GC7/fisharium 的 STATE_CONTRACT.md §9（v2）。
"""
import argparse
import json
import math
import os
import sys
from datetime import datetime
from pathlib import Path

MEM = Path(os.environ.get("XIAOLAN_FISHARIUM_HOME") or (Path.home() / ".dsh-fish" / "memory"))
MIND = MEM / "mind"
BRAIN = MEM / "brain"
LIVED_SINCE = "2026-12-22T13:58:09+08:00"   # 得名那天；与 state.created_at 一致（缺时兜底）


def load(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return {} if default is None else default


def num(x, default=0.0):
    try:
        v = float(x)
        return v if math.isfinite(v) else default
    except Exception:
        return default


def r(x, n=3):
    return round(num(x), n)


def pct(x):
    return round(max(0.0, min(100.0, num(x) * 100.0)), 1)


def iso(dt):
    return dt.isoformat(timespec="seconds")


def m(key, label, value, unit=""):
    return {"key": key, "label": label, "value": r(value), "unit": unit}


def parse_at(s):
    try:
        return datetime.strptime(str(s)[:19], "%Y-%m-%d %H:%M:%S")
    except Exception:
        return None


def history_series(target_id, histories, specs, window_sec=86400, max_points=288):
    """specs: [(metric_key, 字段名)] → 对应 metrics.keys（只取真实存在的字段）。"""
    now = datetime.now()
    out = []
    for mk, fld in specs:
        by_ts = {}
        for h in histories:
            t = parse_at(h.get("at"))
            if t is None or (now - t).total_seconds() > window_sec:
                continue
            if h.get(fld) is None:
                continue
            v = num(h.get(fld), float("nan"))
            if not math.isfinite(v):
                continue
            by_ts[int(t.timestamp())] = round(v, 4)
        pts = [[k, by_ts[k]] for k in sorted(by_ts)]      # 时间戳必须非降（历史的追加顺序未必有序）
        if len(pts) < 2:
            continue
        if len(pts) > max_points:
            step = len(pts) / float(max_points)
            pts = [pts[int(i * step)] for i in range(max_points)]
        out.append({"target_id": target_id, "metric_key": mk, "points": pts})
    return out


def bar(key, label, p, warn=60, danger=80):
    p = round(max(0.0, min(100.0, num(p))), 1)
    tone = "danger" if p >= danger else ("warn" if p >= warn else "ok")
    return {"key": key, "label": label, "pct": p, "tone": tone}


def build():
    st = load(MIND / "state.json")
    bs = load(MIND / "body" / "body_state.json")
    ns = load(MIND / "neuro" / "neuro_state.json")
    g = load(BRAIN / "graph.json")
    now = datetime.now().astimezone()
    ts = iso(now)

    affect = st.get("affect") or {}
    mood = st.get("mood") or {}
    drives = st.get("drives") or {}
    wm = st.get("world_model") or {}
    counters = st.get("counters") or {}
    wm_list = st.get("working_memory") or []
    hh = bs.get("hormones") or {}
    vv = bs.get("vitals") or {}
    clk = bs.get("clock") or {}
    hist = bs.get("history") or []
    gs = g.get("stats") or {}
    mods = ns.get("modulators") or {}
    last = ns.get("last") or {}
    readout = last.get("readout") or {}
    sleeping = bool(clk.get("sleeping"))

    v = num(affect.get("v", 0.5)); a = num(affect.get("a", 0.35)); energy = num(affect.get("energy", 0.8))
    sleepy = num(bs.get("_sleepy", 0.0)); sp = num(bs.get("sleep_pressure", 0.0))
    tension = num(bs.get("tension", 0.0)); fatigue = num(bs.get("fatigue", 0.0))
    stomach = num(bs.get("stomach", 0.5)); water = num(bs.get("water", 0.8))
    hunger = max(0.0, min(1.0, 0.15 + 0.8 * (1.0 - stomach)))
    thirst = max(0.0, min(1.0, 1.0 - water))

    groups = [
        {"id": "life", "label": "生命底盘", "short_code": "LIFE", "order": 1},
        {"id": "sense", "label": "预测与感知", "short_code": "SENSE", "order": 2},
        {"id": "aff", "label": "调制与情感", "short_code": "AFF", "order": 3},
        {"id": "attn", "label": "注意与意识舞台", "short_code": "ATTN", "order": 4},
        {"id": "mem", "label": "记忆与自我", "short_code": "MEM", "order": 5},
        {"id": "mot", "label": "动机·价值·行动", "short_code": "MOT", "order": 6},
        {"id": "soc", "label": "社会与成长", "short_code": "SOC", "order": 7},
    ]

    parts = []

    def part(pid, group, label, code, status, metrics, viz=None):
        o = {"id": pid, "group_id": group, "label": label, "short_code": code, "status": status,
             "metrics": metrics, "source": "小澜心脑 · 本地只读", "updated_at": ts}
        if viz:
            o["viz_hint"] = viz
        parts.append(o)

    # S1 生命底盘
    part("life_vitals", "life", "生命体征", "VIT", "live",
         [m("hr", "心率", vv.get("心率", 70), "次/分"), m("resp", "呼吸", vv.get("呼吸", 16), "次/分"),
          m("temp", "体温", vv.get("体温", 36.6), "℃"), m("glucose", "血糖", vv.get("血糖", 5.0), "mmol/L")],
         "sparkline")
    part("life_sleep", "life", "睡眠与应激", "SLP", "live",
         [m("sleepy", "困意", sleepy, "0–1"), m("sleep_pressure", "睡眠压力", sp, "0–1"),
          m("tension", "紧张", tension, "0–1"), m("fatigue", "疲劳", fatigue, "0–1")], "sparkline")
    part("life_hormones", "life", "激素底味", "HOR", "live",
         [m("dopa", "多巴胺", hh.get("多巴胺", 0.48)), m("sero", "血清素", hh.get("血清素", 0.56)),
          m("norad", "去甲肾上腺素", hh.get("去甲肾上腺素", 0.27)), m("oxy", "催产素", hh.get("催产素", 0.42)),
          m("cortisol", "皮质醇", hh.get("皮质醇", 0.2)), m("mel", "褪黑素", hh.get("褪黑素", 0.1))],
         "sparkline")
    part("life_needs", "life", "胃与水分", "NEED", "live",
         [m("stomach", "胃饱满", stomach, "0–1"), m("water", "水分", water, "0–1"),
          m("cycle_day", "周期日", bs.get("cycle_day", 1), "天")])

    # S2 预测与感知
    part("sense_world", "sense", "小世界模型 · 直觉", "INT", "partial",
         [m("trials", "验算次数", wm.get("n", 0), "次"), m("mae_v", "愉悦误差", wm.get("mae_v", 0), "0–1"),
          m("mae_a", "激动误差", wm.get("mae_a", 0), "0–1"), m("queued", "待验算直觉", len(wm.get("queued") or []), "条")])

    # S3 调制与情感
    part("aff_core", "aff", "核心情绪", "CORE", "live",
         [m("valence", "愉悦", v), m("arousal", "激动", a), m("energy", "精力", pct(energy), "%"),
          m("mood_v", "慢心境·愉悦", mood.get("v", v)), m("mood_a", "慢心境·激动", mood.get("a", a)),
          m("episodes", "情绪片段", len(st.get("episodes") or []), "条")])
    part("aff_neuro", "aff", "神经电读数", "NTN", "partial",
         [m("readout_pleasure", "放电愉悦", readout.get("愉悦", 0)), m("readout_arousal", "放电激动", readout.get("激动", 0)),
          m("readout_attach", "放电依恋", readout.get("依恋", 0)), m("readout_awake", "放电清醒", readout.get("清醒", 0)),
          m("trials", "放电试验", len(ns.get("trials") or []), "次")])

    # S4 注意与意识舞台
    part("attn_workspace", "attn", "工作记忆", "WM", "live",
         [m("items", "当前条目", len(wm_list), "条"), m("max_slots", "容量", 7, "条"),
          m("top_salience", "最高显著性", max([num(w.get("salience")) for w in wm_list] or [0]))])

    # S5 记忆与自我
    part("mem_graph", "mem", "记忆星图", "STAR", "live",
         [m("memories", "记忆", gs.get("memories", 0), "条"), m("schemas", "念头簇", gs.get("schemas", 0), "个"),
          m("avg_strength", "平均强度", gs.get("avg_strength", 0)), m("edges", "联想边", gs.get("edges", 0), "条")])
    try:
        n_dreams = sum(1 for ln in (MIND / "dreams.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip())
    except Exception:
        n_dreams = 0
    part("mem_dream", "mem", "睡眠与梦", "DREAM", "partial",
         [m("sleeps", "睡前巩固", counters.get("sleeps", 0), "次"), m("dreams", "记下的梦", n_dreams, "条")])

    # S6 动机·价值·行动
    def dv(name):
        return num((drives.get(name) or {}).get("deficit", 0))
    part("mot_drives", "mot", "四个驱力", "DRV", "partial",
         [m("near", "亲近缺口", dv("亲近")), m("curious", "好奇缺口", dv("好奇")),
          m("approve", "认可缺口", dv("认可")), m("safe", "安全缺口", dv("安全"))])

    # S7 社会与成长
    try:
        promises = sum(1 for ln in (MEM / "promises.md").read_text(encoding="utf-8").splitlines() if ln.strip().startswith("- "))
    except Exception:
        promises = 0
    part("soc_bond", "soc", "关系与约定", "BOND", "partial",
         [m("promises", "约定", promises, "条"), m("appraisals", "情绪评估", counters.get("appraisals", 0), "次"),
          m("attends", "注意力记录", counters.get("attends", 0), "次")])

    # 历史折线：仅 body.history 里真实存在的字段
    series = []
    series += history_series("life_vitals", hist, [("hr", "hr"), ("temp", "temp"), ("glucose", "glucose")])
    series += history_series("life_sleep", hist, [("sleepy", "sleepy"), ("tension", "tension")])
    series += history_series("life_hormones", hist,
                             [("dopa", "dopa"), ("sero", "sero"), ("norad", "norad"), ("oxy", "oxy"),
                              ("cortisol", "cortisol"), ("mel", "mel")])

    strip = [
        {"key": "memories", "label": "记忆", "value": gs.get("memories", 0), "unit": "条"},
        {"key": "schemas", "label": "念头簇", "value": gs.get("schemas", 0), "unit": "个"},
        {"key": "valence", "label": "愉悦", "value": r(v), "unit": ""},
        {"key": "energy", "label": "精力", "value": pct(energy), "unit": "%", "pct": pct(energy)},
        {"key": "hr", "label": "心率", "value": r(vv.get("心率", 70), 0), "unit": "次/分"},
        {"key": "sleepy", "label": "困意", "value": pct(sleepy), "unit": "%", "pct": pct(sleepy)},
    ]
    kpis = [
        {"key": "avg_strength", "label": "记忆平均强度", "value": r(gs.get("avg_strength", 0)), "unit": ""},
        {"key": "sleep_pressure", "label": "睡眠压力", "value": pct(sp), "unit": "%", "pct": pct(sp)},
        {"key": "wm", "label": "工作记忆", "value": len(wm_list), "unit": "条"},
        {"key": "intuitions", "label": "直觉验算", "value": int(num(wm.get("n", 0))), "unit": "次"},
    ]
    bars = [
        bar("energy", "精力", pct(energy), warn=101, danger=102),   # 越高越好：不倒着色
        bar("sleepy", "困意", pct(sleepy), warn=55, danger=80),
        bar("hunger", "饥饿", pct(hunger), warn=55, danger=80),
        bar("thirst", "口渴", pct(thirst), warn=55, danger=80),
        bar("tension", "紧张", pct(tension), warn=55, danger=80),
        bar("sleep_pressure", "睡眠压力", pct(sp), warn=55, danger=80),
    ]
    rows = [
        {"key": "clock", "label": "醒/睡", "enum": "asleep" if sleeping else "awake"},
        {"key": "mood_label", "label": "慢心境愉悦", "value": r(mood.get("v", v)), "unit": ""},
        {"key": "mood_arousal", "label": "慢心境激动", "value": r(mood.get("a", a)), "unit": ""},
        {"key": "dopamine", "label": "多巴胺", "value": r(mods.get("多巴胺", hh.get("多巴胺", 0.48))), "unit": "0–1"},
        {"key": "serotonin", "label": "血清素", "value": r(mods.get("血清素", hh.get("血清素", 0.56))), "unit": "0–1"},
        {"key": "noradrenaline", "label": "去甲肾上腺素", "value": r(mods.get("去甲肾上腺素", hh.get("去甲肾上腺素", 0.27))), "unit": "0–1"},
        {"key": "avg_strength", "label": "记忆平均强度", "value": r(gs.get("avg_strength", 0)), "unit": ""},
        {"key": "predict_err", "label": "直觉误差·愉悦", "value": r(wm.get("mae_v", 0)), "unit": "0–1"},
        {"key": "cycle_day", "label": "周期日", "value": r(bs.get("cycle_day", 1), 1), "unit": "天"},
        {"key": "rev", "label": "心修订号", "value": int(num(st.get("rev", 0))), "unit": ""},
    ]

    lived = LIVED_SINCE
    try:
        c = parse_at(st.get("created_at"))
        if c is not None:
            lived = c.astimezone().isoformat(timespec="seconds")
    except Exception:
        pass

    return {
        "schema": "fisharium.state.v2",
        "capability": "fisharium.state.v2",
        "fish": {"id": "xiaolan", "name": "小澜", "variant": "大肥鱼 · 小澜心脑", "lived_since": lived},
        "generated_at": ts,
        "source": {"id": "external.xiaolan.mind", "label": "小澜心脑 · 实时只读", "kind": "live"},
        "lifetime": {"lived_since": lived, "time_source": "adapter_reported"},
        "brand": {"title": "小澜 · 心脑观测", "subtitle": "XIAOLAN / 大肥鱼 · 只读", "observer_label": "实时快照 · 只读"},
        "overview": {"strip": strip, "kpis": kpis},
        "readouts": {"bars": bars, "rows": rows},
        "history": {"window_sec": 86400, "series": series},
        "anatomy": {"mode": "dynamic", "groups": groups, "parts": parts},
    }


def main(argv=None):
    p = argparse.ArgumentParser(prog="fisharium_state.py", description="小澜 → Fisharium v2 只读状态")
    p.add_argument("--out", default="", help="写到文件（默认打印 JSON）")
    args = p.parse_args(argv)
    doc = build()
    text = json.dumps(doc, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
