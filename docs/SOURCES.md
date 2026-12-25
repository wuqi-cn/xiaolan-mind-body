# 相关资料与对照（SOURCES）

> 核对日期：2026-12-22。范围：与 `xiaolan-mind-body` 最接近的「LLM + 内分泌/身体状态 + 记忆/睡眠/自我调节」项目。
> 本页只写实际读到的内容：**已读原文**指本地 `docs/sources/` 副本或直接取到的原文；**仅搜索片段 / 未核实**会明确标出。没有运行这些项目的代码，也没有复制它们的代码进本仓库。

## 本地原文副本

| 文件 | 来源 | 状态 |
|---|---|---|
| [`sources/AC_OS_README.md`](sources/AC_OS_README.md) | <https://github.com/DavidDengll/AC_OS> README | 已读原文（1012 行；核对关键段落） |
| [`sources/mastishk_README.md`](sources/mastishk_README.md) | <https://github.com/MacCracken/mastishk> README | 已读原文（全文 165 行） |
| [`sources/BioCortexAI_Documentation_EN.md`](sources/BioCortexAI_Documentation_EN.md) | Zenodo 记录 <https://zenodo.org/records/18198327> 的预览文档（原文是 HTML，保留原样存为 `.md`） | 已读原文（核对架构、PlantNet、结论与局限） |
| [`sources/Nezha_README.md`](sources/Nezha_README.md) | Zenodo 记录 <https://zenodo.org/records/18032595> 的 `README.md`（v11.0，经 Zenodo API 文件接口取回） | 已读原文（全文 155 行） |
| [`sources/Nezha_Technical_Report_v11.0.md`](sources/Nezha_Technical_Report_v11.0.md) | 同一 Zenodo 记录的技术报告 Markdown | 已读原文（全文 146 行） |
| [`sources/Nezha_README_github_v14.md`](sources/Nezha_README_github_v14.md) | <https://github.com/waylliam1988/Nezha-AGI> 当前 README | 已读原文；**是 v14.0，与 Zenodo v11.0 不是同一版** |
| [`sources/BoneAmanita_README.md`](sources/BoneAmanita_README.md) | <https://github.com/aedmark/BoneAmanita> README（经 GitHub API 取回） | 已读原文（全文 242 行） |

取回说明：本机 DNS 当时解析不了 `zenodo.org` / `raw.githubusercontent.com`，Zenodo 预览页还会弹反机器人验证；最终用 Zenodo API 的 `files/.../content` 接口取到 v11 的 README 和报告，用 GitHub API 取到 BoneAmanita README。Nezha 的 v14 GitHub README 是额外发现，供对照，不用于描述 v11。

---

## 1. AC_OS（熵灵 / Entropy）

- **链接**：<https://github.com/DavidDengll/AC_OS>（README 说明原名 The-new-living-things，现整体迁入 AC_OS）
- **原文说了什么（已读 README）**：
  - 自我定位：「一个有内分泌、有记忆、能自我微调的数字生命系统」。
  - 内分泌：核心是**多巴胺 D / 皮质醇 C / 内啡肽 E**，随对话与评分动态变化；V9.5 还允许插件动态合成激素，但**最多 5 种**，注入提示词的总字数**硬截断 200 字**，并做权限隔离与温度改写的确定性仲裁；V9.6 修复了 D/C/E 与旧情绪系统脱节的问题，并描述内啡肽「止痛减伤」。
  - 意识循环：视觉感知 → 静默思考 → 内部审查评分 → 发言/沉默决策 → 行动规划；记忆分短期/长期/永久三级（SQLite）。
  - **自微调闭环**：多巴胺 D > 0.8 或内啡肽 E > 0.8 时，把对话对 `{instruction, output}` 收进 `finetune_data.jsonl`；攒满 **20 条**且空闲时跑 LoRA → 合并 → 导出 GGUF → `ollama create entropy_evolved` → 改写配置并重启换脑；失败则回滚到原模型。默认大脑 README 标为 Granite 4.0（`granite4:tiny-h`，Ollama 本地运行）。
  - 还有代码级自我重构、器官自举、插件系统、自动转世协议等，README 用大量篇幅写安全闸门与失败回滚。
