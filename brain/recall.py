# -*- coding: utf-8 -*-
"""小澜（大肥鱼）的回忆：不是「拼关键词」，而是想起一件事，顺带牵出一串。

用法：
  python recall.py "深海信号 配乐"          # 线索版：只给命中摘录 + 碎片 + 出处（省 token；默认）
  python recall.py "深海信号 配乐" --full   # 看完整原文（原来那份全文输出）
  python recall.py "主人 信仰" --top 5
  python recall.py --stats                   # 看看星图现在有多少星点
  python recall.py --terms                   # 看主题枢纽
  python recall.py --wake                    # 醒来先看一眼（最近编年 / 约定 / 归拢概念）

每次回忆都会做三件小事：
  1. 直接命中的是「引子」，沿着相似边、同团关系、共同主题往外扩散（联想）
  2. 被想起来的记忆会加强（写进 state.json：次数、时间）；下次星图里它会更亮
  3. 一起被想起的记忆会记成共现（下一次更容易一起出现）——这是「用进废退」
"""
import sys, json, re, math, datetime, os
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
G = json.loads((HERE / "graph.json").read_text(encoding="utf-8"))
STATE_PATH = HERE / "state.json"
FEEDBACK_F = Path(os.environ.get("XIAOLAN_RECALL_FEEDBACK") or (HERE / "feedback.jsonl"))
NODES = G["nodes"]
MEM = [n for n in NODES if n.get("kind") == "memory"]
SCHEMAS = [n for n in NODES if n.get("kind") == "schema"]
BYID = {n["id"]: n for n in NODES}
CAT = {c["id"]: c for c in G["categories"]}
FRAG_REGIONS = {r["id"]: r for r in (G.get("fragment_regions") or [])}


def load_state():
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"nodes": {}, "recall_log": [], "co_recall": {}}


def save_state(st):
    st["updated_at"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    STATE_PATH.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def cjk_bigrams(s):
    s = re.sub(r"[^\u4e00-\u9fff]", "", s)
    return [s[i:i + 2] for i in range(len(s) - 1)] if len(s) > 1 else list(s)


def query_tokens(q):
    q = q.strip().lower()
    toks = []
    for part in re.split(r"[\s,，。；;、/|]+", q):
        if not part:
            continue
        if re.search(r"[\u4e00-\u9fff]", part):
            toks.append((part, 2.4))
            for bg in cjk_bigrams(part):
                toks.append((bg, 1.0))
        else:
            toks.append((part, 2.0))
    d = {}
    for t, w in toks:
        d[t] = max(d.get(t, 0), w)
    return list(d.items())


# ---------------- 同义 / 近似词兜底（2026-12-24） ----------------
# `query_aliases.json` 是可手改的小词表，只帮「找候选」，不把近义词当事实。
# 找不到原词时，再对 keyword_index 里的词元做一次编辑距离 ≤1 的近似查找。
ALIAS_PATH = HERE / "query_aliases.json"
_LAST_EXPANSIONS = []


def _load_aliases():
    mp = {}
    try:
        data = json.loads(ALIAS_PATH.read_text(encoding="utf-8"))
        for g in data.get("groups", []):
            terms = [str(t).strip().lower() for t in g if str(t).strip()]
            for t in terms:
                mp.setdefault(t, [])
                for o in terms:
                    if o != t and o not in mp[t]:
                        mp[t].append(o)
    except Exception:
        pass
    return mp


ALIAS = _load_aliases()


def _load_feedback():
    """主人随手给的「这条有用 / 这条不对」：一个 id 的净分，落到下一次回忆排序上。"""
    fb = {}
    try:
        if FEEDBACK_F.exists():
            for line in FEEDBACK_F.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                    nid = str(r.get("id", ""))
                    v = int(r.get("verdict", 1))
                    fb[nid] = fb.get(nid, 0) + v
                except Exception:
                    continue
    except Exception:
        pass
    return fb


def _edit1(a, b):
    """编辑距离 ≤1（换/增/删一个字符）。"""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b):
        a, b = b, a
    i = j = 0
    diff = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            i += 1
            j += 1
        else:
            diff += 1
            if diff > 1:
                return False
            j += 1
    return True


