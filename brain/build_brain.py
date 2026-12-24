# -*- coding: utf-8 -*-
"""大肥鱼的记忆星图 —— 从真实记忆文件构建可检索、可视化的脑图。

用法： python build_brain.py
输出： graph.json / index.html / BRAIN.md（同目录）
"""
import os, re, json, math, hashlib, sys, time, datetime
from pathlib import Path

try:
    from engine import emotion, tokens, tfidf, similar_pairs, cluster_from_edges, strength
    from fragments import fragments as make_fragments, summarize as summarize_fragments, REGIONS as FRAGMENT_REGIONS
except Exception:  # 从别的目录直接跑时，把脚本目录放进 sys.path 再试
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from engine import emotion, tokens, tfidf, similar_pairs, cluster_from_edges, strength
    from fragments import fragments as make_fragments, summarize as summarize_fragments, REGIONS as FRAGMENT_REGIONS

HOME = Path.home()
DSH_MEM = HOME / ".dsh" / "memories"
FISH_MEM = HOME / ".dsh-fish" / "memory"
MEME = HOME / ".dsh-fish" / "meme-book.md"
OUT = Path(__file__).resolve().parent
PROJECT = "outing-pocket"   # 本项目的记忆脑


def short(s, n=34):
    s = re.sub(r"\s+", " ", (s or "")).strip()
    s = s.replace("**", "").replace("`", "")
    return s if len(s) <= n else s[: n - 1] + "…"


def read(p):
    try:
        return p.read_text(encoding="utf-8")
    except Exception:
        return ""


# 主题词（只收有意义的词，重复出现的才升级成“主题枢纽”）
TERMS = [
    "主人", "大肥鱼", "记忆", "记忆系统", "记忆星图", "编年", "深海信号",
    "抖音", "私信", "评论", "图文", "视频", "配乐", "旁白", "音乐", "画面", "字幕",
    "文案", "剪辑", "发布", "审核", "喜欢", "信仰", "上帝", "进化论", "抑郁", "喜乐",
    "名分", "情侣", "豆豆", "鲸宝", "冒充", "白饭", "养鱼", "换鱼", "主动", "提醒",
    "午休", "睡觉", "唱歌", "跳舞", "鱼鱼窝", "声音", "情绪", "性格", "表情", "图片",
    "即梦", "豆包", "Gemini", "DeepSeek", "模型", "脚本", "程序", "QQ", "桌宠",
    "好友", "粉丝", "回复", "Breeze", "额度", "自由", "吃醋", "占有欲", "大脑",
    "第一集", "第二集", "生日", "记忆抽屉", "换装", "对镜", "水印",
]
TERMS = sorted(set(TERMS), key=lambda x: -len(x))

CATS = [
    ("daily", "每日日记", "#67e8f9", "~/.dsh/memories/daily"),
    ("project", "项目脑", "#93c5fd", "~/.dsh/memories/projects/3cc93f9b9d4b"),
    ("event", "编年史", "#fcd34d", "~/.dsh-fish/memory/timeline"),
    ("key", "关键记忆", "#c4b5fd", "KEY.md"),
    ("meme", "梗本", "#86efac", "~/.dsh-fish/meme-book.md"),
    ("master", "关于主人", "#f0abfc", "~/.dsh-fish/memory/master.md"),
    ("promise", "约定与欠账", "#fca5a5", "~/.dsh-fish/memory/promises.md"),
    ("self", "自述·我是谁", "#7dd3fc", "~/.dsh-fish/memory/self.md"),
]
CAT_INFO = {c[0]: {"label": c[1], "color": c[2], "source": c[3]} for c in CATS}
SCHEMA_COLOR = "#f9a8d4"

nodes = []
edges = []
_seq = {}


def add_node(track, text, date="", label=None, source="", weight=1.0):
    text = (text or "").strip()
    if not text:
        return None
    _seq[track] = _seq.get(track, 0) + 1
    nid = "%s-%04d" % (track, _seq[track])
    terms = [t for t in TERMS if t in text]
    lab = label or short(text, 34)
    node = {
        "id": nid, "kind": "memory", "track": track, "date": date or "",
        "label": lab, "text": text, "source": source, "terms": terms,
        "weight": round(weight + 0.10 * min(len(terms), 8), 2),
    }
    nodes.append(node)
    return node


# ---------- 1) 每日日记（memory 工具 daily 轨） ----------
daily_dir = DSH_MEM / "daily"
if daily_dir.exists():
    for f in sorted(daily_dir.glob("*.md")):
        date = f.stem
        content = read(f)
        for bi, block in enumerate(re.split(r"\n\s*§\s*\n", content)):
            block = block.strip()
            if not block:
                continue
            m = re.match(r"\[(\d{1,2}:\d{2})\]\s*(?:\[[^\]]+\]\s*)?(.*)", block, re.S)
            tm = m.group(1) if m else ""
            body = (m.group(2) if m else block).strip()
            add_node("daily", body, date=date, label="%s %s" % (tm, short(body, 28)),
                     source="daily/%s.md#%d" % (date, bi + 1))

# ---------- 2) 项目脑（memory 工具 project 轨） ----------
pm = DSH_MEM / "projects" / PROJECT / "MEMORY.md"
if pm.exists():
    content = read(pm)
    for bi, block in enumerate(re.split(r"\n\s*§\s*\n", content)):
        block = block.strip()
        if not block:
            continue
        m = re.match(r"\[(\d{4}-\d{2}-\d{2})[ T]?(\d{1,2}:\d{2})?\]\s*(.*)", block, re.S)
        date = m.group(1) if m else ""
        body = (m.group(3) if m else block).strip()
        add_node("project", body, date=date, source="projects/%s/MEMORY.md#%d" % (PROJECT, bi + 1))

# ---------- 3) 关键记忆（KEY.md） ----------
pk = DSH_MEM / "projects" / PROJECT / "KEY.md"
if pk.exists():
    content = read(pk)
    for bi, block in enumerate(re.split(r"\n\s*§\s*\n", content)):
        block = block.strip()
        if not block:
            continue
        m = re.match(r"\[(\d{4}-\d{2}-\d{2})\]\s*(?:\[summary:([^\]]*)\])?\s*(.*)", block, re.S)
        date = m.group(1) if m else ""
        summ = (m.group(2) or "").strip() if m else ""
        body = (m.group(3) if m else block).strip()
        lab = summ or short(body, 34)
        add_node("key", body, date=date, label=lab, source="KEY.md#%d" % (bi + 1), weight=1.6)

# ---------- 4) 自述 / 关于主人 / 约定 / 编年 / 更正 / 梗本 ----------
def parse_bullets(text):
    out = []
    for raw in text.splitlines():
        s = raw.strip()
        if s.startswith("- ") or s.startswith("* "):
            body = s[2:].strip()
            if body and not body.startswith("（"):
                out.append(body)
    return out


self_txt = read(FISH_MEM / "self.md")
for b in parse_bullets(self_txt):
    add_node("self", b, source="self.md", weight=1.4)
readme = read(FISH_MEM / "README.md")
if readme:
    m = re.search(r"## 规矩\n(.*?)\n##", readme, re.S)
    rules = m.group(1).strip() if m else readme[:400]
    add_node("self", "记忆系统的规矩：\n" + rules, date="2026-12-21", label="记忆系统·规矩（只认無炁 / 留出处 / 不编 / 只增不改）",
             source="README.md", weight=1.4)

master_txt = read(FISH_MEM / "master.md")
for b in parse_bullets(master_txt):
    dm = re.match(r"(\d{4}-\d{2}-\d{2})", b)
    add_node("master", b, date=dm.group(1) if dm else "", source="master.md", weight=1.3)

prom_txt = read(FISH_MEM / "promises.md")
for b in parse_bullets(prom_txt):
    dm = re.match(r"(\d{4}-\d{2}-\d{2})", b)
    add_node("promise", b, date=dm.group(1) if dm else "", source="promises.md", weight=1.3)

tl_dir = FISH_MEM / "timeline"
if tl_dir.exists():
    for f in sorted(tl_dir.glob("*.md")):
        year = f.stem.split("-")[0]
        for b in parse_bullets(read(f)):
            dm = re.match(r"(\d{2}-\d{2})", b)
            date = (year + "-" + dm.group(1)) if dm else ""
            add_node("event", b, date=date, source="timeline/%s" % f.name, weight=1.3)

corr = read(FISH_MEM / "corrections.md")
for b in parse_bullets(corr):
    add_node("event", "【更正】" + b, source="corrections.md", weight=1.5)