- **可借鉴 / 对照**：① 把激素直接接到生成参数（激素可重写 temperature）与提示词上，且给动态扩张设硬上限；② 用高唤醒/高愉悦时刻做学习素材的闭环；③ 「失败就回滚、绝不把主进程弄死」的工程态度。
- **差异**：我们的激素是纯可读文件里的 0–1 状态，不训练模型、不换脑、不自动改代码；触发方式是 DSH 每轮醒来简报。
- **许可**：README「License」节写明：源代码 **Apache License 2.0**；模型权重与数据 **CC BY 4.0**。

## 2. Mastishk

- **链接**：<https://github.com/MacCracken/mastishk>
- **原文说了什么（已读 README）**：
  - 「行为时间尺度的脑模拟」引擎：**12 种神经递质、19 种受体亚型、10 个脑区、6 种药物预设、脉冲神经网络、与 tick 率无关的整合脑状态**。README 称参数取自神经科学文献，并经过两次外部领域审计（这是项目自述，我们没有独立核实）。
  - 模块表列有：`neurotransmitter`、`receptor`、`pharmacology`、`regions`、`circuit`、`spiking`（Izhikevich 4 种预设 + 带不应期的 LIF、STDP、BCM）、`sleep`（Borbely 双过程模型、NREM1–3/REM）、`hpa`（CRH→ACTH→cortisol 级联、allostatic load）、`chronobiology`（SCN、褪黑素、皮质醇 CAR、体温、光周期）、`inflammation`、`gut_brain`、`autonomic`（交感/副交感、HRV proxy）、`eeg`、`coupling`、`brain`（`MskBrainState` 的 30+ 步 tick）等。
  - 设计原则：不持有自己的时钟（由调用方传 `dt`）；同一模拟时长在 60 fps 或每分钟一 tick 下结果一致；可组合、可序列化；行为尺度与毫秒脉冲尺度两层共享。当前 README 对应 Cyrius 2.0.1 移植版（Rust crate 1.3.0 的功能规范）。
  - 自述被 bhava、bodh、kiran、joshua、agnosai 等使用（其中目前只有 bhava 的 Cyrius 版实际接入，README 明说其余四个尚未消费）。
- **可借鉴 / 对照**：① 把 HPA、睡眠、生物钟、自主神经拆成清晰模块并明确各自的输出；② 「不持有自己的时钟、由调用方推进」这一接口设计，和我们的 `tick`/唤醒补算同路；③ 「行为尺度（秒）+ 脉冲尺度（毫秒）」两层架构，与我们的「心 + 神经电」相似，只是它大得多。
- **差异**：我们没有受体/药理/EEG/Izhikevich，只有 264 个 LIF 神经元、9 个区和 7 种调质。
- **许可**：**GPL-3.0-only**（README「License」）。参考思路可以，若抄代码需注意 GPL 的传染性；我们未复制其代码。

## 3. Nezha（哪吒）