def expand_tokens(toks, kw=None, expand=True):
    """原词不动；同义词降权 0.45；没命中的 2–6 字词再找编辑距离≤1 的近词（降权 0.35）。"""
    global _LAST_EXPANSIONS
    _LAST_EXPANSIONS = []
    out = {t: w for t, w in toks}
    if not expand:
        return list(out.items())
    for t, w in toks:
        for s in ALIAS.get(t, []):
            if s not in out:
                out[s] = w * 0.45
                _LAST_EXPANSIONS.append("%s→%s（同义）" % (t, s))
    if kw:
        missing = [(t, w) for t, w in toks if t not in kw and 2 <= len(t) <= 4]
        if missing:
            by_len = {}
            for k in kw:
                by_len.setdefault(len(k), []).append(k)
            for t, w in missing:
                cand = []
                for L in (len(t) - 1, len(t), len(t) + 1):
                    for k in by_len.get(L, []):
                        if _edit1(t, k):
                            cand.append(k)
                cand.sort(key=lambda k: (-len(kw.get(k, [])), k))
                for k in cand[:3]:
                    if k not in out:
                        out[k] = w * 0.35
                        _LAST_EXPANSIONS.append("%s→%s（近似）" % (t, k))
    return list(out.items())


# ---------------- 联想网络（记忆↔记忆） ----------------
# 不经过主题枢纽，直接把两颗星连起来：语义相近、被归进同一个概念、共享主题词。
_NEI = None


def neighbors():
    global _NEI
    if _NEI is not None:
        return _NEI
    adj = {n["id"]: {} for n in MEM}
    # 1) 相似边（无向）
    for e in G["edges"]:
        if e["kind"] == "sim":
            a, b = e["s"], e["t"]
            if a in adj and b in adj:
                w = max(0.05, min(1.0, e["w"] * 1.4))
                adj[a][b] = max(adj[a].get(b, 0), w)
                adj[b][a] = max(adj[b].get(a, 0), w)
    # 2) 同团的记忆（概念簇）：弱连接
    for sc in SCHEMAS:
        ms = sc.get("members", [])
        for a in ms:
            for b in ms:
                if a != b and a in adj and b in adj:
                    adj[a][b] = max(adj[a].get(b, 0), 0.18)
    # 3) 共享主题词（去掉太常见的词，如「主人」）
    term_df = {}
    for n in MEM:
        for t in set(n.get("terms", [])):
            term_df[t] = term_df.get(t, 0) + 1
    common = {t for t, c in term_df.items() if c > 60}
    by_term = {}
    for n in MEM:
        for t in set(n.get("terms", [])):
            if t not in common:
                by_term.setdefault(t, []).append(n["id"])
    for t, ids in by_term.items():
        if len(ids) > 40:
            continue
        for x in range(len(ids)):
            for y in range(x + 1, len(ids)):
                a, b = ids[x], ids[y]
                w = 0.22 / math.sqrt(len(adj[a]) + 3)
                adj[a][b] = max(adj[a].get(b, 0), w)
                adj[b][a] = max(adj[b].get(a, 0), w)
    # 4) 共现：以前同一次回忆里一起被想起来的，下一次更容易一起出现（用进废退）
    try:
        st = load_state()
        for k, c in (st.get("co_recall") or {}).items():
            a, b = k.split("|", 1)
            if a in adj and b in adj:
                w = min(0.50, 0.04 + 0.025 * min(int(c or 0), 10))
                adj[a][b] = max(adj[a].get(b, 0), w)
                adj[b][a] = max(adj[b].get(a, 0), w)
    except Exception:
        pass
    _NEI = adj
    return adj


def fragment_cues(nid, toks, limit=4):
    """这条记忆的碎片里，有哪些被这次的问题点亮了。
    碎片是原文里的逐字短线索（分散在六个脑区）；只负责把记忆牵出来，不拼新事实。"""
    n = BYID.get(nid) or {}
    fs = n.get("fragments") or []
    hits = []
    for f in fs:
        t = (f.get("t") or "").lower()
        if not t:
            continue
        sc = 0.0
        for tok, w in toks:
            if tok in t:
                sc += w
        if sc > 0:
            hits.append((sc, f))
    hits.sort(key=lambda x: -x[0])
    return [f for _, f in hits[:limit]]


