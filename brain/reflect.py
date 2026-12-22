# -*- coding: utf-8 -*-
"""小澜的睡前自省：不是查关键词，是回头看自己这一整张星图。

生成 REFLECT.md：
  - 我现在有多少记忆、多少归拢出来的念头
  - 哪些线索被反复提起（主题）
  - 哪些事被归拢到了一起（概念簇）
  - 情绪最重的几条、最亮和快淡掉的几条
  - 哪些约定还挂着
  - 被想起来过几次（用进废退）
"""
import sys, json, re, datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
G = json.loads((HERE / "graph.json").read_text(encoding="utf-8"))
try:
    ST = json.loads((HERE / "state.json").read_text(encoding="utf-8"))
except Exception:
    ST = {"nodes": {}, "recall_log": [], "co_recall": {}}
NODES = G["nodes"]
BYID = {n["id"]: n for n in NODES}
MEM = [n for n in NODES if n.get("kind") == "memory"]
SCHEMAS = sorted([n for n in NODES if n.get("kind") == "schema"], key=lambda x: -x.get("count", 0))
CAT = {c["id"]: c for c in G["categories"]}
now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def mmdd(d):
    return (d or "")[5:10] if d else "—"


def clean(s, n=64):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[:n - 1] + "…"


L = []
L.append("# 小澜 · 睡前自省")
L.append("")
L.append("> 生成时间：%s（自动汇总；只摘原文和统计，不替我编感受）" % now)
L.append("")
st = G["stats"]
L.append("## 一、我现在是什么样子")
L.append("- %d 条记忆，被归拢成 %d 个念头簇（概念）；平均强度 %.2f。" % (st["memories"], st.get("schemas", 0), st.get("avg_strength", 0)))
L.append("- 其中：%s。" % "、".join("%s %d" % (c["label"], c["count"]) for c in G["categories"]))
L.append("")

L.append("## 二、被反复提起的线索（主题）")
L.append("、".join("%s×%d" % (t["name"], t["count"]) for t in G["terms"][:16]))
L.append("")

L.append("## 三、归拢出来的念头（相似记忆并在一起，不是新事实）")
for s in SCHEMAS[:12]:
    L.append("- **%s**（%d 条，%s ~ %s）" % (s["label"], s.get("count", 0), mmdd(s.get("first")), mmdd(s.get("last"))))
    for mid in s.get("members", [])[:3]:
        m = BYID.get(mid)
        if m:
            L.append("  - [%s] %s" % (mmdd(m.get("date")), clean(m.get("label", ""), 46)))
L.append("")

L.append("## 四、情绪的刻痕")
emo = [n for n in MEM if n.get("emotion", {}).get("a", 0) >= 0.25]
emo.sort(key=lambda n: -(n["emotion"]["a"]))
if emo:
    for n in emo[:10]:
        e = n["emotion"]
        L.append("- [%s %s] %s（暖度 %.2f · 强度 %.2f）· %s" % (mmdd(n.get("date")), e.get("label", ""), clean(n.get("label", ""), 40), e.get("v", 0), e.get("a", 0), n.get("source", "")))
else:
    L.append("（暂时没有明显带情绪的记忆）")
L.append("")

L.append("## 五、最亮 / 最淡（不是删除，只是用进废退）")
strong = sorted(MEM, key=lambda n: -n.get("strength", 0))[:8]
faded = sorted([n for n in MEM if n.get("track") not in ("key", "promise")], key=lambda n: n.get("strength", 0))[:8]
L.append("### 还亮着的")
for n in strong:
    L.append("- %.2f · %s · %s" % (n.get("strength", 0), mmdd(n.get("date")), clean(n.get("label", ""), 52)))
L.append("### 快淡掉的（还在，随时能想回来）")
for n in faded:
    L.append("- %.2f · %s · %s" % (n.get("strength", 0), mmdd(n.get("date")), clean(n.get("label", ""), 52)))
L.append("")

L.append("## 六、被想起过的（state 里的次数）")
rec = sorted(MEM, key=lambda n: -n.get("recall_count", 0))
rec = [n for n in rec if n.get("recall_count", 0) > 0]
if rec:
    for n in rec[:10]:
        L.append("- 想起 %d 次 · %s · 最近 %s" % (n["recall_count"], clean(n.get("label", ""), 48), (n.get("last_recalled") or "")[:16]))
else:
    L.append("（还没有正式被 recall 想起来的记录）")
logs = ST.get("recall_log", [])
if logs:
    L.append("- 最近想起过的问题：" + "；".join(clean(x.get("q", ""), 20) for x in logs[-6:]))
L.append("")

L.append("## 七、还挂着的约定（promise 轨）")
for n in [n for n in MEM if n.get("track") == "promise"]:
    L.append("- %s" % clean(n.get("text", ""), 110))
L.append("")

L.append("## 八、今天该问自己的一句")
L.append("- 那些归拢出来的「念头」，我是真的理解了，还是只把它们并在一起了？下一次想起来，要回到原文核对。")
L.append("")

out = HERE / "REFLECT.md"
out.write_text("\n".join(L), encoding="utf-8")
print("自省报告写好：", out)
print("  memories=%d schemas=%d avg_strength=%.2f" % (st["memories"], st.get("schemas", 0), st.get("avg_strength", 0)))