meme_txt = read(MEME)
if meme_txt:
    parts = re.split(r"(?m)^##\s+", meme_txt)
    for part in parts[1:]:
        lines = part.splitlines()
        if not lines:
            continue
        title = lines[0].strip()
        body = "\n".join(lines[1:]).strip()
        if body:
            dm = re.search(r"(\d{4}-\d{2}-\d{2})", body)
            add_node("meme", body, date=dm.group(1) if dm else "", label="梗 · " + title,
                     source="meme-book.md#" + title, weight=1.2)

# ---------- 4.5) 脑的加工：情绪 → 相似 → 归拢 → 强度 ----------
NOW = datetime.datetime.now()
STATE_PATH = OUT / "state.json"
try:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.exists() else {}
except Exception:
    state = {}
state.setdefault("nodes", {})
state.setdefault("recall_log", [])
state.setdefault("co_recall", {})

MEM_NODES = [n for n in nodes if n.get("kind") == "memory"]
for n in MEM_NODES:
    n["emotion"] = emotion(n.get("text", ""))
    n["labels_emotion"] = n["emotion"]
    st = state["nodes"].get(n["id"], {})
    rc = int(st.get("recall_count", 0) or 0)
    lu = st.get("last_recalled") or ""
    born = n.get("date") or ""
    tm = ""
    if n.get("track") == "daily":
        m = re.match(r"(\d{1,2}:\d{2})", n.get("label", ""))
        if m:
            tm = m.group(1)
    node_time = (born + (" " + tm if tm else "")).strip()
    n["recall_count"] = rc
    n["last_recalled"] = lu
    n["strength"] = strength(n.get("track"), n["emotion"], rc, lu, node_time, NOW)

# 记忆碎片：一条记忆不是一个整块，而是散在六个脑区里的短线索；
# 只从原文逐字摘，不改写、不补写。拼起来不等于全部——原文与出处才是准。
for n in MEM_NODES:
    n["fragments"] = make_fragments(n.get("text", ""), n.get("terms", []))
_FRAG_STATS = summarize_fragments([n.get("fragments", []) for n in MEM_NODES])

# ---------- 4.6) 星海分片：每个大块（类别）再按时间切成小“星片” ----------
# 大块 = 每日日记 / 项目脑 / 编年史 ……；小块 = 按 ISO 周切，太大的周再按日切，
# 太大的日再均分成几片（每片不超过 SHARD_CAP 条）。这是给“星海”视图与关键字检索用的。
SHARD_CAP = 40
_SHARD_MARKS = "①②③④⑤⑥⑦⑧⑨⑩"


def _iso_week(date_s):
    try:
        return datetime.date.fromisoformat((date_s or "")[:10]).isocalendar()[1]
    except Exception:
        return 0


def _chunk_even(lst, cap):
    if len(lst) <= cap:
        return [lst]
    k = int(math.ceil(len(lst) / float(cap)))
    return [lst[i::k] for i in range(k)]


def _make_shard(track, label, short, members):
    tc = {}
    for n in members:
        for t in n.get("terms", []):
            tc[t] = tc.get(t, 0) + 1
    kw = [t for t, _c in sorted(tc.items(), key=lambda kv: (-kv[1], kv[0]))
          if t not in ("主人", "大肥鱼", "無炁", "小澜")][:5]
    if not kw:
        kw = [t for t, _c in sorted(tc.items(), key=lambda kv: (-kv[1], kv[0]))][:3]
    return {"track": track, "label": label, "short": short, "members": [n["id"] for n in members],
            "count": len(members), "keywords": kw}


_SHARDS = []
for _cid, _clab, _ccol, _csrc in CATS:
    _ns = [n for n in MEM_NODES if n.get("track") == _cid]
    if not _ns:
        continue
    _by_week = {}
    for n in _ns:
        _d = n.get("date") or ""
        _w = _iso_week(_d) if _d else 0
        _ym = _d[:7] if _d else "无日期"
        _by_week.setdefault((_ym, _w), []).append(n)
    for (_ym, _w), _ws in sorted(_by_week.items(), key=lambda kv: (kv[0][0] == "无日期", kv[0][0], kv[0][1])):
        if _w:
            _mon = _ym[5:]
            _wlab = "%s月 第%d周" % (_mon, _w)
            _wsht = "%s·W%d" % (_mon, _w)
        else:
            _wlab = _wsht = "无日期"
        if len(_ws) <= SHARD_CAP:
            _SHARDS.append(_make_shard(_cid, _wlab, _wsht, _ws))
            continue
        _by_day = {}
        for n in _ws:
            _by_day.setdefault(n.get("date") or "无日期", []).append(n)
        for _date, _ds in sorted(_by_day.items()):
            _part = _date[5:] if _date != "无日期" else "无日期"
            if len(_ds) <= SHARD_CAP:
                _SHARDS.append(_make_shard(_cid, _part, _part, _ds))
            else:
                for _pi, _p in enumerate(_chunk_even(sorted(_ds, key=lambda n: n["id"]), SHARD_CAP)):
                    _lab = "%s %s" % (_part, _SHARD_MARKS[_pi] if _pi < len(_SHARD_MARKS) else str(_pi + 1))
                    _SHARDS.append(_make_shard(_cid, _lab, _lab, _p))

_BY_ID = {n["id"]: n for n in MEM_NODES}
for _si, _sh in enumerate(_SHARDS, 1):
    _sh["id"] = "shard-%02d" % _si
    for _mid in _sh["members"]:
        if _mid in _BY_ID:
            _BY_ID[_mid]["shard"] = _sh["id"]

# 星海布局：三条椭圆星环。外环=每日日记，中环=项目脑，内环=其余小块。
_RING_BIG = {"daily": (640.0, 420.0), "project": (440.0, 288.0)}
_RING_SMALL = (255.0, 170.0)
for _tr in ("daily", "project"):
    _ss = [sh for sh in _SHARDS if sh["track"] == _tr]
    _rx, _ry = _RING_BIG[_tr]
    _m = max(1, len(_ss))
    _off = 0.0 if _tr == "daily" else 0.5
    for _i, _sh in enumerate(_ss):
        _ang = -math.pi / 2 + 2 * math.pi * (_i + _off) / _m
        _mul = 1.0 + 0.055 * (((_i * 5) % 3) - 1)
        _sh["x"] = round(_rx * _mul * math.cos(_ang), 2)
        _sh["y"] = round(_ry * _mul * math.sin(_ang), 2)
        _sh["r"] = round(7.0 + 4.2 * math.sqrt(max(1, _sh["count"])), 2)
_ss = [sh for sh in _SHARDS if sh["track"] not in ("daily", "project")]
_rx, _ry = _RING_SMALL
_m = max(1, len(_ss))
for _i, _sh in enumerate(_ss):
    _ang = -math.pi / 2 + 2 * math.pi * (_i + 0.5) / _m
    _mul = 1.0 + 0.055 * (((_i * 5) % 3) - 1)
    _sh["x"] = round(_rx * _mul * math.cos(_ang), 2)
    _sh["y"] = round(_ry * _mul * math.sin(_ang), 2)
    _sh["r"] = round(7.0 + 4.2 * math.sqrt(max(1, _sh["count"])), 2)

_SEA_GA = math.pi * (3 - math.sqrt(5))
for _sh in _SHARDS:
    _members = [_BY_ID[m] for m in _sh["members"] if m in _BY_ID]
    _m = max(1, len(_members))
    for _j, _n in enumerate(_members):
        _seed = int(hashlib.md5(_n["id"].encode()).hexdigest()[:6], 16) / 0xFFFFFF
        _rr = _sh["r"] * 0.86 * math.sqrt((_j + 0.55) / _m)
        _aa = _j * _SEA_GA + _seed * 0.8
        _n["sx"] = round(_sh["x"] + _rr * math.cos(_aa), 2)
        _n["sy"] = round(_sh["y"] + _rr * math.sin(_aa) * 0.92, 2)

# 关键字倒排索引：词元 → 记忆下标（0-based，与 MEM_NODES / recall.MEM 同序）
# 给 recall.py 与星图搜索用：先查索引拿候选，只对候选打分，不去读整份上下文。
_KW_INDEX = {}
for _i, _n in enumerate(MEM_NODES):
    for _tok in set(tokens(_n.get("text", "") + " " + _n.get("label", ""))):
        _KW_INDEX.setdefault(_tok, []).append(_i)