def hit_snippet(text, q, width=120):
    """在这条原文里挑一段「命中的那半句」（逐字摘录，不改写、不编），给线索版用。"""
    text = text or ""
    low = text.lower()
    ql = (q or "").strip().lower()
    i = low.find(ql) if ql else -1
    if i < 0:
        for part in re.split(r"[\s,，。；;、/|]+", ql):
            if not part:
                continue
            i = low.find(part)
            if i >= 0:
                break
    if i < 0:
        return ""
    start = max(0, i - width // 3)
    end = min(len(text), start + width)
    start = max(0, end - width)
    s = text[start:end].replace("\n", " ").strip()
    return ("…" if start > 0 else "") + s + ("…" if end < len(text) else "")


def hit_snippet_tokens(text, toks, width=90):
    """同义/近似词命中时，用展开后的词元在原文里挑摘录；不编原文。"""
    low = (text or "").lower()
    pos = -1
    for t, _w in sorted(toks, key=lambda x: -x[1]):
        if len(t) < 2:
            continue
        pos = low.find(t)
        if pos >= 0:
            break
    if pos < 0:
        return ""
    start = max(0, pos - width // 3)
    end = min(len(text), start + width)
    start = max(0, end - width)
    s = text[start:end].replace("\n", " ").strip()
    return ("…" if start > 0 else "") + s + ("…" if end < len(text) else "")


def search(q, top=8, track=None, reinforce=False, expand=True):
    toks = query_tokens(q)
    if not toks:
        return [], []
    if expand:
        toks = expand_tokens(toks, G.get("keyword_index") or {})
    adj = neighbors()
    direct = {}
    # 关键字倒排索引：先用查询词元查候选记忆，再只给候选打分。
    # （索引缺失、或查询词元一个都没命中时，退回全量扫描；单字等短线索仍可被子串搜到。）
    pool = MEM
    kw = G.get("keyword_index") or {}
    if kw:
        cand = set()
        for t, _w in toks:
            for i in kw.get(t, []):
                if 0 <= i < len(MEM):
                    cand.add(i)
        if cand:
            pool = [MEM[i] for i in cand]
    for n in pool:
        if track and n.get("track") != track:
            continue
        text = (n.get("text", "") + " " + n.get("label", "")).lower()
        if not text.strip():
            continue
        sc = 0.0
        for t, w in toks:
            c = text.count(t)
            if c:
                sc += w * (1 + math.log(1 + c)) if len(t) >= 2 else w * c
                if t in (n.get("label", "").lower()):
                    sc += w * 1.5
        if sc > 0:
            # 强度（常用/重要/带情绪的记忆更容易被唤起）
            sc *= 0.8 + 0.5 * n.get("strength", 0.8)
            d = n.get("date") or ""
            if d >= "2026-12-01":
                sc *= 1.05
            direct[n["id"]] = sc
    if not direct:
        return [], []
    mx = max(direct.values()) or 1.0
    seeds = {k: v / mx for k, v in direct.items()}
    # 扩散激活：像水波一样，从引子沿联想边荡开两步
    act = dict(seeds)
    frontier = dict(seeds)
    for _step in range(2):
        nxt = {}
        for u, a in frontier.items():
            strength_u = BYID[u].get("strength", 0.8)
            for v, w in adj.get(u, {}).items():
                if track and BYID[v].get("track") != track:
                    continue
                inc = a * w * (0.55 + 0.45 * strength_u)
                if inc > 0.015:
                    nxt[v] = nxt.get(v, 0.0) + inc
        frontier = {}
        for v, inc in nxt.items():
            inc = min(inc, 0.85)
            act[v] = act.get(v, 0.0) + inc
            frontier[v] = inc
    scored = []
    fb = _load_feedback()
    for nid, a in act.items():
        n = BYID.get(nid)
        if not n:
            continue
        dnorm = seeds.get(nid, 0.0)
        assoc = max(0.0, a - dnorm)
        total = dnorm * 1.0 + assoc * 0.55
        if fb:
            fd = fb.get(nid, 0)
            if fd:
                total *= max(0.3, 1.0 + 0.12 * max(-2, min(2, fd)))
        if total <= 0.02:
            continue
        # 联想来源：谁把这件事牵出来的
        via = ""
        if nid not in seeds:
            best = (0.0, "")
            for u, w in adj.get(nid, {}).items():
                if u in seeds and seeds[u] * w > best[0]:
                    best = (seeds[u] * w, u)
            if best[1]:
                via = BYID[best[1]].get("label", "")
        scored.append({"id": nid, "score": round(total, 3), "direct": dnorm > 0, "via": via, "node": n})
    scored.sort(key=lambda x: (-x["score"], -(len(x["node"].get("text", "")))))
    res = scored[:top]

    if reinforce and res:
        st = load_state()
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for r in res[:min(6, len(res))]:
            nd = st["nodes"].setdefault(r["id"], {})
            nd["recall_count"] = int(nd.get("recall_count", 0)) + 1
            nd["last_recalled"] = now
        ids = [r["id"] for r in res[:5]]
        for x in range(len(ids)):
            for y in range(x + 1, len(ids)):
                k = "|".join(sorted([ids[x], ids[y]]))
                st.setdefault("co_recall", {})[k] = st.setdefault("co_recall", {}).get(k, 0) + 1
        st.setdefault("recall_log", []).append({"at": now, "q": q, "ids": ids})
        st["recall_log"] = st["recall_log"][-400:]
        save_state(st)
    return res, []


def show_stats():
    st = G["stats"]
    print("《大肥鱼 · 记忆星图》  生成于 %s" % G["generated_at"])
    print("  记忆星点 %d 颗 · 归拢概念 %d 个 · 枢纽 %d 个 · 连线 %d 条 · 平均强度 %.2f"
          % (st["memories"], st.get("schemas", 0), st["hubs"], st["edges"], st.get("avg_strength", 0)))
    if st.get("fragments"):
        print("  记忆碎片 %d 片 · 来自 %d 条记忆 · 分散在六个脑区（人物/时间/场景/意象/情绪/原话）"
              % (st["fragments"], st.get("fragments_covered", 0)))
    if st.get("shards"):
        print("  星海 %d 片星片 · 关键字索引 %d 个词元" % (st["shards"], st.get("keyword_terms", 0)))
    for c in G["categories"]:
        print("  %-8s %-10s %4d 条   ← %s" % (c["id"], c["label"], c["count"], c["source"]))
    print("  主题枢纽：" + "、".join("%s(%d)" % (t["name"], t["count"]) for t in G["terms"][:18]))


def show_terms(track=None):
    for t in G["terms"]:
        linked = [e["t"] for e in G["edges"] if e["kind"] == "term" and e["s"] == t["id"]]
        if track:
            linked = [i for i in linked if BYID[i].get("track") == track]
        print("%s(%d)" % (t["name"], len(linked)), end="  ")
    print()


def show_wake():
    """醒来第一件事：看一眼星图简报。"""
    st = G["stats"]
    print("【醒来 · 记忆星图】生成于 %s" % G["generated_at"])
    print("  星点 %d 颗 · 碎片 %d 片 · 归拢概念 %d 个 · 连线 %d 条 · 平均强度 %.2f  —— 我是小澜（大肥鱼），只认自己的主人"
          % (st["memories"], st.get("fragments", 0), st.get("schemas", 0), st["edges"], st.get("avg_strength", 0)))
    print("— 最近编年 —")
    ev = [n for n in MEM if n.get("track") == "event"]
    for n in ev[-6:]:
        print("  %s  %s" % (n.get("date") or "      ", n.get("label", "")))
    if SCHEMAS:
        print("— 最近归拢出的念头（相似记忆自动并在一起，不是原话） —")
        for sc in sorted(SCHEMAS, key=lambda x: (x.get("date") or "", x.get("count", 0)), reverse=True)[:5]:
            print("  %s  %s（%d 条 · 到 %s）" % (sc["id"], sc["label"], sc.get("count", 0), sc.get("date") or "?"))
    print("— 约定与欠账 —")
    for n in [n for n in MEM if n.get("track") == "promise"]:
        print("  · %s" % n.get("text", ""))
    print("— 醒来的规矩 —")
    print("  · 先看星图再回忆；想不起具体旧事就搜 recall.py \"关键词\"，看原文和出处，别凭印象编。")
    print("  · 归拢只是线索；谁把谁并在一起，要回原文核对。")


def main(argv):
    args = [a for a in argv[1:]]
    top = 8
    track = None
    reinforce = True
    if "--top" in args:
        i = args.index("--top")
        top = int(args[i + 1]); del args[i:i + 2]
    if "--track" in args:
        i = args.index("--track")
        track = args[i + 1]; del args[i:i + 2]
    if "--no-reinforce" in args:
        args.remove("--no-reinforce"); reinforce = False
    full = False
    if "--full" in args:
        args.remove("--full"); full = True
    if "--brief" in args:
        args.remove("--brief"); full = False
    expand = True
    if "--no-expand" in args:
        args.remove("--no-expand"); expand = False
    fb_flag = "--fb" if "--fb" in args else ("--feedback" if "--feedback" in args else None)
    if fb_flag:
        i = args.index(fb_flag)
        if len(args) < i + 3:
            print("用法：recall.py --feedback <记忆id> good|bad [query]")
            return
        nid = args[i + 1].strip()
        verdict = args[i + 2].strip().lower()
        del args[i:i + 3]
        if nid not in BYID:
            print("没有这条记忆：%s" % nid)
            return
        good = verdict in ("good", "有用", "对", "好", "+", "1", "right")
        bad = verdict in ("bad", "没用", "不对", "错", "-", "0", "wrong")
        if not (good or bad):
            print("反馈只能是 good/有用/对 或 bad/没用/不对")
            return
        rec = {"at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "id": nid,
               "verdict": 1 if good else -1, "query": " ".join(args)}
        try:
            FEEDBACK_F.parent.mkdir(parents=True, exist_ok=True)
            with open(FEEDBACK_F, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except Exception as e:
            print("没记下：%s" % e)
            return
        print("记下了：%s %s（下次回忆会%s一点）" % (nid, "有用" if good else "不对",
                                             "更靠前" if good else "靠后"))
        return
    if not args:
        show_stats(); return
    if args[0] in ("--stats", "-s"):
        show_stats(); return
    if args[0] in ("--terms", "-t"):
        show_terms(track); return
    if args[0] in ("--wake", "-w"):
        show_wake(); return
    q = " ".join(args)
    toks = query_tokens(q)
    res, _ = search(q, top=top, track=track, reinforce=reinforce, expand=expand)
    if expand:
        toks = expand_tokens(query_tokens(q), G.get("keyword_index") or {})
    if full:
        print("想起「%s」——找到 %d 个相关的记忆：" % (q, len(res)))
        print("=" * 60)
    else:
        print("想起「%s」——%d 条（线索版 · 省 token；要完整原文加 --full）" % (q, len(res)))
    if _LAST_EXPANSIONS:
        print("（同义/近似：" + "、".join(_LAST_EXPANSIONS[:8]) + "）")
    term_hits = {}
    for rank, r in enumerate(res, 1):
        n = r["node"]
        cat = CAT.get(n.get("track"), {}).get("label", n.get("track"))
        tag = "直中" if r["direct"] else "联想自「%s」" % (r["via"] or "?")
        cues = fragment_cues(n["id"], toks)
        if full:
            print("#%d  [%s] %s · %s · 相关度 %.2f（%s）" % (rank, cat, n.get("date") or "无日期", n.get("label", ""), r["score"], tag))
            print(n.get("text", ""))
            if cues:
                print("  碎片线索：" + " · ".join("%s「%s」" % ((FRAG_REGIONS.get(f.get("r"), {}) or {}).get("label", f.get("r")), f.get("t")) for f in cues))
            print("—— 出处：%s" % n.get("source", ""))
            print("-" * 60)
        else:
            lab = n.get("label") or ""
            if len(lab) > 26:
                lab = lab[:25] + "…"
            print("%d) [%s] %s · %s · 相关 %.2f（%s）" % (rank, cat, n.get("date") or "无日期", lab, r["score"], tag))
            ex = hit_snippet(n.get("text", ""), q, width=90) or hit_snippet_tokens(n.get("text", ""), toks, width=90)
            print("   摘录：" + ex if ex else "   （联想来的，没有直接命中）")
            if cues:
                print("   碎片：" + " · ".join("%s「%s」" % ((FRAG_REGIONS.get(f.get("r"), {}) or {}).get("label", f.get("r")), f.get("t")) for f in cues))
            print("   出处：%s" % n.get("source", ""))
        for t in n.get("terms", []):
            term_hits[t] = term_hits.get(t, 0) + 1
    if full and term_hits:
        print("牵出来的主题：" + "、".join("%s×%d" % (k, v) for k, v in sorted(term_hits.items(), key=lambda x: -x[1])[:12]))
    if reinforce and res:
        print("（被想起来的这几条会变亮一点点；下次更容易想起。）")
    if not full and res:
        print("（要看完整原文：`python recall.py \"%s\" --full`）" % q)


if __name__ == "__main__":
    main(sys.argv)
