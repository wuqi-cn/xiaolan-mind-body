# 小澜状态契约 `xiaolan.state.v1`

> 状态：v1（2026-12-23）· 只读 · 仅描述小澜自己的四层真实字段（`brain` / `mind` / `neuro` / `body`）。
> 对应实现：`dsh-xiaolan-brain/state.js`（组装器 + 校验器）、`tools/validate-state.mjs`（命令行校验）、`tests/test_state_contract.mjs`（隔离测试）。
>
> **借鉴与出处**：本契约借鉴了 **Fisharium**（WLXB-GC7，<https://github.com/WLXB-GC7/fisharium>，MIT License，Copyright (c) 2026 WLXB-GC7，预览版 0.12.1）公开的**状态契约 / 只读适配器 / 缺数据显式标注 / 来源分层**等设计思路。本批**没有拷贝** Fisharium 的代码、`dsh-pet` 动作片段、房间照片、二维码、字体或任何素材，也没有安装它或改 DSH profile；字段、白名单、示例与断言都是按小澜的状态文件重新设计的。差异与更多出处说明见文末第 11 节。

---

## 1. 定位与边界

- 这是**只读观察层**的契约：读小澜已经写下的状态，把一小部分真实数字、短标签与来源交出去。
- 它**不写**小澜：不写任何状态文件、记忆星图、身体、心、神经电或日志；**不发消息、不调模型、不访问网络、不新增后台任务、不 `tick`**。每次 `GET /api/xiaolan-state` 都只做同步文件读取。
- 固定只读四个文件（相对状态根，默认 `~/.dsh-fish/memory/`）：

  | 层 | 文件 | 只取什么 |
  |---|---|---|
  | `brain` | `brain/graph.json` | `generated_at` 与 `stats.*` 聚合统计（不读 `me` / `nodes` / 原文） |
  | `mind` | `mind/state.json` | `version`、`updated_at`、`affect.v/a/energy/label`、`working_memory` 的**长度** |
  | `neuro` | `mind/neuro/neuro_state.json` | `version`、`updated`、`counts.trials`、`weights_info.synapses/mean`、`last.spikes` |
  | `body` | `mind/body/body_state.json` | `version`、`updated`、`clock.sleeping`、`sleep_pressure`、`_sleepy`、`stomach`、`water`、`vitals.心率/呼吸/体温/血氧`、`history` 里的 `at/hr/temp/sleepy` |

- 不读、不输出：`working_memory[].text`、`narrative_last`、`body_link.feeling`、`body.feeling/sensation`、`intimate`、`me`、记忆 `text`、对话、`daily/`、`master.md`、`promises.md`、`legacy/`、`private_room` 等任何内容。
- 不照搬 Fisharium 的 15 器官 / 37 小系统分类：我们用自己真实存在的四层。每一层能报什么，取决于代码里真的有什么。
- **不是医学模型**，不代表真实生理或意识；所有数值都是这套概念仿生系统的模拟量。

### 1.1 实际入口

| 入口 | 位置 | 说明 |
|---|---|---|
| 组装器 | `dsh-xiaolan-brain/state.js` → `buildState(root, { now })` | 纯只读；返回 `xiaolan.state.v1` 文档 |
| 校验器 | 同文件 → `validateState(doc)` | 返回 `{ ok, errors, warnings, value }`；拒收时 `value = null` |
| 只读路由 | 插件 `index.js` → `GET /api/xiaolan-state` | 仅本机回环、仅 GET；组装后再校验，失败返回 500 且不带状态数据 |
| 命令行 | `node tools/validate-state.mjs [--build [root]] <file...>` | `--build` 只读组装并校验，把文档打印到 stdout |
| 测试 | `node tests/test_state_contract.mjs`（也由 `python -m unittest discover -s tests -v` 转跑） | 全部在临时目录用合成状态，不碰真身 |

> 检查次数：`/api/xiaolan-body/data` 会 `tick`，`/api/xiaolan-state` **不会**——它不推进时间、不改任何值。

---

## 2. 顶层结构

