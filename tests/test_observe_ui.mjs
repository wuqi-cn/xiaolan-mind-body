/**
 * 观察窗（/xiaolan-observe）的纯数据映射测试 + 静态安全断言。
 *
 * 运行：node tests/test_observe_ui.mjs
 * 不加载浏览器、不访问 live 状态；只读仓库里的 fixture 与源码。
 */
import assert from 'node:assert/strict'
import { readFileSync, existsSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  LAYERS, LAYER_IDS, STATUS_META, REASON_LABEL, STRIP_SLOTS, KPI_SLOTS, BAR_SLOTS,
  normalizeState, sparkline, fmtNumber, enumLabel, statusInfo, kindLabel,
} from '../dsh-xiaolan-brain/observe-data.js'

const TESTS = []
function test(name, fn) { TESTS.push([name, fn]) }

const REPO = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const PLUGIN = join(REPO, 'dsh-xiaolan-brain')
const read = (rel) => readFileSync(join(REPO, rel), 'utf8')
const readJson = (rel) => JSON.parse(read(rel))
const clone = (o) => JSON.parse(JSON.stringify(o))
const VALID = readJson('fixtures/state.valid.json')
const PARTIAL = readJson('fixtures/state.partial.json')
const LOCKED = readJson('fixtures/state.all-locked.json')

// ---------------------------------------------------------------------------
// 数据映射
// ---------------------------------------------------------------------------

test('全量正常 fixture：四层 live、6+4 首屏、4 bars、8 rows、3 条真实历史', () => {
  const m = normalizeState(VALID)
  assert.equal(m.ok, true, m.error)
  assert.deepEqual(m.warnings, [])
  assert.deepEqual(m.systems.map((s) => `${s.id}:${s.status}`), ['brain:live', 'mind:live', 'neuro:live', 'body:live'])
  assert.equal(m.strip.length, 6)
  assert.ok(m.strip.every((s) => !s.missing && s.display !== '?'))
  assert.deepEqual(m.strip.map((s) => s.key), ['valence', 'arousal', 'energy_pct', 'sleepy', 'hunger', 'thirst'])
  assert.equal(m.strip[0].display, '0.52')
  assert.equal(m.strip[0].source, 'mind.state.affect.v')
  assert.equal(m.strip[0].kind, 'live')
  assert.equal(m.strip[2].unit, '%')
  assert.equal(m.kpis.length, 4)
  assert.ok(m.kpis.every((k) => !k.missing))
  assert.deepEqual(m.bars.map((b) => b.key), ['energy', 'sleepy', 'hunger', 'thirst'])
  assert.ok(m.bars.every((b) => !b.missing && /%$/.test(b.display)))
  assert.equal(m.rows.length, 8)
  assert.equal(m.rows.find((r) => r.key === 'mood').display, '平静')
  assert.equal(m.rows.find((r) => r.key === 'state').display, '醒着')
  assert.equal(m.source.kind, 'live')
  assert.equal(m.failures.length, 0)
  assert.ok(m.history && m.history.series.length === 3)
  assert.deepEqual(m.history.series.map((s) => s.key), ['heart_rate', 'sleepy', 'temperature'])
  for (const s of m.history.series) {
    assert.equal(s.count, 3)
    assert.ok(s.geometry && s.geometry.line.startsWith('M'), s.key)
    assert.ok(!s.geometry.line.includes('NaN'), s.key)
  }
})

test('全锁 fixture：没有数字、没有 history、每层 locked + missing，槽位显式 ?', () => {
  const m = normalizeState(LOCKED)
  assert.equal(m.ok, true, m.error)
  assert.deepEqual(m.systems.map((s) => `${s.id}:${s.status}`), ['brain:locked', 'mind:locked', 'neuro:locked', 'body:locked'])
  assert.ok(m.systems.every((s) => s.reason === 'missing' && s.reasonLabel === REASON_LABEL.missing && s.items.length === 0))
  assert.equal(m.strip.length, 6)
  assert.ok(m.strip.every((s) => s.missing && s.display === '?'))
  assert.equal(m.kpis.length, 4)
  assert.ok(m.kpis.every((s) => s.missing && s.display === '?'))
  assert.equal(m.bars.length, 4)
  assert.ok(m.bars.every((b) => b.missing && b.display === '?' && b.pct === null))
  assert.deepEqual(m.rows, [])
  assert.equal(m.history, null)
  assert.equal(m.failures.length, 4)
  assert.ok(m.failures.every((f) => f.reason === 'missing' && f.reasonLabel))
  // 模型里只有 '?' 和静态标签，没有任何来自“旧值/演示”的数字槽位
  assert.ok(m.strip.every((s) => s.value === null))
  assert.ok(m.kpis.every((s) => s.value === null))
})

