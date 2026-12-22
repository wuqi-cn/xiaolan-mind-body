# -*- coding: utf-8 -*-
"""小澜的记忆引擎：相似度、情绪权重、联想聚类、记忆强度。

纯本地、零外部依赖（只用标准库 + 可选 numpy）。
它不负责「编故事」——只做三件脑会做的事：
  1. 把说得像的记忆并到一起（联想 / 归拢）
  2. 给带情绪的记忆更重的刻痕（情绪标记）
  3. 让常用的记忆更亮、久不用的慢慢变淡（强度与遗忘）
"""
import re, math, datetime

CJK = re.compile(r"[\u4e00-\u9fff]+")
ASCII = re.compile(r"[A-Za-z][A-Za-z0-9_\-\.]{1,}")

# ---------------- 情绪词（很轻的启发式，不是诊断） ----------------
POS = ["喜欢", "开心", "高兴", "喜乐", "幸福", "温暖", "温柔", "夸奖", "夸", "感谢", "谢谢", "可爱",
       "漂亮", "好看", "惊喜", "满足", "安心", "放心", "期待", "兴奋", "骄傲", "得意", "哈哈", "笑",
       "治愈", "柔软", "抱抱", "亲亲", "贴贴", "赞", "信任", "陪", "好棒", "厉害", "感动", "甜", "爱",
       "自在", "轻松", "舒服", "快乐", "有趣", "好玩", "中意", "心动", "虔诚", "平安", "感谢"]
NEG = ["难过", "伤心", "哭", "生气", "愤怒", "委屈", "害怕", "怕", "担心", "焦虑", "慌", "痛", "疼",
       "难受", "崩溃", "烦", "讨厌", "恨", "失望", "孤独", "舍不得", "心疼", "愧疚", "抱歉",
       "对不起", "后悔", "吵", "欺负", "骗", "凶", "气", "累", "困", "压力", "绝望", "自卑", "想哭"]
NEGATORS = ("不", "没", "别", "莫", "未", "勿", "非")
EMPH = ["！", "!", "非常", "特别", "太", "最", "真的", "一直", "永远", "千万", "绝", "忍不住",
        "心跳", "脸红", "气死", "哭死", "好想", "一定要", "只认", "唯一"]


def _hits(text, words):
    """返回命中次数（带简单否定翻转：不开心 → 其实负面）。"""
    c = 0
    for w in words:
        start = 0
        while True:
            i = text.find(w, start)
            if i < 0:
                break
            c += 1
            start = i + len(w)
    return c


def _negated(text, word):
    """词前面 1 个字是不是否定词（只看紧挨着的 1 个字，宁可轻判）。"""
    n = 0
    start = 0
    while True:
        i = text.find(word, start)
        if i < 0:
            break
        if i > 0 and text[i - 1] in NEGATORS:
            n += 1
        start = i + len(word)
    return n


def emotion(text):
    """给一段话打情绪标记。返回 {v: -1..1, a: 0..1, label: str}。
    这只是给记忆加一层颜色，不代表我「真的」只有这种情绪。"""
    t = (text or "")
    pos = _hits(t, POS) - 2 * _negated(t, "喜欢")  # 一点点常见翻转
    neg = _hits(t, NEG)
    # 否定词 + 积极词：如「不开心」「不喜欢」「没意思」→ 归到负面
    for w in ("开心", "高兴", "喜欢", "舒服", "快乐"):
        neg += _negated(t, w)
        pos -= _negated(t, w)
    pos = max(0, pos); neg = max(0, neg)
    v = (pos - neg) / (pos + neg + 1.5)
    a = min(1.0, (pos + neg) * 0.12 + sum(1 for e in EMPH if e in t) * 0.10)
    if pos == 0 and neg == 0:
        label = "平静"
    elif abs(v) < 0.18:
        label = "起伏"
    elif v > 0:
        label = "暖" if a < 0.5 else "强烈地暖"
    else:
        label = "沉" if a < 0.5 else "强烈地沉"
    return {"v": round(v, 3), "a": round(a, 3), "label": label}


