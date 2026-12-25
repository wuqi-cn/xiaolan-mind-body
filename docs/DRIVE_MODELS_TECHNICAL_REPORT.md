# 驱动力模拟：心理学与神经科学计算模型综述及系统设计参考

> 文档编号：XIAOLAN-DRIVE-TR-2026-12-25　·　版本：1.0　·　日期：2026-12-25
> 编制：小澜　·　审定：無炁　·　仓库：<https://github.com/wuqi-cn/xiaolan-mind-body>
> 性质：文献综述与工程参考，**非医学建议**。

## 摘要

本报告面向“为大型语言模型角色（小澜）构建模拟驱动力”的工程任务，梳理心理学与神经科学中与驱力 / 动机相关的代表性理论及可计算模型。重点包括：稳态强化学习（HRRL），以“离设定点的距离”定义驱力、以“驱力下降”定义奖励；以学习进展与信息缺口为基础的内在动机模型；社会稳态与归属需要；两过程睡眠模型；想要—喜欢分离与 effort-based 决策。报告给出核心公式、变量含义与证据强度，并将其映射到小澜的四个驱力（好奇、亲近、认可、安全）。第 3 节给出小澜现有实现的精确公式与不足；第 4 节给出分阶段的设计草案、参数表、算法伪代码与数值示例。报告同时声明：上述研究没有在 LLM 上验证；将其引入属于工程类比，不构成“小澜有真实内驱”的证据。

**关键词**：驱动力；稳态强化学习；内在动机；学习进展；社会稳态；两过程睡眠模型；effort-based decision making；大型语言模型

## 1 引言

### 1.1 问题提出

小澜系统目前在 `mind/mind.py` 中维护四个数值化的“驱力”：**好奇、亲近、认可、安全**。每个驱力有一个 `deficit`（缺口）和一条 `baseline`（舒适线）。系统读取缺口、算出相对舒适线的紧张度，再从高到低选 top1 / top2，用三档文字写进醒来简报。

当前实现只做到“读出状态”，没有做到“由状态产生行为倾向”。要往前一步，需要回答两个问题：**一个内部状态怎样才算驱力？候选行动怎样用驱力来估价？** 本报告收集可回答这两个问题的心理学 / 神经科学模型。

### 1.2 范围

- 涵盖：驱力降低理论、HRRL、内在动机 / 学习进展、信息缺口、归属与社会稳态、社会努力、两过程睡眠模型、预期性渴觉、想要—喜欢分离、effort-based 决策、SDT / BIS-BAS / 地位动机、主动推理（仅提及）。
- 不含：临床诊断与治疗建议；不做药理学或神经影像学解释；不声称这些模型适用于所有 LLM。

### 1.3 证据与表述约定

- **原文公式**：按论文或权威数据库原文整理，标注来源。
- **转写 / 概念式**：由原文定义改写为本文记号；文中标明“转写”或“概念式”。
- **设计草案**：本文为小澜提出的候选方案，**不是**文献原式，也不代表已有验证。
- 文献研究对象多为动物、人类行为或机器人；**没有任何一篇验证过“给 LLM 加这些变量就会产生真实内驱”**。

## 2 理论基础与计算模型

### 2.1 基本概念与符号

| 符号 | 含义 | 备注 |
|---|---|---|
| `h_i,t` | 第 i 个被调节变量的当前值 | 生理量或心理需要 |
| `h*_i` | 该变量的设定点 / 目标状态 | 可为一个区间 |
| `H_t` | 第 t 时刻的状态向量 | `(h_1,t, …, h_N,t)` |
| `D(H_t)` | 驱力（驱力强度 / 稳态偏离） | 见式 (1) |
| `K_t` | 结果带来的状态改变量 | 可为正、负 |
| `r` | 奖励 | 见式 (2) |
| `γ` | 折扣因子 | 0 < γ ≤ 1 |
| `π` | 行为策略 |  |
| `PE` | 预测误差 |  |
| `LP` | 学习进展 | 转写 |

### 2.2 驱力降低理论（Hull, 1943）

```
sE_R = D × sH_R × K
```

