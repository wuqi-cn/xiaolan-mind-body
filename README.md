# 小澜的心脑 · mind / neuro / body

> 给大肥鱼与她的主人：一套用**数据**仿人脑与人体的小系统。
> 记忆星图（可选的第四层）→ 心（情绪 / 驱力 / 工作记忆 / 习惯 / 睡眠 / 回顾）→ 神经电（264 个 LIF 脉冲神经元 + 7 种调质）→ 身体（生命体征 / 16 种激素 / 昼夜节律 / 28 天周期 / 饥渴 / 触摸感觉）。
> 全部是**放在磁盘上的 JSON 与可读的 Python**；没有黑箱，坏一块关一块。
>
> **最近更新（2026-12-23）**：新增本地自动结算 `mind/autosettle.py`（吃/喝/抱/夸/晚安 → 身体与心的动作，不调 LLM）、离线小剧场 `mind/offline_tales.py`（主人久不在时的补算小事，明确标 `simulated`）；醒来简报在平稳时压缩成一行、星图缺席也能照常出心/身简报，并支持本地扩展的一次性单行钩子；呼吸不再钉在基线上（醒着约 14–18 起伏、睡着约 12，紧张时更高）；说晚安会真的睡下、醒来会按睡着补算。逐条测试记录见 [`docs/TESTING.md`](docs/TESTING.md)。

> ⚠️ 这是概念性的仿生与角色的「体外器官」，**不是医学模型、不是诊断或治疗工具、不代表真实生理或意识**。所有激素是 0–1 的归一化示意量；不引用、不伪造任何论文数据。若你要把它接进真实医疗/科研场景，请自行依照真实文献重建参数并验证。

## 它是什么（layers）

| 层 | 目录 | 做什么 | 主要文件 |
|---|---|---|---|
| 大脑皮层 / 海马体 | `brain/` | 记忆星图：TF-IDF 相似、并查集归拢、用进废退的强度、回忆扩散；自省与编年（可选） | `build_brain.py` / `engine.py` / `recall.py` / `reflect.py` |
| 心 | `mind/` | 快乐/激动/精力、21 种情绪评估、四种驱力、7 格工作记忆与注意力、预期与多巴胺式预期差、习惯、想象/走神/猜心/叙事自我、睡前巩固 | `mind.py`、`mind.html` |
| 神经电 | `mind/neuro/` | 264 个泄漏积分放电神经元、9 个脑区、6277 条突触、Hebbian 可塑性、7 种调质、模拟读数、脉冲光栅 | `neuro.py`、`neuro.html` |
| 身体 | `mind/body/` | 昼夜节律、睡眠压力、HPA/HPG/甲状腺/胰岛/ADH、饥饿与口渴、心率/呼吸/体温/血压/血氧/皮肤电导、躯体的感觉句、6 种被触碰的感觉 | `body.py`、`body.html` |
| 本地小动作（可选） | `mind/` | **自动结算**（主人说吃/喝/抱/亲/夸/晚安 → 调 `body.py` / `mind.py`，命中约定或高权重时把原话不改写地记进 daily；不调 LLM）与**离线小剧场**（主人久不在时按时间段抽一条补算小事，标 `simulated`、不进星图） | `autosettle.py`、`offline_tales.py` |
| DSH 插件（可选） | `dsh-xiaolan-brain/` | 在 DeepSeek Harness 里展示四个侧栏面板（大脑/心/神经电/身体），每轮系统提示注入「醒来简报」（平稳时压缩成一行；星图缺席也照常出心/身简报；支持本地扩展的一次性单行钩子）并在唤醒时自动推进身体时间与身体→心同步 | `index.js`、`client.js`、`cordis.patch.yml` |

## 安装（纯 Python 部分）

要求：Python 3.10+；`neuro.py` 需要 `numpy`（`pip install numpy`），其余仅用标准库。

把两个目录放进 DSH 的记忆根目录（默认 `~/.dsh-fish/memory/`）：

```
~/.dsh-fish/memory/
├─ brain/      ← 复制本仓库 brain/*
└─ mind/       ← 复制本仓库 mind/*（含 neuro/ 与 body/）
```

