/**
 * xiaolan.state.v1 契约、只读组装器与校验器的隔离测试。
 *
 * 运行：node tests/test_state_contract.mjs
 * 所有组装器测试都在系统临时目录里写合成状态，不读不写真身 ~/.dsh-fish/memory。
 * 说明：不用 node:test 的子进程 runner（受限环境下 spawn 可能 EPERM），这里是一个
 * 进程内顺序执行的极简断言框架，失败时打印堆栈并以非零退出码结束。
 */
import assert from 'node:assert/strict'
import { mkdtempSync, mkdirSync, writeFileSync, rmSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { buildState, validateState, FORBIDDEN_KEYS, STATE_CONSTANTS } from '../dsh-xiaolan-brain/state.js'

const TESTS = []
function test(name, fn) { TESTS.push([name, fn]) }

const REPO = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const VALID = JSON.parse(readFileSync(join(REPO, 'fixtures', 'state.valid.json'), 'utf8'))
const INVALID = JSON.parse(readFileSync(join(REPO, 'fixtures', 'state.invalid.json'), 'utf8'))
const clone = (o) => JSON.parse(JSON.stringify(o))
const errorsText = (r) => r.errors.join('\n')

const NOW_MS = Date.parse('2026-12-23T12:00:00Z')
const NOW = new Date(NOW_MS)
const T1 = Math.floor((NOW_MS - 60000) / 1000)
const T2 = Math.floor((NOW_MS - 30000) / 1000)

const pad = (n) => String(n).padStart(2, '0')
/** 与 body.py 的 "YYYY-MM-DD HH:MM:SS" 本地时间格式一致（无时区）。 */
function localStamp(ms) {
  const d = new Date(ms)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

function withTemp(fn) {
  const tmp = mkdtempSync(join(tmpdir(), 'xiaolan-state-'))
  try { return fn(tmp) } finally { rmSync(tmp, { recursive: true, force: true }) }
}

function baseGraph() {
  return {
    generated_at: '2026-12-23T19:55:00+08:00',
    me: 'SECRET-ME',
    stats: { memories: 12, schemas: 3, sim_edges: 4, hubs: 2, edges: 20, terms: 5, avg_strength: 0.6 },
    nodes: [{ id: 'SECRET-NODE', text: 'SECRET-TEXT' }],
  }
}
function baseMind() {
  return {
    version: 3,
    updated_at: '2026-12-23T19:58:00+08:00',
    affect: { v: 0.4, a: 0.3, energy: 0.9, label: '愉悦' },
    drives: { 亲近: { deficit: 0.1, baseline: 0.36 } },
    working_memory: [{ id: 'w1', text: 'SECRET-WM', kind: 'intent' }, { id: 'w2', text: 'SECRET-WM2' }],
    narrative_last: 'SECRET-NARRATIVE',
    body_link: { feeling: 'SECRET-FEELING', heart: 70 },
    intentions: [{ text: 'SECRET-INTENT' }],
  }
}
function baseBody() {
  return {
    version: 1,
    updated: '2026-12-23T19:59:00+08:00',
    clock: { sleeping: false, sleep_since: '', meals: [] },
    sleep_pressure: 0.5,
    _sleepy: 0.25,
    stomach: 0.75,
    water: 0.9,
    fatigue: 0.2,
    tension: 0,
    vitals: { 心率: 70, 呼吸: 15, 体温: 36.8, 收缩压: 110, 舒张压: 70, 血氧: 98, 皮肤电导: 2.5, 血糖: 5 },
    feeling: 'SECRET-BODY-FEELING',
    sensation: 'SECRET-SENSATION',
    intimate: { last_text: 'SECRET-INTIMATE' },
    history: [
      { at: localStamp(NOW_MS - 60000), hr: 69, temp: 36.7, sleepy: 0.2, glucose: 5, cortisol: 0.2, oxy: 0.4, dopa: 0.5 },
      { at: localStamp(NOW_MS - 30000), hr: 70, temp: 36.8, sleepy: 0.25, glucose: 5, cortisol: 0.2, oxy: 0.4, dopa: 0.5 },
    ],
  }
}
function baseNeuro() {
  return {
    version: 1,
    updated: '2026-12-23T14:24:00+08:00',
    modulators: { 多巴胺: 0.5 },
    counts: { trials: 2 },
    weights_info: { synapses: 100, mean: 0.02, max: 0.1 },
    last: { at: '2026-12-23T14:24:00+08:00', text: 'SECRET-TRIAL', spikes: 50, readout: { 愉悦: 0.9 } },
  }
}

/** 在临时根写入四份合成状态；overrides 的值可以是对象或原始字符串。 */
function makeRoot(tmp, overrides = {}) {
  const files = {
    'brain/graph.json': overrides.graph ?? baseGraph(),
    'mind/state.json': overrides.mind ?? baseMind(),
    'mind/body/body_state.json': overrides.body ?? baseBody(),
    'mind/neuro/neuro_state.json': overrides.neuro ?? baseNeuro(),
  }
  for (const [rel, data] of Object.entries(files)) {
    const full = join(tmp, rel)
    mkdirSync(dirname(full), { recursive: true })
    writeFileSync(full, typeof data === 'string' ? data : JSON.stringify(data), 'utf8')
  }
  return tmp
}

function metricValue(doc, section, key) {
  const arr = section === 'strip' || section === 'kpis' ? doc.summary[section] : doc.readouts[section]
  return arr.find((m) => m.key === key)
}

// ---------------------------------------------------------------------
// 样例文档
// ---------------------------------------------------------------------

test('fixture: 合法真实形状样例通过校验', () => {
  const r = validateState(VALID)
  assert.equal(r.ok, true, errorsText(r))
  assert.deepEqual(r.warnings, [])
  assert.equal(r.value.systems.length, 4)
})

test('fixture: 故意非法样例被整份拒收，并逐条给出原因', () => {
  const r = validateState(INVALID)
  assert.equal(r.ok, false)
  assert.equal(r.value, null)
  const text = errorsText(r)
  for (const needle of [
    '$.raw_text: forbidden key', '$.dialogue: forbidden key', '$.html: forbidden key',
    '$.summary.strip[0].value', '$.systems[0].reason', '$.systems[0].items',
    '$.readouts.bars[0].pct', '$.readouts.rows[0]', '$.history.series[0].points[1][0]',
  ]) assert.ok(text.includes(needle), `missing error for ${needle}\n${text}`)
})

test('白名单：顶层与子层禁止键、未知键一律拒收', () => {
  for (const key of FORBIDDEN_KEYS) {
    const d = clone(VALID)
    d[key] = 'x'
    const r = validateState(d)
    assert.equal(r.ok, false, `${key} should be rejected`)
    assert.ok(r.errors.some((e) => e.startsWith(`$.${key}:`)), `${key}: ${errorsText(r)}`)
  }
  const nested = clone(VALID)
  nested.summary.strip[0].url = 'https://example.invalid'
  nested.summary.strip[0].raw_text = '原文'
  nested.systems[0].items[0].color = '#ff0000'
  nested.readouts.bars[0].css = 'width:10px'
  const r = validateState(nested)
  assert.equal(r.ok, false)
  const text = errorsText(r)
  for (const needle of [
    '$.summary.strip[0].url: forbidden key', '$.summary.strip[0].raw_text: forbidden key',
    '$.systems[0].items[0].color: forbidden key', '$.readouts.bars[0].css: forbidden key',
  ]) assert.ok(text.includes(needle), `missing ${needle}\n${text}`)

  const unknownTop = clone(VALID)
  unknownTop.mood = 'whatever'
  assert.equal(validateState(unknownTop).ok, false)
})

test('未知子 id：忽略并 warning，不报错也不保留', () => {
  const d = clone(VALID)
  d.systems.push({
    id: 'spleen', label: '脾', status: 'live', source: 'spleen.state',
    items: [{ key: 'x', label: '某值', value: 1, unit: '', source: 'spleen.state.x', kind: 'live' }],
  })
  const r = validateState(d)
  assert.equal(r.ok, true, errorsText(r))
  assert.deepEqual(r.warnings, [{ code: 'unknown_system', target: 'spleen' }])
  assert.equal(r.value.systems.length, 4)
  assert.ok(!r.value.systems.some((s) => s.id === 'spleen'))

  const dup = clone(VALID)
  dup.systems.push(clone(VALID.systems[0]))
  const r2 = validateState(dup)
  assert.equal(r2.ok, true, errorsText(r2))
  assert.ok(r2.warnings.some((w) => w.code === 'duplicate_system' && w.target === 'brain'))
  assert.equal(r2.value.systems.length, 4)
})

test('缺数据语义：locked/error 不带数值、必须有 reason；partial 必须列出 missing', () => {
  const lockedWithItems = clone(VALID)
  lockedWithItems.systems[3].status = 'locked'
  let r = validateState(lockedWithItems)
  assert.equal(r.ok, false)
  assert.ok(errorsText(r).includes('must be empty when status is locked'))
  assert.ok(errorsText(r).includes('required when status is locked'))

  const lockedNoReason = clone(VALID)
  Object.assign(lockedNoReason.systems[3], { status: 'locked', items: [] })
  r = validateState(lockedNoReason)
  assert.equal(r.ok, false)
  assert.ok(errorsText(r).includes('$.systems[3].reason: required when status is locked'))

  const partialNoMissing = clone(VALID)
  partialNoMissing.systems[1].status = 'partial'
  r = validateState(partialNoMissing)
  assert.equal(r.ok, false)
  assert.ok(errorsText(r).includes('partial system must list missing keys'))

  const partial = clone(VALID)
  partial.systems[1].status = 'partial'
  partial.systems[1].missing = ['energy']
  partial.systems[1].items = partial.systems[1].items.filter((m) => m.key !== 'energy')
  const strip = partial.summary.strip.filter((m) => m.key !== 'energy_pct')
  partial.summary.strip = strip
  partial.readouts.bars = partial.readouts.bars.filter((b) => b.key !== 'energy')
  r = validateState(partial)
  assert.equal(r.ok, true, errorsText(r))

  const errorNoReason = clone(VALID)
  Object.assign(errorNoReason.systems[0], { status: 'error', items: [] })
  r = validateState(errorNoReason)
  assert.equal(r.ok, false)
  assert.ok(errorsText(r).includes('required when status is error'))
})

test('locked 之后数值不能借 summary/readouts/history 回流', () => {
  const d = clone(VALID)
  d.systems[3] = { id: 'body', label: '身体', status: 'locked', reason: 'missing', source: 'body.state', items: [] }
  const r = validateState(d)
  assert.equal(r.ok, false)
  const text = errorsText(r)
  assert.ok(text.includes('$.summary.strip[3].source'), text)
  assert.ok(text.includes('$.readouts.bars[1].source'), text)
  assert.ok(text.includes('$.history.series[0].source'), text)
  assert.ok(text.includes('whose system is locked/unavailable/error'), text)
})

test('字段范围：版本、枚举、百分比、点数上限、时间顺序与有限数字', () => {
  const cases = [
    ['unknown schema', (d) => { d.schema = 'xiaolan.state.v2' }],
    ['capability mismatch', (d) => { d.capability = 'xiaolan.state.v1.1' }],
    ['missing generated_at', (d) => { delete d.generated_at }],
    ['bad generated_at', (d) => { d.generated_at = 'not-a-time' }],
    ['bad source kind', (d) => { d.source.kind = 'mystery' }],
    ['missing source label', (d) => { delete d.source.label }],
    ['strip over 6', (d) => { d.summary.strip.push(clone(d.summary.strip[0])) }],
    ['kpis over 4', (d) => { d.summary.kpis.push(clone(d.summary.kpis[0])) }],
    ['NaN metric', (d) => { d.summary.strip[0].value = Number.NaN }],
    ['infinite metric', (d) => { d.summary.strip[0].value = Number.POSITIVE_INFINITY }],
    ['string metric', (d) => { d.summary.strip[0].value = '0.5' }],
    ['metric missing unit', (d) => { delete d.summary.strip[0].unit }],
    ['unknown metric key format', (d) => { d.summary.strip[0].key = 'Bad Key!' }],
    ['unknown metric kind', (d) => { d.summary.strip[0].kind = 'guess' }],
    ['duplicate metric key', (d) => { d.summary.strip[1].key = d.summary.strip[0].key }],
    ['system bad status', (d) => { d.systems[0].status = 'fine' }],
    ['system bad reason', (d) => { d.systems[0].status = 'error'; d.systems[0].items = []; d.systems[0].reason = 'because' }],
    ['bar pct > 100', (d) => { d.readouts.bars[0].pct = 100.1 }],
    ['bar pct < 0', (d) => { d.readouts.bars[0].pct = -0.1 }],
    ['row bad enum', (d) => { d.readouts.rows[0].enum = 'sleeping' }],
    ['row enum+value', (d) => { d.readouts.rows[0].value = 1 }],
    ['row enum+unit', (d) => { d.readouts.rows[0].unit = 'x' }],
    ['row neither enum nor value', (d) => { delete d.readouts.rows[0].enum }],
    ['history window 0', (d) => { d.history.window_sec = 0 }],
    ['history window too large', (d) => { d.history.window_sec = 604801 }],
    ['history 289 points', (d) => { d.history.series[0].points = Array.from({ length: 289 }, (_, i) => [1798000000 + i, 60]) }],
    ['history descending', (d) => { d.history.series[0].points = [[1798000100, 60], [1798000000, 61]] }],
    ['history negative time', (d) => { d.history.series[0].points = [[-1, 60]] }],
    ['failure bad reason', (d) => { d.failures = [{ target: 'mind.state', reason: 'oops' }] }],
    ['failure path-like target', (d) => { d.failures = [{ target: 'C:/secret/mind.json', reason: 'missing' }] }],
    ['failure extra key', (d) => { d.failures = [{ target: 'mind.state', reason: 'missing', message: 'x' }] }],
  ]
  for (const [name, mutate] of cases) {
    const d = clone(VALID)
    mutate(d)
    const r = validateState(d)
    assert.equal(r.ok, false, `${name} should be rejected`)
    assert.equal(r.value, null, `${name} must not return a sanitized value`)
  }
})

// ---------------------------------------------------------------------
// 只读组装器
// ---------------------------------------------------------------------

test('组装器：空状态根 → 四层 locked、无数字、失败原因显式、不泄漏绝对路径', () => {
  withTemp((tmp) => {
    const doc = buildState(tmp, { now: NOW })
    const r = validateState(doc)
    assert.equal(r.ok, true, errorsText(r))
    assert.equal(doc.schema, 'xiaolan.state.v1')
    assert.equal(doc.generated_at, NOW.toISOString())
    assert.equal(doc.source.kind, 'live')
    assert.deepEqual(doc.summary.strip, [])
    assert.deepEqual(doc.summary.kpis, [])
    assert.deepEqual(doc.readouts.bars, [])
    assert.deepEqual(doc.readouts.rows, [])
    assert.equal(doc.history, undefined)
    for (const s of doc.systems) {
      assert.equal(s.status, 'locked', s.id)
      assert.equal(s.reason, 'missing', s.id)
      assert.deepEqual(s.items, [], s.id)
    }
    assert.deepEqual(doc.failures.map((f) => f.target).sort(), ['body.state', 'brain.graph', 'mind.state', 'neuro.state'])
    assert.ok(doc.failures.every((f) => f.reason === 'missing'))
    assert.equal(doc.failures.length, 4)
    assert.ok(!JSON.stringify(doc).includes(tmp), 'absolute state root leaked')
  })
})

test('组装器：真实形状合成状态 → 白名单数字、来源、派生百分比与历史都正确', () => {
  withTemp((tmp) => {
    makeRoot(tmp)
    const doc = buildState(tmp, { now: NOW })
    const r = validateState(doc)
    assert.equal(r.ok, true, errorsText(r))
    assert.deepEqual(r.warnings, [])

    assert.deepEqual(doc.systems.map((s) => [s.id, s.status]), [['brain', 'live'], ['mind', 'live'], ['neuro', 'live'], ['body', 'live']])
    assert.deepEqual(doc.summary.strip.map((m) => m.key), ['valence', 'arousal', 'energy_pct', 'sleepy', 'hunger', 'thirst'])
    assert.equal(metricValue(doc, 'strip', 'valence').value, 0.4)
    assert.equal(metricValue(doc, 'strip', 'valence').source, 'mind.state.affect.v')
    assert.equal(metricValue(doc, 'strip', 'valence').kind, 'live')
    assert.equal(metricValue(doc, 'strip', 'energy_pct').value, 90)
    assert.equal(metricValue(doc, 'strip', 'energy_pct').kind, 'derived')
    assert.equal(metricValue(doc, 'strip', 'sleepy').value, 25)
    assert.equal(metricValue(doc, 'strip', 'hunger').value, 35)   // 0.15 + 0.8*(1-0.75)
    assert.equal(metricValue(doc, 'strip', 'hunger').kind, 'derived')
    assert.equal(metricValue(doc, 'strip', 'thirst').value, 10)

    assert.deepEqual(doc.summary.kpis.map((m) => [m.key, m.value]), [['memories', 12], ['avg_strength', 0.6], ['wm_count', 2], ['neuro_trials', 2]])
    assert.deepEqual(doc.readouts.bars.map((b) => [b.key, b.pct]), [['energy', 90], ['sleepy', 25], ['hunger', 35], ['thirst', 10]])
    assert.deepEqual(doc.readouts.rows.find((x) => x.key === 'state'), { key: 'state', label: '状态', enum: 'awake', source: 'body.state.clock.sleeping', kind: 'live' })
    assert.equal(doc.readouts.rows.find((x) => x.key === 'mood').enum, 'glad')
    assert.equal(doc.readouts.rows.find((x) => x.key === 'heart_rate').value, 70)

    assert.equal(doc.history.window_sec, 86400)
    assert.deepEqual(doc.history.series.map((s) => s.key), ['heart_rate', 'sleepy', 'temperature'])
    const hr = doc.history.series.find((s) => s.key === 'heart_rate')
    assert.deepEqual(hr.points, [[T1, 69], [T2, 70]])
    assert.deepEqual(doc.history.series.find((s) => s.key === 'sleepy').points, [[T1, 20], [T2, 25]])
    assert.deepEqual(doc.history.series.find((s) => s.key === 'temperature').points, [[T1, 36.7], [T2, 36.8]])

    const text = JSON.stringify(doc)
    for (const secret of ['SECRET-WM', 'SECRET-NODE', 'SECRET-TEXT', 'SECRET-NARRATIVE', 'SECRET-FEELING', 'SECRET-BODY-FEELING', 'SECRET-SENSATION', 'SECRET-INTIMATE', 'SECRET-TRIAL', 'SECRET-INTENT']) {
      assert.ok(!text.includes(secret), `private text leaked: ${secret}`)
    }
  })
})

test('组装器：历史只取窗口内真实样本，超过 288 点均匀降采样且保留首尾', () => {
  withTemp((tmp) => {
    const body = baseBody()
    body.history = [{ at: localStamp(NOW_MS - 25 * 3600 * 1000), hr: 55, temp: 36.2, sleepy: 0.1 }]
    for (let i = 0; i < 400; i++) {
      const ms = NOW_MS - (400 - i) * 15000
      body.history.push({ at: localStamp(ms), hr: 60 + i / 100, temp: 36.5, sleepy: 0.3 })
    }
    makeRoot(tmp, { body })
    const doc = buildState(tmp, { now: NOW })
    const r = validateState(doc)
    assert.equal(r.ok, true, errorsText(r))
    assert.equal(doc.history.series.length, 3)
    for (const s of doc.history.series) {
      assert.equal(s.points.length, 288, s.key)
      assert.ok(s.points.every((p) => p[0] >= Math.floor(NOW_MS / 1000) - 86400 && p[0] <= Math.floor(NOW_MS / 1000)), s.key)
      for (let i = 1; i < s.points.length; i++) assert.ok(s.points[i][0] >= s.points[i - 1][0], `${s.key} order`)
    }
    const hr = doc.history.series.find((s) => s.key === 'heart_rate')
    assert.equal(hr.points[0][0], Math.floor((NOW_MS - 400 * 15000) / 1000))
    assert.equal(hr.points[hr.points.length - 1][0], Math.floor((NOW_MS - 15000) / 1000))
    assert.equal(hr.points[hr.points.length - 1][1], 63.99)
  })
})

test('组装器：单个状态文件损坏 → 该层 error + 原因，不拿旧值/演示值补齐，文档仍可校验', () => {
  withTemp((tmp) => {
    makeRoot(tmp, { mind: '{ this is not json' })
    const doc = buildState(tmp, { now: NOW })
    const r = validateState(doc)
    assert.equal(r.ok, true, errorsText(r))
    const mind = doc.systems.find((s) => s.id === 'mind')
    assert.equal(mind.status, 'error')
    assert.equal(mind.reason, 'invalid')
    assert.deepEqual(mind.items, [])
    assert.ok(doc.failures.some((f) => f.target === 'mind.state' && f.reason === 'invalid'))
    assert.ok(!doc.summary.strip.some((m) => ['valence', 'arousal', 'energy_pct'].includes(m.key)))
    assert.ok(!doc.readouts.bars.some((b) => b.key === 'energy'))
    assert.deepEqual(doc.summary.kpis.map((m) => m.key), ['memories', 'avg_strength', 'neuro_trials'])
    assert.ok(!doc.readouts.rows.some((x) => x.key === 'mood'))
    // 其它层照常来自真实文件
    assert.equal(doc.systems.find((s) => s.id === 'body').status, 'live')
    assert.equal(metricValue(doc, 'strip', 'sleepy').value, 25)
  })
})

test('组装器：版本不匹配 → unavailable/unsupported；缺字段 → partial 并列出 missing', () => {
  withTemp((tmp) => {
    const mind = baseMind()
    mind.version = 2
    makeRoot(tmp, { mind })
    let doc = buildState(tmp, { now: NOW })
    let r = validateState(doc)
    assert.equal(r.ok, true, errorsText(r))
    let sys = doc.systems.find((s) => s.id === 'mind')
    assert.equal(sys.status, 'unavailable')
    assert.equal(sys.reason, 'unsupported')
    assert.deepEqual(sys.items, [])
    assert.ok(!doc.summary.strip.some((m) => m.key === 'valence'))
    assert.ok(!doc.failures.some((f) => f.target === 'mind.state'))
  })

  withTemp((tmp) => {
    const mind = baseMind()
    delete mind.affect.a
    makeRoot(tmp, { mind })
    const doc = buildState(tmp, { now: NOW })
    const r = validateState(doc)
    assert.equal(r.ok, true, errorsText(r))
    const sys = doc.systems.find((s) => s.id === 'mind')
    assert.equal(sys.status, 'partial')
    assert.ok(sys.missing.includes('arousal'))
    assert.ok(!sys.items.some((m) => m.key === 'arousal'))
    assert.ok(!doc.summary.strip.some((m) => m.key === 'arousal'))
    assert.equal(metricValue(doc, 'strip', 'valence').value, 0.4)
  })
})

test('组装器：无历史样本时不输出 history（不画假折线）', () => {
  withTemp((tmp) => {
    const body = baseBody()
    body.history = []
    makeRoot(tmp, { body })
    const doc = buildState(tmp, { now: NOW })
    assert.equal(doc.history, undefined)
    assert.equal(validateState(doc).ok, true)
  })
})

test('组装器：百分比只来自真实 0–1 字段；不输出 raw/dialogue 等任何键', () => {
  withTemp((tmp) => {
    makeRoot(tmp)
    const doc = buildState(tmp, { now: NOW })
    const text = JSON.stringify(doc)
    for (const key of ['raw_text', 'dialogue', 'content', 'prompt', 'message', 'avatar_url', 'html', 'color']) {
      assert.ok(!text.includes(`"${key}"`), `unexpected key ${key}`)
    }
    for (const b of doc.readouts.bars) {
      assert.ok(b.pct >= 0 && b.pct <= 100, `${b.key} pct out of range`)
      assert.ok(!('tone' in b) && !('color' in b), 'bar must not carry arbitrary style')
    }
    assert.equal(STATE_CONSTANTS.HISTORY_MAX_POINTS, 288)
  })
})

// ---------------------------------------------------------------------
// 极简 runner：顺序执行，失败不中断其余用例的统计
// ---------------------------------------------------------------------
let failed = 0
for (const [name, fn] of TESTS) {
  try {
    fn()
    console.log(`PASS  ${name}`)
  } catch (err) {
    failed++
    console.log(`FAIL  ${name}`)
    console.log(String(err && err.stack ? err.stack : err).split('\n').map((l) => `  ${l}`).join('\n'))
  }
}
console.log(`\n${TESTS.length - failed}/${TESTS.length} passed`)
process.exit(failed ? 1 : 0)