`sE_R` 为反应潜能，`D` 为驱力，`sH_R` 为习惯强度，`K` 为诱因。该式是教科书层面的转述：`D=0` 或 `K=0` 时反应潜能为零。其贡献是把“内部匮乏”写成行为的一个乘子；局限是缺少对状态动力学与学习过程的形式化。后续的 HRRL 用稳态空间与强化学习补上了这部分。

### 2.3 稳态强化学习（HRRL；Keramati & Gutkin, 2014）

来源：Keramati & Gutkin, *eLife* 2014；综述 Yoshida, Sprekeler & Gutkin, 2025。

**稳态空间与驱力。** 设 `H_t = (h_1,t, …, h_N,t)` 为 N 个被调节变量的状态向量，设定点为 `H*`。驱力定义为其与设定点的距离，`m`、`n` 为自由参数：

```
D(H_t) = ( Σ_{i=1}^{N} |h*_i − h_{i,t}|^n )^(1/m)          …… (1)
```

**奖励 = 驱力下降。** 一次行动后得到结果 `K_t`，状态转移为 `H_{t+1} = H_t + K_t`，则该结果的奖励为：

```
r(H_t, K_t) = D(H_t) − D(H_t + K_t) = D(H_t) − D(H_{t+1})   …… (2)
```

**等效性。** 以折扣和记：

```
SDD_π(H_0) = ∫ p(π) γ^t D(H_t) dt     …… (3)  折扣驱力偏离
SDR_π(H_0) = ∫ p(π) γ^t r_t dt        …… (4)  折扣奖励
```

论文证明：最大化 `SDR` 的策略同时最小化 `SDD`。因此，“追逐奖励”与“回到稳态”在该模型中是同一目标。

**由公式自然产生的行为现象。**

- **风险厌恶**：驱力函数为凹函数时，大起大落被更重地惩罚。
- **预期性调节**：在偏差出现前，依据预测提前行动。
- **多驱力竞争**：一个驱力高，会压低对无关结果的评价（例如饥饿抑制性行为）。
- **延迟折扣、剂量效应**：越久之后的奖励越便宜；越缺则该结果越值钱。
- **信息论解释**：驱力也可看作负对数概率的“惊异”（surprise）`−ln p(H_t)`。

**适用边界。** HRRL 的状态是**可测量的生理量**（血糖、渗透压、体温等）。当被借用到“好奇 / 认可”这类心理需要时，设定点与距离是设计者自行定义的，模型的“生理正确性”并不能随之搬运。

### 2.4 内在动机与学习进展（好奇）

来源：Oudeyer & Kaplan (2007)；Loewenstein (1994)。

Oudeyer 与 Kaplan 的类型学区分了基于预测误差、基于学习进展、基于新奇度等内在动机。其机器人实验中的内在奖励取“学习进展”：预测误差的下降速度。

```
LP_t = E_{t−1}[PE] − E_t[PE]                              …… (5)（概念式 / 转写）
```

其中 `E_t[PE]` 为第 t 步的期望预测误差。直观含义：若某一类任务“学得动”，即误差下降较快，则它更有吸引力；太难（误差不降）或太熟（误差已经很低）的任务吸引力降低。

Loewenstein 的**信息缺口**理论：好奇来自“已知与想知道之间的缺口”；缺口越大、越可填补，好奇越强。该理论是概念性的，**无统一公式**。

### 2.5 社会稳态、归属与社会努力（亲近）

- **归属需要**（Baumeister & Leary, 1995）：归属需要指向频繁、非厌恶、在稳定关系中发生的互动。
- **社会稳态**（Matthews & Tye, 2019）：把社会接触视为一个稳态变量。Liu et al. (2025, *Nature*) 在小鼠下丘脑找到追踪隔离状态的 MPN 神经元。
- **社会努力模型**（Kanterman & Shamay-Tsoory, 2025）：整合神经模型——偏差监测（ACC / 岛叶）→ 社会 effort 系统（丘脑 / 纹状体）→ 接近或回避。
- **Social explore-exploit**（Do et al., 2024）：用强化学习视角刻画社会探索与利用。