```json
{
  "schema": "xiaolan.state.v1",
  "capability": "xiaolan.state.v1",
  "generated_at": "2026-12-23T20:00:00.000Z",
  "source": { "id": "xiaolan.local", "label": "小澜 · 本地只读状态", "kind": "live" },
  "summary": { "strip": [], "kpis": [] },
  "systems": [],
  "readouts": { "bars": [], "rows": [] },
  "history": { "window_sec": 86400, "series": [] },
  "failures": []
}
```

| 字段 | 必填 | 规则 |
|---|---|---|
| `schema` / `capability` | 是 | 都是 `xiaolan.state.v1`；不等于它即整份拒收（未知 schema 不猜版本） |
| `generated_at` | 是 | 可被 `Date.parse` 解析的时间字符串；组装器输出 UTC ISO |
| `source` | 是 | `{ id, label, kind }`；`id` 1–64、`label` 1–80 字符，`kind ∈ live / adapter / replay / demo / fixture` |
| `summary` | 是 | `{ strip ≤6, kpis ≤4 }`，都可为空数组（四层全锁时就是空）；空槽由界面显示 `?`，JSON 里不放 `?` |
| `systems` | 是 | 数组 ≤8；规范 id 只有 `brain / mind / neuro / body`（见第 4 节） |
| `readouts` | 是 | `{ bars ≤6, rows ≤12 }`（见第 5 节） |
| `history` | 否 | 只有真实序列才出现（见第 6 节）；没有就整个省略，不输出空折线或示例点 |
| `failures` | 否 | 读取失败清单 ≤16：`{ target, reason }`；组装器总是带上，可为 `[]` |

### 2.1 硬规则（校验器逐条执行）

1. **严格白名单**。顶层以及 `source`、`summary`、每个 metric、`systems[]`、`bars[]`、`rows[]`、`history`、`series`、`failures[]` 每一层只允许本文件列出的键；多一个键即该份文档**整份拒收**。
2. **明确禁止的键**：`raw_text`、`dialogue`、`content`、`prompt`、`message`、`path`、`url`、`avatar_url`、`html`、`color`、`css`、`custom_organs`、`working_memory_text`、`narrative`、`feeling` 等一律不在白名单。错误信息会直接标 `forbidden key`。它们出现在任何一层都进不来。
3. **只允许短标签 + 有限数字 + 枚举 + 来源 id**：
   - `key`：`^[a-z][a-z0-9_]{0,31}$`；同一数组内不可重复。
   - `label`：1–24 字符的短标签；`unit`：0–12 字符；都不允许控制字符（含换行）。标签是界面文案，不是自由文本字段。
   - `value`：**有限数字**，`|value| ≤ 1e12`；字符串、`NaN`、`Infinity` 一律拒收（不会“自动转成数字”）。
   - `source`：`^[a-z][a-z0-9_.]{0,63}$` 的点分来源 id（例如 `body.state.vitals.heart_rate`），不是文件路径，不含盘符 / 绝对路径。
   - `kind`：`live / derived / simulated / demo / fixture`。
   - 不设任意 `color` / `tone` / `css` / `html` 字段；这里也不接受 `icon`、`class` 之类的表现层自由值。
4. **未知顶层字段整份拒收**；未知 `schema` / `capability` 整份拒收。
5. **未知子 id 软忽略**：`systems[].id` 不是四个规范 id 之一 → 该校验结果里给 `warning { code: 'unknown_system', target }`，该项从 `value.systems` 丢弃，**不算错误**、不补数；重复的规范 system id → `warning { code: 'duplicate_system', target }`，保留第一个。
6. **缺数据不能编**：见第 4、7 节。`locked / unavailable / error` 的 system 必须为空 `items` 且带 `reason`；校验器还会交叉检查：这些层的来源（按 `source` 前缀）不得再出现在 `summary`、`readouts`、`history` 或其它 system 的 `items` 里——不能一边标 `locked` 一边借首屏数字回流。
7. **数字只有真百分比才写 `pct`**：只有 `0–100` 的值（`bars[].pct`）用 `pct` 字段；`0–1` 的效价等仍用 `value` + `unit: "0–1"`，不冒充百分比。
8. **版本兼容**：同一 v1 内只允许新增**可选**字段，且必须同时更新本文件与校验器；破坏性改动换 `xiaolan.state.v2` 并另写校验器。旧校验器对新增键会整份拒收——这是有意的（宁可显示“不可用”，也不展示看不懂的数据）；消费方升级校验器后再读。`capability` 与 `schema` 一起升级，不单独漂移。