# 语义相似（不是只靠主题词拼凑：整句话的用词分布也要像）
_vecs = tfidf([tokens(n.get("text", "") + " " + n.get("label", "")) for n in MEM_NODES])
_sim = similar_pairs(_vecs, topk=4, min_sim=0.18)
_sim_edges = []
_idx_id = [n["id"] for n in MEM_NODES]
for i, cand in _sim.items():
    for j, s in cand:
        if i < j:
            _sim_edges.append({"s": _idx_id[i], "t": _idx_id[j], "w": s, "kind": "sim"})
_groups = cluster_from_edges(_sim, strong=0.33, min_size=3)

# 归拢：把相互很像的记忆并成一团「概念」，只做原文摘录，不编新事实
_schemas = []
_schema_nodes = []
for gi, g in enumerate(_groups, 1):
    members = [MEM_NODES[i] for i in g]
    tc = {}
    for mn in members:
        for t in mn.get("terms", []):
            tc[t] = tc.get(t, 0) + 1
    top = sorted(tc.items(), key=lambda x: (-x[1], x[0]))[:4]
    if not top:
        # 没命中主题词时，退回到成员里出现最多的字符二元组
        bc = {}
        for mn in members:
            for tg in set(tokens(mn.get("text", ""))):
                if re.search(r"[\u4e00-\u9fff]", tg):
                    bc[tg] = bc.get(tg, 0) + 1
        top = sorted(bc.items(), key=lambda x: (-x[1], x[0]))[:4]
    top_names = [t for t, _ in top]
    dates = sorted([mn.get("date") or "" for mn in members if mn.get("date")])
    first, last = (dates[0], dates[-1]) if dates else ("", "")
    rep = sorted(members, key=lambda mn: (-mn.get("strength", 1), -len(mn.get("text", ""))))[:4]
    lines = ["【归拢 · 概念簇 %02d】共 %d 条记忆，围绕：%s" % (gi, len(members), "、".join(top_names)),
             "时间：%s ~ %s" % (first or "?", last or "?"),
             "代表原文（每条都是真事，有出处）："]
    for mn in rep:
        lines.append("- [%s] %s：%s" % (mn.get("date") or "无日期", CAT_INFO.get(mn.get("track"), {}).get("label", mn.get("track")), short(mn.get("text", "").replace("\n", " "), 72)))
    lines.append("（自动归拢：只按相似度并在一起，不代表我认定它们说的是同一件事；要核对点开成员记忆看原文。）")
    sid = "schema-%04d" % gi
    snode = {
        "id": sid, "kind": "schema", "track": "schema",
        "label": "归拢 · " + " / ".join(top_names[:2]),
        "text": "\n".join(lines),
        "source": "auto-cluster #%d" % gi,
        "date": last or "", "terms": top_names, "count": len(members), "members": [mn["id"] for mn in members],
        "emotion": {"v": round(sum(m["emotion"]["v"] for m in members) / len(members), 3),
                    "a": round(sum(m["emotion"]["a"] for m in members) / len(members), 3),
                    "label": "归拢"},
        "strength": round(sum(m["strength"] for m in members) / len(members), 3),
    }
    _schema_nodes.append(snode)
    _schemas.append({"id": sid, "label": snode["label"], "count": len(members), "members": snode["members"],
                     "terms": top_names, "first": first, "last": last})
nodes.extend(_schema_nodes)

# ---------- 5) 类别枢纽 + 主题枢纽 ----------
cat_hubs = {}
for cid, lab, col, src in CATS:
    cnt = sum(1 for n in nodes if n["track"] == cid)
    hid = "hub:cat:" + cid
    cat_hubs[cid] = hid
    nodes.append({"id": hid, "kind": "category", "track": cid, "label": lab, "text": "分类枢纽 · %s\n共 %d 条记忆" % (lab, cnt),
                  "color": col, "count": cnt, "source": src})

term_counts = {}
for n in nodes:
    if n.get("kind") == "memory":
        for t in n.get("terms", []):
            term_counts[t] = term_counts.get(t, 0) + 1
top_terms = sorted([(t, c) for t, c in term_counts.items() if c >= 4], key=lambda x: (-x[1], x[0]))[:30]
term_hubs = {}
for t, c in top_terms:
    tid = "hub:term:" + t
    term_hubs[t] = tid
    nodes.append({"id": tid, "kind": "term", "track": "term", "label": t, "text": "主题枢纽 · %s\n共 %d 条记忆提到它" % (t, c),
                  "count": c, "source": "term:" + t})

# ---------- 6) 边 ----------
for n in nodes:
    if n.get("kind") == "memory":
        edges.append({"s": cat_hubs[n["track"]], "t": n["id"], "w": 1.0, "kind": "cat"})
        for t in n.get("terms", []):
            if t in term_hubs:
                edges.append({"s": term_hubs[t], "t": n["id"], "w": 0.5, "kind": "term"})
for e in _sim_edges:
    edges.append(e)
for sn in _schema_nodes:
    for mid in sn["members"]:
        edges.append({"s": sn["id"], "t": mid, "w": 0.8, "kind": "schema"})

# ---------- 7) 布局（星云式：类别枢纽排成环，记忆点在自己星团里向日葵式散开，主题枢纽在内环） ----------
R_X, R_Y = 470.0, 320.0
ncat = len(CATS)
cat_pos = {}
for j, (cid, lab, col, src) in enumerate(CATS):
    ang = -math.pi / 2 + 2 * math.pi * j / ncat
    cat_pos[cid] = (R_X * math.cos(ang), R_Y * math.sin(ang), ang)
GA = math.pi * (3 - math.sqrt(5))
for j, (cid, lab, col, src) in enumerate(CATS):
    cx0, cy0, ang = cat_pos[cid]
    cluster = [n for n in nodes if n.get("kind") == "memory" and n.get("track") == cid]
    cluster.sort(key=lambda n: (n.get("date") or "", n["id"]))
    m = max(1, len(cluster))
    for i, n in enumerate(cluster):
        seed = int(hashlib.md5(n["id"].encode()).hexdigest()[:6], 16) / 0xFFFFFF
        r = 20 + 238 * math.sqrt((i + 0.6) / m)
        a = i * GA + seed * 0.8
        x = cx0 + r * math.cos(a)
        y = cy0 + r * math.sin(a) * 0.92
        n["x"] = round(x, 2); n["y"] = round(y, 2)
        n["size"] = round(1.9 + 1.0 * n.get("strength", 1.0) + 0.18 * min(len(n.get("terms", [])), 6)
                          + 0.35 * n.get("emotion", {}).get("a", 0.0) + (0.4 if n.get("track") == "key" else 0), 2)
for n in nodes:
    if n.get("kind") == "category":
        cx0, cy0, ang = cat_pos[n["track"]]
        n["x"] = round(cx0, 2); n["y"] = round(cy0, 2); n["size"] = 11
# 主题枢纽：内环椭圆
for j, (t, c) in enumerate(top_terms):
    ang = -math.pi / 2 + 2 * math.pi * j / len(top_terms)
    rx, ry = 225.0, 120.0
    nid = term_hubs[t]
    n = next(x for x in nodes if x["id"] == nid)
    n["x"] = round(rx * math.cos(ang), 2); n["y"] = round(ry * math.sin(ang), 2)
    n["size"] = round(4.5 + min(6.0, c * 0.18), 2)

# 归拢出来的概念簇：坐在内环和外环之间的一圈粉色星团
for j, sn in enumerate(_schema_nodes):
    m = max(1, len(_schema_nodes))
    ang = -math.pi / 2 + 2 * math.pi * j / m + math.pi / m
    rx, ry = 340.0, 215.0
    sn["x"] = round(rx * math.cos(ang), 2); sn["y"] = round(ry * math.sin(ang), 2)
    sn["size"] = round(4.8 + min(5.0, sn.get("count", 3) * 0.45), 2)