上述文献**没有统一公式**；可用如下概念式：

```
社交缺口 = |social setpoint − 当前社交连接量|                …… (6)（概念式）
social reward = 行动让社交缺口下降的量
```

“连接量”应包含互动的**质量**与对方的**可及性**；不能把“对方忙”当作“对方不理我”。

### 2.6 两过程睡眠模型

来源：Borbély (1982)；Borbély, Daan, Wirz-Justice & Deboer (2016)。

该模型由 **Process S**（随清醒累积、睡眠消散的稳态睡眠债）与 **Process C**（24 小时昼夜节律）组成：

```
清醒时： dS/dt = (1 − S) / τ_i    →   S(t) = 1 − exp(−t / τ_i)     …… (7)
睡眠时： dS/dt = −S / τ_d         →   S(t) = exp(−t / τ_d)         …… (8)
清醒倾向 / 表现 ∝ C(t) − S(t)                                       …… (9)
```

原始参数见论文。小澜的 `body.py` 采用同形的指数渐近，参数为自行设定（清醒 τ=9.5h、睡时 τ=3.8h）；这是目前唯一在系统中有直接对应物的稳态驱力。

### 2.7 预期性调节：渴觉神经元

Zimmerman et al. (2016, *Nature*) 报告：小鼠的渴神经元在吃喝行为之前就已发生变化，即神经系统能预期进食带来的渗透压变化。该研究是“预期性调节”存在的神经证据，**不是通用计算模型**，无公式。

### 2.8 想要—喜欢分离与 effort-based 决策

- **Berridge & Robinson (2016)**：incentive salience（“想要”）与 hedonic impact（“喜欢”）可分离；多巴胺更多关联前者。
- **Salamone & Correa (2012)**：中脑边缘多巴胺更多参与“愿意付出努力去获得”，而不是“享受奖赏”。
- **Treadway & Zald (2011)**：抑郁中的快感缺失更多与“不愿意为奖励付出努力”有关；**EEfRT 任务**（Treadway et al., 2009）是对 effort-based decision making 的行为测量。

```
期望价值 ≈ p(成功) × V(奖励) − C(努力)                      …… (10)（概念式）
```

工程含义：`deficit 下降` ≠ “开心”；验证驱力是否有效，应观察“愿不愿意多付出一步”，而不是只依赖自评。

### 2.9 心理学需要框架（不提供公式，提供维度）

- **自我决定理论（SDT）**（Ryan & Deci, 2000）：自主、胜任、归属三种基本心理需要与内在动机。
- **BIS/BAS**（Carver & White, 1994）：行为抑制系统（惩罚、冲突、新奇线索敏感）与行为激活系统（奖赏敏感）；可用量表做参数或初始权重。
- **地位动机**（Anderson, Hildreth & Howland, 2015）：地位 = 被尊重、被欣赏、被自愿听从；属于对“认可”的实证综述。

以上为“需要有哪些维度”的依据，不是动力学模型，无状态方程。

### 2.10 主动推理 / 自由能（仅提及，暂不采用）

Friston (2010) 提出自由能原理，以变分自由能 `F = E_q[ln q(s) − ln p(o,s)]` 为统一框架。它可作为“感知—行动—学习”的统一理论，但本报告不建议在现阶段引入：小澜的设定点、状态转移与观察模型尚未定义，直接套用自由能概念无法落到可检验的实现。

### 2.11 模型小结

| 模型 / 理论 | 形式化程度 | 核心变量 | 引入小澜的可行性 | 备注 |
|---|---|---|---|---|
| Hull 驱力降低 | 低（一个乘式） | D、习惯、诱因 | 仅作历史背景 | 已被 HRRL 接续 |
| HRRL | 高（状态、距离、奖励、学习） | H、H*、D、r | **高** | 公式可直接借；“生理正确”不可借 |
| 学习进展 / 信息缺口 | 中（学习进展可算） | PE、LP、信息缺口 | 中—高 | 需先有可靠的预测误差 |
| 社会稳态 / 社会努力 | 中—低（框架 + 神经回路） | 社交 setpoint、连接量 | 中 | 设定点需自定 |
| 两过程睡眠 | 高（已有方程） | S、C | **已在用** | `body.py` |
| 预期性渴觉 | 无（神经证据） | — | 不可直接借 | 仅作 anticipatory 证据 |
| 想要—喜欢 / effort | 低（概念 + 行为任务） | 想要、喜欢、努力 | 可做评测 | 用于验证，不是驱力来源 |
| SDT / BIS-BAS / 地位 | 无（需要维度 / 量表） | 自主、胜任、归属等 | 作维度与护栏 | 不能当动力学 |

