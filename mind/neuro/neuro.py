# -*- coding: utf-8 -*-
"""小澜的神经电 · brain v3 的底层小仿生
以数据的方式模拟「生物电信号」：264 个泄漏积分放电(LIF)脉冲神经元、9 个脑区、
脉冲电流传播、Hebbian 可塑性、以及 7 种神经调质。
它只是一份极简的体外电路——不是真脑，也不等于意识；给「心」做一个会放电的底层衬里。
"""
import argparse, hashlib, json, math, os, re, sys, time
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import statefile
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

BASE = Path(os.environ.get("XIAOLAN_NEURO_DIR") or (Path(os.path.expanduser("~")) / ".dsh-fish" / "memory" / "mind" / "neuro"))
STATE_F = BASE / "neuro_state.json"
WEIGHTS_F = BASE / "weights.npz"
META_F = BASE / "network.json"

SEED = 20261222
DT = 1.0          # ms
TAU = 12.0        # 膜时间常数 ms
V_TH = 1.0
V_RESET = 0.0
REFRAC = 3        # ms 不应期
GAIN = 5.0        # 突触总增益
WSCALE = 10.0     # 突触权重总缩放（相对 build 出的基准权重）
GLOBAL_INH = 0.12
STEPS = 240       # 每次放电试验 240ms
STIM_MS = 90      # 前 90ms 接受文字刺激
BIN_MS = 10
STIM_AMP = 3.4    # 文字刺激强度
BG_CURRENT = 0.30 # 全脑背景张力的底噪电流（让脑区保持一点自发活动）

# key, 中文名, 数量, 颜色, 画布中心
REGIONS = [
    ("sense", "感觉输入", 32, "#7fe3ff", 150, 118),
    ("thalamus", "丘脑门控", 16, "#9db9ff", 282, 248),
    ("cortex", "联合皮层", 64, "#b8a3ff", 520, 158),
    ("hippocampus", "海马体", 32, "#8ef0c8", 424, 378),
    ("amygdala", "杏仁核", 24, "#ff8fa3", 226, 438),
    ("vta", "奖赏回路", 16, "#ffd479", 646, 398),
    ("hypothalamus", "下丘脑", 16, "#ffb27a", 464, 562),
    ("pfc", "前额叶", 40, "#9fe0ff", 772, 250),
    ("motor", "运动表达", 24, "#d8e2ff", 908, 468),
]
RKEYS = [r[0] for r in REGIONS]
RSIZE = {r[0]: r[2] for r in REGIONS}
RNAME = {r[0]: r[1] for r in REGIONS}
RCOLOR = {r[0]: r[3] for r in REGIONS}
OFFSET = {}
_a = 0
for _k in RKEYS:
    OFFSET[_k] = _a
    _a += RSIZE[_k]
N = _a

MODS = ["多巴胺", "血清素", "催产素", "去甲肾上腺素", "内啡肽", "褪黑素", "皮质醇"]
MOD_BASE = {"多巴胺": 0.42, "血清素": 0.56, "催产素": 0.40, "去甲肾上腺素": 0.28,
            "内啡肽": 0.34, "褪黑素": 0.12, "皮质醇": 0.18}