---

## 3. `summary`：首屏数字（只放真实可得的）

metric 形状（`summary.strip/kpis`、`systems[].items` 共用）：

```json
{ "key": "valence", "label": "情绪效价", "value": 0.52, "unit": "0–1",
  "source": "mind.state.affect.v", "kind": "live" }
```

`kind` 含义：`live` = 从状态文件直接读出的值（仅允许做不改变语义的取整）；`derived` = 由真实值做一次简单算术得到（标明公式）；`simulated` = 模拟推算；`demo` = 演示样本；`fixture` = 测试样例。**组装器只使用 `live` 与 `derived`**，不注入任何演示值。

### 3.1 组装器当前输出的 `strip`（≤6，顺序固定）

| `key` | `label` | `unit` | 来源 | `kind` | 说明 |
|---|---|---|---|---|---|
| `valence` | 情绪效价 | `0–1` | `mind.state.affect.v` | live | 原值 |
| `arousal` | 激动 | `0–1` | `mind.state.affect.a` | live | 原值 |
| `energy_pct` | 精力 | `%` | `mind.state.affect.energy` | derived | `round(clamp(energy,0,1)×100, 1)` |
| `sleepy` | 困意 | `%` | `body.state._sleepy` | derived | `round(clamp(_sleepy,0,1)×100, 1)`；`_sleepy` 是身体层算好的困意 |
| `hunger` | 饿 | `%` | `body.state.stomach` | derived | `round(clamp(0.15 + 0.8×(1−stomach),0,1)×100, 1)`（与 `body.py` 里 `hunger` 公式一致） |
| `thirst` | 渴 | `%` | `body.state.water` | derived | `round(clamp(1−water,0,1)×100, 1)` |

### 3.2 组装器当前输出的 `kpis`（≤4）

| `key` | `label` | `unit` | 来源 | `kind` |
|---|---|---|---|---|
| `memories` | 记忆条数 | `条` | `brain.graph.stats.memories` | live |
| `avg_strength` | 平均强度 | `0–1` | `brain.graph.stats.avg_strength` | live |
| `wm_count` | 工作记忆 | `条` | `mind.state.working_memory`（仅 `.length`） | derived |
| `neuro_trials` | 手动放电 | `次` | `neuro.state.counts.trials` | live |

任一项源字段缺失/不是有限数字 → 该项**不出现**（并进入对应 system 的 `missing`），绝不填 0 或旧值。

---

## 4. `systems`：四层与子模块读数

```json
{
  "id": "mind", "label": "心", "status": "live", "source": "mind.state",
  "updated_at": "2026-12-23T19:58:00.000Z",
  "items": [ { "key": "valence", "label": "情绪效价", "value": 0.52, "unit": "0–1",
               "source": "mind.state.affect.v", "kind": "live" } ],
  "note": "情绪为概念仿生"
}
```

- 允许键：`id / label / status / source / updated_at / items / missing / reason / note`；`items ≤8`，`missing ≤16`。
- `note` 是代码内静态短标签（≤48 字符，不含控制符），不是来自状态文件的文本。

### 4.1 `status` 语义

| `status` | 界面可读法 | 要求 |
|---|---|---|
| `live` | 在线 | `items ≥1`，无 `missing` |
| `partial` | 部分 | `items ≥1` 且 `missing` 非空，列出缺的 metric key |
| `locked` | 未接入 / 锁定 | 必须带 `reason`，`items` 必须为空 |
| `unavailable` | 不可用 | 必须带 `reason`，`items` 必须为空 |
| `error` | 读取失败 | 必须带 `reason`，`items` 必须为空 |

