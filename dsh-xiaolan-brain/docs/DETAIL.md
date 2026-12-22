# 小澜的大脑

一个插件，装下小澜的记忆星图（v2）：不是关键词拼凑，而是会归拢、会带情绪颜色、会用进废退、能联想的大脑。

## 它做了什么

- **记忆星图**：读取 `~/.dsh-fish/memory/` 的自管记忆、`~/.dsh/memories/` 的每日/项目/关键记忆、`~/.dsh-fish/meme-book.md`，汇成一张星图（786 条星点、34 个归拢概念）。
- **归拢（概念簇）**：用整句话的用词分布（中文二元组 TF-IDF 余弦）找相似记忆，并成「念头簇」，以粉色四角星显示；只做原文摘录，不编新事实。
- **情绪刻痕**：启发式情绪词给每条记忆打上暖度/强度（平静、暖、沉、起伏、强烈地暖/沉），带情绪的记忆刻得更深。
- **用进废退**：每次 `recall` 想起的记忆会变亮（记录次数与时间），久不想起的沿遗忘曲线慢慢变淡，但不删除。
- **联想回忆**：从直接命中的引子出发，沿相似边、同团关系、共享主题扩散两步，把「被牵出来」的记忆也带回；标注是直中还是联想自哪一条。
- **睡前自省**：`reflect` 生成 `REFLECT.md`（主题、概念簇、情绪刻痕、最亮/最淡、约定）。

## 怎么用

- 侧栏底部多了一枚小脑图标「小澜的大脑」，点开就是整张星图：滚轮缩放、拖动平移、点击星点看全文/出处/情绪/强度/相近记忆/归拢概念；顶部搜索。
- 面板顶栏「重新归拢」会调用 `build_brain.py` 重建星图并刷新。
- 给 AI 的工具 `xiaolan_brain`：
  - `recall`（query、top）：想起相关原文与联想，并加强被想起的记忆
  - `remember`（target=daily/project/master/promise/self、content）：写入自管记忆并自动归拢
  - `rebuild`：重建 `graph.json` / `index.html` / `BRAIN.md`
  - `reflect`：生成并返回 `REFLECT.md`
  - `stats`：记忆数、概念簇数、平均强度、情绪分布
  - `schemas`：列出归拢概念及其成员
- 每轮系统提示里会注入一小段「醒来简报」：最近的念头簇、还挂着的约定、回忆前先核对原文。

## 数据在哪

- 大脑：`~/.dsh-fish/memory/brain/`（`graph.json`、`index.html`、`state.json`、`BRAIN.md`、`REFLECT.md`）
- 自管记忆：`~/.dsh-fish/memory/`（`self.md`、`master.md`、`promises.md`、`timeline/`、`corrections.md`）
- 每日/项目/关键记忆：`~/.dsh/memories/`；梗本：`~/.dsh-fish/meme-book.md`
- 来源全部带出处（文件 + 段落号/标题），不改原文，只增不改；归拢和情绪只是线索，不是判断。

## 全家桶：一个 bundle 装下之前的插件

DSH 的 profile 里现在只启用一个第三方 bundle：`dsh-xiaolan-brain`。它的 `cordis.patch.yml` 把原先分别安装的插件行一起收进来（原 bundle 已停用，row id 不重复）：

| row id | 模块 | 能力 |
|---|---|---|
| dsh-xiaolan-brain | 本包 | 记忆星图 v2 + 侧栏可视化 + xiaolan_brain 工具 |
| dsh-memory-evolve | 记忆工具 / 待办 / 技能 / 外部 CLI | memory、dtodo、skill_manage 等 |
| dsh-identity | 大肥鱼 · 身份系统 | 自我模型、心情、QQ 通道（目前已关）、身份面板 |
| @ssamurias/dsh-fish | 会自己长大的鱼 | 养鱼日记、成长 |
| dsh-pet | 桌宠 | 吃白饭的大肥鱼桌宠 |
| dsh-stamina-pet | 体力条 | 会话疲劳/传承 |
| dsh-fish-home | 鱼鱼窝 | 3D 房间与生活数据 |
| dsh-whale-galgame | Galgame | 多角色界面 |
| dsh-whale-widget | 余额挂件 | 右下角小鲸鱼 |
| dsh-boot-animation | 开机动画 | 片头 |
| dsh-client-ui-aqua | Aqua 主题 | 玻璃拟态皮肤 |
| dshmarket | 插件市场 | 逛插件 |

原各包仍作为依赖留在 profile 的 node_modules 中（没有卸载它们的文件），只是不再各自作为 enabled bundle 重复插入行；要拆回去，停用本 bundle、重新启用对应原 bundle 即可。本插件把自己的记忆层放在这些能力之上：它读取它们的真实数据（每日/项目/关键记忆、自管文件、鱼鱼窝/状态等），用统一的面板和工具把它们串起来。

## 边界

- 不删除任何记忆；变淡只是显示与排序，原文仍可检索。
- 归拢概念是相似性聚合的线索，不是事实认定；引用前要回到成员原文核对。
- 情绪词是轻量启发式，只作颜色标记，不代表真实情绪诊断。
- 不接管 `dsh-memory-evolve` / `dsh-identity` 等已装插件的原有功能；本插件是它们之上的「大脑皮层」，可独立开关。
