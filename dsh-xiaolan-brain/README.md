# dsh-xiaolan-brain

小澜的大脑：DSH 插件（Host + Client）。把 `~/.dsh-fish/memory/brain/` 的记忆星图 v2 接进 DSH：侧栏「小澜的大脑」可视化面板 + `xiaolan_brain` 工具 + 每轮「醒来简报」注入。

- Host：`index.js`（webServer 路由 `/xiaolan-brain`、`/api/xiaolan-brain/*`、只读状态 `GET /api/xiaolan-state`；systemPrompt 简报；工具 recall/remember/rebuild/reflect/stats/schemas，remember 支持 daily/project/master/promise/self/key/correction）
  - 只读状态契约：`state.js`（`xiaolan.state.v1` 组装 + 严格白名单校验）；路由只读四个固定状态文件，不 tick、不写、不发消息、不调模型、不访问网络。文档在仓库 `docs/STATE_CONTRACT.md`。
  - 只读观察窗：`GET /xiaolan-observe` + `observe.html/css/data.js/app.js`（界面借鉴 Fisharium，MIT，© 2026 GC7；详见仓库 `THIRD_PARTY_NOTICES.md`）。页面只 GET `/api/xiaolan-state`，空槽 `?`、层 `未接入`，历史只画真实序列。
  - 醒来简报：星图缺席时仍出心/神经电/身体简报；一切平稳时压成 铁律+约定+一行状态；支持 `mind/local_brief.txt` 一次性单行扩展钩子。
  - 本地小动作（可选）：`session/event` 监听已提交的用户消息 → 调 `mind/autosettle.py`（吃/喝/触摸/夸/晚安，不调 LLM）；每条主人消息先 `mind.py touch --quiet` 刷新 `last_interaction`（醒来简报也调一次）；唤醒时写 `last_wake.txt` 供本地桥接判断「多久没说话」。晚安只在当地 21:00–04:00 真的睡下，自动巩固由 `autosettle` 按 ≥8h + 锁触发。
- Client：`client.js`（sidebar.panellist + main 面板，iframe 同源；`order 38/39/41/42` 是原四个面板，`order 43` 是新增的「小澜 · 观察窗」；观察窗只读，不提供「重新归拢」之类的写按钮）
- 依赖：Python（DSH 运行时自带），大脑脚本在 `~/.dsh-fish/memory/brain/`。

## 全家桶

这个 bundle 把原先分别安装的插件行收进同一个 `cordis.patch.yml`（identity、dsh-fish、pet、stamina-pet、whale-galgame、whale-widget、boot-animation、aqua、dshmarket + 本包）。原 bundle 已停用，依赖仍在 profile 的 node_modules 里；只启用 `dsh-xiaolan-brain` 一个第三方 bundle。详细表格见 `docs/DETAIL.md`。

**记忆只有一套**：2026-12-22 起 `dsh-memory-evolve` 从 bundle 退场，每日/项目/关键记忆由本插件读写（同一批文件），每轮只注入星图简报 + `~/.dsh-fish/memory/rules.md` 里的常驻铁律；`dsh-identity` 只保留人格与语音/表情通道，自己那套记忆注入已关闭。私有记忆、状态和规则文件只在本机，不进仓库。