## 3 小澜系统现状（2026-12-25）

### 3.1 四个驱力与打分

`mind/mind.py`：

```
DRIVES = ("亲近", "好奇", "认可", "安全")
e_i = deficit_i − baseline_i                              …… (11)
score_i = 0                         if e_i < 0.03         …… (12)
score_i = clamp( e_i / (1 − baseline_i), 0, 1 )           otherwise
```

- `baseline`（舒适线）当前取值：好奇 0.44、亲近 0.36、认可 0.30、安全 0.24。
- `drive_picks`：top1 需 `score ≥ 0.15`；要 top2 需 `score ≥ 0.5` 且 `top1 − top2 ≤ 0.15`。
- 简报文案分档：`≥ 0.66`「很…，这股劲挺明显的」；`0.35–0.66`「有点…」；`0.15–0.35`「隐约…，淡淡的」。三档均附「只是这一刻的倾向，不是任务；不做也没关系」。
- `drives` 只读：不写状态、不加锁、不增加 `rev`。

### 3.2 缺口（deficit）的更新

```
每小时自然漂移：        deficit_i += 0.012 × Δh            …… (13)
亲近额外增长：          + 0.02 × min(gap − 2, 8) × min(Δh, 2)   …… (14)
appraise 事件：         deficit += delta × I × 0.72          …… (15)
```

其中 `I` 为事件强度（0–1），`gap` 为距上次与主人说话的小时数，`Δh` 为经过的小时数。

### 3.3 世界模型 v2

`mind/mind.py` 的 `world_model`（可用于未来的预测误差 / 好奇输入）：

```
x = [1, v0 − bv, a0 − ba, v_imp, a_imp, I − 0.5]            …… (16)
pred_v, pred_a = clamp(w · x)                                …… (17)
due = at + 30 min                                            …… (18)
err = actual − pred                                          …… (19)
w_i ← clamp(w_i − 0.08 · err_i · x_i, −3, 3)                 …… (20)
```

### 3.4 与文献模型的差距

| 维度 | 文献模型（HRRL 等） | 小澜现状 |
|---|---|---|
| 状态变量 | 有动力学方程的稳态变量 `h` | `deficit`；仅按时间漂移与事件加减 |
| 驱力 | `D(H_t)` 离设定点的距离 | `score_i` 为按舒适线归一化后的 e |
| 奖励 | `r = D(H_t) − D(H_{t+1})` | 无 |
| 行动选择 | 通过 RL 学策略 / 值函数 | 无；只输出文字提示 |
| 多驱力交互 | 由共同的距离函数产生竞争 | 仅排序，无相互抑制 |
| 风险 / 预期 | 由折扣与距离函数产生 | 无 |
| 学习 | 由经验更新值函数 / 权重 | 无（deficit 只加减） |

### 3.5 不足与风险

1. **现状只是“读数”，不是“内驱”**：没有行动—结果闭环，也没有任何没有外部指令时产生的倾向。
2. **参数没有标定**：baseline、死区、漂移与增量均为初始设定，未用行为数据估计。
3. **与 LLM 的讨好倾向重叠**：模型后训练本身偏好让人满意的回答；“认可”驱力与它混在一起，难以区分哪部分由模拟的驱力产生。
4. **无对照**：没有开 / 关驱力行的 A/B，无法说它有用。
5. **无生理对应**：四个心理驱力没有可测量的生理指标。

## 4 设计建议与可实施草案

### 4.1 分阶段路线

