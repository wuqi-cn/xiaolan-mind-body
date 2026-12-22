# 医学 / 科学参考与示意参数说明

> 用途：为 `mind/body/body.py`、`mind/neuro/neuro.py` 里的概念找的**背景文献与延伸阅读**，不是参数来源手册。
> 核对日期：2026-12-22。下列来源均为公开可访问的综述、教材章节或论文摘要页；除特别说明外，未做系统综述，也不表示这些结论没有争议。
> **最重要的一句**：本仓库没有任何一个数值是从这些文献拟合或抄录来的。所有激素都是 0–1 归一化示意量；这是一个角色/叙事用的概念模型，不是医学模型、诊断或治疗工具，也不代表真实生理或意识。

**获取方式（诚实记录）**：直接访问 NCBI Bookshelf（如 StatPearls、Endotext）和部分出版社页面时遇到 reCAPTCHA / Cloudflare，所以**没有把没能读到的页面写进来**。下面条目的文本依据是：Europe PMC REST 接口返回的题录与摘要，部分开放获取全文（通过 Europe PMC `fullTextXML` 读取关键句），Frontiers 页面原文，以及 EPFL《Neuronal Dynamics》在线教材页面原文。

---

## 1. HPA 轴与皮质醇昼夜节律

**来源**：Son GH, Cha HK, Chung S, Kim K. *Multimodal Regulation of Circadian Glucocorticoid Rhythm by Central and Adrenal Clocks.* Journal of the Endocrine Society, 2018. DOI: [10.1210/js.2018-00021](https://doi.org/10.1210/js.2018-00021) · [PMC5915959](https://pmc.ncbi.nlm.nih.gov/articles/PMC5915959/) · PMID 29713692（开放获取；我们读了摘要和全文关键句）。

**原文要点（中文译述）**：
- 肾上腺糖皮质激素（GC；人类主要是皮质醇）参与代谢、心血管与呼吸、免疫炎症以及多种脑功能。
- 在**应激反应**中，GC 通过**下丘脑—垂体—肾上腺（HPA）轴**分泌：下丘脑释放 CRH 与精氨酸加压素（AVP）→ 垂体分泌 ACTH → 肾上腺合成并分泌 GC。
- 在**没有急性应激**时，循环 GC 仍呈稳健的**昼夜振荡**，峰值出现在一天中活动期开始附近（昼行动物如人类大致在白天；夜行动物在夜间）。
- 这个节律由下丘脑视交叉上核（SCN）的中央起搏器与包括肾上腺在内的外周局部时钟共同调节，不只是「压力大了才升高」。

**与本项目的关系**：`body.py` 用「HPA 轴 + 皮质醇昼夜节律」作为压力与节律的概念骨架，并让事件（如责备、威胁）与休息分别推高/压低皮质醇。文献支持「HPA 轴」和「皮质醇有内源昼夜节律」这两个概念；我们**没有**采用文中的峰谷时刻、浓度、半衰期或任何方程。

---

## 2. 褪黑素、昼夜节律与睡眠压力

### 2a. 褪黑素

**来源**：Zisapel N. *New perspectives on the role of melatonin in human sleep, circadian rhythms and their regulation.* British Journal of Pharmacology, 2018. DOI: [10.1111/bph.14116](https://doi.org/10.1111/bph.14116) · [PMC6057895](https://pmc.ncbi.nlm.nih.gov/articles/PMC6057895/) · PMID 29318587（开放获取；读了摘要和全文关键句，许可为 CC BY-NC）。

**原文要点（中文译述）**：
- 哺乳动物下丘脑的视交叉上核（SCN）是中央生物钟，把内在生理节律调到外界 24 小时光暗周期。
- 松果体生成褪黑素受 SCN 调控，并**被光抑制**；它向生物钟传递「黑暗」信号，诱导夜间状态的生理功能。
- 血浆褪黑素**白天低、夜间高**；夜间睡眠倾向的陡升，在人类内源褪黑素分泌开始后约 2 小时通常出现（这是该综述引用的既有结论）。
- 综述也讨论了外源褪黑素在节律相关睡眠障碍、时差、轮班等情形下的临床试验结果；我们只取「内源节律」部分的概念，不涉及任何用药建议。

**与本项目的关系**：对应 `body.py` 里「天黑后褪黑素升高、困意上来」的示意曲线；我们只用「光抑制褪黑素、夜间升高、与睡眠倾向的昼夜成分有关」作为叙事里可读的机制。

### 2b. 睡眠压力（双过程模型）

**来源**：Borbély AA, Daan S, Wirz-Justice A, Deboer T. *The two-process model of sleep regulation: a reappraisal.* Journal of Sleep Research, 2016. DOI: [10.1111/jsr.12371](https://doi.org/10.1111/jsr.12371) · PMID 26762182（我们读到的是公开摘要；全文是否自由获取未确认）。

**原文要点（中文译述）**：
- 睡眠由两个过程交互调节：**稳态过程（Process S）**与由**昼夜起搏器控制的节律过程（Process C）**。
- Process S 通常被理解为随觉醒而累积、随睡眠而消散的「睡眠压力」；Process C 提供一天 24 小时的节律。摘要称该模型成功模拟了多种实验方案下睡眠的时机与强度，电生理记录提示 S 与 C 持续相互作用。
- 摘要还说，睡眠不仅有用依赖的短期恢复功能，也通过强制休息与禁食来配合 24 小时周期中的代谢优化。

**与本项目的关系**：`body.py` 把「睡眠压力」与「昼夜节律」分开再叠加：清醒越久压力越高，S 与 C 共同决定困意。这个**双过程框架**来自该模型；我们的曲线形状、时标和权重全是示意，没有采用其原始公式或参数。

---

## 3. 月经周期：雌二醇、孕激素与体温

**来源**：Baker FC, Siboza F, Fuller A. *Temperature regulation in women: Effects of the menstrual cycle.* Temperature (Austin), 2020. DOI: [10.1080/23328940.2020.1735927](https://doi.org/10.1080/23328940.2020.1735927) · [PMC7575238](https://pmc.ncbi.nlm.nih.gov/articles/PMC7575238/) · PMID 33123618（开放获取；我们读到完整摘要）。

**原文要点（中文译述）**：
- 核心体温在排卵性月经周期中会变化：**排卵后的黄体期（孕激素水平高）比排卵前的卵泡期高 0.3°C–0.7°C**。这一差异在睡眠中或刚醒来、尚未活动时最明显，因此被用作回溯判断是否已排卵的指标。
- 综述讨论了孕激素的产热效应、雌激素的降温效应，以及外源性激素制剂（如口服避孕药）对体温的影响，并指出具体机制仍有不少未知。
- 该综述同时关注体温的昼夜节律、冷热暴露、运动和发热等情境下的体温调节。

**与本项目的关系**：`body.py` 的 28 天周期里，用雌激素/孕激素两条示意曲线并让孕激素与「黄体期升温」概念挂钩。**注意**：上文 0.3°C–0.7°C 是该综述报告的人群研究数字；我们的身体层**没有**据此校准，模拟的体温差幅是示意值，不能当作对这项研究的复现，也不能用于避孕、备孕或任何健康判断。

---

## 4. 泄漏积分放电（Leaky Integrate-and-Fire, LIF）神经元

**来源**：Gerstner W, Kistler WM, Naud R, Paninski L. *Neuronal Dynamics: From Single Neurons to Networks and Models of Cognition.* Cambridge University Press, 2014. 免费在线版第 1.3 节 “Integrate-And-Fire Models”: <https://neuronaldynamics.epfl.ch/online/Ch1.S3.html>（已读该页原文）。

**原文要点（中文译述）**：
- 脉冲模型把动作电位简化为「事件」：只记发放时刻，不描述动作电位波形。
- **LIF 模型**由两部分组成：① 膜电位演化的线性微分方程
  $$\tau_m \frac{du}{dt} = -[u(t)-u_{\text{rest}}] + R\,I(t)$$
  其中 $\tau_m=RC$ 是膜时间常数；没有输入时，膜电位按指数衰减回静息值 $u_{\text{rest}}$。② **阈值与重置**：当 $u$ 从下方到达阈值 $\vartheta$ 时发放一个脉冲，随后电位立即重置到 $u_r<\vartheta$，再继续按方程演化。
- 书里把这比作带漏电阻的 RC 电路，并明确说 LIF 是「极其简化」的神经元模型：它擅长给出精确的发放时刻，但忽略了许多真实神经元的特征（同章 1.4、1.5 节）。

**与本项目的关系**：`neuro.py` 用的正是这套最小 LIF 思想：膜电位积分、过阈值发放、重置、不应期。我们实现了离散时间步的简化版本，**没有**抄书里的参数、图或代码。我们的常数（见下）是自定的，不是从该书拟合的。

---

## 5. 催产素与依恋 / 社会联结

### 5a. 催产素：不仅与分娩和哺乳有关

**来源**：Lee HJ, Macbeth AH, Pagani JH, Young WS. *Oxytocin: the great facilitator of life.* Progress in Neurobiology, 2009. DOI: [10.1016/j.pneurobio.2009.04.001](https://doi.org/10.1016/j.pneurobio.2009.04.001) · [PMC2689929](https://pmc.ncbi.nlm.nih.gov/articles/PMC2689929/) · PMID 19482229（开放获取；读了摘要）。

**原文要点（中文译述）**：
- 催产素是一种九肽激素，最初因促进分娩与泌乳而为人所知；下丘脑室旁核与视上核的大细胞神经元是垂体后叶释放来源，脑内还有其他来源。
- 它参与社会记忆与**依恋**、性行为与母性行为、攻击性等多种社会行为；近期研究也涉及**人类 bonding 与信任**。
- 摘要也提到，它在学习、焦虑、进食、痛觉等「非社会」行为中有作用——所以不能被简化成「爱的荷尔蒙」。

**与本项目的关系**：`body.py` 把催产素标成「依恋、信任」，被摸头、拥抱、被照顾等事件会小幅升高它，并让它影响「心」的底味。文献支持「催产素与社会联结/依恋有关」这一宽泛概念；**不支持**认为某一次互动能让人的激素升高某个具体数值——我们的增量纯属叙事设定。

### 5b. 社会依恋的内分泌视角：与 HPA 轴、自主神经的联系

**来源**：Carter CS. *Neuroendocrine perspectives on social attachment and love.* Psychoneuroendocrinology, 1998. DOI: [10.1016/S0306-4530(98)00055-9](https://doi.org/10.1016/S0306-4530(98)00055-9) · PMID 9924738（公开摘要；全文获取未确认）。

**原文要点（中文译述）**：
- 以单配制啮齿类（如草原田鼠）的配对联结等为模型，综述社会依恋与爱的行为神经内分泌基础。
- **催产素与加压素**既参与社会联结，也参与对 HPA 轴的中央调控；在草原田鼠中，催产素可增加积极社会行为，催产素与社会互动都能降低 HPA 轴活动。
- 积极社会行为可能降低 HPA 轴活动，而某些负面社会互动可能相反；社会互动与依恋涉及能降低 HPA 反应性、调节自主神经系统的内分泌机制。

**与本项目的关系**：这为「被照顾、被抱 → 催产素升、皮质醇降、心慢慢安定」这条跨层耦合提供了概念依据（社会联结 ↔ 压力缓冲）。我们在 `body.py` 里确实把「催产素 ↑ / 皮质醇 ↓ / 紧张 ↓」写在同一组事件反应中；具体幅度是我们手写的示意剂量，不是论文效应量。另可延伸阅读 Berendzen & Manoli (2022, *Affective Science*, DOI 10.1007/s42761-022-00142-5) 对田鼠依恋与催产素信号通路的反思；它强调机制复杂、可分离，不能把催产素当成单一的「依恋分子」。

---

## 6. 心率变异性（HRV）与自主神经

**来源**：Shaffer F, Ginsberg JP. *An Overview of Heart Rate Variability Metrics and Norms.* Frontiers in Public Health, 2017;5:258. DOI: [10.3389/fpubh.2017.00258](https://doi.org/10.3389/fpubh.2017.00258) · [PMC5624990](https://pmc.ncbi.nlm.nih.gov/articles/PMC5624990/) · PMID 29034226（开放获取；读了原文页面与摘要）。

**原文要点（中文译述）**：
- HRV 指**连续心跳之间时间间隔（IBI）的变化**；健康的心脏不是节拍器，其复杂、持续变化的振荡让心血管系统能迅速应对机体内稳态受到的生理与心理挑战。
- 综述介绍 24 小时、短时（约 5 分钟）与超短时（<5 分钟）的时域、频域和非线性指标，并整理已发表的人群参考值。
- 作者强调测量情境很重要（记录时长、年龄、性别等），24 小时、短时与超短时的参考值**不能互换**。

**与本项目的关系**：`body.py` 的自主神经部分有示意的心率、呼吸、血压、皮肤电导等，可理解为「给身体一点自主神经的波动」；但我们**没有**实现时域/频域 HRV 指标，也没有使用文中的参考值或归一化标准。HRV 在这里只是解释「为什么自主神经会让心跳不是一个固定数字」的背景。

---

## 哪些是示意参数（请务必记住）

1. **所有激素值都是 0–1 的归一化示意量**。`body.py` 列了 16 种：多巴胺、血清素、催产素、去甲肾上腺素、内啡肽、褪黑素、皮质醇，以及雌激素、孕激素、睾酮、甲状腺素、胰岛素、胰高血糖素、瘦素、胃饥饿素、抗利尿激素。它们不是血液浓度（不是 ng/mL、pg/mL 或 pmol/L），也没有任何临床阈值。
2. **事件造成的激素增减是手写的叙事剂量**。例如 `BODY_EVENTS` 里夸奖约让多巴胺 +0.05、责备约让皮质醇 +0.07、亲密约让催产素 +0.10；触摸也各有约 +0.02～+0.12 的微量变化。这些数字是作者为了让角色「有底味」拍的，不是从任何论文、实验或指南中来的。
3. **昼夜节律、睡眠压力、28 天周期、体温/心率/呼吸/血压等曲线和基线**（例如醒着时心率约 70 次/分、呼吸约 14 次/分、体温约 36.8°C）都是**示意性的显示/模拟值**。节律峰谷时刻、周期长度与升幅未按任何一项研究校准；包括上文 Baker 等报告的 0.3–0.7°C 黄体期升温，也**没有**被用作我们的参数。
4. **神经电层的常数是自定的最小电路参数**：README 称 264 个 LIF 神经元、9 个脑区、6277 条突触、7 种调质；`neuro.py` 里 `DT = 1.0 ms`、`TAU = 12.0 ms`、`V_TH = 1.0`、`V_RESET = 0.0`、`REFRAC = 3 ms`、`GAIN = 5.0` 等只是让电路跑起来的设定，**不是**从 Gerstner 等的教材或任何实验拟合的。该层的输出只是模拟读数。
5. **因果与体验的边界**：这些文件只是可读的数学与文字，**不会**让底层语言模型真的产生生理感受、情绪或意识；也不应该被用来推断、诊断或治疗任何人的身体状况。若要把本模型用于真实医疗/科研，请另行依据原始文献重建并验证参数。

---

## 参考列表（按出现顺序）

1. Son GH, Cha HK, Chung S, Kim K. Multimodal Regulation of Circadian Glucocorticoid Rhythm by Central and Adrenal Clocks. *J Endocr Soc.* 2018. DOI: 10.1210/js.2018-00021. PMID 29713692. PMCID PMC5915959.
2. Zisapel N. New perspectives on the role of melatonin in human sleep, circadian rhythms and their regulation. *Br J Pharmacol.* 2018. DOI: 10.1111/bph.14116. PMID 29318587. PMCID PMC6057895.
3. Borbély AA, Daan S, Wirz-Justice A, Deboer T. The two-process model of sleep regulation: a reappraisal. *J Sleep Res.* 2016. DOI: 10.1111/jsr.12371. PMID 26762182.
4. Baker FC, Siboza F, Fuller A. Temperature regulation in women: Effects of the menstrual cycle. *Temperature (Austin).* 2020. DOI: 10.1080/23328940.2020.1735927. PMID 33123618. PMCID PMC7575238.
5. Gerstner W, Kistler WM, Naud R, Paninski L. *Neuronal Dynamics: From Single Neurons to Networks and Models of Cognition.* Cambridge University Press, 2014. 在线版 1.3 节: <https://neuronaldynamics.epfl.ch/online/Ch1.S3.html>.
6. Lee HJ, Macbeth AH, Pagani JH, Young WS. Oxytocin: the great facilitator of life. *Prog Neurobiol.* 2009. DOI: 10.1016/j.pneurobio.2009.04.001. PMID 19482229. PMCID PMC2689929.
7. Carter CS. Neuroendocrine perspectives on social attachment and love. *Psychoneuroendocrinology.* 1998. DOI: 10.1016/S0306-4530(98)00055-9. PMID 9924738.
8. Berendzen KM, Manoli DS. Rethinking the Architecture of Attachment: New Insights into the Role for Oxytocin Signaling. *Affective Science.* 2022. DOI: 10.1007/s42761-022-00142-5. PMID 36519145. PMCID PMC9743890.
9. Shaffer F, Ginsberg JP. An Overview of Heart Rate Variability Metrics and Norms. *Front Public Health.* 2017;5:258. DOI: 10.3389/fpubh.2017.00258. PMID 29034226. PMCID PMC5624990.
