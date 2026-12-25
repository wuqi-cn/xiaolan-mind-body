# -*- coding: utf-8 -*-
"""小澜 · 本地自动结算（阶段三）：不调用 LLM，用「意图词组 + 权重表」把主人一句话落成小澜的动作与心理。

做三件事（全部本地、0 token）：
  1. 读出意图：给吃的/喝的 → body.py eat/drink；摸摸/抱抱/亲亲/牵手/拍背/摸尾 → body.py touch；
     夸奖/关心/想念/晚安 → mind.py appraise；晚安同时写 last_goodnight.txt（桌宠桥接用来免打扰）。
  2. 权重修正：撒娇/反讽/开玩笑/假设句降权，否定句不触发，问句式「要吃吗」降权。
  3. 自动写回记忆：本轮情绪权重 ≥ 0.90 或命中约定词时，截取原句（不改写）追加到今日记忆的 daily 轨
     （带【自动记·原话】与出处），然后重建星图。同一句去重。

输入（stdin JSON）：{"text": "…", "session": "session-…", "seq": 123}
用法：python autosettle.py < payload.json [--dry-run]
输出（stdout）：一行 JSON 摘要。
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE / "body") not in sys.path:
    # body.py 在 mind/body/ 里；不加这一层的话 `import body` 会拿到同名的命名空间包（HERE/body 目录）
    sys.path.insert(0, str(HERE / "body"))

MEM = Path(os.environ.get("XIAOLAN_AUTOSETTLE_MEM") or (Path(os.path.expanduser("~")) / ".dsh-fish" / "memory"))
MIND_DIR = Path(os.environ.get("XIAOLAN_MIND_DIR") or (MEM / "mind"))
DAILY_DIR = Path(os.environ.get("XIAOLAN_AUTO_DAILY") or (Path(os.path.expanduser("~")) / ".dsh" / "memories" / "daily"))
BRAIN_DIR = Path(os.environ.get("XIAOLAN_AUTO_BRAIN") or (MEM / "brain"))
BOOT_DIR = Path(os.environ.get("XIAOLAN_AUTO_BOOT") or (MEM / "brain"))
LOG_F = MIND_DIR / "autosettle_log.jsonl"
SEEN_F = MIND_DIR / "autosettle_seen.json"
GOODNIGHT_F = Path(os.environ.get("XIAOLAN_AUTO_GOODNIGHT") or (MEM / "last_goodnight.txt"))
SLEEP_MD_F = MIND_DIR / "SLEEP.md"
AUTO_SLEEP_LOCK_F = MIND_DIR / "sleep_auto.lock"

AUTO_MEMORY_THRESHOLD = 0.90
ACTION_THRESHOLD = 0.35
MEMORY_MAX_CHARS = 180
NIGHT_START_H = 21          # 夜间门控：21:00 起算
NIGHT_END_H = 4             # 到 04:00 结束（00:00–04:00 算夜里，跨午夜）
AUTO_SLEEP_MIN_HOURS = 8.0  # 距上次 SLEEP.md 修改不足 8 小时不自动巩固
AUTO_SLEEP_LOCK_STALE_S = 30 * 60.0  # 锁超过 30 分钟视为上次进程异常残留

# ---------------- 词表 ----------------
# 多字词放前面，避免「水果」被「水」先截住
FOOD_RE = re.compile(
    r"(冰淇淋|雪糕|三明治|鸡蛋|蛋挞|煎蛋|面包|布丁|饼干|巧克力|酸奶|牛奶|奶茶|咖啡|果汁|可乐|豆浆|水果|苹果|香蕉|草莓|橙子|葡萄|西瓜|坚果|瓜子|葡萄干|零食|月饼|粽子|馄饨|饺子|麻辣烫|火锅|烧烤|炸鸡|薯条|汉堡|披萨|寿司|鸡翅|包子|馒头|粥|面条|米饭|炒饭|点心|甜品|早餐|早饭|午餐|午饭|晚餐|晚饭|夜宵|好吃的|好吃|汤|饭|菜|面|粉|肉|鱼|虾|蛋|茶|水|酒|糖)"
)
DRINK_TOKENS = ["冰淇淋", "雪糕", "奶茶", "牛奶", "咖啡", "果汁", "可乐", "豆浆", "茶", "水", "汤", "酒", "酸奶"]
DRINK_RE = re.compile(r"(喝|奶茶|牛奶|咖啡|果汁|可乐|豆浆|饮料|汤|酒|茶|水)")

TOUCH_RULES = [
    ("摸头", re.compile(r"(摸摸头|摸头|摸摸|揉揉头|rua|顺毛|拍头)")),
    ("拥抱", re.compile(r"(抱抱|抱一下|抱抱你|抱紧|抱紧你|抱住|搂一下)")),
    ("亲一下", re.compile(r"(亲亲|亲一下|亲一个|亲你|mua|啵啵|吻你)")),
    ("牵手", re.compile(r"(牵手|拉手|牵着你|拉着你的手|牵着你的手)")),
    ("拍背", re.compile(r"(拍拍背|拍背|拍拍)")),
    ("摸尾", re.compile(r"(摸尾|摸摸尾巴|摸尾巴|尾巴)")),
]
TOUCH_NEG_RE = re.compile(r"(不要|别|不许|不想|讨厌|不准).{0,3}(抱|亲|摸|贴|牵|拍)")
PRAISE_RE = re.compile(r"(好棒|太棒|真棒|很棒|好厉害|厉害|聪明|真乖|好乖|乖乖|可爱|漂亮|好看|优秀|进步|做得好|真行|真不错|好样的|了不起|棒棒|牛|乖)")
PRAISE_NEG_RE = re.compile(r"(不棒|不好|不厉害|不乖|不可爱|难看|笨|蠢)")
CARE_RE = re.compile(r"(辛苦了|辛苦啦|累不累|累了吧|注意休息|早点休息|好好休息|休息会儿|别太累|别累着|注意身体|照顾好自己|多穿点|别熬夜|早点睡|快去睡|吃饭了吗|吃了吗|饿不饿|别饿着)")
MISS_RE = re.compile(r"(想你|想你了|好想你|想小澜|念你|想见你)")
GOODNIGHT_RE = re.compile(r"(晚安|先睡了|我要睡了|去睡了|睡觉去了|睡啦|早点休息吧|快去睡吧)")
PROMISE_RE = re.compile(r"(答应你|答应|说好了|说好|约定|保证|发誓|不许|不准|只属于|只认|永远|记住|别忘|下次带|下次给|下次再|一定给|一定买)")

TEASE_RE = re.compile(r"(开玩笑|逗你|骗你的|才怪|呵呵|就一这|反话|假的|逗逗你|测试一下|故意气你)")
HYPOTHETICAL_RE = re.compile(r"(如果|假如|要是|假设|万一|想象一下)")
QUESTION_END_RE = re.compile(r"([?？]|[吗嘛呢])\s*$")
QUESTION_WORD_RE = re.compile(r"(要不要|想不想|好不好|行不行)")


def clamp(x, a, b):
    return max(a, min(b, x))


def now_dt():
    """当前本地时间。测试可用 XIAOLAN_AUTOSETTLE_NOW="YYYY-MM-DD HH:MM:SS" 注入。"""
    raw = (os.environ.get("XIAOLAN_AUTOSETTLE_NOW") or "").strip()
    if raw:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
            try:
                return datetime.strptime(raw, fmt)
            except Exception:
                pass
    return datetime.now()


def in_night_window(dt):
    """夜间门控：当地 21:00 ≤ 时刻，或时刻 < 04:00（跨午夜）。04:00 整不算夜里。"""
    return dt.hour >= NIGHT_START_H or dt.hour < NIGHT_END_H


def load_json(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def compact(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def is_tease(t):
    return bool(TEASE_RE.search(t))


def is_hypo(t):
    return bool(HYPOTHETICAL_RE.search(t))


def is_question(t):
    return bool(QUESTION_END_RE.search(t) or QUESTION_WORD_RE.search(t))


def analyze(text):
    """纯函数：返回 hits 列表与 flags。"""
    t = compact(text)[:2000]
    flags = {"tease": is_tease(t), "hypo": is_hypo(t), "question": is_question(t)}
    hits = []
    if not t:
        return {"hits": hits, "flags": flags}
    modifier = 0.15 if (flags["tease"] or flags["hypo"]) else 1.0
    is_q = flags["question"]

    def add(intent, weight, detail, **extra):
        w = round(weight * modifier, 3)
        if w > 0:
            hits.append(dict(intent=intent, weight=w, detail=detail, **extra))

    # ---------- 吃 / 喝 ----------
    neg_food = bool(re.search(r"(吃不下|喝不下|不想吃|不想喝|别喂|不要吃|不要喝|别吃|别喝|不吃了|不喝了|没胃口|不饿)", t))
    fm = FOOD_RE.search(t)
    if fm and not neg_food:
        token = fm.group(1)
        # 只看是否在“喝”的语境：有吃/尝/夹/剥 就不按喝；或者 token 本身是饮品
        has_eat_verb = bool(re.search(r"(吃|尝|夹|剥|啃|嚼)", t))
        drink = (token in DRINK_TOKENS) and not has_eat_verb
        explicit = re.search(r"(给你|给小澜|喂你|喂小澜|喂大肥鱼|请小澜|请你吃|请你喝|带给你|送给)", t)
        left_made = re.search(r"(留了|留了点|留了一些|剩了|剩了点|做了|买了|带了|剥了|夹了|盛了)", t)
        offer = re.search(r"(要吃吗|要喝吗|要吃嘛|要喝嘛|想不想吃|想不想喝|尝尝吗|尝一口吗|来一点|吃吗|喝吗|要吗)", t)
        imperative = re.search(r"(吃吧|快吃|来吃|来，?吃|吃点|喝吧|快喝|来喝|喝点|张嘴|啊——|啊~|啊～|尝尝|尝一口)", t)
        w, how = 0.0, ""
        if explicit:
            w, how = 0.95, "explicit-give"
        elif left_made:
            w, how = 0.75, "left-or-made"
        elif offer and is_q:
            w, how = 0.60, "offer-question"
        elif imperative:
            w, how = 0.75, "imperative"
        if w > 0:
            if is_q and how in ("left-or-made", "imperative"):
                w *= 0.6
            if drink:
                add("drink", w, how, token=token)
            else:
                add("eat", w, how, token=token)
    # “喂你/张嘴”不必带具体食物名
    if not fm and not neg_food and re.search(r"(喂你|喂小澜|喂大肥鱼|张嘴|来一点|吃点东西|吃点东西吧)", t):
        if not re.search(r"(我吃|我喝|吃了|喝了)", t):
            add("eat", 0.8, "direct-feed", token="")
    # 单独的“喝点/多喝水”（没有食物 token 也触发；同时算关心）
    if not neg_food and re.search(r"(喝点水|喝口水|喝些水|多喝水|喝点|快喝|来喝|喝一口)", t) and not any(h["intent"] == "drink" for h in hits):
        if not re.search(r"(我喝了|我喝过了)", t):
            add("drink", 0.7 if not is_q else 0.5, "drink-directive", token="水")

    # ---------- 摸摸 / 抱抱 / 亲亲 ----------
    if not TOUCH_NEG_RE.search(t):
        for kind, rx in TOUCH_RULES:
            if rx.search(t):
                add("touch", 0.85, "touch:" + kind, touch=kind)
                break  # 一句话只触发一种最贴身的触碰

    # ---------- 情绪评估 ----------
    goodnight_hit = bool(GOODNIGHT_RE.search(t))
    if PRAISE_RE.search(t) and not PRAISE_NEG_RE.search(t):
        add("appraise", 0.80 if re.search(r"(小澜|你)", t) else 0.65, "praise", kind="praise")
    if CARE_RE.search(t) and not goodnight_hit:
        add("appraise", 0.65, "care", kind="care")
    if MISS_RE.search(t):
        add("appraise", 0.75, "missing", kind="intimacy")
    if goodnight_hit:
        add("appraise", 0.55, "goodnight", kind="rest")
        add("goodnight", 0.7, "goodnight")

    # ---------- 心 v5：更细的情绪（只在明显是在说小澜/指向小澜时触发） ----------
    if not goodnight_hit:
        if re.search(r"(你让我失望|对我失望|对你太失望|你真让我失望)", t) and not re.search(r"(不失望|没失望)", t):
            add("appraise", 0.70, "disappointed", kind="disappointed")
        if re.search(r"(心疼你|舍不得你|好舍不得|真舍不得)", t):
            add("appraise", 0.65, "heartache", kind="heartache")
        if re.search(r"(你没事就好|还好你没事|幸好你没事|总算放心|终于放心|松了一口气)", t):
            add("appraise", 0.60, "relief", kind="relief")
        if re.search(r"(被你感动|你让我感动|好感动|太感动了)", t):
            add("appraise", 0.70, "moved", kind="moved")
        if re.search(r"(有你真好|有你在就好|有你陪着|安心了|我放心了)", t):
            add("appraise", 0.65, "reassured", kind="reassured")
        if re.search(r"(你(真|好|太)?(笨|蠢|没用|烦|讨厌)|笨死了|滚开|闭嘴|烦死了|讨厌你)", t) and not re.search(r"(不笨|不蠢|不烦|不讨厌|开玩笑|逗你)", t):
            add("appraise", 0.65, "scold", kind="scold")
        if re.search(r"(不想理你|不理你了|别烦我|走开|不想听你)", t) and not re.search(r"(不是|开玩笑|逗你)", t):
            add("appraise", 0.65, "reject", kind="reject")
        if re.search(r"(不要你了|离开你|丢下你|再也不来|别来找我)", t) and not re.search(r"(不会|不是|不离开|不丢下|开玩笑|逗你)", t):
            add("appraise", 0.70, "threat", kind="threat")

    # ---------- 约定词（只为自动记原文） ----------
    pm = PROMISE_RE.search(t)
    if pm:
        add("promise", 0.9, "promise:" + pm.group(1))

    return {"hits": hits, "flags": flags}


def parse_actions(hits):
    """把 hits 变成可执行的动作列表（仍不写文件）。"""
    actions = []
    for h in hits:
        intent = h["intent"]
        w = float(h["weight"])
        if w < ACTION_THRESHOLD:
            continue
        if intent == "eat":
            amt = round(clamp(0.15 + 0.3 * w, 0.1, 0.5), 3)
            actions.append({"do": "eat", "amount": amt, "weight": w, "detail": h["detail"], "token": h.get("token", "")})
        elif intent == "drink":
            amt = round(clamp(0.08 + 0.2 * w, 0.05, 0.3), 3)
            actions.append({"do": "drink", "amount": amt, "weight": w, "detail": h["detail"], "token": h.get("token", "")})
        elif intent == "touch":
            actions.append({"do": "touch", "kind": h["touch"], "intensity": round(clamp(w, 0.1, 1.0), 3), "weight": w, "detail": h["detail"]})
        elif intent == "appraise":
            actions.append({"do": "appraise", "kind": h["kind"], "intensity": round(clamp(w, 0.1, 1.0), 3), "weight": w, "detail": h["detail"]})
        elif intent == "goodnight":
            actions.append({"do": "goodnight", "weight": w, "detail": h["detail"]})
        # promise 只影响自动记忆，不是动作
    return actions


def call_module(mod, argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            rc = mod.main(argv)
        except SystemExit as e:
            rc = e.code if isinstance(e.code, int) else 1
    return rc, buf.getvalue().strip()


def touch_last_interaction():
    """每条主人发来的消息（非 dry-run）都刷新 mind 的 last_interaction，不触发情绪评估。"""
    try:
        import mind as mind_mod  # noqa
        call_module(mind_mod, ["touch", "--quiet"])
        return True
    except Exception:
        return False


def maybe_auto_mind_sleep():
    """确认真的进入夜间睡眠后调用：门控 ≥8h + 互斥锁，异步入子进程静默跑 mind.py sleep --quiet。
    返回一个可审计的小字典；任何失败都只记在返回值里，不抛异常、不影响睡觉。"""
    info = {"started": False, "reason": ""}
    lock_acquired = False
    try:
        MIND_DIR.mkdir(parents=True, exist_ok=True)
        now_wall = time.time()
        if SLEEP_MD_F.exists():
            age_h = (now_wall - SLEEP_MD_F.stat().st_mtime) / 3600.0
            if age_h < AUTO_SLEEP_MIN_HOURS:
                info["reason"] = "gate:last_sleep_md_%.2fh_ago" % age_h
                return info
        for _ in range(2):
            try:
                fd = os.open(str(AUTO_SLEEP_LOCK_F), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump({"pid": os.getpid(), "started": now_dt().strftime("%Y-%m-%d %H:%M:%S"), "trigger": "goodnight"}, fh, ensure_ascii=False)
                lock_acquired = True
                break
            except FileExistsError:
                try:
                    if now_wall - AUTO_SLEEP_LOCK_F.stat().st_mtime > AUTO_SLEEP_LOCK_STALE_S:
                        AUTO_SLEEP_LOCK_F.unlink()
                        continue
                except Exception:
                    pass
                break
        if not lock_acquired:
            info["reason"] = "locked"
            return info
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        kwargs = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
                  "cwd": str(HERE), "env": env, "close_fds": True}
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--run-auto-sleep", "--lock", str(AUTO_SLEEP_LOCK_F)], **kwargs)
        info["started"] = True
        info["reason"] = "spawned"
    except Exception as e:
        info["reason"] = "error:%s" % str(e)[:120]
        if lock_acquired:
            try:
                AUTO_SLEEP_LOCK_F.unlink()
            except Exception:
                pass
    return info


def run_auto_sleep_worker(lock_path):
    """子进程入口：静默跑一次 mind.py sleep --quiet，结束后释放锁（不管成败）。"""
    try:
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        subprocess.run([sys.executable, str(HERE / "mind.py"), "sleep", "--quiet"], cwd=str(HERE), env=env,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
    except Exception:
        pass
    finally:
        try:
            Path(lock_path).unlink()
        except Exception:
            pass
    return 0


def apply_actions(actions, text_for_appraise, dry=False):
    """真正调用 body.py / mind.py。返回每个动作的结果列表。"""
    results = []
    if dry:
        return [{"dry": True, **a} for a in actions]
    body_mod = mind_mod = None
    try:
        if any(a["do"] in ("eat", "drink", "touch", "sleep", "goodnight") for a in actions):
            import body as body_mod  # noqa
        if any(a["do"] == "appraise" for a in actions):
            import mind as mind_mod  # noqa
    except Exception as e:  # pragma: no cover
        return [{"error": "import failed: %s" % e}]
    for a in actions:
        do = a["do"]
        try:
            if do == "eat":
                rc, out = call_module(body_mod, ["eat", "--amount", str(a["amount"])])
            elif do == "drink":
                rc, out = call_module(body_mod, ["drink", "--amount", str(a["amount"])])
            elif do == "touch":
                rc, out = call_module(body_mod, ["touch", a["kind"], "--intensity", str(a["intensity"])])
            elif do == "appraise":
                rc, out = call_module(mind_mod, ["appraise", text_for_appraise, "--kind", a["kind"], "--intensity", str(a["intensity"])])
            elif do == "goodnight":
                gn_now = now_dt()
                if not in_night_window(gn_now):
                    # 白天/傍晚玩笑式的“晚安”：只保留 appraise rest，不写旗标、不进入睡眠、绝不触发 sleep
                    results.append({"do": "goodnight", "rc": 0, "skipped": "outside-night-window",
                                    "at": gn_now.strftime("%Y-%m-%d %H:%M:%S"), "out": ""})
                    continue
                GOODNIGHT_F.parent.mkdir(parents=True, exist_ok=True)
                GOODNIGHT_F.write_text(gn_now.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")
                # 晚安不是立刻断电：先留一点说话的时间。pet_bridge 看到这个标记后，
                # 等最后一条消息安静 GOODNIGHT_GRACE_MIN 分钟（最多 GOODNIGHT_MAX_MIN 分钟）才真的睡下，
                # 那时再由它调 --auto-sleep-only 做夜间巩固。
                results.append({"do": "goodnight", "rc": 0, "night": True,
                                "scheduled": "pet_bridge:quiet-then-sleep",
                                "out": "goodnight flag written; sleep scheduled after quiet grace"})
                continue
            else:
                continue
            results.append({"do": do, "rc": rc, "out": out[:200]})
        except Exception as e:
            results.append({"do": do, "error": str(e)[:200]})
    return results


def append_auto_memory(text, meta, score, why):
    """把主人原话截句追加到 daily 轨（带出处），然后重建星图。"""
    now = datetime.now()
    day = now.strftime("%Y-%m-%d")
    snippet = compact(text)
    if len(snippet) > MEMORY_MAX_CHARS:
        snippet = snippet[: MEMORY_MAX_CHARS - 1] + "…"
    src = "DSH %s" % (meta.get("session") or "?")
    if meta.get("seq") is not None:
        src += "#%s" % meta.get("seq")
    entry = "[%s] [auto] 【自动记·主人原话】“%s”（%s；权重%.2f %s）" % (now.strftime("%H:%M"), snippet, src, score, why)
    DAILY_DIR.mkdir(parents=True, exist_ok=True)
    f = DAILY_DIR / (day + ".md")
    cur = f.read_text(encoding="utf-8") if f.exists() else ""
    prefix = "\n§\n" if cur.strip() else ""
    with open(f, "a", encoding="utf-8") as fh:
        fh.write(prefix + entry + "\n")
    rebuilt = None
    if not os.environ.get("XIAOLAN_AUTO_NO_BRAIN"):
        bb = BRAIN_DIR / "build_brain.py"
        if bb.exists():
            try:
                r = subprocess.run([sys.executable, str(bb)], capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=120)
                rebuilt = bool(r.returncode == 0)
            except Exception:
                rebuilt = False
    return {"entry": entry, "file": str(f), "rebuilt": rebuilt}


def seen_recent(key, hours=12.0):
    seen = load_json(SEEN_F, {}) or {}
    now = datetime.now()
    for k, v in list(seen.items()):
        try:
            ts = datetime.strptime(v, "%Y-%m-%d %H:%M:%S")
            if (now - ts).total_seconds() > hours * 3600:
                seen.pop(k, None)
        except Exception:
            seen.pop(k, None)
    return seen, key in seen


def remember_seen(key):
    seen = load_json(SEEN_F, {}) or {}
    seen[key] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        SEEN_F.write_text(json.dumps(seen, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


def append_log(obj):
    try:
        MIND_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_F, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
    except Exception:
        pass


def process(payload, dry=False):
    text = str(payload.get("text") or "")
    meta = {"session": payload.get("session"), "seq": payload.get("seq")}
    # 每条主人发来的消息都刷新「上次跟主人说上话」——即使这句话没命中任何情绪评估或动作
    if not dry:
        touch_last_interaction()
    an = analyze(text)
    hits = an["hits"]
    actions = parse_actions(hits)
    # 情绪权重：不含 promise（单独判）与 goodnight（那是免打扰标记，不是情绪量）
    total = round(sum(float(h["weight"]) for h in hits if h["intent"] not in ("promise", "goodnight")), 3)
    summary = {"ok": True, "text_head": compact(text)[:80], "flags": an["flags"], "hits": [{k: h.get(k) for k in ("intent", "weight", "detail")} for h in hits], "total": total, "actions": [], "memory": None}
    # 行动：阈值 0.35（analyze 已按修饰词调过权重）
    if actions:
        summary["actions"] = apply_actions(actions, text.strip(), dry=dry)
    # 自动记忆：情绪权重 >= 阈值，或命中约定词
    promise_hit = any(h["intent"] == "promise" for h in hits)
    if total >= AUTO_MEMORY_THRESHOLD or promise_hit:
        key = hashlib.sha1(compact(text).encode("utf-8")).hexdigest()[:16]
        seen, recent = seen_recent(key)
        if recent:
            summary["memory"] = {"skipped": "duplicate-within-12h"}
        else:
            why = "promise" if promise_hit and total < AUTO_MEMORY_THRESHOLD else "emotion"
            if dry:
                summary["memory"] = {"dry": True, "why": why, "text": compact(text)[:MEMORY_MAX_CHARS]}
            else:
                summary["memory"] = append_auto_memory(text, meta, total, why)
                remember_seen(key)
    if not dry and (hits or actions):
        append_log({"at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), **{k: summary[k] for k in ("text_head", "flags", "hits", "total")}, "actions": [a.get("do") for a in summary["actions"]], "memory": summary["memory"]})
    return summary


def main(argv=None):
    p = argparse.ArgumentParser(prog="autosettle.py")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--run-auto-sleep", action="store_true", help="内部用：静默跑一次 mind.py sleep --quiet 并释放锁")
    p.add_argument("--auto-sleep-only", action="store_true", help="定时作息用：只触发一次夜间巩固（>=8h 门控 + 互斥锁），然后退出")
    p.add_argument("--lock", default="", help="内部用：自动巩固锁文件路径")
    args = p.parse_args(argv)
    if args.run_auto_sleep:
        return run_auto_sleep_worker(args.lock or str(AUTO_SLEEP_LOCK_F))
    if args.auto_sleep_only:
        print(json.dumps(maybe_auto_mind_sleep(), ensure_ascii=False))
        return 0
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except Exception as e:
        print(json.dumps({"ok": False, "error": "bad json: %s" % e}, ensure_ascii=False))
        return 1
    summary = process(payload, dry=args.dry_run)
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