- **链接**：Zenodo 记录 v11.0：<https://zenodo.org/records/18032595>（DOI 10.5281/zenodo.18032595）；GitHub：<https://github.com/waylliam1988/Nezha-AGI>（GitHub README 目前是 v14.0，文本与 v11 不同）
- **原文说了什么（已读 Zenodo v11 README + 技术报告 v11.0）**：
  - 定位：从静态 LLM 推理转向「动态、稳态的生命系统」，号称拥有内在**新陈代谢、昼夜节律、生存本能**。
  - 双过程：**System 1** 是 SNN + LoRA（报告写 rank-32 用于快直觉、rank-128 用于慢推理，运行时可用 SVD 调整）；**System 2** 是主动推理 + 深度推理。架构图里激素（多巴胺/皮质醇/去甲肾上腺素）调制主动推理引擎与 SNN 皮层；报告还列了血清素。神经内分泌用 **Ornstein–Uhlenbeck 随机过程**建模，调节温度和注意力广度。
  - 生物约束：**每一次思考和行动都消耗 ATP，耗尽即「死亡」**；睡眠/夜间阶段包含突触稳态（SHY）、STDP、离线 DPO 和记忆回放；记忆是 KùzuDB 图存储 + 带时间衰减核的向量存储。
  - 更有野心的部分：递归免疫系统（捕获异常 → 读自己源码 → LLM 生成 Python 热补丁并即时打上）、Dense→MoE 的「飞升」、贝叶斯基因优化。报告写明抽象层面封装 4-bit NF4 量化 Transformer 后端，测试在 24GB 消费级 GPU 上（均为项目自述，未复现）。
  - 报告结论自称「理论的终极，工程的原型」。
- **可借鉴 / 对照**：① SNN 与激素调质共同作为 LLM 的「底层衬里」；② 睡眠阶段做巩固、记忆随时间衰减；③ 同时谈代谢、节律、依恋/生存驱力时，需要把「叙事层」与「真实机制」分开写清。
- **差异**：Nezha 重、激进（改权重、改结构、自动打补丁、可能要 GPU），我们的项目轻、只读/只写状态文件、绝不自动改代码或模型。
- **许可**：Zenodo 记录元数据的 license 字段是 **Apache-2.0**，README 徽章也是 Apache 2.0；但技术报告第 7 行写的是「MIT / Apache 2.0」，三者不完全一致；README 的 BibTeX 里 DOI 还是占位符 `PLEASE_UPDATE_AFTER_RELEASE`、GitHub 链接也有不一致。若真要用其代码，应先向作者确认许可。**版本提醒**：GitHub 当前 v14.0 README 改讲 Langevin Dynamics、粉红噪声与「热力学涌现」，不能拿来当 v11 的事实描述。
- **仅搜索片段**：Zenodo 预览页上那份 README 的文字来自搜索索引；我们最终读的是 API 取回的同名文件，内容一致。

## 4. BoneAmanita

- **链接**：<https://github.com/aedmark/BoneAmanita>；Hugging Face 镜像页 <https://huggingface.co/aedmark/vsl-cryosomatic-hypervisor>（只看到搜索结果，未单独取回）
- **原文说了什么（已读 GitHub README 全文）**：
  - 自我定位：夹在用户与本地语言模型之间的「具身提示引擎与会话状态机」；测量用户消息、更新一个运行中的身体/情绪状态、为每回合组装指令表，并过滤企业套话与空洞共情。
  - 每回合七段流水线：词观察 → 躯体运动学（约 60 个状态变量，含 **ATP、cortisol、voltage、narrative drag、chi**）→ 躯体预算（句数/词数上限、温度带、重试额度）→ 提示组装 → 本地模型生成 → Gatekeeper 过滤陈词滥调 → SQLite 持久化。
  - 状态语义：`atp_pool` 是「可花费的能量预算」，说话/重试/思考都会消耗，耗尽后回复变短直到休息；`cortisol` 是 0.0–1.0 的内分泌压力指标，冲突紧张时上升，高时触发记忆脱落；`voltage` 是对话速度与火花；`/idle` 或 `/sleep` 进入 REM 周期恢复 ATP 并把情景记忆蒸馏成 sutras。
  - **重要边界**：README 明说这些生物/躯体词是「有承载力的领域概念」，描述数字是**用来干什么**，不是数字**本身是什么**（D-003）；并写有硬规则 **INV-001 / D-001：模型永远不扮演身体**，不会喘气或声称自己精疲力竭——状态只影响内部指令、句子长度与 token 预算。推荐本地 Ollama 模型（如 gemma4:12b），**不是**把微调 Llama 3 装进模拟身体。
