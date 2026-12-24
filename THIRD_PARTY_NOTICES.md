# Third-Party Notices / 第三方声明

本仓库的原创代码与文档以 MIT License 发布（见根目录 `LICENSE`）。下面是「小澜 · 观察窗」（`/xiaolan-observe`）**实际复用 / 移植**的第三方内容与对应许可。

## Fisharium

- 项目：**Fisharium**（大肥鱼状态面板，预览版 **0.12.1**）
- 仓库：<https://github.com/WLXB-GC7/fisharium>
- 署名：**WLXB-GC7**（项目 README 与任务说明中的名字；上游 `main` 分支 `LICENSE` 当前署名为 **GC7**）
- 许可：**MIT License**
- 上游 LICENSE 原文署名：`Copyright (c) 2026 GC7`
- README / 任务说明中的署名也写作 `Copyright (c) 2026 WLXB-GC7`（同一项目 / 作者的另一种写法）。下面保留上游 LICENSE 的原文，不改写版权行。

### 本仓库复用了什么、怎么改的

| 本仓库文件 | 来自 Fisharium | 使用方式 |
|---|---|---|
| `dsh-xiaolan-brain/observe.css` | `src/styles.css`（整份，约 56 KB） | 以整份样式作为基础（保留原有头部注释），在文件顶部加来源与许可说明，在文件末尾追加小澜自己的 `.xlh-*` 适配规则：房间背景 / 小澜立绘图层、来源 chip 的 live 颜色、sparkline、详情页来源列表、关于页与响应式。 |
| `dsh-xiaolan-brain/observe-app.js` | `src/client-template.js` 中 550W 环形 HUD 的 SVG 几何（圆形 / 弧线 / 旋转组）与 `.fh-orb` 轨道符号的 SVG 形状 | 转写为本页的 `RING_SVG` / `ORB_SVG` 常量；水印文字由 `550W` 改成 `XIAOLAN`；没有复制它的 React 逻辑、状态机、适配器注册、设置或存储代码。 |
| 布局与视觉语言 | `README.md`、`src/styles.css`、`src/client-template.js` | 观察室主舞台、六格首屏条、左右读数栏、底部层级 dock、详情页 / 指标卡 / 状态徽章的 class 与结构，从它的 15 器官 / 37 小系统页面改写为小澜的四层（brain / mind / neuro / body）。 |

**本仓库自己的新增部分**：`observe-data.js`（四层映射、固定槽位、`?` 缺值语义、sparkline 几何）、`observe-app.js` 的渲染 / 路由 / 只读 fetch / 事件、`observe.html`、房间背景的自绘 SVG、`observe.html` 顶栏的鲸鱼小图标、小澜立绘的同源加载与「澜」字徽记降级，以及全部观察窗测试、文档与静态断言。没有复制 Fisharium 的 `src/validator.js`、器官注册表、dictionary 文案、`src/origin/*.css`、Fixtures 或“接入你的鱼”页面。

**没有搬任何第三方素材**：Fisharium 的 `assets/media/room.jpg`、`assets/media/pet-*.webm`（来自 dsh-pet，Copyright (c) 2026 PC2005-cloud）、`assets/media/wechat-qr.png`、Pexels 房间照片、字体以及任何图片 / 视频 / 二维码都没有进入本仓库。观察窗里的房间背景是本页自绘 SVG；因此没有附带 dsh-pet 或 Pexels 的许可与 CREDITS。没有安装 Fisharium 插件，没有改 DSH profile。

**观察窗主视觉的小澜立绘**：`mind/body/art.jpg` 是小澜的本地私有立绘（豆包 AI 生成，933×1400，右下角带可见「豆包AI生成」水印），**不在本仓库、不随仓库分发**。仓库里的页面只通过同源只读路由 `/xiaolan-body/art.jpg` 引用它，原图不裁切、不重绘、不遮住水印；本地没有该图或预览未传 `--art` 时，页面降级为「澜」字徽记与「立绘未加载 · 本地立绘不随仓库分发」。仓库内截图均使用该降级版，不含立绘画面。

> 参考方式说明：上游 GitHub 连接不稳定，参考文件是从 jsDelivr 的 Fisharium `@main` 文件镜像读取的（`package.json` 版本为 `0.12.1`；`src/styles.css`、`src/client-template.js`、`LICENSE` 等与主分支一致）。参考用源码目录不提交进本仓库；仅上表中列出的部分按 MIT 保留署名与许可后进入本仓库。

### Fisharium MIT License（上游原文）

```text
MIT License

Copyright (c) 2026 GC7

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

署名补充（不改变上述许可原文）：`Copyright (c) 2026 WLXB-GC7`（Fisharium 项目 README 与任务说明中的写法）。

## 本仓库自有部分

`xiaolan.state.v1` 契约、`state.js`、`observe-data.js`、`observe.html`、`observe-app.js` 中除上表注明之外的所有代码与文案、自绘 SVG、测试和文档，均为本仓库原创，按根目录 `LICENSE`（MIT）发布。观察窗只读取 `xiaolan.state.v1`，不包含任何第三方运行时依赖或 CDN。