test('部分失败 fixture：partial 列出 missing、error 不显示 items，缺的槽位为 ? 而不是 0', () => {
  const m = normalizeState(PARTIAL)
  assert.equal(m.ok, true, m.error)
  const mind = m.systems.find((s) => s.id === 'mind')
  const neuro = m.systems.find((s) => s.id === 'neuro')
  assert.equal(mind.status, 'partial')
  assert.deepEqual(mind.missing, ['energy'])
  assert.ok(mind.items.every((i) => i.key !== 'energy'))
  assert.equal(neuro.status, 'error')
  assert.equal(neuro.reason, 'invalid')
  assert.deepEqual(neuro.items, [])
  assert.equal(m.strip.find((s) => s.key === 'energy_pct').display, '?')
  assert.equal(m.strip.find((s) => s.key === 'sleepy').display, '41.2')
  assert.equal(m.kpis.find((s) => s.key === 'neuro_trials').display, '?')
  assert.equal(m.bars.find((b) => b.key === 'energy').display, '?')
  assert.ok(!m.rows.some((r) => r.key === 'neuro_trials'))
  assert.deepEqual(m.failures.map((f) => `${f.target}:${f.reason}`), ['neuro.state:invalid'])
  // 错误层旧值（若被塞回 items 也不会显示）
  assert.ok(!JSON.stringify(m).includes('6277'))
  assert.ok(!JSON.stringify(m).includes('1101'))
  // 防御：即使有人绕过校验器给 error 层塞 items，映射也不显示
  const evil = clone(PARTIAL)
  evil.systems.find((s) => s.id === 'neuro').items = [{ key: 'synapses', label: '突触', value: 999, unit: '条', source: 'neuro.state.weights_info.synapses', kind: 'live' }]
  const em = normalizeState(evil)
  assert.deepEqual(em.systems.find((s) => s.id === 'neuro').items, [])
  assert.ok(!JSON.stringify(em).includes('999'))
})

test('未知 system：忽略并 warning；缺失的规范层得到 locked 占位', () => {
  const withUnknown = clone(VALID)
  withUnknown.systems.push({
    id: 'spleen', label: '脾', status: 'live', source: 'spleen.state',
    items: [{ key: 'x', label: '某值', value: 1234, unit: '', source: 'spleen.state.x', kind: 'live' }],
  })
  const m = normalizeState(withUnknown)
  assert.equal(m.ok, true)
  assert.deepEqual(m.warnings, [{ code: 'unknown_system', target: 'spleen' }])
  assert.equal(m.systems.length, 4)
  assert.ok(!JSON.stringify(m).includes('1234'))
  assert.ok(!m.systems.some((s) => s.id === 'spleen'))

  const missingBrain = clone(VALID)
  missingBrain.systems = missingBrain.systems.filter((s) => s.id !== 'brain')
  const m2 = normalizeState(missingBrain)
  assert.equal(m2.ok, true)
  const brain = m2.systems.find((s) => s.id === 'brain')
  assert.equal(brain.status, 'locked')
  assert.equal(brain.reason, 'missing')
  assert.equal(brain.placeholder, true)
  assert.deepEqual(brain.items, [])
})