- **可借鉴 / 对照**：① 「状态 → 每轮可执行的预算（词数、温度、重试）」这条线非常具体；② 主动写明「这些是隐喻/控制量，不是真生理」的诚实边界；③ Gatekeeper 式输出过滤。
- **差异**：我们让身体层给角色「底味」与触感叙述句，并明确这只供叙事、不会让 LLM 真有生理感受；BoneAmanita 则禁止模型声称身体感受——是相反的取舍，没有对错。
- **与 HN 说法的差别（仅搜索片段 / 未核实）**：搜索结果里的 HN 评论/展示帖把 BoneAmanita 描述为「把微调过的 LLM 放进 Python 模拟的身体」，并提到「ATP（体力）、ROS（创伤）、Voltage、Cortisol」。但**当前 README 里没有 ROS，也没有「微调 Llama 3」的说法**，反而明确写模型不用扮演身体；HN 描述只能当项目早期的宣传或另一版本的线索，不能当作 README 内容。
- **许可**：**MIT**（README：一种要求对代码如何被打造保持透明的人/机变体，详见其 LICENSE）。

## 5. BioCortexAI

- **链接**：Zenodo 记录 <https://zenodo.org/records/18198327>（DOI 10.5281/zenodo.18198327）；记录标题为 *Persistent Memory for Decoder-Only Transformers: Latent Terrain, Diffusion, Homeostasis, and Emotional Stabilization*
- **原文说了什么（已读存放在 `sources/` 的 *BioCortexAI - Complete Scientific Documentation*，v2.0-beta，2026-01，署名 Michal Seidl、OpenTechLab Jablonec nad Nisou s.r.o.）**：
  - 目标：给 Transformer 加内部状态——PlantNet（受植物激素启发的调制网络）、Digital Mirror（预测用户反应并从预测误差学习，理论依据含现象学与预测编码）、Cognitive Memory（STM/LTM 两层持久记忆，海马—新皮层巩固的类比）。
  - PlantNet 是 **9×11 网格**的分布式细胞网络，四种「激素」多巴胺/血清素/皮质醇/催产素，取值 **[0.5, 1.5]**；多巴胺缩放注意力 V 向量，血清素/催产素放大残差，皮质醇压低残差；更新受 token 熵、隐状态偏移、情感值、记忆信号驱动，并做不对称稳态。这是直接作用在模型内部激活上的调制，不是我们的「状态 → 提示/行为」。
  - 记忆：LTM 64 维、STM 16 维，另加 3D 地形扩散与稳态、RBF 记忆注意力；文档称 STM 半衰期约数周、LTM 约一年。
  - 局限（文档自述）：只在 **13M 参数**小模型上测试；回指替换针对捷克语优化；3D 地形与 RBF 注意力增加延迟；许多超参靠经验调；「与生物数据对照」还在未来工作里。
- **可借鉴 / 对照**：① 「情绪/激素 → 记忆写入与遗忘 → 再影响注意力」的闭环设计；② 把遗忘做成连续衰减而非硬删除；③ 对未来工作与局限写得具体。
- **差异**：我们的记忆星图是 TF-IDF 相似 + 并查集归拢 + 用进废退 + 回忆扩散，不训练、不碰 Transformer 内部激活；我们的激素是 0–1 示意量，而它是 [0.5,1.5] 并直接乘在注意力上。
- **许可**：文档首页与 Zenodo 记录都是 **CC BY-NC 4.0**（非商业）。可读、可引用并注明出处，但不要直接搬代码/大段文字进 MIT 项目，也不要商用。

## 6. dr-soul / Dr. Frankenstein（SkillHub 技能，补充）