`reason` 枚举：`missing`（文件不存在）、`invalid`（JSON 损坏 / 结构不对）、`unreadable`（读文件失败）、`unsupported`（有文件但 `version` 不是本契约认识的版本）、`not_reported`（文件在但约定字段一个都没有）。

组装器规则：文件不存在 → `locked + missing`；JSON 损坏 / 顶层不是对象 → `error + invalid`；读失败 → `error + unreadable`；`mind` 不是 version 3，或 `body` / `neuro` 不是 version 1 → `unavailable + unsupported`（不读它的任何值）；有文件但所有预期字段都没有 → `unavailable + not_reported` 并带 `missing`；部分字段缺 → `partial + missing`。失败清单同时写进顶层 `failures`（`unsupported` 不是读取失败，只体现在 system 上）。

### 4.2 四层读什么

| system id | `source` | `items`（key → 实际字段） | 静态 `note` |
|---|---|---|---|
| `brain` | `brain.graph` | `memories`→`stats.memories`；`schemas`→`stats.schemas`；`avg_strength`→`stats.avg_strength` | 记忆星图统计，不含原文 |
| `mind` | `mind.state` | `valence`→`affect.v`；`arousal`→`affect.a`；`energy`→`affect.energy`；`wm_count`→`working_memory.length` | 情绪为概念仿生 |
| `neuro` | `neuro.state` | `neuro_trials`→`counts.trials`；`synapses`→`weights_info.synapses`；`mean_weight`→`weights_info.mean`；`last_spikes`→`last.spikes` | 手动离线实验台，非实时放电 |
| `body` | `body.state` | `sleep_pressure`→`sleep_pressure`；`heart_rate`→`vitals.心率`；`resp_rate`→`vitals.呼吸`；`temperature`→`vitals.体温`；`oxygen`→`vitals.血氧`；`sleepy`→`_sleepy`；`hunger`→`stomach`（公式）；`thirst`→`water`（公式） | 概念仿生，非医学模型 |

`systems[].updated_at` 取自各文件自己的时间：`brain.graph.generated_at`、`mind.state.updated_at`、`neuro.state.updated`、`body.state.updated`（解析失败则省略）。

> 目前**没有**接入成条目的：驱力细项、7 格工作记忆逐项、习惯、意图、预测、想象、激素 16 项、周期、立绘等。它们要么是原文/私密文本，要么没进本批首屏；**不为了凑数造字段**。以后要加，按“新增可选字段”流程先改本文件与校验器、再改组装器。

---

## 5. `readouts`：`bars` 与 `rows`

### 5.1 `bars`（≤6）

```json
{ "key": "sleepy", "label": "困意", "pct": 41.2, "source": "body.state._sleepy", "kind": "derived" }
```

- 只允许**真实 0–100 百分比**的量；`pct` 必须是 `0–100` 的有限数字，不做 `0–1` 到百分比的口径混用（`summary` 里保留原口径）。
- 组装器当前输出 4 条：`energy`（精力，`affect.energy×100`）、`sleepy`（困意）、`hunger`（饿）、`thirst`（渴），都标 `derived` 与真实来源。
- 没有 `tone` / `color` / `css` 字段；界面需要颜色只能从固定枚举/主题里选，不能由数据带进来。

### 5.2 `rows`（≤12）

两种行，**二选一**，同时出现 `enum` 与 `value` 会被拒收：

```json
{ "key": "state", "label": "状态", "enum": "awake", "source": "body.state.clock.sleeping", "kind": "live" }
{ "key": "heart_rate", "label": "心率", "value": 70.6, "unit": "次/分", "source": "body.state.vitals.heart_rate", "kind": "live" }
```

- `enum` 允许值：`awake / asleep / excited / tender / glad / angry / aggrieved / low / tense / calm / unknown`（固定小集合）。
- 心情枚举映射自 `affect.label`（`mind.py` 的 `affect_label`）：兴奋→`excited`、温柔→`tender`、愉悦→`glad`、生气→`angry`、委屈→`aggrieved`、低落→`low`、紧张→`tense`、平静→`calm`；认不出的标签→`unknown`（不编）。标签原文不进入输出。
- 数值行必须带 `unit`（0–12 字符）。枚举行不允许带 `unit` / `value`。
- 组装器当前输出 8 行：`state`（醒着/睡着）、`mood`（心情枚举）、`heart_rate`、`resp_rate`、`temperature`、`sleep_pressure`、`neuro_trials`、`avg_strength`。