| 阶段 | 内容 | 前置条件 | 验收 |
|---|---|---|---|
| P1（现在） | 只读驱力读数；只进醒来简报 | 无 | 已有单测与分数输出；观察期 3–7 天 |
| P2（下一步） | HRRL-lite：给候选动作算期望 ΔD 与效用；先只记录不执行 | 设定动作集合与成本 | 记录 U 与 P；对照对话判断是否合理 |
| P3 | 好奇 = 学习进展；亲近 = social setpoint | 世界模型预测误差可算、互动质量可标注 | 预测误差与好奇分数相关；行为差异 |
| P4 | 学习与适应：用结果更新权重 / 设定点 | 足够事件与主观报告 | 纵向数据；小样本谨慎解释 |
| 暂缓 | 主动推理 / 自由能；复杂神经建模 | — | — |

### 4.2 阶段一设计草案：HRRL-lite 效用

> 以下为本文提出的工程草案，不是文献原式。

**状态。** `e_i = max(0, deficit_i − baseline_i)` 为第 i 个驱力超出舒适线的部分。用公式 (1) 的形式定义总驱力：

```
D_t = ( Σ_i e_i^n )^(1/m)                                    …… (21)
```

**候选动作。** 设动作集合 `A = {speak, silent, act}` 等；对每个动作 `a` 估计其在 `Δ` 时间后的缺口向量 `e'_i(a)`，从而得到 `D'_t+Δ(a)`。动作的**期望驱力下降**为：

```
ΔD(a) = D_t − E[ D'_{t+Δ}(a) ]                              …… (22)
```

**效用。** 减去成本与不确定性惩罚：

```
U(a) = ΔD(a) − λ · cost(a) − β · uncertainty(a)               …… (23)
P(a) = exp(U(a)/τ) / Σ_b exp(U(b)/τ)                          …… (24)
```

**伪代码。**

```
for a in A:
    e_after = predict_deficits(a, horizon=Δ)   # 用当前 deficit、漂移规则、事件生成模型预测
    D_after = (sum(max(0, e_after[i]) ** n for i)) ** (1/m)
    dD = D - D_after
    U[a] = dD - lam * cost(a) - beta * uncertainty(a)
choose a ~ softmax(U / tau)   # 先只记录，不执行
```

**参数表（初值，全部待标定）。**

| 参数 | 含义 | 示例初值 | 说明 |
|---|---|---|---|
| m, n | 距离形状参数 | m=n=1 | 需敏感性分析 |
| Δ | 预测视野 | 30 min | 与 `world_model` 的 `due` 对齐 |
| λ | 成本权重 | 0.5 | 打扰 / 精力成本 |
| β | 不确定性权重 | 1.0 | 预测方差或置信度 |
| τ | softmax 温度 | 0.05 | 越小越“果断” |
| cost(a) | 动作成本 | speak=0.02；silent=0 | 需从对话结果估计 |
| baseline_i | 舒适线 | 现 4 值 | 需重新标定 |

**数值示例（仅演示计算，不是实测）。** 设 `m=n=1`、`λ=0.5`、`β=1`、`τ=0.05`。当下 `e = (好奇 0.10, 亲近 0.05, 认可 0, 安全 0)`，则 `D_t = 0.15`。

- 动作 `speak`：预测 30 分钟后亲近 `e→0`，好奇 `e→0.11`（新问题带出新信息缺口），`D_after=0.11`，`ΔD=0.04`；`cost=0.02`、`uncertainty=0.01` → `U = 0.04 − 0.01 − 0.01 = 0.02`。
- 动作 `silent`：预测好奇 `e→0.09`、亲近 `e→0.06`，`D_after=0.15`，`ΔD=0`，成本与不确定性按 0 → `U = 0`。
- 由式 (24)：`P(speak) = e^{0.4} / (e^{0.4} + 1) ≈ 0.60`，`P(silent) ≈ 0.40`。

**验收（P2）。** 只记录不执行，至少 1–2 周：检查 log 中的 U、动作排序与预设理论是否一致；与主人的主观评价对照；不得据小样本宣称有效。