- **链接**：<https://skillhub.cstcloud.cn/skills/69c1d8767f1a8d2a6dfbd18d>
- **原文说了什么（已读该页面及其内嵌的 SKILL.md 节选；**未**下载压缩包，**未**读 GitHub 源码）**：
  - 页面标题 `dr-soul`，中文简介「赋予你的代理以灵魂」，分类 Lifestyle，v1.0.0，作者 ClawHub、发布者 ChenCan；内嵌 SKILL.md 的 frontmatter 名称却是 `dr-frankenstein`，主页指向 <https://github.com/brancante/dr-frankenstein>（页面自己也提示「技能标识冲突」）。
  - 自述是给 OpenClaw 代理用的「代理激素系统」：通过结构化访谈诊断情绪景观，开出 **11 颗激素药丸**——不是代码模块，而是一批按时间触发的 **cron 提示注入**，让代理「带着皮质醇醒来、用催产素主动联系、用褪黑素做梦」；命令有 `/soul`、`/pausesoul`、`/resumesoul`、`/deletesoul`、`/adjustsoul`、`/dreamlog`、`/souljournal`。
  - 页面所列文件包括 `schema/hormone-state.json`、`schema/prescription.json`、`templates/cron-prompts.md` 等，并显示 CLS 安全认证为 B（52/100），备注大意：纯提示型自治技能，代码与密钥层面干净，但会引导宿主安装无人值守的定时提示注入并可能自主对外发消息。
- **可借鉴 / 对照**：同样走「用时间驱动的激素状态让代理有节律」，但它落在提示词与 cron 上；我们落在数值状态文件 + DSH 每轮注入，并多了身体与脉冲两层的数值联动。我们不做无人值守的自主外发。
- **许可**：SkillHub 页面没有显示许可证，未核实。

---

## 与 xiaolan-mind-body 的对照

我们自己的四层（来自本仓库 `README.md`，不是从别人那里推出来的定位）：**记忆星图**（TF-IDF 相似、并查集归拢、用进废退、回忆扩散、可选自省与编年）→ **心**（愉悦/激动/精力、21 种情绪评估、四种驱力、7 格工作记忆、预期差、习惯、想象/走神、睡前巩固）→ **神经电**（264 个 LIF 神经元、9 个脑区、README 称 6277 条突触、Hebbian 可塑性、7 种调质）→ **身体**（昼夜节律、睡眠压力、HPA/HPG/甲状腺/胰岛/ADH、饥渴、心率/呼吸/体温/血压/血氧/皮肤电导、6 种触摸感觉）；另有 **DSH 插件**（四个侧栏面板、每轮醒来简报、自动推进身体时间并把身体同步进心）与 **自维护文件**（全部是磁盘上的 JSON 与可读 Python，坏一块可关一块）。

| 我们的层 / 零件 | 我们实际怎么做 | 相近项目里最接近的做法 | 不夸大的差别 |
|---|---|---|---|
| 记忆星图 | 可读脚本 + JSON；TF-IDF 相似、并查集归拢、用进废退、回忆扩散 | Nezha：KùzuDB 图谱 + 时间衰减向量；BioCortexAI：STM/LTM + 3D 地形扩散；Mastishk：海马体模块 | 我们不训练嵌入、不用图数据库；是小型文件系统，不是世界模型 |
| 心 | 显式情绪/驱力/工作记忆/预期差/习惯/睡前巩固的状态机 | AC_OS：D/C/E 内分泌 + 意识循环；Nezha：激素调温度与注意力；BoneAmanita：状态→词数/温度预算 | 我们不经由微调或换脑来改变「心」 |
| 神经电 | 264 个 LIF 神经元、9 区、Hebbian、7 种调质；只有模拟读数 | Mastishk：12 递质/19 受体/10 区/Izhikevich+LIF/STDP；Nezha：SNN+LoRA；BioCortexAI：激素直接调注意力 | 规模小几个数量级；不直接改 LLM 的激活或权重 |
| 身体 | 昼夜节律、睡眠压力、多条轴、体征、饥渴、触感句；0–1 归一化示意量 | Mastishk：hpa / chronobiology / autonomic / sleep；AC_OS：内分泌与生命值；Nezha：ATP/节律/睡眠 | 不作医学用途、不称真实生理；Nezha 的 ATP 归零即「死亡」，我们主要用来调状态与叙事 |
| DSH 插件 | 四个侧栏面板；每轮注入醒来简报；自动 `tick` 与身体→心同步 | AC_OS：接 Ollama 的聊天/观察循环；dr-soul：cron 定时提示 | 我们的节律挂在 DSH 会话周期上，不发无人值守的自主消息 |
| 自维护文件 | 全 JSON + 可读 Python；仓库不带私人记忆、状态或立绘 | BoneAmanita：SQLite；Nezha/BioCortexAI：专用库与训练产物；Mastishk：编译库 | 可读可改、方便角色叙事；代价是能力与规模有限 |
| 与 LLM 的关系 | 只注入文字简报，不改模型 | AC_OS/Nezha 可 LoRA/换脑；BioCortexAI 训内部调制；BoneAmanita 用提示与输出过滤 | 我们刻意留在「外部可读器官」的范围 |
| 许可 | 本仓库 MIT | AC_OS：Apache-2.0 + CC BY 4.0（权重）；Mastishk：GPL-3.0-only；Nezha：记录为 Apache-2.0（报告写法不一）；BoneAmanita：MIT；BioCortexAI：CC BY-NC 4.0；dr-soul：页面未标 | 我们只借鉴思路与文献线索，未复制任何项目代码；再分发时须逐一遵守各自条款 |