test('数值 0 不是缺值：0/0% 正常显示；缺项与非法数字显示 ?', () => {
  const d = clone(VALID)
  d.summary.strip[0].value = 0                       // valence = 0
  d.summary.kpis[0].value = 0                        // memories = 0
  d.readouts.bars[0].pct = 0                         // energy = 0%
  d.readouts.rows.find((r) => r.key === 'heart_rate').value = 0
  const m = normalizeState(d)
  assert.equal(m.strip[0].display, '0')
  assert.equal(m.strip[0].missing, false)
  assert.equal(m.kpis[0].display, '0')
  assert.equal(m.bars[0].display, '0%')
  assert.equal(m.bars[0].pct, 0)
  assert.equal(m.bars[0].missing, false)
  assert.equal(m.rows.find((r) => r.key === 'heart_rate').display, '0')

  const hole = clone(VALID)
  hole.summary.strip = hole.summary.strip.filter((x) => x.key !== 'arousal')
  hole.readouts.bars = hole.readouts.bars.filter((x) => x.key !== 'sleepy')
  hole.summary.kpis = hole.summary.kpis.filter((x) => x.key !== 'memories')
  const hm = normalizeState(hole)
  assert.equal(hm.strip.find((s) => s.key === 'arousal').display, '?')
  assert.equal(hm.strip.find((s) => s.key === 'arousal').missing, true)
  assert.equal(hm.bars.find((b) => b.key === 'sleepy').display, '?')
  assert.equal(hm.bars.find((b) => b.key === 'sleepy').missing, true)
  assert.equal(hm.kpis.find((k) => k.key === 'memories').display, '?')
  // 其余槽位不因缺项而错位/重复
  assert.deepEqual(hm.strip.map((s) => s.key), STRIP_SLOTS.map((s) => s.key))
  assert.equal(hm.strip.find((s) => s.key === 'thirst').display, '12')
  // 0 与缺值不同
  assert.notEqual(m.strip[0].display, '?')

  assert.equal(fmtNumber(0), '0')
  assert.equal(fmtNumber(null), '?')
  assert.equal(fmtNumber(Number.NaN), '?')
  assert.equal(fmtNumber(Number.POSITIVE_INFINITY), '?')
})

test('history：没有序列 → null；无效点被丢弃；超过 288 点只保留最近 288 个；等值线不除零', () => {
  const noHistory = clone(VALID)
  delete noHistory.history
  assert.equal(normalizeState(noHistory).history, null)

  const emptyHistory = clone(VALID)
  emptyHistory.history.series = [{ ...emptyHistory.history.series[0], points: [] }]
  assert.equal(normalizeState(emptyHistory).history, null)

  const badPoints = clone(VALID)
  badPoints.history.series[0].points = [[1798000000, 70], ['x', 71], [1798000900, null], [1798001800, 72]]
  const bm = normalizeState(badPoints)
  assert.deepEqual(bm.history.series[0].points, [[1798000000, 70], [1798001800, 72]])

  const many = clone(VALID)
  many.history.series[0].points = Array.from({ length: 400 }, (_, i) => [1798000000 + i * 15, 60 + i / 100])
  const mm = normalizeState(many)
  const hr = mm.history.series[0]
  assert.equal(hr.count, 288)
  assert.equal(hr.points[0][0], 1798000000 + (400 - 288) * 15)
  assert.equal(hr.points[287][0], 1798000000 + 399 * 15)
  assert.ok(hr.geometry && !hr.geometry.line.includes('NaN'))

  assert.equal(sparkline([]), null)
  assert.equal(sparkline([[1, 'x']]), null)
  const flat = sparkline([[1, 5], [2, 5], [3, 5]], { width: 100, height: 20 })
  assert.ok(flat && !flat.line.includes('NaN') && !flat.area.includes('NaN'))
  const one = sparkline([[1, 5]], { width: 100, height: 20 })
  assert.equal(one.single, true)
  assert.ok(one.line.includes('M50.00'))
})

test('文档不是 xiaolan.state.v1：整页不进入数字模型，只返回错误文本', () => {
  for (const raw of [null, [], 'x', {}, { ...clone(VALID), schema: 'xiaolan.state.v2' }, { ...clone(VALID), capability: 'fisharium.state.v1.2' }]) {
    const m = normalizeState(raw)
    assert.equal(m.ok, false)
    assert.equal(typeof m.error, 'string')
    assert.ok(m.error.length > 0)
    assert.deepEqual(m.strip, [])
    assert.deepEqual(m.kpis, [])
    assert.deepEqual(m.bars, [])
    assert.deepEqual(m.systems, [])
    assert.equal(m.history, null)
  }
})