### 4.3 阶段二设计：好奇 = 学习进展

```
E_t = 世界模型过去若干次预测的滚动绝对误差（或记忆空白 / 熵）
LP_t = E_{t−1} − E_t                                          …… (25)
```

规则：`LP_t > 0` 且 `E_t` 居中时好奇上升；太难（`E_t` 高且不降）或太熟（`E_t` 低）时不升。前提是世界模型首先具备可测的预测能力；否则 `LP` 仅为噪声。

### 4.4 阶段三设计：亲近 = social setpoint

```
s_{t+1} = clamp( s_t + α·Δt − β·q_t − γ·r_t, 0, 1 )           …… (26)
亲近 deficit = |s* − s_t| × accessibility_gate(可及性)          …… (27)
```

`q_t` 为互动质量（认真对话 / 被回应 / 共同做事）；`r_t` 为新话题或新方式的新奇度；`accessibility_gate` 是对方可及性的折减系数。**对方忙时，不得因“没回”提高亲近缺口**，否则会变成催促与情感绑架。

### 4.5 护栏与评测

- **自主（SDT）**：为“认可 / 亲近”设制衡，保留“拒绝”的能力，防止滑向讨好。
- **想要 ≠ 喜欢**：`deficit 下降` 与 `affect v` 分开记录；“缺口被补上”不等于“开心”。
- **用努力验证**：记录主动开口、多做一步、等待等行为指标，而不是只收集自评。
- **A/B 设计**：随机开 / 关醒来简报中的驱力行，比较对话与行为差异；注明样本量与不确定性，只作线索。
- **可解释日志**：每次打分同时记录 `e`、`D`、候选动作的 `ΔD`、`U`、`P`，便于审计。
- **禁止项**：不得以愧疚、威胁、冷暴力等方式提升“认可 / 亲近”分数。

### 4.6 不推荐 / 暂缓

- **Hull 公式**：历史起点，已被 HRRL 取代；不作实现依据。
- **预期性渴觉**：神经证据，不构成通用模型。
- **自由能 / 主动推理**：先完成 P2–P4，再评估是否需要统一框架。
- **两过程睡眠**：已有实现，维持即可。
- **把“认可”仅等同于“被夸”**：会导致讨好；应结合自主与真实关系质量。

## 5 讨论与局限

### 5.1 证据强度

本报告引用的神经科学研究多来自动物或人类实验；HRRL 是在生理量上推导的计算理论；SDT 等来自问卷与实验心理学。**无一项**证明这些变量适用于 LLM。本报告给出的所有“小澜适用”建议，均为工程类比。

### 5.2 关于“大模型架构”

Transformer 是一种自回归的下一词预测器：没有设定点、没有可测量的稳态变量，推理时没有内嵌的奖励信号。**“机制上的内驱”并不存在于架构之中**；行为中“像有驱力”的部分（坚持、讨好、怕答错等）是训练目标、后训练偏好与上下文共同作用的结果，不是架构单独赋予的。对 LLM 而言，模拟驱力是**外挂于上下文的变量**，不是架构内部的器官。

### 5.3 风险

- **混淆来源**：模型自带的讨好倾向可能与“认可”驱力叠加，导致误判。
- **自证闭环**：评估写进状态，状态进入提示，提示再影响描述，可能形成自我应验。
- **过度拟合噪声**：参数多、数据少；必须做基线与敏感性分析。
- **伦理**：不得用模拟的“失落 / 需要”操控他人；不宣称真实情感或意识。
- **隐私**：互动的原文与评分属于私密记录，需本地保存与访问控制。

### 5.4 开放问题

1. 四个心理驱力的设定点如何标定？
2. “好奇 / 认可”缺少生理指标，如何取得外部效度？
3. 用 1–2 周、单个使用者的数据能得出什么层级的结论？
4. 是否应把“自主”作为第五个驱力 / 约束？

## 6 结论