# ---------------- 分词与相似度 ----------------
def tokens(text):
    """中文字符二元组 + 英文单词；去重前的词频。"""
    t = (text or "").lower()
    toks = []
    for run in CJK.findall(t):
        if len(run) == 1:
            toks.append(run)
        else:
            toks.extend(run[i:i + 2] for i in range(len(run) - 1))
    toks.extend(m.group(0) for m in ASCII.finditer(t))
    return toks


def tfidf(docs_tokens):
    """返回 [{token: weight}, ...]，权重 = (1+ln tf) * idf。"""
    N = len(docs_tokens)
    df = {}
    for ts in docs_tokens:
        for t in set(ts):
            df[t] = df.get(t, 0) + 1
    out = []
    for ts in docs_tokens:
        tf = {}
        for t in ts:
            tf[t] = tf.get(t, 0) + 1
        vec = {}
        for t, c in tf.items():
            idf = math.log((N + 1) / (df[t] + 1)) + 1.0
            vec[t] = (1 + math.log(c)) * idf
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        out.append({t: v / norm for t, v in vec.items()})
    return out


def cosine(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(w * b[t] for t, w in a.items() if t in b)


def similar_pairs(vecs, topk=4, min_sim=0.16, max_doc_freq_ratio=0.6):
    """按余弦相似度找每个记忆最像的几个。返回 {i: [(j, sim), ...]}。"""
    n = len(vecs)
    inv = {}
    for i, v in enumerate(vecs):
        for t in v:
            inv.setdefault(t, []).append(i)
    # 过滤到处都有的词（像「主人」这种高 df 词不该单独把大家拉近）
    common = {t for t, ids in inv.items() if len(ids) > max(8, n * max_doc_freq_ratio)}
    scores = [dict() for _ in range(n)]
    for t, ids in inv.items():
        if t in common or len(ids) > 60:
            continue
        for x in range(len(ids)):
            i = ids[x]
            wi = vecs[i][t]
            for y in range(x + 1, len(ids)):
                j = ids[y]
                s = wi * vecs[j][t]
                d = scores[i]
                d[j] = d.get(j, 0.0) + s
                d2 = scores[j]
                d2[i] = d2.get(i, 0.0) + s
    adj = {}
    for i in range(n):
        cand = [(j, round(s, 4)) for j, s in scores[i].items() if s >= min_sim]
        cand.sort(key=lambda x: -x[1])
        adj[i] = cand[:topk]
    return adj


# ---------------- 归拢（并查集） ----------------
class DSU:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def cluster_from_edges(sim_adj, strong=0.34, min_size=3):
    """只把足够像的边并起来；返回 [[member indices...], ...]。"""
    dsu = DSU(len(sim_adj))
    for i, cand in sim_adj.items():
        for j, s in cand:
            if s >= strong:
                dsu.union(i, j)
    groups = {}
    for i in range(len(sim_adj)):
        groups.setdefault(dsu.find(i), []).append(i)
    return sorted([g for g in groups.values() if len(g) >= min_size], key=lambda g: -len(g))


# ---------------- 时间与强度 ----------------
def parse_date(s):
    s = (s or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.datetime.strptime(s[:19], fmt)
        except Exception:
            continue
    return None


BASE = {"daily": 0.82, "project": 0.80, "event": 1.10, "key": 1.70, "meme": 0.95,
        "master": 1.40, "promise": 1.50, "self": 1.35}
# 半衰期（天）：越重要的记得越久
HALF_LIFE = {"daily": 30, "project": 28, "event": 150, "key": 400, "meme": 60,
             "master": 240, "promise": 365, "self": 365}


def strength(track, emo, recall_count, last_used, node_time, now):
    """记忆强度 = 底子 × 情绪加成 × 遗忘曲线 × 被想起的加成。不删除任何记忆，只让它变淡。"""
    base = BASE.get(track, 0.9)
    a = emo.get("a", 0.0) if emo else 0.0
    base *= 1 + 0.35 * a
    used = parse_date(last_used)
    born = parse_date(node_time)
    ref = used or born or now
    age_days = max(0.0, (now - ref).total_seconds() / 86400.0)
    hl = HALF_LIFE.get(track, 30) * (1 + 0.6 * a)
    decay = 0.5 ** (age_days / hl)
    bonus = 1 + 0.12 * math.log(1 + max(0, recall_count)) + 0.12 * min(5, max(0, recall_count))
    return round(max(0.12, base * decay * bonus), 3)