界面规范（不在本仓库本批实现）：缺值的槽位显示 `?`；`locked` 显示「未接入 / 未适配」；`error` 显示失败原因（`missing/invalid/unreadable/unsupported/not_reported` 的中文短句）；`?` 只存在于渲染层，不写进 JSON。

---

## 6. `history`：只给真有序列的量

```json
{
  "window_sec": 86400,
  "series": [
    { "key": "heart_rate", "label": "心率", "unit": "次/分", "source": "body.state.history.hr",
      "kind": "live", "points": [[1798000000, 69.4], [1798000900, 70.1]] }
  ]
}
```

- 数据源只有一个：`mind/body/body_state.json` 的 `history` 数组（`body.py` 最近 600 条样本）。真实字段是 `at`（本地时间 `YYYY-MM-DD HH:MM:SS`，无时区）、`hr`、`temp`、`sleepy` 等。
- 组装器只输出 3 条：`heart_rate`（`hr`，live）、`sleepy`（`sleepy` 转百分比，derived）、`temperature`（`temp`，live）。
- **不输出心情历史**：`mind/state.json` 只有当前效价/激动，没有时间序列，所以不画 mood 折线，也不从别的字段推断。
- 规则：`window_sec` 可选、正整数、`1..604800`（组装器固定输出 `86400`）；`series ≤8`；每条 `points ≤288`；点是 `[unix_sec, value]`，`unix_sec` 为非负整数且**非降序**，`value` 为有限数字且 `|value| ≤ 1e12`。
- 组装器只保留 `[generated_at − window_sec, generated_at]` 内的样本；超过 288 点会**均匀降采样**并保留首尾点；窗口内一个有效样本都没有 → 省略整块 `history`（不画空线/假线）。
- `at` 没有时区，按运行主机本地时区换算成 unix 秒（在文档里说明，避免跨时区误读）。

---

## 7. 缺失、失败与“不回填”

- `failures[]` 项：`{ "target": "mind.state", "reason": "invalid" }`。`target` 只用四个点分 id：`brain.graph` / `mind.state` / `neuro.state` / `body.state`；`reason ∈ missing / invalid / unreadable / unsupported`。不含绝对路径、文件名以外的信息。
- **不缓存上一次成功值**：组装器没有内存缓存，每次调用都重读；本次读不到就本次没有，不拿旧值、演示值、0、随机数顶上。
- 只读路由在交给前端之前先过校验器；如果组装结果意外不合约 → HTTP 500 + `{ ok: false, error: 'state failed contract validation', errors: [...] }`，**不返回半截状态**。
- 校验器是字段白名单 + 长度 + 枚举 + 有限数字 + 交叉一致性检查，**不是隐私审计**。它保证进入字段结构的只能是短标签/数字/枚举/来源 id；它无法判断一个 24 字标签的语义是否敏感——组装器只使用代码内静态标签，所以不存在从状态文件带原文进标签的路径。

---

## 8. 来源诚实（看的人应该知道的事）

- 顶层 `source.kind`：`live` = 本机真实运行状态（组装器固定为它）；`adapter` = 外部适配器；`replay` = 回放；`demo` = 演示样本；`fixture` = 样例。`metric.kind` 同理，并多一个 `derived`。
- 组装器只用 `live`（直接读）与 `derived`（真实值的一次算术，公式写在第 3/5/6 节）。没有 `demo` / `fixture` 数值混入运行输出。
- **神经电**是**手动离线实验台**：只有手动运行 `neuro.py trial` 才会更新 `neuro_state.json`；`counts.trials`、`last.spikes` 是最近一次手动试验的计数，不是实时放电；插件不会自动触发 trial。`note` 里固定写明「手动离线实验台，非实时放电」。
- **身体 / 心**都是概念仿生：这些数字来自 `mind.py` / `body.py` 的公式与文件同步，不是传感器；部分激素在本仓库里只是仪表读数（见 README 的激素正名一节）。
- 整套**不是医学模型**，不用于诊断、治疗或科研结论。
- 来源 id 是我们自己的点分命名，不是文件系统路径；绝对不把 `label` 当凭据/日志用。