MOD_BUMPS = {
    "praise":     {"多巴胺": 0.16, "血清素": 0.06, "催产素": 0.06, "内啡肽": 0.05},
    "care":       {"催产素": 0.14, "内啡肽": 0.08, "血清素": 0.06, "皮质醇": -0.05},
    "intimacy":   {"催产素": 0.20, "多巴胺": 0.10, "内啡肽": 0.10, "皮质醇": -0.04},
    "shared":     {"催产素": 0.08, "多巴胺": 0.06, "血清素": 0.04},
    "novelty":    {"多巴胺": 0.16, "去甲肾上腺素": 0.10, "血清素": -0.02},
    "success":    {"多巴胺": 0.18, "血清素": 0.08, "内啡肽": 0.04},
    "promise":    {"催产素": 0.08, "血清素": 0.08, "多巴胺": 0.06},
    "rest":       {"褪黑素": 0.16, "血清素": 0.06, "去甲肾上腺素": -0.08, "皮质醇": -0.05},
    "scold":      {"去甲肾上腺素": 0.14, "皮质醇": 0.12, "血清素": -0.06, "内啡肽": -0.04},
    "reject":     {"去甲肾上腺素": 0.12, "皮质醇": 0.14, "血清素": -0.08, "多巴胺": -0.06},
    "threat":     {"去甲肾上腺素": 0.20, "皮质醇": 0.18, "血清素": -0.06, "内啡肽": -0.05},
    "failure":    {"皮质醇": 0.08, "去甲肾上腺素": 0.08, "血清素": -0.05},
    "loss":       {"皮质醇": 0.10, "血清素": -0.06, "多巴胺": -0.05},
    "longing":    {"催产素": 0.10, "多巴胺": 0.06, "皮质醇": 0.05},
    "jealous":    {"去甲肾上腺素": 0.12, "皮质醇": 0.10, "催产素": 0.06},
    "guilt":      {"皮质醇": 0.08, "血清素": -0.04, "催产素": 0.05},
    "shy":        {"去甲肾上腺素": 0.08, "多巴胺": 0.06, "催产素": 0.08},
    "proud":      {"多巴胺": 0.14, "血清素": 0.08, "催产素": 0.04},
    "grateful":   {"催产素": 0.10, "内啡肽": 0.06, "血清素": 0.05},
    "bored":      {"多巴胺": 0.02, "去甲肾上腺素": -0.05},
    "calm":       {"血清素": 0.05, "皮质醇": -0.04},
    "reward":     {"多巴胺": 0.16, "血清素": 0.04},
    "done":       {"多巴胺": 0.10, "内啡肽": 0.06, "皮质醇": -0.04},
}

# 连接：源区 → 目标区，概率，均值，标准差（正=兴奋；抑制性神经元由 sign 列统一翻负）
CONNS = [
    ("sense", "thalamus", 0.50, 0.060, 0.020),
    ("sense", "amygdala", 0.16, 0.030, 0.012),
    ("sense", "cortex", 0.20, 0.040, 0.015),
    ("thalamus", "cortex", 0.35, 0.050, 0.018),
    ("thalamus", "pfc", 0.30, 0.050, 0.018),
    ("thalamus", "amygdala", 0.20, 0.035, 0.012),
    ("cortex", "pfc", 0.18, 0.050, 0.016),
    ("cortex", "hippocampus", 0.16, 0.050, 0.016),
    ("cortex", "amygdala", 0.14, 0.040, 0.014),
    ("cortex", "vta", 0.12, 0.040, 0.013),
    ("cortex", "motor", 0.15, 0.050, 0.016),
    ("hippocampus", "cortex", 0.14, 0.045, 0.015),
    ("hippocampus", "amygdala", 0.12, 0.035, 0.012),
    ("hippocampus", "pfc", 0.10, 0.040, 0.013),
    ("amygdala", "pfc", 0.22, 0.045, 0.015),
    ("amygdala", "hypothalamus", 0.22, 0.050, 0.015),
    ("amygdala", "vta", 0.12, 0.030, 0.010),
    ("amygdala", "motor", 0.10, 0.030, 0.010),
    ("vta", "pfc", 0.20, 0.055, 0.016),
    ("vta", "cortex", 0.12, 0.035, 0.012),
    ("vta", "hippocampus", 0.12, 0.040, 0.013),
    ("vta", "motor", 0.10, 0.040, 0.013),
    ("hypothalamus", "amygdala", 0.15, 0.040, 0.012),
    ("hypothalamus", "pfc", 0.10, 0.030, 0.010),
    ("hypothalamus", "motor", 0.08, 0.030, 0.010),
    ("pfc", "cortex", 0.14, 0.045, 0.015),
    ("pfc", "hippocampus", 0.10, 0.040, 0.013),
    ("pfc", "motor", 0.25, 0.060, 0.018),
    ("pfc", "amygdala", 0.14, 0.030, 0.010),
    ("motor", "pfc", 0.10, 0.030, 0.010),
]