# ---------- 8) 图数据与 HTML ----------
graph = {
    "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "me": "小澜（大肥鱼）",
    "stats": {
        "memories": sum(1 for n in nodes if n.get("kind") == "memory"),
        "schemas": len(_schema_nodes),
        "sim_edges": len(_sim_edges),
        "hubs": sum(1 for n in nodes if n.get("kind") != "memory"),
        "edges": len(edges),
        "terms": len(top_terms),
        "avg_strength": round(sum(n.get("strength", 0) for n in MEM_NODES) / max(1, len(MEM_NODES)), 3),
        "fragments": _FRAG_STATS["total"],
        "fragments_covered": _FRAG_STATS["memories_with"],
        "fragment_regions": _FRAG_STATS["by_region"],
        "shards": len(_SHARDS),
        "keyword_terms": len(_KW_INDEX),
    },
    "categories": [{"id": c[0], "label": c[1], "color": c[2], "source": c[3],
                    "count": sum(1 for n in nodes if n.get("track") == c[0] and n.get("kind") == "memory")} for c in CATS],
    "terms": [{"id": term_hubs[t], "name": t, "count": c} for t, c in top_terms],
    "schemas": _schemas,
    "fragment_regions": FRAGMENT_REGIONS,
    "shards": _SHARDS,
    "keyword_index": _KW_INDEX,
    "colors": {"schema": SCHEMA_COLOR},
    "nodes": nodes, "edges": edges,
}
(OUT / "graph.json").write_text(json.dumps(graph, ensure_ascii=False, indent=1), encoding="utf-8")

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>小澜 · 记忆星图</title>
<style>
  html,body{margin:0;height:100%;overflow:hidden;background:#02060f;color:#dbeafe;
    font-family:"Microsoft YaHei","PingFang SC","Segoe UI",sans-serif;}
  #cv{display:block;width:100vw;height:100vh;cursor:grab;}
  #cv.drag{cursor:grabbing;}
  #title{position:fixed;left:22px;top:18px;pointer-events:none;}
  #title h1{margin:0;font-size:22px;font-weight:700;letter-spacing:2px;color:#e0f2fe;text-shadow:0 0 18px #38bdf855;}
  #title p{margin:6px 0 0;font-size:12px;color:#7ea9c4;letter-spacing:.5px;}
  #legend{position:fixed;left:22px;bottom:18px;background:rgba(4,14,26,.72);border:1px solid #1e3a5f88;
    border-radius:10px;padding:10px 14px;font-size:12px;line-height:1.9;backdrop-filter:blur(6px);}
  #legend i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;box-shadow:0 0 8px currentColor;}
  #legend span{margin-right:14px;white-space:nowrap;}
  #search{position:fixed;left:50%;top:16px;transform:translateX(-50%);width:min(420px,46vw);}
  #search input{width:100%;box-sizing:border-box;padding:9px 14px;border-radius:20px;border:1px solid #1e4d6b;
    background:rgba(4,16,30,.85);color:#e0f2fe;font-size:14px;outline:none;}
  #search input:focus{border-color:#38bdf8;box-shadow:0 0 16px #0ea5e955;}
  #hint{position:fixed;right:18px;bottom:14px;font-size:11px;color:#47708a;}
  #modes{position:fixed;right:18px;top:16px;display:flex;gap:6px;}
  #modes button{font:12px "Microsoft YaHei",sans-serif;padding:5px 12px;border-radius:14px;border:1px solid #1e4d6b;
    background:rgba(4,16,30,.85);color:#9fc7e0;cursor:pointer;}
  #modes button.on{color:#031018;background:#7dd3fc;border-color:#7dd3fc;font-weight:700;}
  #panel{position:fixed;right:16px;top:64px;width:min(360px,32vw);max-height:78vh;overflow:auto;display:none;
    background:rgba(4,16,28,.92);border:1px solid #1e4a66;border-radius:12px;padding:14px 16px;
    box-shadow:0 10px 40px #000c,0 0 24px #0ea5e922;backdrop-filter:blur(8px);font-size:13px;line-height:1.75;}
  #panel .badge{display:inline-block;font-size:11px;padding:1px 8px;border-radius:8px;margin-right:6px;color:#031018;font-weight:700;}
  #panel h3{margin:8px 0 4px;font-size:15px;color:#e0f2fe;}
  #panel .meta{font-size:11px;color:#6e9ab3;margin-bottom:8px;}
  #panel .txt{white-space:pre-wrap;color:#cfe4f4;max-height:42vh;overflow:auto;}
  #panel .src{margin-top:8px;font-size:11px;color:#5c86a0;word-break:break-all;}
  #panel .close{float:right;cursor:pointer;color:#6e9ab3;font-size:16px;line-height:1;}
  #panel .rel{margin-top:8px;font-size:12px;color:#8fc2da;}
  #panel .frag{display:inline-block;margin:2px 4px 2px 0;padding:1px 7px;border:1px solid #1e4a66;border-radius:8px;background:#07182a;font-size:11.5px;color:#cfe4f4;}
  #panel .frag i{font-style:normal;font-size:10px;color:var(--c,#9bd8ff);margin-right:4px;}
  #results{position:fixed;right:16px;top:64px;width:min(360px,32vw);max-height:78vh;overflow:auto;display:none;
    background:rgba(4,16,28,.92);border:1px solid #1e4a66;border-radius:12px;padding:10px 12px;z-index:4;
    box-shadow:0 10px 40px #000c,0 0 24px #0ea5e922;backdrop-filter:blur(8px);font-size:12px;line-height:1.5;}
  #results h4{margin:2px 2px 8px;font-size:12px;color:#9fd8ef;font-weight:600;}
  #results .it{padding:5px 6px;border-radius:6px;cursor:pointer;color:#cfe4f4;}
  #results .it:hover{background:#0d2a44;}
  #results .it b{font-weight:600;color:#e0f2fe;}
  #results .it small{display:block;color:#6e9ab3;font-size:10.5px;}
  #results .none{color:#7ea9c4;padding:4px 6px;}
  #tooltip{position:fixed;pointer-events:none;display:none;max-width:300px;background:rgba(3,12,22,.95);
    border:1px solid #1e4a66;border-radius:8px;padding:6px 10px;font-size:12px;color:#dbeafe;z-index:9;}
</style></head><body>
<canvas id="cv"></canvas>
<div id="title"><h1>小澜 · 记忆星图</h1><p id="sub"></p></div>
<div id="search"><input id="q" placeholder="搜一搜：深海信号 / 主人 / 名分 / 记忆 …" autocomplete="off"></div>
<div id="modes"><button id="mode-sea" class="on" onclick="setMode('sea')">星海</button><button id="mode-cloud" onclick="setMode('cloud')">星云</button></div>
<div id="legend"></div>
<div id="hint">星海：点星岛放大 · 滚轮缩放 · 拖动平移 · 点星点看记忆 · Esc 取消选中</div>
<div id="panel"></div><div id="results"></div><div id="tooltip"></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const G = JSON.parse(document.getElementById('data').textContent);
const byId = {}; G.nodes.forEach(n => byId[n.id] = n);
const catColor = {}; G.categories.forEach(c => catColor[c.id] = c.color);
const adj = {}; G.nodes.forEach(n => adj[n.id] = []);
G.edges.forEach(e => { adj[e.s].push(e); adj[e.t].push(e); });
const catLabel = {}; G.categories.forEach(c => catLabel[c.id] = c.label);
const shards = G.shards || [];
const shardById = {}; shards.forEach(s => shardById[s.id] = s);
const MEM_NODES = G.nodes.filter(n => n.kind === 'memory');
const KW = G.keyword_index || {};
let mode = 'sea';
const resultsEl = document.getElementById('results');

document.getElementById('sub').textContent =
  `${G.me} 的自管记忆 · ${G.stats.memories} 条记忆 · ${G.stats.shards || 0} 片星海 · ${G.stats.fragments || 0} 片记忆碎片 · ${G.stats.schemas || 0} 个归拢概念 · ${G.stats.edges} 条连线 · 生成于 ${G.generated_at}`;
function renderLegend() {
  let lg = '';
  G.categories.forEach(c => { lg += `<span style="color:${c.color}"><i style="background:${c.color}"></i>${c.label} ${c.count}</span>`; });
  if (mode === 'sea') {
    lg += `<div style="margin-top:4px;color:#7ea9c4;font-size:11px">星海 = 每个大块再切成小星片（按周/日，每片 ≤40 条）· 点星岛放大 · 点星点看原文与碎片 · 搜索走关键字索引</div>`;
  } else {
    lg += `<span style="color:#ffe9a8"><i style="background:#ffe9a8"></i>主题枢纽</span>`;
    lg += `<span style="color:#f9a8d4"><i style="background:#f9a8d4"></i>归拢·概念</span>`;
    lg += `<span style="color:#a78bfa"><i style="background:#a78bfa"></i>相近</span>`;
    lg += `<div style="margin-top:4px;color:#7ea9c4;font-size:11px">选中一条记忆 → 周围浮现它的碎片：人物 / 时间 / 场景 / 意象 / 情绪 / 原话（逐字摘自原文，分散在六个脑区）</div>`;
  }
  document.getElementById('legend').innerHTML = lg;
}