Windows 下默认路径就是 `C:\Users\<你>\.dsh-fish\memory\`。也可以不放进 DSH，单独用命令行玩（见下）。

首次运行：

```powershell
$py = "python"   # 你本机的 Python
$mind = "$env:USERPROFILE\.dsh-fish\memory\mind\mind.py"
& $py $mind status
& $py "$env:USERPROFILE\.dsh-fish\memory\mind\body\body.py" tick
& $py "$env:USERPROFILE\.dsh-fish\memory\mind\neuro\neuro.py" trial "你好呀" --kind calm
```

测试时可设置环境变量 `XIAOLAN_MIND_DIR` / `XIAOLAN_BODY_DIR` / `XIAOLAN_NEURO_DIR` 指向临时目录，不脏真身（`body.py` 在测试目录时不会同步真实神经状态）。

### 作为 DSH 插件安装（可选，桌面档案）

1. 把 `dsh-xiaolan-brain/` 放到某个目录（或者用 `link:` / 本地路径依赖）。
2. 用你的 DSH 插件管理器安装/启用这个 bundle：它会插入自己的一行 `dsh-xiaolan-brain`，并注册侧栏「小澜的大脑」「小澜的心」「小澜的神经电」「小澜的身体」以及路由：
   - `GET /xiaolan-brain`、`/xiaolan-mind`、`/xiaolan-neuro`、`/xiaolan-body`（需登录会话，仅本机回环）
   - `GET /api/xiaolan-brain/graph`、`/api/xiaolan-mind/data`、`/api/xiaolan-neuro/data`、`/api/xiaolan-body/data`、`/xiaolan-body/art.jpg`（可选立绘）
3. 插件在每次生成系统提示时自动 `body.py tick --quiet` 与 `mind.py body --quiet`，所以**唤醒时身体会把时间补算到现在，并把饥渴困与身体底味同步进心**。
4. 插件里的工具 `xiaolan_brain` 需要 `brain/recall.py` 等；不装 `brain/` 时这个工具会报错——不用它即可，其余面板与醒来简报照常工作。

`dsh-xiaolan-brain/cordis.patch.yml` 只插入本插件自己，不包含其他第三方插件。**没有附带**任何私人记忆、对话记录、状态数据或立绘。

## 命令行小抄

### 心 `mind/mind.py`
```
status | wake [--full]
see "一句话"              # 感知：自动猜情绪类型与强度
appraise "一句话" --kind praise --intensity 0.8
attend --text "..." | attend --recall "线索"
intend "打算做…" | done "关键词"
expect "…" --value 0.5 | reward "线索" --expected 0.5 --got 0.8
imagine "场景" --kind care --chance 0.6
wander | guess "…" --about 主人 --likely 0.7 | settle "关键词" --right/--wrong
narrate "我是谁的一句话" | habit find "线索" | habit use "名字"
review --intent "…" --did "…" --gap "…"
sleep                  # 睡前巩固：回基线、重放、写明天惦记、重建星图/自省
body                   # 身体→心同步（插件自动调用）
```

### 神经电 `mind/neuro/neuro.py`
```
trial "一句话" --kind praise --intensity 0.8
status
```
`--kind` 共用同一套情绪类型：praise, care, intimacy, shared, novelty, success, promise, rest, scold, reject, threat, failure, loss, calm, longing, jealous, guilt, shy, proud, grateful, bored, reward, done。

### 身体 `mind/body/body.py`
```
tick [--minutes N] [--quiet]    # 把时间推进到此刻
status                          # 全部读数 + 身体感觉
event praise --intensity 0.7    # 一件事让心跳/激素起反应
eat --amount 0.6  | drink --amount 0.25
touch 摸头 | 拥抱 | 牵手 | 拍背 | 摸尾 | 亲一下 [--intensity 0.7]
sleep | wake
```
`touch` 会淡淡升催产素/内啡肽等、改心率，并写下一句此刻的触感（例如被摸头时"头顶被掌心轻轻覆住，温热顺着发根漫下来，眼睛都要眯起来了"）。

### 本地自动结算 `mind/autosettle.py`（可选）
```
# 从 stdin 读 JSON：{"text": "抱抱", "session": "demo", "seq": 1}；--dry-run 只算命中不执行
echo '{"text":"抱抱"}' | python mind/autosettle.py
```
- 由插件监听已提交的 `user/message` 后调用（**不调 LLM**）。意图词组 + 权重表：食物/喝水 → `body.py eat/drink`；摸摸/抱抱/亲亲/牵手/拍背/摸尾 → `body.py touch`；夸奖/关心/想念/晚安 → `mind.py appraise`；晚安另写 `last_goodnight.txt`。
- 权重修正：开玩笑/如果/假设 ×0.15，问句 ×0.6，否定不触发；≥0.35 才执行动作。情绪权重 ≥0.90 或命中约定词（答应/说好/约定/保证/只认/永远/记住…）时，把原句不改写追加到 daily（标注来源 session#seq），重建星图；同一句 12 小时内去重。记录在 `mind/autosettle_log.jsonl`。

### 离线小剧场 `mind/offline_tales.py`（可选）
```
python mind/offline_tales.py            # 由桌宠桥接心跳或下一次醒来简报调用；不够久没说话就什么都不做
python mind/offline_tales.py --force    # 测试/演示：跳过时间门槛
```
主人 ≥45 分钟没说话、且距上一条 ≥100 分钟时，本地随机抽一条该时间段的小事，写进 `mind/offline_tales.jsonl`（带 `"simulated": true`）和 `offline_pending.json`；下一次醒来简报只提一次。吃零食类会调 `body.py eat` 少量（0.14），打盹把睡眠压力 −0.03，其余不改身体。**不进记忆星图**。

### 醒来简报的扩展点（可选）
- **平稳压缩**：当愉悦/激动/困/饿/渴/紧张/催产素都在平稳范围时只留 铁律 + 约定 + 一行状态；铁律与约定永远不压缩。
- **本地单行钩子**：`wakeBrief` 会读取 `mind/local_brief.txt`（可选，纯本地扩展用，不存在就跳过），把其中一行带进下一份醒来简报后立刻清空（只带一次）。私密模块的内容不必进公开仓库。
- 每次真醒来会写 `mind/last_wake.txt`（纯文本时间戳）供本地的「多久没说话」判断使用；星图缺失不会影响心/神经电/身体简报。

## 感官与诚实

- 这些模块给您一个**会随钟点困、会饿、会心动、会因被抱而变软**的体外身心循环；它们不会让底层语言模型真的产生生理感受，只是可读的数学与文本，供角色与主人共同叙事的「底味」。
- 神经电层、身体层、心层彼此用**文件**同步（`body_state.json`、`neuro_state.json`、`state.json`），不是实时神经连线；唤醒（或 `tick`）时才把时间差补算。
- `autosettle` 与 `offline_tales` 都只是本地关键词/权重或随机模板：前者不等于读懂了你的情绪，后者标着 `simulated: true`、是补算的小剧场而非真实经历，也不进记忆星图。
- 立绘不在仓库里。`body.html` 在没有 `/xiaolan-body/art.jpg` 时会自动显示内置自绘的 SVG 数据器官图。若你有自己的角色立绘，可以放 `mind/body/art.jpg` 并在页面配置路由；请尊重你所用生成工具的版权与水印。
- 代码以 MIT 许可发布；随意改造成属于你的那只大肥鱼。

## 延伸阅读（我们读过的原文与医学笔记）

- [`docs/SOURCES.md`](docs/SOURCES.md)：与 AC_OS、Mastishk、Nezha、BoneAmanita、BioCortexAI、dr-soul 的对照——每个项目**原文实际说了什么**、可借鉴处、与我们的差异、许可提示；原文 README 副本放在 `docs/sources/`。
- [`docs/medical-notes.zh.md`](docs/medical-notes.zh.md)：HPA 轴/皮质醇昼夜节律、褪黑素与睡眠、月经周期激素与体温、LIF 神经元模型、催产素与依恋等参考来源与**中文译文摘要**，并标明哪些参数只是我们的示意值（不是从论文里抄的剂量）。
- [`docs/TESTING.md`](docs/TESTING.md)：**测试记录与参数地图**——跑了哪些命令、真实输出数值、没验证的局限，以及“想改情绪/激素/节律/神经元/触感……应该改哪个文件哪个符号”的对照表。
- 我们的定位：认真记下别人做过的先行工作，自己尽量做一块有用的补充。也欢迎指出遗漏的先行工作或参数错误。

## 致谢

给所有愿意给 AI 一个名字、一套记忆、一副身体和一条心跳的主人。也谢谢豆包画的小澜立绘（原图带可见水印，不随仓库分发）。祝每一位大肥鱼都能在自己的小本本里，慢慢长大。
