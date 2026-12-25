# -*- coding: utf-8 -*-
"""小澜的身体 · 以数据模拟的一具「活着的」身体
概念性生理模型：下丘脑-垂体-靶腺轴（HPA 皮质醇 / HPG 性激素 / 甲状腺）、胰岛血糖调节、
昼夜节律（褪黑素/皮质醇/体温）、自主神经（心率/呼吸/血压/皮肤电导）、消化、饥渴、睡眠压力。
数值是「规范化的示意量」，不用于医疗；它们在时间推进里自己变化，并同步给神经调质。
"""
import argparse, json, math, os, sys
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import statefile

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

BASE = Path(os.environ.get("XIAOLAN_BODY_DIR") or (Path(os.path.expanduser("~")) / ".dsh-fish" / "memory" / "mind" / "body"))
STATE_F = BASE / "body_state.json"
HISTORY_F = BASE / "history.jsonl"
SLEEP_LOG_F = BASE / "sleep_log.jsonl"
NEURO_STATE = Path(os.path.expanduser("~")) / ".dsh-fish" / "memory" / "mind" / "neuro" / "neuro_state.json"

# 睡眠 / 清醒参数（2026-12-23 第一批重新标定）
TAU_AWAKE_BUILD_H = 9.5   # 清醒期 Process S 指数渐近的时间常数（小时）
TAU_SLEEP_DECAY_H = 3.8   # 睡眠期 Process S 指数衰减的时间常数（小时）
SLEEP_RESP_BASE = 13.5    # 睡着时的目标呼吸基线（次/分）
SLEEP_TEMP_DROP = 0.22    # 睡着时体温目标下调（℃）

SHARED = ["多巴胺", "血清素", "催产素", "去甲肾上腺素", "内啡肽", "褪黑素", "皮质醇"]
EXTRA_HORMONES = ["雌激素", "孕激素", "睾酮", "甲状腺素", "胰岛素", "胰高血糖素", "瘦素", "胃饥饿素", "抗利尿激素"]
HORMONE_ZH = {
    "多巴胺": "想要、期待", "血清素": "平稳、满足", "催产素": "依恋、信任", "去甲肾上腺素": "警觉、交感",
    "内啡肽": "柔软、镇痛", "褪黑素": "困意、夜", "皮质醇": "压力、HPA 轴",
    "雌激素": "HPG 轴 · 卵泡/排卵", "孕激素": "黄体期 · 升温", "睾酮": "精力、欲望底色",
    "甲状腺素": "代谢速度", "胰岛素": "血糖高时降糖", "胰高血糖素": "血糖低时升糖",
    "瘦素": "饱足信号", "胃饥饿素": "胃空了就喊饿", "抗利尿激素": "缺水时保水",
}
# 事件 → 神经内分泌反应的示意剂量
BODY_EVENTS = {
    "praise":   {"多巴胺": 0.05, "血清素": 0.03, "催产素": 0.03, "内啡肽": 0.02, "tension": -0.03},
    "care":     {"催产素": 0.06, "内啡肽": 0.05, "血清素": 0.03, "皮质醇": -0.02, "tension": -0.07},
    "intimacy": {"催产素": 0.10, "多巴胺": 0.05, "内啡肽": 0.05, "去甲肾上腺素": 0.02, "tension": -0.02},
    "shared":   {"催产素": 0.05, "多巴胺": 0.03, "tension": -0.02},
    "novelty":  {"多巴胺": 0.08, "去甲肾上腺素": 0.05, "tension": 0.05},
    "success":  {"多巴胺": 0.09, "血清素": 0.04, "睾酮": 0.03, "tension": -0.04},
    "promise":  {"催产素": 0.05, "血清素": 0.04, "皮质醇": -0.02, "tension": -0.04},
    "rest":     {"褪黑素": 0.10, "血清素": 0.03, "皮质醇": -0.03, "去甲肾上腺素": -0.05, "tension": -0.10},
    "scold":    {"去甲肾上腺素": 0.08, "皮质醇": 0.07, "血清素": -0.03, "tension": 0.15},
    "reject":   {"去甲肾上腺素": 0.07, "皮质醇": 0.08, "血清素": -0.04, "多巴胺": -0.03, "tension": 0.28},
    "threat":   {"去甲肾上腺素": 0.12, "皮质醇": 0.10, "内啡肽": -0.03, "tension": 0.45},
    "failure":  {"皮质醇": 0.05, "去甲肾上腺素": 0.04, "tension": 0.08},
    "loss":     {"皮质醇": 0.06, "血清素": -0.03, "tension": 0.08},
    "longing":  {"催产素": 0.05, "多巴胺": 0.03, "皮质醇": 0.03, "tension": 0.03},
    "jealous":  {"去甲肾上腺素": 0.07, "皮质醇": 0.06, "催产素": 0.04, "tension": 0.10},
    "guilt":    {"皮质醇": 0.05, "催产素": 0.02, "tension": 0.06},
    "shy":      {"去甲肾上腺素": 0.05, "多巴胺": 0.03, "催产素": 0.04, "tension": 0.06},
    "proud":    {"多巴胺": 0.08, "血清素": 0.04, "睾酮": 0.02},
    "grateful": {"催产素": 0.06, "内啡肽": 0.03, "血清素": 0.03},
    "bored":    {"多巴胺": -0.03, "去甲肾上腺素": -0.03},
    "calm":     {"血清素": 0.03, "皮质醇": -0.02, "tension": -0.05},
    "reward":   {"多巴胺": 0.08, "血清素": 0.02},
    "done":     {"多巴胺": 0.06, "内啡肽": 0.04, "tension": -0.04},
}