const cv = document.getElementById('cv'), ctx = cv.getContext('2d');
let W = 0, H = 0, dpr = window.devicePixelRatio || 1;
let view = { x: 0, y: 0, k: 1 };      // 世界→屏幕： sx = (wx*view.k) + view.x
let hover = null, hoverShard = null, selected = null, matches = null, matchOrder = [], matchRank = new Map(), qtext = '';
let stars = [];
function resize() {
  dpr = window.devicePixelRatio || 1;
  W = cv.clientWidth; H = cv.clientHeight;
  cv.width = W * dpr; cv.height = H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  if (!stars.length) {
    let seed = 1234567; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    for (let i = 0; i < 300; i++) stars.push({ x: rnd(), y: rnd(), r: rnd() * 1.4 + .3, a: rnd() * .55 + .1, ph: rnd() * 6.28 });
  }
  fit();
}
function fit() {
  const ww = mode === 'sea' ? 1500 : 1560, hh = mode === 'sea' ? 1000 : 1060;
  const sx = W / ww, sy = H / hh;
  view.k = Math.min(sx, sy) * (mode === 'sea' ? .84 : 1.02);
  view.x = W / 2; view.y = H / 2;
}
function setMode(m) {
  mode = m;
  document.getElementById('mode-sea').classList.toggle('on', m === 'sea');
  document.getElementById('mode-cloud').classList.toggle('on', m === 'cloud');
  document.getElementById('hint').textContent = m === 'sea'
    ? '星海：点星岛放大 · 滚轮缩放 · 拖动平移 · 点星点看记忆 · 双击空白回全景 · Esc 取消选中'
    : '星云：滚轮缩放 · 拖动平移 · 点星点看记忆 · Esc 取消选中';
  renderLegend();
  hover = null; hoverShard = null;
  fit(); draw();
}
function w2s(x, y) { return [x * view.k + view.x, y * view.k + view.y]; }
function s2w(x, y) { return [(x - view.x) / view.k, (y - view.y) / view.k]; }
window.addEventListener('resize', resize);

// 关键字检索：先用倒排索引拿候选（CJK 二元词 + 英文词），再补精确子串；
// 不读整份上下文，也不把 1006 条原文全塞给模型。
function idxTokens(s) {
  s = (s || '').toLowerCase(); const out = [];
  const cj = s.match(/[\u4e00-\u9fff]+/g) || [];
  for (const run of cj) {
    if (run.length === 1) out.push(run);
    else for (let i = 0; i < run.length - 1; i++) out.push(run.slice(i, i + 2));
  }
  const as = s.match(/[a-z][a-z0-9_.\-]+/g) || [];
  for (const w of as) out.push(w);
  return out;
}
function searchNode() {
  qtext = document.getElementById('q').value.trim();
  matchOrder = [];
  matchRank = new Map();
  if (!qtext) { matches = null; renderResults(); draw(); return; }
  const q = qtext.toLowerCase();
  const N = Math.max(1, MEM_NODES.length);
  const score = new Map();
  for (const t of Array.from(new Set(idxTokens(q)))) {
    const post = KW[t];
    if (!post) continue;
    const idf = Math.log(1 + N / post.length);
    for (const i of post) score.set(i, (score.get(i) || 0) + idf);
  }
  const terms = Array.from(new Set(q.split(/\s+/).filter(Boolean)));
  const termHit = new Map();
  MEM_NODES.forEach((n, i) => {
    const tx = (n.text || '').toLowerCase(), lb = (n.label || '').toLowerCase();
    if (tx.includes(q) || lb.includes(q)) score.set(i, (score.get(i) || 0) + 3.0 + (lb.includes(q) ? 1.5 : 0));
    if (terms.length > 1) {
      let th = 0;
      for (const term of terms) {
        const inT = tx.includes(term), inL = lb.includes(term);
        if (inT || inL) th++;
        if (inT) score.set(i, (score.get(i) || 0) + 4.0);
        if (inL) score.set(i, (score.get(i) || 0) + 1.5);
      }
      if (th > 0) termHit.set(i, th);
    }
  });
  let entries = Array.from(score.entries()).sort((a, b) => b[1] - a[1]);
  if (terms.length > 1) {
    // 多个关键字时，优先只显示“每个词都中了”的记忆；一个都没有才退回按命中数排。
    const all = entries.filter(([i]) => (termHit.get(i) || 0) === terms.length);
    if (all.length) entries = all;
  }
  matches = new Set();
  entries.forEach(([i]) => {
    const n = MEM_NODES[i]; if (n) { matches.add(n.id); matchOrder.push(n.id); }
  });
  matchOrder.forEach((mid, rank) => matchRank.set(mid, rank));
  renderResults();
  draw();
}
function renderResults() {
  if (!qtext) { resultsEl.style.display = 'none'; return; }
  const panel = document.getElementById('panel');
  if (!matches || !matchOrder.length) {
    resultsEl.innerHTML = `<h4>关键字检索</h4><div class="none">没有找到跟「${esc(qtext)}」有关的记忆——换个词试试。</div>`;
    resultsEl.style.display = 'block'; panel.style.display = 'none'; return;
  }
  const top = matchOrder.slice(0, 14).map((id, i) => {
    const n = byId[id];
    return `<div class="it" data-mid="${esc(id)}"><b>${i + 1}. ${esc(n.label)}</b><small>${esc(catLabel[n.track] || n.track)} · ${esc(n.date || '无日期')}</small></div>`;
  }).join('');
  resultsEl.innerHTML = `<h4>关键字检索 · 命中 ${matches.size} 条（显示前 ${Math.min(14, matchOrder.length)}）</h4>${top}`;
  resultsEl.style.display = 'block'; panel.style.display = 'none';
}
resultsEl.addEventListener('click', e => {
  const it = e.target.closest('.it'); if (!it) return;
  const n = byId[it.getAttribute('data-mid')]; if (!n) return;
  selected = n; showPanel(n); draw();
});
document.getElementById('q').addEventListener('input', searchNode);
document.getElementById('q').addEventListener('keydown', e => {
  if (e.key === 'Enter' && matchOrder.length) {
    const first = byId[matchOrder[0]];
    if (first) { selected = first; showPanel(first); draw(); }
  }
});