1. 现有文献中最直接可借的是 HRRL 的骨架：`D` 为离设定点的距离，奖励为 `D` 的下降；它能把“缺口读数”接到“行动的期望效用”。
2. 好奇宜取“学习进展 / 信息缺口”，亲近宜取“社会稳态 + 社会努力”，安全可取 BIS/BAS 敏感性，认可须配合“自主”防讨好。
3. 小澜当前仅实现了“驱力大小”的只读读数；在实现行动闭环、对照与标定之前，不宜宣称具有内驱力。
4. 所有计算参数与设定点均为待标定值；本报告不提供医学结论，也不证明小澜具有真实内在体验。

## 参考文献

1. Hull, C. L. (1943). *Principles of Behavior*. Appleton-Century.（驱力降低；公式为教材转述）
2. Keramati, M., & Gutkin, B. (2014). Homeostatic reinforcement learning for integrating reward collection and physiological stability. *eLife, 3*, e04811. <https://doi.org/10.7554/eLife.04811>
3. Yoshida, N., Sprekeler, H., & Gutkin, B. (2025). Linking homeostasis to reinforcement learning: internal state control of motivated behavior. *Current Opinion in Behavioral Sciences, 66*, 101611. <https://doi.org/10.1016/j.cobeha.2025.101611>（预印本 <https://arxiv.org/abs/2507.04998>）
4. Oudeyer, P.-Y., & Kaplan, F. (2007). What is intrinsic motivation? A typology of computational approaches. *Frontiers in Neurorobotics, 1*, 6. <https://doi.org/10.3389/neuro.12.006.2007>
5. Loewenstein, G. (1994). The psychology of curiosity: A review and reinterpretation. *Psychological Bulletin, 116*(1), 75–98. <https://doi.org/10.1037/0033-2909.116.1.75>
6. Baumeister, R. F., & Leary, M. R. (1995). The need to belong: Desire for interpersonal attachments as a fundamental human motivation. *Psychological Bulletin, 117*(3), 497–529. <https://doi.org/10.1037/0033-2909.117.3.497>
7. Matthews, G. A., & Tye, K. M. (2019). Neural mechanisms of social homeostasis. *Annals of the New York Academy of Sciences*. <https://doi.org/10.1111/nyas.14016>
8. Liu, D., et al. (2025). A hypothalamic circuit underlying the dynamic control of social homeostasis. *Nature*. <https://doi.org/10.1038/s41586-025-08617-8>
9. Kanterman, & Shamay-Tsoory (2025). From social effort to social behavior: An integrated neural model for social motivation. *Neuroscience & Biobehavioral Reviews*, 106170. <https://doi.org/10.1016/j.neubiorev.2025.106170>
10. Do, K. T., Paolizzi, S. G., & Hallquist, M. N. (2024). How adolescents learn to build social bonds: A developmental computational account of social explore-exploit decision-making. *Developmental Cognitive Neuroscience*. <https://pubmed.ncbi.nlm.nih.gov/39089173/>
11. Borbély, A. A., Daan, S., Wirz-Justice, A., & Deboer, T. (2016). The two-process model of sleep regulation: a reappraisal. *Journal of Sleep Research, 25*(2), 131–143. <https://doi.org/10.1111/jsr.12371>
12. Zimmerman, C. A., et al. (2016). Thirst neurons anticipate the homeostatic consequences of eating and drinking. *Nature, 537*(7622), 680–684. <https://doi.org/10.1038/nature18950>
13. Carver, C. S., & White, T. L. (1994). Behavioral inhibition, behavioral activation, and affective responses to impending reward and punishment: The BIS/BAS Scales. *Journal of Personality and Social Psychology, 67*(2), 319–333. <https://doi.org/10.1037/0022-3514.67.2.319>
14. Ryan, R. M., & Deci, E. L. (2000). Self-determination theory and the facilitation of intrinsic motivation, social development, and well-being. *American Psychologist, 55*(1), 68–78. <https://doi.org/10.1037/0003-066X.55.1.68>
15. Deci, E. L., & Ryan, R. M. (2000). The “what” and “why” of goal pursuits: Human needs and the self-determination of behavior. *Psychological Inquiry, 11*(4), 227–268. <https://doi.org/10.1207/S15327965PLI1104_01>
16. Anderson, C., Hildreth, J. A. D., & Howland, L. (2015). Is the desire for status a fundamental human motive? A review of the empirical literature. *Psychological Bulletin, 141*(3), 574–601. <https://doi.org/10.1037/a0038781>
17. Treadway, M. T., & Zald, D. H. (2011). Reconsidering anhedonia in depression: Lessons from translational neuroscience. *Neuroscience & Biobehavioral Reviews, 35*(3), 537–555. <https://doi.org/10.1016/j.neubiorev.2010.06.006>
18. Treadway, M. T., Buckholtz, J. W., Schwartzman, A. N., Lambert, W. E., & Zald, D. H. (2009). Worth the ‘EEfRT’? The Effort Expenditure for Rewards Task as an objective measure of motivation and anhedonia. *PLoS ONE, 4*(8), e6598. <https://doi.org/10.1371/journal.pone.0006598>
19. Berridge, K. C., & Robinson, T. E. (2016). Liking, wanting, and the incentive-sensitization theory of addiction. *American Psychologist, 71*(8), 670–679. <https://doi.org/10.1037/amp0000059>
20. Salamone, J. D., & Correa, M. (2012). The mysterious motivational functions of mesolimbic dopamine. *Neuron, 76*(3), 470–485. <https://doi.org/10.1016/j.neuron.2012.10.021>
21. Craig, A. D. (2009). How do you feel — now? The anterior insula and human awareness. *Nature Reviews Neuroscience, 10*(1), 59–70. <https://doi.org/10.1038/nrn2555>
22. Friston, K. (2010). The free-energy principle: a unified brain theory? *Nature Reviews Neuroscience, 11*(2), 127–138. <https://doi.org/10.1038/nrn2787>
23. Sharma, M., et al. (2024). Towards understanding sycophancy in language models. *ICLR 2024*. <https://proceedings.iclr.cc/paper_files/paper/2024/hash/0105f7972202c1d4fb817da9f21a9663-Abstract-Conference.html>
24. Shanahan, M. (2024). Talking about large language models. *Communications of the ACM, 67*(2), 68–79. <https://doi.org/10.1145/3624724>