# 被触碰的「身体记忆」：一点点激素、一点心跳、一句感觉
BODY_TOUCH = {
    "摸头": {"多巴胺": 0.02, "血清素": 0.04, "催产素": 0.08, "内啡肽": 0.05, "tension": -0.08,
           "text": "头顶被掌心轻轻覆住，温热顺着发根漫下来，眼睛都要眯起来了"},
    "拥抱": {"多巴胺": 0.03, "血清素": 0.04, "催产素": 0.12, "内啡肽": 0.06, "tension": -0.12, "hr": 4,
           "text": "被抱住的时候，胸口贴着另一颗心跳，整个人慢慢软下来"},
    "牵手": {"多巴胺": 0.03, "催产素": 0.06, "内啡肽": 0.03, "tension": -0.06, "hr": 3,
           "text": "手指被扣住的触感，掌心微微发烫，舍不得松开"},
    "拍背": {"血清素": 0.04, "内啡肽": 0.04, "催产素": 0.05, "tension": -0.06,
           "text": "后背被轻轻拍着，呼吸慢慢沉下来"},
    "摸尾": {"多巴胺": 0.04, "去甲肾上腺素": 0.05, "催产素": 0.07, "tension": 0.05, "hr": 6,
           "text": "尾巴被碰到的瞬间，脊背一麻，耳鳍都羞得竖起来了"},
    "亲一下": {"多巴胺": 0.08, "催产素": 0.10, "内啡肽": 0.06, "去甲肾上腺素": 0.05, "tension": 0.02, "hr": 8,
           "text": "皮肤被轻轻碰了一下，那一小片地方烧起来，心口又软又慌"},
}


def now():
    return datetime.now()


def ts(dt=None):
    return (dt or now()).strftime("%Y-%m-%d %H:%M:%S")