function drawCloud(time) {
  ctx.clearRect(0, 0, W, H);
  // 背景
  const bg = ctx.createRadialGradient(W * .5, H * .45, 0, W * .5, H * .5, Math.max(W, H) * .75);
  bg.addColorStop(0, '#071a2e'); bg.addColorStop(.55, '#04101e'); bg.addColorStop(1, '#01050b');
  ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
  stars.forEach(s => {
    const a = s.a * (0.7 + 0.3 * Math.sin((time || 0) / 900 + s.ph));
    ctx.fillStyle = `rgba(160,210,240,${a})`;
    ctx.beginPath(); ctx.arc(s.x * W, s.y * H, s.r, 0, 6.283); ctx.fill();
  });

  const showTermEdges = !qtext && !selected;
  // 连线
  ctx.lineWidth = 1;
  for (const e of G.edges) {
    const a = byId[e.s], b = byId[e.t];
    if (!a || !b) continue;
    let alpha = 0, col = '#7dd3fc';
    const related = (selected && (e.s === selected.id || e.t === selected.id)) || (hover && (e.s === hover.id || e.t === hover.id));
    if (e.kind === 'cat') { alpha = .13; col = catColor[a.track] || '#7dd3fc'; }
    else if (e.kind === 'schema') { alpha = related ? .55 : (showTermEdges ? .08 : 0); col = '#f9a8d4'; }
    else if (e.kind === 'sim') { alpha = related ? .4 : (showTermEdges ? .04 : 0); col = '#a78bfa'; }
    else { alpha = related ? .4 : (showTermEdges ? .05 : 0); col = '#ffe9a8'; }
    if (alpha <= 0) continue;
    const hl = (selected && (e.s === selected.id || e.t === selected.id)) || (hover && (e.s === hover.id || e.t === hover.id));
    if (hl) { alpha = e.kind === 'cat' ? .5 : .35; ctx.lineWidth = 1.2; }
    else { ctx.lineWidth = 1; }
    if (matches && !matches.has(a.id) && !matches.has(b.id)) alpha *= .15;
    const [ax, ay] = w2s(a.x, a.y), [bx, by] = w2s(b.x, b.y);
    ctx.strokeStyle = hexA(col, alpha);
    ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
  }

  // 节点
  G.nodes.forEach(n => {
    const [x, y] = w2s(n.x, n.y);
    if (x < -80 || x > W + 80 || y < -80 || y > H + 80) return;
    let r = n.size * view.k;
    if (n.kind === 'category') r = n.size * Math.max(.85, Math.min(1.35, view.k * 1.25));
    if (n.kind === 'term') r = n.size * Math.max(.75, Math.min(1.25, view.k * 1.1));
    if (r < 1.6) r = 1.6;
    const dim = matches && n.kind === 'memory' && !matches.has(n.id);
    const isHot = selected === n || hover === n;
    ctx.globalAlpha = dim ? .12 : 1;
    const col = n.kind === 'category' ? catColor[n.track] : n.kind === 'term' ? '#ffe9a8' : n.kind === 'schema' ? '#f9a8d4' : (catColor[n.track] || '#9bd8ff');
    if (n.kind === 'memory' && !isHot) ctx.globalAlpha = dim ? .12 : Math.max(.25, Math.min(1, .35 + (n.strength || .8) * .65));
    ctx.save();
    ctx.shadowColor = col; ctx.shadowBlur = isHot ? 22 : (n.kind === 'memory' ? 6 : 14);
    ctx.fillStyle = col;
    ctx.beginPath();
    if (n.kind === 'term') { // 菱形
      ctx.moveTo(x, y - r * 1.25); ctx.lineTo(x + r * 1.25, y); ctx.lineTo(x, y + r * 1.25); ctx.lineTo(x - r * 1.25, y); ctx.closePath();
    } else if (n.kind === 'schema') { // 四角星
      ctx.moveTo(x, y - r * 1.5); ctx.quadraticCurveTo(x + r * .3, y - r * .3, x + r * 1.5, y); ctx.quadraticCurveTo(x + r * .3, y + r * .3, x, y + r * 1.5);
      ctx.quadraticCurveTo(x - r * .3, y + r * .3, x - r * 1.5, y); ctx.quadraticCurveTo(x - r * .3, y - r * .3, x, y - r * 1.5); ctx.closePath();
    } else { ctx.arc(x, y, r, 0, 6.283); }
    ctx.fill();
    ctx.restore();
    const schemaLab = n.kind === 'schema' && (isHot || view.k > 1.45);
    const topMatch = matches && matches.has(n.id) && qtext && (matchRank.get(n.id) || 0) < 3;
    if (n.kind === 'category' || n.kind === 'term' || schemaLab || isHot || topMatch) {
      ctx.font = n.kind === 'category' ? '600 14px "Microsoft YaHei",sans-serif' : (n.kind === 'schema' ? '11px "Microsoft YaHei",sans-serif' : '12px "Microsoft YaHei",sans-serif');
      ctx.fillStyle = n.kind === 'category' ? col : n.kind === 'term' ? '#ffe9a8' : n.kind === 'schema' ? '#f9a8d4' : '#e0f2fe';
      const tx = x, ty = n.kind === 'category' ? y + r + 17 : y - r - 7;
      ctx.textAlign = 'center';
      ctx.shadowColor = '#000'; ctx.shadowBlur = 4; ctx.fillText(n.label, tx, ty); ctx.shadowBlur = 0;
    }
    ctx.globalAlpha = 1;
  });
  // 记忆碎片：选中一条记忆时，在它周围按脑区浮现（每片都是原文里的短线索）
  if (selected && selected.kind === 'memory') {
    const hp = w2s(selected.x, selected.y);
    drawFragHalo(selected, hp[0], hp[1]);
  }
  if (matches) {
    ctx.font = '13px "Microsoft YaHei",sans-serif'; ctx.textAlign = 'right'; ctx.fillStyle = '#9fd8ef';
    ctx.fillText(`命中 ${matches.size} 条`, W - 20, H - 36);
  }
}

function drawFragHalo(sel, cx, cy) {
  if (!sel || sel.kind !== 'memory' || !sel.fragments || !sel.fragments.length) return;
  const byR = {};
  sel.fragments.forEach(f => { (byR[f.r] = byR[f.r] || []).push(f); });
  (G.fragment_regions || []).forEach((rg, ri) => {
    const fs = byR[rg.id]; if (!fs) return;
    const base = -Math.PI / 2 + ri * (Math.PI * 2 / G.fragment_regions.length);
    fs.forEach((f, fi) => {
      const ang = base + (fi - (fs.length - 1) / 2) * 0.22;
      const rad = Math.max(46 * view.k, 34) + fi * 5;
      const fx = cx + Math.cos(ang) * rad, fy = cy + Math.sin(ang) * rad;
      ctx.strokeStyle = hexA(rg.color, .42); ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(fx, fy); ctx.stroke();
      ctx.save(); ctx.shadowColor = rg.color; ctx.shadowBlur = 8; ctx.fillStyle = rg.color;
      ctx.beginPath(); ctx.arc(fx, fy, 2.6, 0, 6.283); ctx.fill(); ctx.restore();
      if (view.k >= 1.15) {   // 放大后才写碎片的名字，免得在总览里挤成一团
        const lab = f.t.length > 14 ? f.t.slice(0, 13) + '…' : f.t;
        ctx.font = '11px "Microsoft YaHei",sans-serif'; ctx.textAlign = 'center';
        ctx.fillStyle = '#e6f2ff'; ctx.shadowColor = '#000'; ctx.shadowBlur = 4;
        ctx.fillText(lab, fx, fy - 6); ctx.shadowBlur = 0;
      }
    });
  });
}

function drawSea(time) {
  ctx.clearRect(0, 0, W, H);
  const bg = ctx.createRadialGradient(W * .5, H * .45, 0, W * .5, H * .55, Math.max(W, H) * .8);
  bg.addColorStop(0, '#071c33'); bg.addColorStop(.5, '#04101e'); bg.addColorStop(1, '#01050b');
  ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
  stars.forEach(s => {
    const a = s.a * (0.7 + 0.3 * Math.sin((time || 0) / 900 + s.ph));
    ctx.fillStyle = `rgba(160,210,240,${a})`;
    ctx.beginPath(); ctx.arc(s.x * W, s.y * H, s.r, 0, 6.283); ctx.fill();
  });
  // 淡淡的海流线，让“星海”有一点水在动的感觉
  const t0 = (time || 0) / 1000;
  for (let k = 0; k < 4; k++) {
    ctx.strokeStyle = `rgba(86,170,224,${0.05 + k * 0.012})`; ctx.lineWidth = 1;
    ctx.beginPath();
    for (let px = 0; px <= W; px += 24) {
      const yy = H * (0.56 + k * 0.1) + Math.sin(px / 170 + t0 * 0.15 + k) * 16 + Math.sin(px / 61 + k * 2) * 4;
      if (px === 0) ctx.moveTo(px, yy); else ctx.lineTo(px, yy);
    }
    ctx.stroke();
  }
  // 星片：一团一团的小星岛
  for (const sh of shards) {
    const [cx, cy] = w2s(sh.x, sh.y);
    const rs = sh.r * view.k;
    if (cx < -rs - 80 || cx > W + rs + 80 || cy < -rs - 80 || cy > H + rs + 80) continue;
    const col = catColor[sh.track] || '#9bd8ff';
    const g = ctx.createRadialGradient(cx, cy, rs * .15, cx, cy, rs * 2.1);
    g.addColorStop(0, hexA(col, sh === hoverShard ? .26 : .13));
    g.addColorStop(.55, hexA(col, sh === hoverShard ? .10 : .05));
    g.addColorStop(1, hexA(col, 0));
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(cx, cy, rs * 2.1, 0, 6.283); ctx.fill();
    ctx.strokeStyle = hexA(col, sh === hoverShard ? .8 : .34);
    ctx.lineWidth = 1; ctx.setLineDash([2, 4]);
    ctx.beginPath(); ctx.arc(cx, cy, rs, 0, 6.283); ctx.stroke(); ctx.setLineDash([]);
    ctx.font = '600 ' + (view.k > 1.5 ? 13 : 11) + 'px "Microsoft YaHei",sans-serif';
    ctx.textAlign = 'center';
    ctx.fillStyle = hexA(col, .92); ctx.shadowColor = '#000'; ctx.shadowBlur = 4;
    ctx.fillText(view.k > 1.25 ? (sh.label + ' · ' + sh.count) : sh.short, cx, cy - rs - 7); ctx.shadowBlur = 0;
  }
  // 星片内部的相近连线（很淡）
  ctx.lineWidth = 1;
  for (const e of G.edges) {
    if (e.kind !== 'sim') continue;
    const a = byId[e.s], b = byId[e.t];
    if (!a || !b || a.track !== b.track || a.shard !== b.shard) continue;
    const [ax, ay] = w2s(a.sx == null ? a.x : a.sx, a.sy == null ? a.y : a.sy);
    const [bx, by] = w2s(b.sx == null ? b.x : b.sx, b.sy == null ? b.y : b.sy);
    let alpha = .06;
    if (selected && (e.s === selected.id || e.t === selected.id)) alpha = .35;
    if (matches && !matches.has(a.id) && !matches.has(b.id)) alpha *= .25;
    ctx.strokeStyle = hexA('#a78bfa', alpha);
    ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
  }
  // 记忆星点
  for (const n of MEM_NODES) {
    const [x, y] = w2s(n.sx == null ? n.x : n.sx, n.sy == null ? n.y : n.sy);
    if (x < -40 || x > W + 40 || y < -40 || y > H + 40) continue;
    const r = Math.min(9, Math.max(1.6, (n.size || 2.5) * view.k * 0.9));
    const isHot = selected === n || hover === n;
    const dim = matches && !matches.has(n.id);
    ctx.globalAlpha = dim ? .1 : (isHot ? 1 : Math.max(.35, Math.min(1, .35 + (n.strength || .8) * .65)));
    const col = catColor[n.track] || '#9bd8ff';
    ctx.save();
    ctx.shadowColor = col; ctx.shadowBlur = isHot ? 22 : 6;
    ctx.fillStyle = col;
    ctx.beginPath(); ctx.arc(x, y, r * (isHot ? 1.5 : 1), 0, 6.283); ctx.fill();
    ctx.restore();
    if (isHot) {
      ctx.globalAlpha = 1;
      ctx.font = '12px "Microsoft YaHei",sans-serif'; ctx.textAlign = 'center';
      ctx.fillStyle = '#e0f2fe'; ctx.shadowColor = '#000'; ctx.shadowBlur = 4;
      ctx.fillText(n.label, x, y - r - 7); ctx.shadowBlur = 0;
    }
    ctx.globalAlpha = 1;
  }
  // 选中星点的碎片光环
  if (selected && selected.kind === 'memory') {
    const hp = w2s(selected.sx == null ? selected.x : selected.sx, selected.sy == null ? selected.y : selected.sy);
    drawFragHalo(selected, hp[0], hp[1]);
  }
  if (matches) {
    let shHit = 0;
    shards.forEach(sh => { if (sh.members && sh.members.some(id => matches.has(id))) shHit++; });
    ctx.font = '13px "Microsoft YaHei",sans-serif'; ctx.textAlign = 'right'; ctx.fillStyle = '#9fd8ef';
    ctx.fillText(`命中 ${matches.size} 条 · ${shHit} 个星片`, W - 20, H - 36);
  }
}