test('标签映射：状态 / 原因 / 枚举 / kind 都是固定短词，不把原始枚举直接抛给界面', () => {
  assert.equal(statusInfo('locked').label, '未接入')
  assert.equal(statusInfo('error').label, '读取失败')
  assert.equal(statusInfo('nonsense').label, '未接入')
  assert.equal(enumLabel('glad'), '愉悦')
  assert.equal(enumLabel('asleep'), '睡着')
  assert.equal(enumLabel('nonsense'), '未知')
  assert.equal(kindLabel('live'), '实时读取')
  assert.equal(kindLabel('derived'), '由实时值推算')
  assert.equal(REASON_LABEL.unsupported, '状态版本不支持')
  assert.deepEqual(LAYER_IDS, ['brain', 'mind', 'neuro', 'body'])
  assert.equal(LAYERS.length, 4)
  assert.ok(STRIP_SLOTS.length === 6 && KPI_SLOTS.length === 4 && BAR_SLOTS.length === 4)
  assert.deepEqual(Object.keys(STATUS_META).sort(), ['error', 'live', 'locked', 'partial', 'unavailable'])
})

// ---------------------------------------------------------------------------
// 静态断言：资源全部本地、只读、不碰写接口、不存浏览器缓存、出处可见
// ---------------------------------------------------------------------------

const HTML = read('dsh-xiaolan-brain/observe.html')
const APP = read('dsh-xiaolan-brain/observe-app.js')
const DATA = read('dsh-xiaolan-brain/observe-data.js')
const CSS = read('dsh-xiaolan-brain/observe.css')
const CLIENT = read('dsh-xiaolan-brain/client.js')