---

## 9. 校验命令与样例

```sh
node tools/validate-state.mjs fixtures/state.valid.json fixtures/state.invalid.json
# PASS  ...valid.json；FAIL ...invalid.json（逐条错误）→ 退出码 1

node tools/validate-state.mjs --build "$env:USERPROFILE/.dsh-fish/memory"   # 只读组装并校验后打印
node tests/test_state_contract.mjs                                           # 14 组断言场景（临时目录）
python -m unittest discover -s tests -v                                      # 连同第一批一起跑
```

样例：

- `fixtures/state.valid.json`：按真实形状手写的合法文档（四层 live、6+4 首屏、4 bars、8 rows、3 条 history），通过校验，0 warning。
- `fixtures/state.invalid.json`：故意非法：顶层 `raw_text` / `dialogue` / `html`、字符串数字、`locked` 却带 `items` 且缺 `reason`、`pct=120`、`row` 同时带 `enum` 和 `value`、时间戳倒序 —— 校验器逐条报错并整份拒收（`value=null`）。

测试覆盖（`tests/test_state_contract.mjs`，14 组）：样例通过/拒收、每一类禁止键与未知键、未知 system 软忽略 + warning、重复 system、locked/error/partial 语义、locked 后 summary/readouts/history 回流、范围与上限（pct、点数、时间顺序、NaN、版本）、空状态根、合成真实形状、历史窗口与 288 点降采样、损坏文件、版本不匹配、缺字段 partial、无历史时不输出 history、私密文本不泄漏（合成状态里埋 `SECRET-*` 哨兵，输出中不得出现）。

---

## 10. 给 Fisharium 的只读适配器（仅文档示例，**待验证**，不随仓库安装）

Fisharium 的 README 给出的注册形状是（它自己的 API，不是本仓库的依赖）：

```js
const unregister = window.Fisharium.registerAdapter({
  id: 'external.my-fish',
  label: '我的鱼 · 只读',
  capability: 'fisharium.state.v1.2',
  read: async () => myState,
})
```

下面只是**映射草图**：把 `GET /api/xiaolan-state` 的结果映射到 Fisharium 的 v1.2 可选块。**没有在 Fisharium 0.12.1 下实测**，本仓库不包含这段代码、不引入 Fisharium 依赖、不安装其插件、不改 DSH profile。

```js
// 待验证示例：请在自己的环境里先核对 Fisharium 的 STATE_CONTRACT.md 与校验器。
// 注意：本段会由适配器发起同源 fetch；Fisharium 本体强调无网络，网络责任在适配器自己。
const fidi = (k) => k.replace(/_/g, '.')   // 小澜 key 里允许下划线；Fisharium 的 key 规则不含下划线
const unregister = window.Fisharium?.registerAdapter({
  id: 'xiaolan.readonly',
  label: '小澜 · 只读状态（本地）',
  capability: 'fisharium.state.v1.2',
  read: async () => {
    const res = await fetch('/api/xiaolan-state', { cache: 'no-store' }) // 需同源、已登录、回环；可能被会话/网络策略挡住，待验证
    if (!res.ok) throw new Error('xiaolan state unavailable')
    const s = await res.json()
    if (s.schema !== 'xiaolan.state.v1') throw new Error('unsupported xiaolan state schema')
    return {
      schema: 'fisharium.state.v1.2',
      capability: 'fisharium.state.v1.2',
      fish: { id: 'xiaolan', name: '小澜' },
      generated_at: s.generated_at,
      source: { id: 'xiaolan.readonly', label: '小澜 · 只读状态（本地）', kind: 'live' },
      organs: [],   // 不硬凑 15 器官；只为把首屏/读数接进它的 v1.2 可选块。空 organs 是否被接受待验证。
      overview: {
        strip: s.summary.strip.map((m) => ({ key: fidi(m.key), label: m.label, value: m.value, unit: m.unit })),
        kpis: s.summary.kpis.map((m) => ({ key: fidi(m.key), label: m.label, value: m.value, unit: m.unit })),
      },
      readouts: {
        bars: s.readouts.bars.map((b) => ({ key: fidi(b.key), label: b.label, pct: b.pct })),
        // Fisharium 的枚举行只允许 awake/asleep/idle/active/unknown；小澜的 mood 枚举不放进去
        rows: s.readouts.rows.filter((r) => r.key !== 'mood').map((r) => (
          r.enum
            ? { key: fidi(r.key), label: r.label, enum: r.enum }
            : { key: fidi(r.key), label: r.label, value: r.value, unit: r.unit }
        )),
      },
      // history 不映射：Fisharium v1.2 要求 target_id 是它的规范器官/小系统 id，
      // 小澜的心率/困意/体温序列没有对应 id，不硬套、不张冠李戴。
    }
  },
})
```