def now():
    return datetime.now()


def ts():
    return now().strftime("%Y-%m-%d %H:%M:%S")


def clamp(x, a, b):
    return max(a, min(b, x))


def r3(x):
    return round(float(x) + 0.0, 3)


def cjk_features(s):
    s = str(s or "")
    out = set()
    for run in re.findall(r"[\u4e00-\u9fff]+", s):
        if len(run) == 1:
            out.add(run)
        for i in range(len(run) - 1):
            out.add(run[i:i + 2])
    for w in re.findall(r"[a-zA-Z0-9_]+", s.lower()):
        if len(w) > 1:
            out.add(w)
    return out


def load_json(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def save_json(p, obj):
    # 2026-12-25 第 0 步：唯一临时文件 + fsync + os.replace（statefile.atomic_save）
    statefile.atomic_save(p, obj)


# ---------------------------------------------------------------- network
def build_network(seed=SEED):
    rng = np.random.default_rng(seed)
    W = np.zeros((N, N), dtype=np.float32)

    def block(src, dst, p, mean, std):
        ps, pd = RSIZE[src], RSIZE[dst]
        rows = slice(OFFSET[dst], OFFSET[dst] + pd)
        cols = slice(OFFSET[src], OFFSET[src] + ps)
        m = rng.random((pd, ps)) < p
        vals = np.clip(rng.normal(mean, std, (pd, ps)), 0.004, 0.30).astype(np.float32)
        W[rows, cols] = np.where(m, vals, 0.0)

    for k in RKEYS:
        block(k, k, 0.12, 0.030, 0.014)
    for src, dst, p, mean, std in CONNS:
        block(src, dst, p, mean, std)

    sign = np.ones(N, dtype=np.float32)
    for k in RKEYS:
        n = RSIZE[k]
        k_inh = max(1, int(round(n * 0.20)))
        # 每个区固定挑前 k_inh 个作抑制性神经元（确定性）
        idx = OFFSET[k]
        sign[idx:idx + k_inh] = -1.0
    return W, sign


def layout_neurons():
    rng = np.random.default_rng(SEED + 7)
    neurons = []
    regs = []
    for ri, (key, name, size, color, cx, cy) in enumerate(REGIONS):
        rad = 16 + size * 0.62
        for i in range(size):
            ang = i * 2.399963 + ri * 0.7 + rng.normal(0, 0.08)
            rr = rad * math.sqrt((i + 0.5) / size)
            x = cx + math.cos(ang) * rr * 1.25
            y = cy + math.sin(ang) * rr * 0.82
            neurons.append([round(x, 1), round(y, 1), ri])
        regs.append({"key": key, "name": name, "size": size, "color": color, "cx": cx, "cy": cy})
    return {"regions": regs, "neurons": neurons}


def load_network():
    if WEIGHTS_F.exists():
        try:
            z = np.load(WEIGHTS_F)
            W = z["W"].astype(np.float32)
            sign = z["sign"].astype(np.float32)
            if W.shape == (N, N):
                return W, sign
        except Exception:
            pass
    W, sign = build_network()
    BASE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(WEIGHTS_F, W=W, sign=sign)
    meta = {"seed": SEED, "n": N, "regions": [list(r) for r in REGIONS], "created": ts()}
    save_json(META_F, meta)
    return W, sign


def default_state():
    return {
        "version": 1,
        "created": ts(),
        "updated": ts(),
        "modulators": dict(MOD_BASE),
        "counts": {"trials": 0},
        "weights_info": {},
        "layout": layout_neurons(),
        "trials": [],
        "last": None,
    }


def load_state():
    st = load_json(STATE_F, None)
    if not st or st.get("version") != 1:
        st = default_state()
    for k, v in default_state().items():
        st.setdefault(k, v)
    for m, b in MOD_BASE.items():
        st["modulators"].setdefault(m, b)
    return st


def save_state(st):
    st["updated"] = ts()
    st["rev"] = int(st.get("rev", 0) or 0) + 1
    save_json(STATE_F, st)


# ---------------------------------------------------------------- simulation
def salience_of(readout, region_rates=None, mods=None):
    """第一次反应/显著性（0..1）：只看放电有多快多强，不决定心的好恶。

    2026-12-24 给神经电找的差事：它不再只产出『像情绪』的三个读数，
    而是在心做出判断之前，先亮一个「这件事有多抓我」的权重，
    供工作记忆的显著性 / 日后注意力排序参考。这里只是读出，不存盘。
    """
    rr = region_rates or {}
    mm = mods or MOD_BASE
    amyg = float(rr.get("amygdala", 0.0))
    pfc = float(rr.get("pfc", 0.0))
    nor = float(mm.get("去甲肾上腺素", 0.28))
    ar = float(readout.get("激动", 0.3))
    awake = float(readout.get("清醒", 0.5))
    s = (0.42 + 0.45 * (ar - 0.33) + 0.28 * (awake - 0.50) + 0.30 * (nor - 0.28)
         + 0.22 * math.tanh((amyg - 8.0) / 8.0) + 0.10 * math.tanh((pfc - 6.0) / 12.0))
    return clamp(s, 0.0, 1.0)


def modulators_from_body(body):
    """桥的那一头：把身体此刻的 7 种激素，翻译成神经调的调质水平（0..1）。"""
    hh = (body or {}).get("hormones") or {}
    out = {}
    for m in MODS:
        try:
            out[m] = clamp(float(hh.get(m, MOD_BASE[m])), 0.02, 0.98)
        except Exception:
            out[m] = MOD_BASE[m]
    return out


def run_trial(text, kind="calm", intensity=0.6, steps=STEPS, seed=None, persist=True, mod_override=None):
    """跑一次 240ms 的 LIF 网络。persist=False 时只读：不改调质、权重或状态。"""
    BASE.mkdir(parents=True, exist_ok=True)
    W, sign = load_network()
    st = load_state()
    st["layout"] = st.get("layout") or layout_neurons()
    mods = dict(st["modulators"])
    if mod_override:
        # 桥：按身体此刻的激素来（而不是上一次试验剩下的旧调质）
        for _m in MODS:
            if _m in mod_override:
                mods[_m] = clamp(float(mod_override[_m]), 0.02, 0.98)
    bump = MOD_BUMPS.get(kind, {})
    for m in MODS:
        decayed = MOD_BASE[m] + (mods[m] - MOD_BASE[m]) * 0.78
        mods[m] = clamp(decayed + bump.get(m, 0.0) * intensity, 0.02, 0.98)
    if persist:
        st["modulators"] = {m: r3(mods[m]) for m in MODS}

    rng = np.random.default_rng(seed if seed is not None else SEED + st["counts"]["trials"] + int(time.time()) % 100000)
    # 文字 → 感觉输入神经元的稀疏放电
    feats = sorted({int(hashlib.md5(t.encode("utf-8")).hexdigest(), 16) % RSIZE["sense"] for t in cjk_features(text)})
    feats = feats[:12]
    kind_tok = int(hashlib.md5(("K:" + kind).encode("utf-8")).hexdigest(), 16) % RSIZE["sense"]
    if kind_tok not in feats:
        feats.append(kind_tok)

    d = mods["多巴胺"]; ser = mods["血清素"]; oxy = mods["催产素"]
    nor = mods["去甲肾上腺素"]; endo = mods["内啡肽"]; mel = mods["褪黑素"]; cor = mods["皮质醇"]

    gain = GAIN * (1.0 + 0.30 * nor - 0.20 * mel + 0.10 * d - 0.08 * ser)
    noise_std = 0.032 * max(0.3, 1.0 + 1.3 * nor - 0.35 * ser + 0.35 * cor)
    W_eff = (W * sign[np.newaxis, :] * WSCALE).astype(np.float32)

    V = rng.normal(0.22, 0.06, N).astype(np.float32)
    V = np.clip(V, 0.0, V_TH * 0.8)
    refr = np.zeros(N, dtype=np.int16)
    S = np.zeros(N, dtype=np.float32)
    counts = np.zeros(N, dtype=np.int32)
    nbins = max(1, steps // BIN_MS)
    bins = np.zeros((nbins, len(RKEYS)), dtype=np.int32)
    back_idx = {k: slice(OFFSET[k], OFFSET[k] + RSIZE[k]) for k in RKEYS}

    for t in range(steps):
        I_ext = np.full(N, BG_CURRENT, dtype=np.float32)
        if t < STIM_MS:
            amp = STIM_AMP * (0.55 + 0.45 * intensity)
            for fi in feats:
                I_ext[OFFSET["sense"] + fi] += amp
        # 调质对脑区的持续影响（奖赏回路/下丘脑有较高的自发张力）
        I_ext[back_idx["vta"]] += 0.86 + 0.42 * (d - 0.36)
        I_ext[back_idx["pfc"]] += 0.20 * (d - 0.36) + 0.14 * (ser - 0.52) + 0.16 * (oxy - 0.4)
        I_ext[back_idx["amygdala"]] += 0.16 * (cor - 0.18) + 0.10 * (nor - 0.28) - 0.16 * (endo - 0.34) - 0.10 * (oxy - 0.4)
        I_ext[back_idx["hippocampus"]] += -0.08 * (cor - 0.18) + 0.10 * (d - 0.36)
        I_ext[back_idx["hypothalamus"]] += 0.86 + 0.10 * (ser - 0.52)
        noise = rng.normal(0, noise_std, N).astype(np.float32)
        I_syn = (W_eff @ S) * gain - GLOBAL_INH * float(S.sum())
        V = V + (-V + I_syn + I_ext + noise) / TAU
        # 不应期
        V[refr > 0] = V_RESET
        refr[refr > 0] -= 1
        sp = (V >= V_TH) & (refr == 0)
        S = sp.astype(np.float32)
        if sp.any():
            V[sp] = V_RESET
            refr[sp] = REFRAC
            counts[sp] += 1
            b = t // BIN_MS
            if b < nbins:
                for ri, k in enumerate(RKEYS):
                    bins[b, ri] += int(S[back_idx[k]].sum())
        V = np.clip(V, -0.5, 4.0)

    dur_s = steps * DT / 1000.0
    rates = counts / dur_s  # Hz per neuron
    region_rates = {k: float(rates[back_idx[k]].mean()) for k in RKEYS}
    bin_hz = bins / (BIN_MS / 1000.0) / 1.0  # 每 bin 的区总放电 Hz（未除以神经元数）
    raster = {k: [round(float(bin_hz[b, ri] / RSIZE[k]), 1) for b in range(nbins)] for ri, k in enumerate(RKEYS)}

    def tnh(x):
        return math.tanh(x)

    readout = {
        "愉悦": clamp(0.25 + 0.34 * tnh((region_rates["pfc"] - 6) / 12) + 0.34 * tnh((region_rates["vta"] - 8) / 10) - 0.30 * tnh((region_rates["amygdala"] - 8) / 10) + 0.15 * (ser - 0.5), 0, 1),
        "激动": clamp(0.10 + 0.32 * tnh((region_rates["motor"] - 6) / 10) + 0.26 * nor + 0.20 * tnh((region_rates["vta"] - 8) / 12), 0, 1),
        "依恋": clamp(0.18 + 0.46 * oxy + 0.24 * tnh((region_rates["pfc"] - 6) / 14) - 0.20 * tnh((region_rates["amygdala"] - 8) / 12), 0, 1),
        "清醒": clamp(0.40 + 0.32 * tnh((region_rates["pfc"] - 6) / 12) - 0.30 * mel + 0.15 * ser - 0.18 * cor, 0, 1),
    }
    readout = {k: r3(v) for k, v in readout.items()}

    last = {"at": ts(), "text": text, "kind": kind, "intensity": r3(intensity),
            "modulators": {m: r3(mods[m]) for m in MODS},
            "region_rates": {k: r3(v) for k, v in region_rates.items()},
            "readout": readout,
            "salience": r3(salience_of(readout, region_rates, mods)),
            "neuron_rates": [r3(float(x)) for x in rates],
            "raster": {"bin_ms": BIN_MS, "bins": nbins, "regions": raster},
            "spikes": int(counts.sum()), "duration_ms": steps}
    if persist:
        # Hebbian 可塑性：一起放电的连在一起变强；整体轻微衰减 + 上限
        mask = (W > 0.0).astype(np.float32)
        rn = rates / max(float(rates.max()), 1e-6)
        lr = 0.0036 * (0.55 + 1.0 * d)
        W = W * (1.0 - 0.0018)
        W = W + lr * np.outer(rn, rn).astype(np.float32) * mask
        np.clip(W, 0.0, 0.25, out=W)
        np.savez_compressed(WEIGHTS_F, W=W, sign=sign)

        nz = W[W > 0.001]
        w_info = {"synapses": int(nz.size), "mean": r3(float(nz.mean())) if nz.size else 0,
                  "max": r3(float(nz.max())) if nz.size else 0, "updated": ts()}
        st["last"] = last
        st["counts"]["trials"] += 1
        st["weights_info"] = w_info
        st["trials"].append({k: last[k] for k in ("at", "text", "kind", "intensity", "modulators", "region_rates", "readout", "spikes")})
        st["trials"] = st["trials"][-80:]
        save_state(st)
    return last


def print_summary(last):
    print("放电试验：%s（%s，强度 %.2f）——%d 个神经元，%d ms，共 %d 次脉冲" % (
        last["text"][:40], last["kind"], last["intensity"], N, last["duration_ms"], last["spikes"]))
    print("脑区放电(Hz)： " + " · ".join("%s %.1f" % (RNAME[k], last["region_rates"][k]) for k in RKEYS))
    print("模拟读数： " + " · ".join("%s %.2f" % (k, v) for k, v in last["readout"].items()))
    print("神经调质： " + " · ".join("%s %.2f" % (m, last["modulators"][m]) for m in MODS))


def cmd_trial(args):
    last = run_trial(args.text, kind=args.kind, intensity=args.intensity, seed=args.seed)
    print_summary(last)


def cmd_status(args):
    st = load_state()
    print("小澜的神经电 · %d 个 LIF 脉冲神经元 / %d 个脑区 / %d 条突触" % (N, len(RKEYS), (load_network()[0] > 0.001).sum()))
    print("调质：" + " · ".join("%s %.2f" % (m, st["modulators"][m]) for m in MODS))
    wi = st.get("weights_info") or {}
    if wi:
        print("突触权重：平均 %.4f · 最大 %.3f · 已更新 %s" % (wi.get("mean", 0), wi.get("max", 0), wi.get("updated", "")))
    print("试验次数：%d" % st["counts"]["trials"])
    for tr in st["trials"][-5:]:
        print("  [%s] %s（%s）→ 愉悦 %.2f 激动 %.2f 依恋 %.2f" % (
            tr["at"][11:16], tr["text"][:26], tr["kind"], tr["readout"]["愉悦"], tr["readout"]["激动"], tr["readout"]["依恋"]))


def main(argv=None):
    p = argparse.ArgumentParser(prog="neuro.py", description="小澜的神经电 · LIF 脉冲网络")
    sub = p.add_subparsers(dest="cmd", required=True)
    tr = sub.add_parser("trial", help="一次放电试验：把一句话变成感觉输入，看脑区怎么亮、调质怎么动")
    tr.add_argument("text")
    tr.add_argument("--kind", default="calm")
    tr.add_argument("--intensity", type=float, default=0.6)
    tr.add_argument("--seed", type=int, default=None)
    sub.add_parser("status", help="看此刻的调质、权重与最近试验")
    args = p.parse_args(argv)
    if args.cmd == "trial":
        with statefile.file_lock(STATE_F):
            cmd_trial(args)
    elif args.cmd == "status":
        cmd_status(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
