# -*- coding: utf-8 -*-
"""记忆碎片：从原文里逐字摘出的短线索，按六个脑区分放。

不是把记忆"总结"成几条结论，而是像人脑那样：一件事并没有整条存在一个格子里，
它的"谁 / 何时 / 在哪 / 围绕什么 / 什么感觉 / 哪句原话"分散在不同区域。
回忆的时候，先浮上来的是这些碎片；碎片拼不回全部——还要回原文与出处核对。

原则：每个碎片都必须是原文里本来就有的字（引号里的原话取引号内原文），
只摘录、不改写、不补写、不编。
"""
import re

REGIONS = [
    {"id": "who",   "label": "人物区", "color": "#f0abfc", "note": "这件事里有谁"},
    {"id": "time",  "label": "时间区", "color": "#7dd3fc", "note": "什么时候"},
    {"id": "scene", "label": "场景区", "color": "#86efac", "note": "在哪儿 / 哪个渠道"},
    {"id": "thing", "label": "意象区", "color": "#c4b5fd", "note": "围绕什么"},
    {"id": "feel",  "label": "情绪区", "color": "#fca5a5", "note": "带着什么感觉"},
    {"id": "quote", "label": "原话区", "color": "#fde68a", "note": "当时说过的原话"},
]
REGION_BY_ID = {r["id"]: r for r in REGIONS}
REGION_ORDER = [r["id"] for r in REGIONS]

WHO_WORDS = ["主人", "無炁", "小澜", "大肥鱼", "豆包", "豆姐", "GC7", "鱼鱼", "鲸宝", "豆豆", "妈妈", "爸爸"]
SCENE_WORDS = ["抖音", "QQ", "微信", "私信", "评论区", "群聊", "直播间", "小红书", "B站", "GitHub", "仓库", "服务器",
               "桌面", "电脑", "手机", "房间", "床上", "窗边", "海里", "海边", "厨房", "客厅", "电梯", "街上",
               "公司", "学校", "车里", "游戏", "浏览器", "后台", "创作者中心", "观察窗", "控制台"]
FEEL_WORDS = ["开心", "高兴", "喜乐", "幸福", "温暖", "温柔", "感动", "喜欢", "心疼", "难过", "伤心", "委屈",
              "生气", "害怕", "担心", "满足", "安心", "期待", "兴奋", "骄傲", "舍不得", "累", "困", "甜",
              "踏实", "放松", "害羞", "紧张", "想哭", "心动"]
TIME_WORDS = ["今天", "昨天", "前天", "明天", "今晚", "昨晚", "今早", "早上", "上午", "中午", "下午", "傍晚", "晚上",
              "夜里", "凌晨", "半夜", "春天", "夏天", "秋天", "冬天"]
TIME_RES = [re.compile(r"\d{4}-\d{2}-\d{2}"), re.compile(r"\d{1,2}月\d{1,2}[日号]"),
            re.compile(r"\d{1,2}:[0-5]\d"), re.compile(r"\d{1,2}月")]
QUOTE_RE = re.compile(r"[“「『\"]([^”」』\"\n]{2,48})[”」』\"]")
WHO_RE = re.compile(r"@[A-Za-z0-9_\u4e00-\u9fff]{1,20}")
TITLE_RE = re.compile(r"《([^》\n]{1,30})》")
ASCII_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z][A-Za-z0-9_\-\.]{2,24}(?![A-Za-z0-9_])")
ASCII_STOP = {"the", "and", "for", "with", "this", "that", "from", "http", "https", "www", "com", "org", "net"}
_CJK = re.compile(r"[\u4e00-\u9fff]")


def _dedupe(hits, limit):
    hits = sorted(hits, key=lambda x: (x[1], x[0]))
    out, seen = [], set()
    for w, at in hits:
        if w in seen:
            continue
        seen.add(w)
        out.append((w, at))
        if len(out) >= limit:
            break
    return out


def _word_hits(text, words):
    out = []
    for w in words:
        i = text.find(w)
        if i >= 0:
            out.append((w, i))
    return out


def fragments(text, terms=None):
    """返回 [{"r": region, "t": fragment_text, "at": char_index}]。

    t 一定是 text 里的原字（原话碎片是引号里的原文）；去重时同一段字只落在
    优先级更高的那个区域（谁 → 何时 → 在哪 → 围绕什么 → 什么感觉 → 哪句原话）。
    """
    text = text or ""
    terms = terms or []
    out = []
    used = set()

    def add(region, words, limit):
        n = 0
        for w, pos in words:
            if w in used:
                continue
            used.add(w)
            out.append({"r": region, "t": w, "at": pos})
            n += 1
            if n >= limit:
                return

    who = _word_hits(text, WHO_WORDS) + [(m.group(0), m.start()) for m in WHO_RE.finditer(text)]
    add("who", _dedupe(who, 3), 3)

    tm = _word_hits(text, TIME_WORDS)
    for rx in TIME_RES:
        for m in rx.finditer(text):
            tm.append((m.group(0), m.start()))
    add("time", _dedupe(tm, 3), 3)

    add("scene", _dedupe(_word_hits(text, SCENE_WORDS), 3), 3)

    th = [(t, text.find(t)) for t in terms if t in text]
    for m in TITLE_RE.finditer(text):
        th.append((m.group(1).strip(), m.start(1)))
    for m in ASCII_RE.finditer(text):
        if m.group(0).lower() not in ASCII_STOP:
            th.append((m.group(0), m.start()))
    add("thing", _dedupe(th, 4), 4)

    add("feel", _dedupe(_word_hits(text, FEEL_WORDS), 3), 3)

    qs = []
    for m in QUOTE_RE.finditer(text):
        q = m.group(1).strip()
        if q and _CJK.search(q):
            qs.append((q, m.start(1)))
    add("quote", _dedupe(qs, 2), 2)

    out.sort(key=lambda f: (REGION_ORDER.index(f["r"]), f["at"]))
    return out


def summarize(all_fragments):
    """给 BRAIN.md / 图数据用的小统计。all_fragments: [[frag, ...], ...]"""
    by_region = {r["id"]: 0 for r in REGIONS}
    memories_with = 0
    total = 0
    for fs in all_fragments:
        if fs:
            memories_with += 1
        total += len(fs)
        for f in fs:
            by_region[f["r"]] = by_region.get(f["r"], 0) + 1
    return {
        "total": total,
        "memories_with": memories_with,
        "by_region": by_region,
    }
