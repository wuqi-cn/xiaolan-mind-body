# dsh-xiaolan-fisharium-adapter

小澜心脑 → Fisharium 的**只读适配插件**（Host + Client）。

- Host：`index.js` 在 DSH 里注册一条仅限回环的只读路由 `GET /api/xiaolan-fisharium/state`，每次请求运行 `~/.dsh-fish/memory/mind/fisharium_state.py`，输出 `fisharium.state.v2`。
- Client：`client.js` 等 `window.Fisharium` 出现后注册 `external.xiaolan.mind` 适配器，`read()` 只向同源路由发 GET；卸载时注销。
- 不写核心状态、不 tick、不调模型、不访问外网、不接通话/麦克风/摄像头。
- 依赖：DSH（开发时 `^0.3.0-rc.4`）、本机 Python、已安装并启用的 Fisharium 本体（**第三方，不在本仓库**）。

安装（在 DSH desktop profile 里）：把本目录作为本地 bundle 安装/启用，确保 `mind/fisharium_state.py` 已在本机 `~/.dsh-fish/memory/mind/`。Fisharium 的首页会用这个适配器读小澜的真实状态。

边界：首页数据接上了，但 Fisharium **ABYSS 的 37 个规范子系统还没映射**，下潜看到的仍是它自带的名称，不是小澜的 12 个部件；Fisharium 的动效补丁改在它的本地副本里（`getReducedMotion` → false），上游升级/重装会被覆盖。