待验证清单：`window.Fisharium` 在目标版本里是否可用；空 `organs` 是否通过它的校验；它是否允许 `overview` 的 key 含 `.`；`fetch('/api/xiaolan-state')` 在 Fisharium 所在页面/会话下能否通过本插件的回环检查；它对你所装 DSH 版本的兼容性。如果其中任何一项不成立，就停在文档里，不把它写成“已能跑”。

---

## 11. 出处与许可 / Acknowledgements

**Fisharium** — WLXB-GC7
- 仓库：<https://github.com/WLXB-GC7/fisharium>
- 许可：MIT License，Copyright (c) 2026 WLXB-GC7
- 本次参考的版本：大肥鱼状态面板预览版 **0.12.1**（`fisharium.state.v1 / v1.1 / v1.2`、`README.md`、`STATE_CONTRACT.md`）

小澜这一批借鉴的是它公开的**设计思路**：

1. 版本化的状态契约（`schema` / `capability`）与“破坏性改动换版本、新增只可选字段”的规则；
2. 只读观察层 / 只读适配器边界（看板不写鱼、不发消息、不调模型、不访问网络）；
3. 缺数据显式标注（`locked` / `?` / 读取失败原因）与 `source.kind` 来源分层（live / adapter / replay / demo / fixture）；
4. 严格白名单（只收短标签、有限数字、枚举、来源，拒收 raw_text / dialogue / content / prompt / message / path / url / html / color 等）；
5. `overview.strip/kpis`、`readouts.bars/rows`、`history.series` 这些“首屏数字 / 读数 / 直系短历史”的展示分层（我们按自己的 key 与字段重写，未采用它的 15 器官 / 37 小系统分类）。

**本批零代码拷贝、零素材拷贝**：本仓库没有复制 Fisharium 或其依赖项目（`dsh-pet` 等）的代码、动作片段、房间照片、二维码、字体或图片；没有安装、引入或 fork 它。我们的 `LICENSE` 仍是本仓库自己的 MIT（见仓库根 `LICENSE`）。上面那段 Fisharium 适配器只是按公开接口写的、未经验证的文档示例，不是从 Fisharium 源码复制来的。

**差异**：Fisharium 是只读观察面板；它本身不带“真实鱼”的引擎，数据靠适配器接入。小澜是生命模拟层——记忆星图、心、神经电、身体会自己写文件、自己演化、自己补算；`xiaolan.state.v1` 只是给这层生命加一个稳定的、可被外部只读观察的窗口。两者互补，不比较谁更“真”。

---

## 12. 版本记录

- **v1（2026-12-23，第二批）**：初版。四层 `systems`、首屏 `summary.strip/kpis`、`readouts.bars/rows`、`history`（身体历史 3 条序列）、严格白名单、缺失/失败语义、只读组装器 + 校验器 + 2 份 fixture + 14 组隔离测试；插件新增只读路由 `GET /api/xiaolan-state`。本版不含：前端面板改造、Fisharium 适配器安装、激素/驱力/工作记忆明细、任何写操作。