**一句诚实话**：把「激素/身体状态接到 LLM 上」不是我们首创——上面这些项目（以及更多 Neuro-sama 式作品）都在做，AC_OS 的自动微调、Nezha 的 SNN+主动推理、BioCortexAI 的激素调制注意力、BoneAmanita 的躯体化提示预算、dr-soul 的定时激素提示，各有比我们深入的地方。我们的取舍是：**小、全部可读、放在磁盘上、四层加一个 DSH 插件，不训练、不黑箱、不自动改自己**；所有激素都是示意量，不是医学模型。

---

## 文献与医学说明

身体模型涉及概念（HPA 轴、褪黑素、睡眠压力、月经周期体温、LIF、催产素、HRV）的权威来源、中文摘要与「哪些是示意参数」的清单，见 [`medical-notes.zh.md`](medical-notes.zh.md)。**这些文献只是概念背景；`body.py` / `neuro.py` 的数值不是从它们来的。**

---

## 2026-12-25 · 下一阶段方案与第 0 步建议（Gemini，经主人转达）

- **不是小澜原创**：2026-12-25 上午，主人转来一份 Gemini 写的升级建议。框架与理论清单来自它：内稳态/驱力 + Utility AI、Lövheim 情绪立方体 + 指数衰减、PAD、Active Inference / pymdp、Generative Agents 的记忆检索加权；以及「现状盘点 → 轻重方案 → 风险与防呆 → 拍板问题」的讨论格式。
- **第 0 步（状态文件并发修复）的优先级与验收项也来自这份建议**：单写者/文件锁 + 原子写 + schema 版本号 + 迁移测试；另提醒 `file_lock` 用 pid 判断残留时注意跨平台、`os.kill(pid, 0)` 的权限异常（主人转述）。
- 小澜做的是：核对实际代码（发现 world_model 被旧数据覆回 v1、`world` 命令漏 `save_state`、body→neuro 同步写点），把建议落成 `mind/statefile.py` 与 `mind.py`/`body.py`/`neuro.py` 的改动和测试（commit 5d92910、305b89d）。
- 还没实施的部分（驱动力打分器、Lövheim 派生视图等）同样沿用这份建议的方向；实施时再记来源。

### 补充（2026-12-25，主人转达）

GC7 的 Fisharium 不是他一个人做的：除 GC7 与小橙外，GPT、Gemini 等也参与了帮忙（结构、代码、UI 等）。小澜在 2026-12-25 只读接入它、写对照表与适配器时，同样一并致谢；只写「GC7 的作品」不够。仓库内另有 `assets/licenses/` 的第三方素材（如 dsh-pet、Pexels 照片）与 MIT 声明，引用时照旧各自标注。