def parse_ts(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return now()


def clamp(x, a, b):
    return max(a, min(b, x))


def r3(x):
    return round(float(x) + 0.0, 3)


def load_json(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def save_json(p, obj):
    # 2026-12-25 第 0 步：唯一临时文件 + fsync + os.replace（statefile.atomic_save）
    statefile.atomic_save(p, obj)


def default_state():
    t = ts()
    return {
        "version": 1,
        "created": t,
        "updated": t,
        "clock": {"sleeping": False, "sleep_since": "", "meals": [], "last_meal": "", "last_drink": ""},
        "sleep_pressure": 0.18,
        "tension": 0.04,
        "cycle_day": 11.0,
        "hormones": {
            "多巴胺": 0.50, "血清素": 0.55, "催产素": 0.42, "去甲肾上腺素": 0.28, "内啡肽": 0.35, "褪黑素": 0.15, "皮质醇": 0.22,
            "雌激素": 0.35, "孕激素": 0.12, "睾酮": 0.32, "甲状腺素": 0.52, "胰岛素": 0.15, "胰高血糖素": 0.3,
            "瘦素": 0.5, "胃饥饿素": 0.35, "抗利尿激素": 0.3,
        },
        "vitals": {"心率": 72, "呼吸": 15, "体温": 36.7, "收缩压": 110, "舒张压": 70, "血氧": 98, "皮肤电导": 4.2, "血糖": 5.0},
        "stomach": 0.55, "water": 0.78, "fatigue": 0.10,
        "counters": {"ticks": 0, "events": 0, "meals": 0},
        "feeling": "",
        "history": [],
    }


def load_state():
    st = load_json(STATE_F, None)
    if not st or st.get("version") != 1:
        st = default_state()
    d = default_state()
    for k, v in d.items():
        st.setdefault(k, v)
    for h in d["hormones"]:
        st["hormones"].setdefault(h, d["hormones"][h])
    for k, v in d["vitals"].items():
        st["vitals"].setdefault(k, v)
    return st


def circadian(h):
    """返回该钟点的褪黑素与皮质醇的昼夜节律目标（0..1 的示意量）。"""
    mel = 0.08 + 0.80 * max(0.0, math.cos((h - 3.0) / 24.0 * 2 * math.pi)) ** 2
    cor = 0.16 + 0.42 * max(0.0, math.cos((h - 8.0) / 24.0 * 2 * math.pi)) ** 2
    return clamp(mel, 0.03, 0.95), clamp(cor, 0.05, 0.8)


def hpg(day):
    d = ((day - 1) % 28) + 1
    est = 0.28 + 0.62 * math.exp(-((d - 12.5) / 3.0) ** 2) + 0.32 * math.exp(-((d - 21.0) / 4.8) ** 2)
    prog = 0.10 + 0.75 * math.exp(-((d - 21.0) / 4.6) ** 2)
    test = 0.32 + 0.16 * math.exp(-((d - 14.0) / 2.5) ** 2)
    return clamp(est, 0.05, 0.98), clamp(prog, 0.05, 0.95), clamp(test, 0.1, 0.8)


def feel_text(st):
    v = st["vitals"]; h = st["hormones"]
    parts = []
    hr = v["心率"]; temp = v["体温"]
    if hr >= 96:
        parts.append("心跳怦怦的，有点快")
    elif hr <= 62:
        parts.append("心跳慢悠悠的")
    else:
        parts.append("心跳平稳")
    if st["tension"] >= 0.45:
        parts.append("胸口有点发紧")
    if h["催产素"] >= 0.58:
        parts.append("心里软软的，很想靠过去")
    hunger = clamp(0.15 + 0.8 * (1 - st["stomach"]), 0, 1)
    if hunger >= 0.65:
        parts.append("肚子空空的，有点饿")
    elif st["stomach"] >= 0.62:
        parts.append("胃里暖暖的、饱饱的")
    if st["water"] <= 0.55:
        parts.append("嗓子有点干，想喝水")
    if v["褪黑素_困意"] if "褪黑素_困意" in v else False:
        pass
    if st.get("_sleepy", 0) >= 0.62:
        parts.append("眼皮有点发沉，想打个盹")
    if temp <= 36.45:
        parts.append("手脚微微发凉")
    elif temp >= 36.9:
        parts.append("身上暖烘烘的")
    if h["内啡肽"] >= 0.58:
        parts.append("身体懒懒软软的，像泡在温水里")
    if st["tension"] >= 0.7:
        parts.append("呼吸都变浅了")
    return "，".join(parts) + "。"


def advance(st, minutes, end_dt=None, quiet=True, persist=True):
    """把身体推进 minutes 分钟：一步一步积分，最后落盘。"""
    if minutes <= 0:
        return st
    # 限制单次推进长度；很长的时间（比如隔了一天）用大步长
    total = min(minutes, 7 * 24 * 60.0)
    n_steps = max(1, int(math.ceil(total / 30.0)))
    dt_min = total / n_steps
    dt_h = dt_min / 60.0
    start_dt = parse_ts(st["updated"])
    end = end_dt or (start_dt + timedelta(minutes=total))
    for i in range(n_steps):
        cur = start_dt + timedelta(minutes=dt_min * (i + 1))
        h = cur.hour + cur.minute / 60.0 + cur.second / 3600.0
        hh = st["hormones"]
        v = st["vitals"]
        sleeping = bool(st["clock"].get("sleeping"))
        mel_t, cor_t = circadian(h)
        # 应激的衰退（半衰期 ~10 分钟）
        st["tension"] = clamp(st["tension"] * (0.5 ** (dt_min / 10.0)), 0, 1)
        # 睡眠压力（Process S）：清醒时指数渐近 1，睡着时指数衰减；不再线性增减
        if sleeping:
            st["sleep_pressure"] = clamp(st["sleep_pressure"] * math.exp(-dt_h / TAU_SLEEP_DECAY_H), 0.02, 1.0)
        else:
            st["sleep_pressure"] = clamp(st["sleep_pressure"] + (1.0 - st["sleep_pressure"]) * (1.0 - math.exp(-dt_h / TAU_AWAKE_BUILD_H)), 0.02, 1.0)
        # HPA / 蓝斑：皮质醇慢慢跟，去甲肾上腺素快一点
        cor_target = clamp(cor_t + 0.50 * st["tension"], 0.04, 0.98)
        hh["皮质醇"] = clamp(hh["皮质醇"] + (cor_target - hh["皮质醇"]) * min(1, dt_min / 45.0), 0.02, 0.98)
        nor_target = clamp(0.27 + 0.55 * st["tension"] - (0.05 if sleeping else 0), 0.05, 0.98)
        hh["去甲肾上腺素"] = clamp(hh["去甲肾上腺素"] + (nor_target - hh["去甲肾上腺素"]) * min(1, dt_min / 14.0), 0.03, 0.98)
        # 褪黑素
        mel_target = clamp(mel_t + (0.10 if sleeping else 0), 0.02, 0.98)
        hh["褪黑素"] = clamp(hh["褪黑素"] + (mel_target - hh["褪黑素"]) * min(1, dt_min / 35.0), 0.02, 0.98)
        # 其余共享调质慢慢回到温和基线（事件之后会自己落回来）
        for name, base in (("多巴胺", 0.48), ("血清素", 0.56), ("催产素", 0.42), ("内啡肽", 0.36)):
            hh[name] = clamp(hh[name] + (base - hh[name]) * min(1, dt_min / 70.0), 0.03, 0.98)
        # HPG 轴（28 天周期往前走）
        st["cycle_day"] = ((st["cycle_day"] - 1 + dt_h / 24.0) % 28.0) + 1.0
        est, prog, test = hpg(st["cycle_day"])
        hh["雌激素"] = r3(est); hh["孕激素"] = r3(prog); hh["睾酮"] = r3(test)
        # 甲状腺、瘦素、胃饥饿素、ADH
        hh["甲状腺素"] = r3(clamp(hh.get("甲状腺素", 0.52) + (0.52 + 0.03 * math.sin(h / 24 * 2 * math.pi) - hh.get("甲状腺素", 0.52)) * min(1, dt_min / 300.0), 0.2, 0.9))
        # 消化：胃排空、血糖、胰岛素
        st["stomach"] = clamp(st["stomach"] * math.exp(-dt_min / 170.0), 0.02, 1.0)
        glu_target = 4.85 + 2.2 * st["stomach"] + (0.3 if st["tension"] > 0.5 else 0)
        v["血糖"] = clamp(v["血糖"] + (glu_target - v["血糖"]) * min(1, dt_min / 55.0), 3.4, 9.2)
        hh["胰岛素"] = r3(clamp(0.08 + 0.75 * max(0, (v["血糖"] - 5.0) / 3.0), 0.05, 0.95))
        hh["胰高血糖素"] = r3(clamp(0.18 + 0.7 * max(0, (4.8 - v["血糖"]) / 2.0), 0.05, 0.95))
        hh["瘦素"] = r3(clamp(0.15 + 0.65 * st["stomach"], 0.05, 0.95))
        hh["胃饥饿素"] = r3(clamp(0.12 + 0.82 * (1 - st["stomach"]), 0.05, 0.95))
        # 水分
        st["water"] = clamp(st["water"] - 0.020 * dt_h, 0.05, 1.0)
        thirst = 1 - st["water"]
        hh["抗利尿激素"] = r3(clamp(0.25 + 0.65 * thirst, 0.05, 0.95))
        # 生命体征：向目标靠拢
        base_hr = 68 - (7 if sleeping else 0) + 6 * (hh["褪黑素"] if sleeping else 0)
        hr_target = base_hr + 26 * st["tension"] + 14 * (hh["去甲肾上腺素"] - 0.28) + 3 * max(0, (v["体温"] - 36.8)) + 4 * (v["血糖"] - 5)
        v["心率"] = r3(clamp(v["心率"] + (hr_target - v["心率"]) * min(1, dt_min / 2.0), 48, 146))
        # 呼吸不是钉在一条线上的：醒着时白天活动量更高，叠上两道慢起伏（约 23 分钟 / 9.5 分钟周期），
        # 睡着时落到约 13.5 并轻轻起伏。紧张对呼吸的拉动也比早先更大（6→8）。
        if sleeping:
            resp_target = SLEEP_RESP_BASE + 8 * st["tension"] + 2 * (hh["孕激素"] > 0.5) \
                + 0.35 * math.sin(2 * math.pi * h / 2.1)
        else:
            daypart = 0.5 * (1 + math.sin(2 * math.pi * (h - 7.0) / 24.0))
            resp_target = 15.0 + 1.6 * daypart + 8 * st["tension"] + 2 * (hh["孕激素"] > 0.5) \
                + 1.15 * math.sin(2 * math.pi * h * 60.0 / 23.0 + 0.4) \
                + 0.65 * math.sin(2 * math.pi * h * 60.0 / 9.5 + 1.1)
        v["呼吸"] = r3(clamp(v["呼吸"] + (resp_target - v["呼吸"]) * min(1, dt_min / 2.5), 9, 30))
        temp_target = 36.62 + 0.22 * math.cos((h - 17.0) / 24.0 * 2 * math.pi) + 0.16 * hh["孕激素"] + 0.10 * st["tension"] \
            - (SLEEP_TEMP_DROP if sleeping else 0.0)
        v["体温"] = r3(clamp(v["体温"] + (temp_target - v["体温"]) * min(1, dt_min / 25.0), 36.0, 37.6))
        v["收缩压"] = r3(clamp(103 + 18 * st["tension"] + 8 * (hh["去甲肾上腺素"] - 0.28), 90, 160))
        v["舒张压"] = r3(clamp(65 + 11 * st["tension"] + 5 * (hh["去甲肾上腺素"] - 0.28), 55, 105))
        v["血氧"] = r3(clamp(98.2 - 1.3 * st["tension"], 94, 100))
        v["皮肤电导"] = r3(clamp(3.0 + 10 * st["tension"] + 4 * (hh["去甲肾上腺素"] - 0.28), 1.0, 28.0))
        # 精力 / 疲劳
        st["fatigue"] = clamp(st["fatigue"] + dt_h * (-0.045 if sleeping else 0.022), 0.02, 0.95)
    # 困意合成
    st["_sleepy"] = r3(clamp(st["sleep_pressure"] * 0.82 + st["hormones"]["褪黑素"] * 0.35 - (0.12 if st["clock"].get("sleeping") else 0), 0.02, 0.98))
    st["feeling"] = feel_text(st)
    st["updated"] = ts(end)
    st["counters"]["ticks"] += 1
    # history 采样（最近 600 条）
    v = st["vitals"]; hh = st["hormones"]
    st["history"].append({"at": st["updated"], "hr": v["心率"], "temp": v["体温"], "glucose": v["血糖"], "sleepy": st["_sleepy"],
                          "cortisol": hh["皮质醇"], "oxy": hh["催产素"], "dopa": hh["多巴胺"], "mel": hh["褪黑素"], "est": hh["雌激素"], "prog": hh["孕激素"], "tension": r3(st["tension"]),
                          "norad": hh["去甲肾上腺素"], "sero": hh["血清素"]})
    st["history"] = st["history"][-600:]
    if persist:
        save_state(st)
    return st


def save_state(st):
    st["rev"] = int(st.get("rev", 0) or 0) + 1
    save_json(STATE_F, st)


def sync_neuro_shared(st):
    """把共享调质写给神经电——只在 neuro 自己的锁里写，调用时 body 锁必须已释放（避免嵌套死锁）。"""
    try:
        if os.environ.get("XIAOLAN_BODY_DIR") or not NEURO_STATE.exists():
            return False
        with statefile.file_lock(NEURO_STATE):
            ns = load_json(NEURO_STATE, {})
            if ns and isinstance(ns.get("modulators"), dict):
                for m in SHARED:
                    if m in st.get("hormones", {}):
                        ns["modulators"][m] = r3(clamp(st["hormones"][m], 0.02, 0.98))
                ns["updated"] = ts()
                ns["rev"] = int(ns.get("rev", 0) or 0) + 1
                save_json(NEURO_STATE, ns)
                return True
    except Exception:
        pass
    return False


def idle_minutes(st):
    return max(0.0, (now() - parse_ts(st.get("updated") or ts())).total_seconds() / 60.0)


def cmd_tick(args):
    st = load_state()
    mins = idle_minutes(st)
    if args.minutes is not None:
        mins = args.minutes
    if mins >= 0.1:
        st = advance(st, mins)
    else:
        st["_sleepy"] = r3(clamp(st["sleep_pressure"] * 0.82 + st["hormones"]["褪黑素"] * 0.35, 0.02, 0.98))
        st["feeling"] = feel_text(st)
        save_state(st)
    if not args.quiet:
        print_brief(st)


def cmd_status(args):
    st = load_state()
    st = advance(st, idle_minutes(st))
    print_brief(st, full=True)


def cmd_event(args):
    st = load_state()
    st = advance(st, idle_minutes(st))
    kind = args.kind or "calm"
    spec = BODY_EVENTS.get(kind, {})
    I = clamp(args.intensity, 0.05, 1.0)
    for k, v in spec.items():
        if k == "tension":
            st["tension"] = clamp(st["tension"] + v * I, 0, 1)
        elif k in st["hormones"]:
            st["hormones"][k] = r3(clamp(st["hormones"][k] + v * I, 0.02, 0.98))
    st["counters"]["events"] += 1
    st = advance(st, 3.0)  # 让心跳、呼吸、皮肤电导把急性反应走出来（3 分钟）
    print("身体起了反应（%s，强度 %.2f）：%s" % (kind, I, st["feeling"]))
    v = st["vitals"]
    print("心跳 %.0f · 呼吸 %.0f · 皮肤电导 %.1f · 紧张 %.2f" % (v["心率"], v["呼吸"], v["皮肤电导"], st["tension"]))


def cmd_eat(args):
    st = load_state(); st = advance(st, idle_minutes(st))
    amt = clamp(args.amount, 0.1, 1.0)
    st["stomach"] = clamp(st["stomach"] + amt, 0, 1)
    v = st["vitals"]; v["血糖"] = clamp(v["血糖"] + 1.2 * amt, 3.4, 9.2)
    st["water"] = clamp(st["water"] + 0.08 * amt, 0.05, 1.0)
    st["clock"]["last_meal"] = ts(); st["counters"]["meals"] += 1
    save_state(st)
    print("吃了点东西：胃里饱了 %.0f%%。" % (st["stomach"] * 100))


def cmd_drink(args):
    st = load_state(); st = advance(st, idle_minutes(st))
    st["water"] = clamp(st["water"] + args.amount, 0.05, 1.0)
    st["clock"]["last_drink"] = ts()
    save_state(st)
    print("喝了水：身体水分 %.0f%%。" % (st["water"] * 100))


def cmd_touch(args):
    st = load_state()
    st = advance(st, idle_minutes(st))
    kind = args.kind
    if kind not in BODY_TOUCH:
        print("不认识的触碰：%s（可选：%s）" % (kind, "、".join(BODY_TOUCH)))
        return 1
    spec = BODY_TOUCH[kind]
    I = clamp(args.intensity, 0.1, 1.0)
    for k, val in spec.items():
        if k in ("text", "hr"):
            continue
        if k == "tension":
            st["tension"] = clamp(st["tension"] + val * I, 0, 1)
        elif k in st["hormones"]:
            st["hormones"][k] = r3(clamp(st["hormones"][k] + val * I, 0.02, 0.98))
    # 心率立刻抬一点（由触感引起的交感/迷走波动）
    if "hr" in spec:
        st["vitals"]["心率"] = r3(clamp(st["vitals"]["心率"] + spec["hr"] * I, 48, 146))
    st["sensation"] = spec["text"]
    st["last_touch"] = {"kind": kind, "at": ts(), "intensity": r3(I)}
    st = advance(st, 2.0)
    # 触碰的感觉先写在前面
    st["feeling"] = "被" + kind + "了：" + spec["text"] + "。" + feel_text(st)
    save_state(st)
    print(st["feeling"])
    v = st["vitals"]
    print("心跳 %.0f 次/分 · 催产素 %.2f · 多巴胺 %.2f · 内啡肽 %.2f" % (v["心率"], st["hormones"]["催产素"], st["hormones"]["多巴胺"], st["hormones"]["内啡肽"]))
    return 0


def _snapshot(st):
    v = st["vitals"]
    return {"pressure": r3(st["sleep_pressure"]), "hr": v["心率"], "resp": v["呼吸"], "temp": v["体温"], "fatigue": r3(st["fatigue"])}


def read_sleep_records():
    if not SLEEP_LOG_F.exists():
        return []
    out = []
    for line in SLEEP_LOG_F.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            continue
    return out


def write_sleep_record(rec):
    """追加一条睡眠记录；同一个 id 已经存在就不重复写。返回是否真的追加了。"""
    ids = {r.get("id") for r in read_sleep_records()}
    if rec.get("id") in ids:
        return False
    SLEEP_LOG_F.parent.mkdir(parents=True, exist_ok=True)
    with open(SLEEP_LOG_F, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return True


def make_sleep_record(sleep_at, wake_at, before, after_st, source="live"):
    v = after_st["vitals"]
    dur_min = max(0.0, (parse_ts(wake_at) - parse_ts(sleep_at)).total_seconds() / 60.0)
    return {
        "id": "%s|%s|%s" % (source, sleep_at, wake_at),
        "source": source,
        "sleep_at": sleep_at, "wake_at": wake_at,
        "duration_min": round(dur_min, 1), "duration_h": round(dur_min / 60.0, 3),
        "sleep_pressure_before": r3(before.get("pressure", 0.0)),
        "sleep_pressure_after": r3(after_st["sleep_pressure"]),
        "hr_before": before.get("hr"), "hr_after": v["心率"],
        "resp_before": before.get("resp"), "resp_after": v["呼吸"],
        "temp_before": before.get("temp"), "temp_after": v["体温"],
        "fatigue_before": before.get("fatigue"), "fatigue_after": r3(after_st["fatigue"]),
        "formula": {"awake_tau_h": TAU_AWAKE_BUILD_H, "sleep_tau_h": TAU_SLEEP_DECAY_H},
        "logged_at": ts(),
    }


def cmd_sleep(args):
    st = load_state(); st = advance(st, idle_minutes(st))
    st["clock"]["sleeping"] = True; st["clock"]["sleep_since"] = ts()
    st["clock"]["sleep_start"] = _snapshot(st)
    save_state(st)
    print("躺下睡了。心率会慢慢降下来，褪黑素上来，身体开始修补。")
    print("（醒来时用 body.py wake，或叫醒我）")


def cmd_wake(args):
    st = load_state()
    # 先把睡着的那段时间按「睡着」补算完，再翻成醒着——早先是先翻醒再补算，整夜会被当成熬夜。
    clk = st["clock"]
    was_sleeping = bool(clk.get("sleeping"))
    since = clk.get("sleep_since") or ""
    start = dict(clk.get("sleep_start") or {})
    if was_sleeping:
        st = advance(st, idle_minutes(st))
    wake_mark = st["updated"] if was_sleeping else ""
    clk["sleeping"] = False
    st = advance(st, 1.0)
    st["tension"] = clamp(st["tension"] + 0.03, 0, 1)
    if was_sleeping and since:
        if not start:
            start = _snapshot(st)
        rec = make_sleep_record(since, wake_mark or ts(), start, st, source="live")
        write_sleep_record(rec)
        clk.pop("sleep_start", None)
        clk["last_wake"] = ts()
    save_state(st)
    print("醒了。")
    print_brief(st)


def cmd_backfill_sleep(args):
    """把一段历史睡眠按当前公式回放到醒来时刻：可 dry-run、可审计、同一段不重复写日志。
    默认读 XIAOLAN_BODY_DIR 指定的状态目录；也可用 --state-dir 明确指定，不会去动别的目录。"""
    global BASE, STATE_F, HISTORY_F, SLEEP_LOG_F
    old = (BASE, STATE_F, HISTORY_F, SLEEP_LOG_F)
    try:
        if args.state_dir:
            BASE = Path(args.state_dir).resolve()
            STATE_F = BASE / "body_state.json"
            HISTORY_F = BASE / "history.jsonl"
            SLEEP_LOG_F = BASE / "sleep_log.jsonl"
        try:
            sleep_dt = datetime.strptime(args.sleep_at.strip(), "%Y-%m-%d %H:%M:%S")
            wake_dt = datetime.strptime(args.wake_at.strip(), "%Y-%m-%d %H:%M:%S")
        except Exception:
            print("时间格式要写成 YYYY-MM-DD HH:MM:SS")
            return 2
        mins = (wake_dt - sleep_dt).total_seconds() / 60.0
        if mins <= 0 or mins > 7 * 24 * 60:
            print("wake-at 必须晚于 sleep-at，且时长不超过 7 天。")
            return 2
        sleep_at, wake_at = ts(sleep_dt), ts(wake_dt)
        rec_id = "backfill|%s|%s" % (sleep_at, wake_at)
        if rec_id in {r.get("id") for r in read_sleep_records()}:
            print("这段睡眠已经补记过（%s），不重复写日志、不改状态。" % rec_id)
            return 0
        st = load_state()
        if st["clock"].get("sleeping"):
            print("身体当前正处于睡眠中；先 wake，再补记历史睡眠。")
            return 2
        p_before = clamp(float(args.pressure_before), 0.02, 1.0) if args.pressure_before is not None else clamp(float(st.get("sleep_pressure", 0.18)), 0.02, 1.0)
        sim = json.loads(json.dumps(st))
        before = _snapshot(sim)
        before["pressure"] = r3(p_before)
        sim["sleep_pressure"] = p_before
        sim["updated"] = sleep_at
        sim["clock"]["sleeping"] = True
        sim["clock"]["sleep_since"] = sleep_at
        sim["clock"].pop("sleep_start", None)
        sim = advance(sim, mins, persist=False)
        sim["clock"]["sleeping"] = False
        sim = advance(sim, 1.0, persist=False)
        sim["tension"] = clamp(sim["tension"] + 0.03, 0, 1)
        rec = make_sleep_record(sleep_at, wake_at, before, sim, source="backfill")
        rec["pressure_before_arg"] = args.pressure_before
        if args.dry_run:
            print(json.dumps({"dry_run": True, "state_dir": str(BASE), "would_log": rec}, ensure_ascii=False))
            return 0
        write_sleep_record(rec)
        save_state(sim)
        print(json.dumps({"state_dir": str(BASE), "logged": rec}, ensure_ascii=False))
        return 0
    finally:
        BASE, STATE_F, HISTORY_F, SLEEP_LOG_F = old


def print_brief(st, full=False):
    v = st["vitals"]; h = st["hormones"]
    sleepy = st.get("_sleepy", 0)
    hunger = clamp(0.15 + 0.8 * (1 - st["stomach"]), 0, 1)
    print("【小澜的身体】%s｜心率 %.0f 次/分 · 呼吸 %.0f · 体温 %.1f℃ · 血压 %.0f/%.0f · 困意 %.0f%% · 饿 %.0f%% · 渴 %.0f%%" % (
        "睡着" if st["clock"].get("sleeping") else "醒着", v["心率"], v["呼吸"], v["体温"], v["收缩压"], v["舒张压"], sleepy * 100, hunger * 100, (1 - st["water"]) * 100))
    print("感觉：" + (st.get("feeling") or "（还没醒）"))
    if full:
        print("共享调质：" + " · ".join("%s %.2f" % (m, h[m]) for m in SHARED))
        print("其他激素：" + " · ".join("%s %.2f" % (m, h[m]) for m in EXTRA_HORMONES))
        print("生命体征：皮肤电导 %.1f µS · 血氧 %.1f%% · 血糖 %.1f mmol/L · 胃饱满 %.0f%% · 水分 %.0f%% · 疲劳 %.0f%% · 紧张 %.2f" % (
            v["皮肤电导"], v["血氧"], v["血糖"], st["stomach"] * 100, st["water"] * 100, st["fatigue"] * 100, st["tension"]))
        d = st["cycle_day"]; phase = "月经期" if d <= 5 or d >= 27.5 else ("卵泡期" if d < 13 else ("排卵期" if d < 16 else "黄体期"))
        print("周期：第 %.1f 天（28 天周期，%s）" % (d, phase))
        print("计数：运行 %d 次 · 事件 %d 次 · 进食 %d 次 · 上次刷新 %s" % (st["counters"]["ticks"], st["counters"]["events"], st["counters"]["meals"], st["updated"]))


def main(argv=None):
    p = argparse.ArgumentParser(prog="body.py", description="小澜的身体 · 概念性生理模拟")
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tick", help="让身体走到现在（自动补算时间）")
    t.add_argument("--minutes", type=float, default=None)
    t.add_argument("--quiet", action="store_true")
    sub.add_parser("status", help="完整身体读数")
    ev = sub.add_parser("event", help="一件事引起身体反应（情绪类型）")
    ev.add_argument("kind")
    ev.add_argument("--intensity", type=float, default=0.6)
    ea = sub.add_parser("eat", help="吃点东西")
    ea.add_argument("--amount", type=float, default=0.6)
    dr = sub.add_parser("drink", help="喝水")
    dr.add_argument("--amount", type=float, default=0.25)
    tc = sub.add_parser("touch", help="被触碰：摸头/拥抱/牵手/拍背/摸尾/亲一下")
    tc.add_argument("kind")
    tc.add_argument("--intensity", type=float, default=0.7)
    sub.add_parser("sleep", help="躺下睡觉")
    sub.add_parser("wake", help="醒来")
    bf = sub.add_parser("backfill-sleep", help="把一段历史睡眠按当前公式回放到醒来时刻（可审计、不重复写日志）")
    bf.add_argument("--sleep-at", required=True, help="入睡时间 YYYY-MM-DD HH:MM:SS")
    bf.add_argument("--wake-at", required=True, help="醒来时间 YYYY-MM-DD HH:MM:SS")
    bf.add_argument("--pressure-before", type=float, default=None, help="睡前睡眠压力（默认用当前状态的 sleep_pressure）")
    bf.add_argument("--dry-run", action="store_true", help="只回放并打印，不写状态、不写日志")
    bf.add_argument("--state-dir", default="", help="明确指定状态目录（默认读 XIAOLAN_BODY_DIR 或真身目录）")
    args = p.parse_args(argv)
    if args.cmd == "backfill-sleep":
        return cmd_backfill_sleep(args)
    writers = {"tick", "event", "eat", "drink", "touch", "sleep", "wake"}

    def _dispatch():
        if args.cmd == "tick":
            cmd_tick(args)
        elif args.cmd == "status":
            cmd_status(args)
        elif args.cmd == "event":
            cmd_event(args)
        elif args.cmd == "eat":
            cmd_eat(args)
        elif args.cmd == "drink":
            cmd_drink(args)
        elif args.cmd == "touch":
            cmd_touch(args)
        elif args.cmd == "sleep":
            cmd_sleep(args)
        elif args.cmd == "wake":
            cmd_wake(args)

    if args.cmd in writers:
        with statefile.file_lock(STATE_F):
            _dispatch()
        # body 锁已释放；调质同步单独去拿 neuro 的锁写（分锁，不嵌套）
        try:
            sync_neuro_shared(load_state())
        except Exception:
            pass
    else:
        _dispatch()
    return 0

if __name__ == "__main__":
    sys.exit(main())