test('静态：页面资源全部同源本地，没有外链图片/字体/脚本/CSS/CDN', () => {
  assert.ok(!/(?:src|href)\s*=\s*["']\s*(?:https?:)?\/\//i.test(HTML), 'HTML has external src/href')
  assert.ok(!/url\(\s*["']?\s*(?:https?:)?\/\//i.test(CSS), 'CSS has external url()')
  assert.ok(!/@import/i.test(CSS), 'CSS @import is not allowed')
  assert.ok(!/@font-face/i.test(CSS), 'CSS @font-face is not allowed')
  assert.ok(!/https?:\/\//i.test(APP), 'observe-app.js must not contain external URLs')
  assert.ok(!/https?:\/\//i.test(DATA), 'observe-data.js must not contain external URLs')
  assert.ok(!/<(?:img|video|audio|iframe|object|embed)\b/i.test(HTML), 'HTML must not embed external media')
  // 主视觉是本机同源的立绘 <img>（/xiaolan-body/art.jpg），除此之外不嵌入任何媒体。
  assert.ok(APP.includes('<img class="xlh-portrait-img" src="/xiaolan-body/art.jpg"'), 'portrait img must use the same-origin local art route')
  assert.ok(!/<(?:video|audio|iframe|object|embed)\b/i.test(APP), 'app renders no video/audio/iframe/object/embed tags')
  for (const m of APP.matchAll(/<img\b[^>]*\bsrc="([^"]+)"/gi)) {
    assert.equal(m[1], '/xiaolan-body/art.jpg', `unexpected img src: ${m[1]}`)
  }
  // 页面的 <link>/<script> 只指向本插件的静态路由
  for (const m of HTML.matchAll(/(?:href|src)="([^"]+)"/g)) {
    assert.ok(m[1].startsWith('/xiaolan-observe'), `unexpected resource: ${m[1]}`)
  }
  for (const needed of ['/xiaolan-observe.css', '/xiaolan-observe-app.js']) assert.ok(HTML.includes(needed), needed)
})

test('静态：只 GET /api/xiaolan-state，没有 POST/tick/写入/模型/外网/浏览器存储', () => {
  const fetches = [...APP.matchAll(/\bfetch\s*\(/g)]
  assert.equal(fetches.length, 1, 'page should have exactly one fetch call')
  assert.ok(APP.includes("const API_STATE = '/api/xiaolan-state'"))
  assert.ok(APP.includes('fetch(API_STATE'))
  assert.ok(!/\bmethod\s*:/.test(APP), 'no HTTP method override')
  assert.ok(!/method\s*:\s*['"]POST/i.test(APP), 'no POST request in app')
  assert.ok(!/\bbody\s*:/.test(APP), 'no request body in app')
  assert.ok(!/cache\s*:\s*['"](?:force-cache|only-if-cached)/.test(APP), 'must not force cached state')
  for (const forbidden of [
    '/api/xiaolan-body/data', '/api/xiaolan-mind/data', '/api/xiaolan-neuro/data',
    '/api/xiaolan-brain/rebuild', '/api/xiaolan-brain/host', '/api/xiaolan-brain/graph',
  ]) assert.ok(!APP.includes(forbidden), `forbidden endpoint referenced: ${forbidden}`)
  for (const s of ['localStorage', 'sessionStorage', 'indexedDB', 'document.cookie', 'XMLHttpRequest', 'WebSocket', 'EventSource']) {
    assert.ok(!APP.includes(s), `app must not use ${s}`)
  }
  assert.ok(!/localStorage|sessionStorage|indexedDB|document\.cookie/i.test(HTML), 'HTML must not use browser storage')
  assert.ok(!/\bnavigator\.sendBeacon\b/.test(APP))
  // 数据模块是纯函数模块：无 fetch、无 DOM
  assert.ok(!/\bfetch\s*\(/.test(DATA))
  assert.ok(!/document\.|window\./.test(DATA))
  // 两个模块都没有第三方 import / CDN
  assert.ok(!/from\s+['"]https?:/.test(APP + DATA))
  assert.ok(!/import\s*\(/.test(APP + DATA))
})

test('静态：只读页面与源码里的出处、MIT 与许可声明可见', () => {
  for (const text of [APP, CSS]) assert.ok(text.includes('Fisharium'), 'Fisharium credit missing')
  assert.ok(APP.includes('界面借鉴自'))
  assert.ok(APP.includes('Copyright (c) 2026 GC7'))
  assert.ok(APP.includes('xiaolan.state.v1'))
  assert.ok(APP.includes('概念仿生，非医学模型'))
  assert.ok(APP.includes('WLXB-GC7'))
  assert.ok(APP.includes('THIRD_PARTY_NOTICES.md'))
  assert.ok(CSS.includes('Copyright (c) 2026 GC7'))
  assert.ok(CSS.includes('src/styles.css'))
  assert.ok(CSS.includes('.xlh-portrait'))
  assert.ok(existsSync(join(REPO, 'THIRD_PARTY_NOTICES.md')))
  const notices = read('THIRD_PARTY_NOTICES.md')
  for (const needle of [
    'Fisharium', 'WLXB-GC7', 'MIT License', 'Copyright (c) 2026 GC7',
    'Permission is hereby granted, free of charge', 'THE SOFTWARE IS PROVIDED "AS IS"',
    'src/styles.css', 'client-template.js',
  ]) assert.ok(notices.includes(needle), `THIRD_PARTY_NOTICES missing: ${needle}`)
  // 不把第三方素材打进来（允许文字里提到“没有使用 dsh-pet”，但不能有素材文件名或 data: 媒体块）
  assert.ok(!/wechat-qr|wechatQr|pet-(?:idle|seek|wave|sleep|happy|eat|explore|uneasy)|room\.jpg/i.test(APP + HTML + CSS), 'third-party media must not be embedded')
  assert.ok(!/data:(?:image|video)\//i.test(APP + HTML + CSS), 'no embedded data: media blobs')
})

test('立绘：主视觉是小澜的同源立绘 + error 降级，不再有鲸鱼主视觉', () => {
  // 主视觉 <img>：同源只读路由、带水印原图、933×1400 比例、有说明性 alt
  assert.ok(APP.includes('src="/xiaolan-body/art.jpg"'))
  assert.ok(APP.includes('width="933" height="1400"'))
  const alt = (APP.match(/class="xlh-portrait-img"[^>]*\balt="([^"]+)"/) || [])[1] || ''
  assert.ok(alt.includes('小澜') && alt.includes('立绘'), `portrait alt missing 小澜/立绘: ${alt}`)
  assert.ok(alt.includes('豆包'), 'portrait alt should mention 豆包 AI generation')
  assert.ok(APP.includes('class="xlh-portrait-fallback"'))
  assert.ok(APP.includes('立绘未加载'))
  assert.ok(APP.includes('本地立绘不随仓库分发'))
  assert.ok(APP.includes("view.addEventListener('error'"))
  assert.ok(APP.includes("classList.add('is-failed')"))
  assert.ok(CSS.includes('.xlh-portrait.is-failed .xlh-portrait-img'))
  assert.ok(CSS.includes('.xlh-portrait.is-failed .xlh-portrait-fallback'))
  // 蓝鲸主视觉已移除；房间背景与 Fisharium 的环形/文字水印还在
  assert.ok(!APP.includes('WHALE_SVG'))
  assert.ok(!APP.includes('xlh-whale'))
  assert.ok(!CSS.includes('.xlh-whale'))
  assert.ok(!APP.includes('蓝鲸大肥鱼'))
  assert.ok(APP.includes('const ROOM_SVG'))
  assert.ok(APP.includes('const RING_SVG'))
  assert.ok(APP.includes('XIAOLAN'))
  // 页面文案：观察窗叫小澜，Fisharium 的项目名与署名照旧保留
  assert.ok(APP.includes('<h1>小澜观察窗 <small>XIAOLAN</small></h1>'))
  assert.ok(APP.includes('<div class="fh-capname"><b>小澜</b>'))
  assert.ok(APP.includes('小澜的豆包 AI 生成全身立绘'))
  assert.ok(APP.includes('不随仓库分发'))
  assert.ok(APP.includes('大肥鱼状态面板'), 'Fisharium project attribution must stay')
  assert.ok(APP.includes('Copyright (c) 2026 GC7'))
})

test('预览工具：--art 可选且只在本机预览时返回立绘；默认不碰私有目录、走 404 降级', () => {
  const PREVIEW = read('tools/observe-preview.mjs')
  assert.ok(PREVIEW.includes("arg('--art', '')"))
  assert.ok(PREVIEW.includes("url.pathname === '/xiaolan-body/art.jpg'"))
  assert.ok(PREVIEW.includes("'image/jpeg'"))
  assert.ok(!/readFileSync\([^)]*(?:\.dsh-fish|homedir|os\.homedir)/i.test(PREVIEW), 'preview must not read ~/.dsh-fish by default')
  assert.ok(!/\bhomedir\b/.test(PREVIEW), 'preview must not resolve the home directory')
  assert.ok(PREVIEW.includes('if (!art) return send(404'), 'without --art the art route must 404')
  assert.ok(PREVIEW.includes("if (artArg)"), 'only read the art file when --art is passed')
})

test('静态：client.js 注册第五个入口（order 43, ?embed=1），不改原有四个', () => {
  assert.ok(CLIENT.includes("const OBSERVE_ID = 'xiaolan-observe-panel'"))
  assert.ok(CLIENT.includes("const OBSERVE_PATH = '/xiaolan-observe'"))
  assert.ok(CLIENT.includes("const OBSERVE_LABEL = '小澜 · 观察窗'"))
  assert.ok(CLIENT.includes('src = OBSERVE_PATH + \'?embed=1\''))
  assert.ok(CLIENT.includes('order: 43'))
  assert.ok(CLIENT.includes("name: 'sidebar.panellist', id: OBSERVE_ID"))
  assert.ok(CLIENT.includes("name: 'main', key: OBSERVE_ID"))
  for (const old of ['xiaolan-brain-panel', 'xiaolan-mind-panel', 'xiaolan-neuro-panel', 'xiaolan-body-panel']) assert.ok(CLIENT.includes(old))
  // 观察窗面板本身不带写入按钮（没有 fetch / POST）
  const observeFn = CLIENT.slice(CLIENT.indexOf('function ObservePanel()'), CLIENT.indexOf('return {\n      inject:'))
  assert.ok(observeFn.length > 0)
  assert.ok(!/fetch\s*\(/.test(observeFn), 'ObservePanel must not call fetch')
  assert.ok(!/POST|rebuild/.test(observeFn))
})

test('静态：package.json 的 files 带上观察窗资源与新模块', () => {
  const pkg = JSON.parse(read('dsh-xiaolan-brain/package.json'))
  for (const f of ['index.js', 'state.js', 'observe.html', 'observe.css', 'observe-data.js', 'observe-app.js', 'client.js']) {
    assert.ok(pkg.files.includes(f), `package.json files missing ${f}`)
  }
})

// ---------------------------------------------------------------------------
let failed = 0
for (const [name, fn] of TESTS) {
  try { fn(); console.log(`PASS  ${name}`) } catch (err) {
    failed++
    console.log(`FAIL  ${name}`)
    console.log(String(err && err.stack ? err.stack : err).split('\n').map((l) => `  ${l}`).join('\n'))
  }
}
console.log(`\n${TESTS.length - failed}/${TESTS.length} passed`)
process.exit(failed ? 1 : 0)