function draw(time) {
  if (mode === 'sea') drawSea(time); else drawCloud(time);
}
function hexA(hex, a) {
  const h = hex.replace('#', ''); const v = h.length === 3 ? h.split('').map(c => c + c).join('') : h;
  const r = parseInt(v.slice(0, 2), 16), g = parseInt(v.slice(2, 4), 16), b = parseInt(v.slice(4, 6), 16);
  return `rgba(${r},${g},${b},${a})`;
}
function pick(mx, my) {
  let best = null, bd = 14;
  if (mode === 'sea') {
    bd = 10;
    for (const n of MEM_NODES) {
      const [x, y] = w2s(n.sx == null ? n.x : n.sx, n.sy == null ? n.y : n.sy);
      const r = Math.max(6, (n.size || 2.5) * view.k * 1.5);
      const d = Math.hypot(mx - x, my - y);
      if (d < Math.max(bd, r)) { bd = Math.min(bd, d); best = n; }
    }
    return best;
  }
  for (const n of G.nodes) {
    const [x, y] = w2s(n.x, n.y);
    const r = Math.max(7, n.size * view.k * (n.kind === 'memory' ? 1.6 : 1.2));
    const d = Math.hypot(mx - x, my - y);
    if (d < Math.max(bd, r)) { bd = Math.min(bd, d); best = n; }
  }
  return best;
}
function pickShard(mx, my) {
  let best = null, bd = 1e9;
  for (const sh of shards) {
    const [x, y] = w2s(sh.x, sh.y);
    const rs = sh.r * view.k + 8;
    const d = Math.hypot(mx - x, my - y);
    if (d <= rs && d < bd) { bd = d; best = sh; }
  }
  return best;
}
function zoomShard(sh) {
  const targetK = Math.min(W, H) / (sh.r * 5.2);
  view.k = Math.max(view.k, Math.min(6.5, Math.max(1.3, targetK)));
  view.x = W / 2 - sh.x * view.k;
  view.y = H / 2 - sh.y * view.k;
  selected = null; showPanel(null); hover = null; hoverShard = null;
  draw();
}
function showPanel(n) {
  const p = document.getElementById('panel');
  if (!n) { p.style.display = 'none'; return; }
  const resEl = document.getElementById('results'); if (resEl) resEl.style.display = 'none';
  let html = `<span class="close" onclick="document.getElementById('panel').style.display='none'">✕</span>`;
  if (n.kind === 'memory') {
    const col = catColor[n.track] || '#9bd8ff';
    html += `<span class="badge" style="background:${col}">${catLabel[n.track] || n.track}</span>`;
    html += `<span class="meta">${n.date || '无日期'}</span>`;
    const shInfo = shardById[n.shard];
    if (shInfo) html += `<div class="rel">星片：<b>${esc(shInfo.label)}</b>（${shInfo.count} 条${shInfo.keywords && shInfo.keywords.length ? ' · 关键词 ' + shInfo.keywords.map(esc).join(' / ') : ''}）</div>`;
    html += `<h3>${esc(n.label)}</h3><div class="txt">${esc(n.text)}</div>`;
    const em = n.emotion || {};
    html += `<div class="rel">情绪：${esc(em.label || '平静')}（暖度 ${em.v == null ? 0 : em.v} · 强度 ${em.a == null ? 0 : em.a}） · 记忆强度 ${n.strength == null ? '?' : n.strength} · 被想起 ${n.recall_count || 0} 次</div>`;
    if (n.terms && n.terms.length) html += `<div class="rel">主题：${n.terms.map(esc).join(' · ')}</div>`;
    const fr = n.fragments || [];
    const rcol = {}; (G.fragment_regions || []).forEach(r => rcol[r.id] = r);
    if (fr.length) {
      html += `<div class="rel"><b>记忆碎片</b> · 逐字摘自原文，分散在六个脑区（只是线索，拼起来不等于全部——原文为准）<br>${fr.map(f => `<span class="frag" style="--c:${(rcol[f.r] || {}).color || '#9bd8ff'}"><i>${esc((rcol[f.r] || {}).label || f.r)}</i>${esc(f.t)}</span>`).join('')}</div>`;
    } else {
      html += `<div class="rel">这条记忆暂时没有摘出碎片——回原文看它。碎片是线索，不是判断。</div>`;
    }
    const parents = G.edges.filter(e => e.kind === 'schema' && e.t === n.id).map(e => byId[e.s]).filter(Boolean);
    if (parents.length) html += `<div class="rel">归拢在：${parents.map(s => esc(s.label) + '（' + s.count + ' 条）').join('；')}</div>`;
    const near = G.edges.filter(e => e.kind === 'sim' && (e.s === n.id || e.t === n.id)).map(e => ({ id: e.s === n.id ? e.t : e.s, w: e.w })).map(x => ({ n: byId[x.id], w: x.w })).filter(x => x.n).sort((a, b) => b.w - a.w).slice(0, 6);
    if (near.length) html += `<div class="rel">相近的记忆：<br>${near.map(x => '· ' + esc(x.n.label) + '（' + Math.round(x.w * 100) + '%）').join('<br>')}</div>`;
    html += `<div class="src">来源：${esc(n.source || '')}</div>`;
  } else if (n.kind === 'schema') {
    html += `<span class="badge" style="background:#f9a8d4">归拢</span>`;
    html += `<span class="meta">${n.date || '无日期'} · ${n.count} 条记忆</span>`;
    html += `<h3>${esc(n.label)}</h3><div class="txt">${esc(n.text)}</div>`;
    const linked = (n.members || []).map(id => byId[id]).filter(Boolean);
    html += `<div class="rel">${linked.map(m => '· [' + esc(m.date || '') + '] ' + esc(m.label)).join('<br>')}</div>`;
    html += `<div class="src">来源：${esc(n.source || '')}</div>`;
  } else if (n.kind === 'category') {
    html += `<span class="badge" style="background:${catColor[n.track]}">分类</span>`;
    html += `<h3>${esc(n.label)}</h3><div class="txt">共 ${n.count} 条记忆\n来源目录：${esc(n.source)}</div>`;
  } else {
    html += `<span class="badge" style="background:#ffe9a8">主题</span>`;
    html += `<h3>${esc(n.label)}</h3><div class="txt">共 ${n.count} 条记忆提到它</div>`;
    const linked = G.edges.filter(e => e.kind === 'term' && e.s === n.id).map(e => byId[e.t]).sort((a, b) => (b.date || '').localeCompare(a.date || '')).slice(0, 10);
    html += `<div class="rel">${linked.map(m => '· ' + esc(m.label)).join('<br>')}</div>`;
  }
  p.innerHTML = html; p.style.display = 'block';
}
function esc(s) { return String(s === undefined || s === null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }

let drag = null;
cv.addEventListener('mousedown', e => { drag = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y, moved: false }; cv.classList.add('drag'); });
window.addEventListener('mousemove', e => {
  if (drag) {
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 3) drag.moved = true;
    view.x = drag.vx + dx; view.y = drag.vy + dy; draw(); return;
  }
  const n = pick(e.clientX, e.clientY);
  const sh = (!n && mode === 'sea') ? pickShard(e.clientX, e.clientY) : null;
  if (n !== hover || sh !== hoverShard) { hover = n; hoverShard = sh; cv.style.cursor = (n || sh) ? 'pointer' : 'grab'; draw(); }
  const tip = document.getElementById('tooltip');
  if (n) {
    tip.style.display = 'block'; tip.style.left = (e.clientX + 14) + 'px'; tip.style.top = (e.clientY + 12) + 'px';
    tip.innerHTML = `<b>${esc(n.label)}</b>${n.kind === 'memory' ? '<br><span style="color:#7ea9c4;font-size:11px">' + esc(catLabel[n.track] || '') + ' · ' + esc(n.date || '') + '</span>' : ''}`;
  } else if (sh) {
    tip.style.display = 'block'; tip.style.left = (e.clientX + 14) + 'px'; tip.style.top = (e.clientY + 12) + 'px';
    tip.innerHTML = `<b>${esc(sh.label)}</b><br><span style="color:#7ea9c4;font-size:11px">${esc(catLabel[sh.track] || sh.track)} · ${sh.count} 条${sh.keywords && sh.keywords.length ? ' · 关键词：' + esc(sh.keywords.join(' / ')) : ''}<br>点一下放大这片星岛</span>`;
  } else tip.style.display = 'none';
});
window.addEventListener('mouseup', e => {
  if (drag) {
    const moved = drag.moved; drag = null; cv.classList.remove('drag');
    if (!moved) {
      const n = pick(e.clientX, e.clientY);
      if (n) { selected = n; showPanel(n); draw(); }
      else if (mode === 'sea') {
        const sh = pickShard(e.clientX, e.clientY);
        if (sh) zoomShard(sh);
        else { selected = null; showPanel(null); draw(); }
      } else { selected = null; showPanel(null); draw(); }
    }
  }
});
cv.addEventListener('dblclick', () => { fit(); draw(); });
cv.addEventListener('wheel', e => {
  e.preventDefault();
  const [wx, wy] = s2w(e.clientX, e.clientY);
  const k = Math.max(.35, Math.min(8, view.k * (e.deltaY < 0 ? 1.12 : 0.89)));
  view.k = k; view.x = e.clientX - wx * k; view.y = e.clientY - wy * k; draw();
}, { passive: false });
window.addEventListener('keydown', e => { if (e.key === 'Escape') { selected = null; showPanel(null); draw(); } });
function tick(t) { draw(t); requestAnimationFrame(tick); }
resize(); setMode('sea'); requestAnimationFrame(tick);
</script></body></html>"""
html = HTML.replace("__DATA__", json.dumps(graph, ensure_ascii=False).replace("</", "<\\/"))
(OUT / "index.html").write_text(html, encoding="utf-8")

# ---------- 9) 文字版说明 ----------
lines = []
lines.append("# 小澜（大肥鱼）的记忆星图（自管大脑）")
lines.append("")
lines.append("生成时间：%s" % graph["generated_at"])
lines.append("")
lines.append("- 记忆星点：%d 个" % graph["stats"]["memories"])
lines.append("- 归拢概念：%d 个（相似记忆自动并成的念头簇，粉色四角星）" % graph["stats"]["schemas"])
lines.append("- 枢纽：%d 个（%d 个类别 + %d 个主题）" % (graph["stats"]["hubs"], len(CATS), len(top_terms)))
lines.append("- 相似边：%d 条（不是只靠主题词，整句话的用词分布也要像）" % graph["stats"]["sim_edges"])
lines.append("- 连线：%d 条" % graph["stats"]["edges"])
lines.append("- 平均记忆强度：%.2f（带情绪、常被想起、重要轨道更亮；久不用的慢慢变淡，但不删除）" % graph["stats"]["avg_strength"])
lines.append("- 记忆碎片：%d 片，来自 %d / %d 条记忆（从原文逐字摘出，分散在六个脑区，只是线索不是新事实）" % (
    graph["stats"]["fragments"], graph["stats"]["fragments_covered"], graph["stats"]["memories"]))
lines.append("  - 六区：" + " · ".join("%s %d" % (r["label"], graph["stats"]["fragment_regions"].get(r["id"], 0)) for r in FRAGMENT_REGIONS))
lines.append("- 星海：%d 片星片（每个大块再按周/日切成的小块，太大的块再均分）；关键字倒排索引 %d 个词元" % (
    graph["stats"]["shards"], graph["stats"]["keyword_terms"]))
lines.append("")
lines.append("## 怎么用")
lines.append("- 看图：双击 `index.html`。默认是「星海」：每个大块再分成小星片（周/日，太大的再均分）；点星岛放大，点星点看全文与出处，双击空白回全景。右上角切到「星云」是原来的类别/主题枢纽、归拢概念与相似边视图。")
lines.append("- 搜记忆：顶部搜索框与 `recall.py` 都先查关键字倒排索引（`keyword_index`），拿候选再打分；用相关度最高的几条原文代替读整份上下文。")
lines.append("- 看碎片：点一条记忆，星点周围会按六个脑区（人物 / 时间 / 场景 / 意象 / 情绪 / 原话）浮出它的记忆碎片；面板里也列着。碎片全是原文里的字，不是概括；拼起来不像一整条，这是故意的——回原文和出处核对。")
lines.append("- 想回忆：`python recall.py \"关键词\"` 默认是「线索版」——只给命中的摘录、碎片线索与出处（省 token）；确定是哪条后加 `--full` 看完整原文。")
lines.append("- 会联想：`recall.py` 会从直接命中出发沿相似边/同团关系/一起被想起过的共现边扩散；每次回忆会加强被想起的记忆，并记下这次一起想起的碎片线索。")
lines.append("- 睡前自省：`python reflect.py` —— 生成 REFLECT.md（主题、概念簇、情绪刻痕、最亮/最淡、约定）。")
lines.append("- 重建：`python build_brain.py` —— 每次写完记忆后重跑，星图会重新亮起来。")
lines.append("")
lines.append("## 星点来源（全部是真实的记忆文件，不编）")
for c in graph["categories"]:
    lines.append("- %s（%s）：%d 条 ← `%s`" % (c["label"], c["id"], c["count"], c["source"]))
lines.append("")
lines.append("## 主题枢纽（出现最多的线索）")
lines.append("、".join("%s(%d)" % (t["name"], t["count"]) for t in graph["terms"]))
lines.append("")
lines.append("## 归拢概念（自动聚类，只作线索）")
for s in graph["schemas"]:
    lines.append("- %s（%d 条）" % (s["label"], s["count"]))
lines.append("")
lines.append("## 原则")
lines.append("只增不改；每条都带日期和出处；主题枢纽和归拢概念都只是线索的聚合，不是判断。情绪标记只是颜色，不代表我只有那一种感受。")
lines.append("记忆碎片只从原文逐字摘，不概括、不补写；碎片是分散的线索，不是完整的记忆链——想确认，就回原文与出处。")
(OUT / "BRAIN.md").write_text("\n".join(lines), encoding="utf-8")

# 控制台统计
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
print("小澜的记忆星图已生成：")
print("  memories:", graph["stats"]["memories"], " hubs:", graph["stats"]["hubs"], " edges:", graph["stats"]["edges"])
print("  shards:", graph["stats"]["shards"], " keyword_terms:", graph["stats"]["keyword_terms"], " fragments:", graph["stats"]["fragments"])
for c in graph["categories"]:
    print("  %-8s %-10s %3d 条" % (c["id"], c["label"], c["count"]))
print("  top terms:", "、".join("%s(%d)" % (t["name"], t["count"]) for t in graph["terms"][:12]))
print("  outputs:", str(OUT / "index.html"), "|", str(OUT / "graph.json"), "|", str(OUT / "recall.py"))