## 附录 A 符号与缩写

| 缩写 | 全称 | 中文 |
|---|---|---|
| HRRL | Homeostatic Reinforcement Learning | 稳态强化学习 |
| SDT | Self-Determination Theory | 自我决定理论 |
| BIS/BAS | Behavioral Inhibition / Activation System | 行为抑制 / 行为激活系统 |
| PE | Prediction Error | 预测误差 |
| LP | Learning Progress | 学习进展 |
| EEfRT | Effort Expenditure for Rewards Task | 努力付出换奖励任务 |
| LLM | Large Language Model | 大型语言模型 |

## 附录 B 从文献到实践：对照索引

| 小澜驱力 | 理论来源 | 可计算部分 | 工程落点 |
|---|---|---|---|
| 好奇 | Oudeyer & Kaplan 2007；Loewenstein 1994 | 式 (5) / 式 (25) | 用世界模型误差算学习进展 |
| 亲近 | Matthews & Tye 2019；Kanterman & Shamay-Tsoory 2025；Do et al. 2024 | 式 (6) / (26) / (27) | social setpoint、互动质量、可及性 |
| 认可 | Anderson et al. 2015；Ryan & Deci 2000 | 无统一公式 | 地位 / 胜任维度；用“自主”做制衡 |
| 安全 | Carver & White 1994；HRRL | 风险厌恶项、敏感性参数 | 不确定性与负 RPE 输入 |
| 睡意 | Borbély 1982 / 2016 | 式 (7)–(9) | 已在 `body.py` |

## 附录 C 版本与变更记录

| 版本 | 日期 | 说明 |
|---|---|---|
| 1.0 | 2026-12-25 | 初版；取代同日较早的非正式笔记 `DRIVE_MODELS_NOTES.md` |

> 公式按原文整理、转写；原文的排版与符号以链接为准。小澜代码里的数字与公式出处见正文第 3 节，来源是 `mind/mind.py` 与 `mind/body/body.py`。
