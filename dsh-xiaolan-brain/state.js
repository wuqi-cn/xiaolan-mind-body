/**
 * 小澜只读状态契约 — xiaolan.state.v1
 *
 * 设计参考：Fisharium（WLXB-GC7，MIT，预览版 0.12.1）公开的状态契约、只读适配器、
 * 缺数据显式标注与来源分层思路。本文件为按小澜真实字段重新编写的原创实现，
 * 没有拷贝 Fisharium 的代码或素材。详见 docs/STATE_CONTRACT.md。
 *
 * 边界：只读取下面四个固定的状态文件，只输出短标签 + 有限数字 + 枚举 + 来源 id。
 * 不读取记忆正文、日记、prompt、对话、私密模块；不写任何文件；不访问网络；不调模型。
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

export const STATE_SCHEMA = 'xiaolan.state.v1'
export const STATE_CAPABILITY = 'xiaolan.state.v1'
export const SYSTEM_IDS = ['brain', 'mind', 'neuro', 'body']

const SOURCE_KINDS = ['live', 'adapter', 'replay', 'demo', 'fixture']
const METRIC_KINDS = ['live', 'derived', 'simulated', 'demo', 'fixture']
const SYSTEM_STATUS = ['live', 'partial', 'locked', 'unavailable', 'error']
const SYSTEM_REASONS = ['missing', 'invalid', 'unreadable', 'unsupported', 'not_reported']
const ENUM_VALUES = ['awake', 'asleep', 'excited', 'tender', 'glad', 'angry', 'aggrieved', 'low', 'tense', 'calm', 'unknown']
const FAILURE_REASONS = ['missing', 'invalid', 'unreadable', 'unsupported']

const KEY_RE = /^[a-z][a-z0-9_]{0,31}$/
const SOURCE_RE = /^[a-z][a-z0-9_.]{0,63}$/
const CONTROL_RE = /[\u0000-\u001f\u007f]/

/** 明确禁止出现在契约里的键（用于给出更清楚的校验报错）。 */
export const FORBIDDEN_KEYS = [
  'raw_text', 'dialogue', 'content', 'prompt', 'message', 'path', 'url', 'avatar_url',
  'html', 'color', 'css', 'custom_organs', 'working_memory_text', 'narrative', 'feeling',
]

const TOP_KEYS = ['schema', 'capability', 'generated_at', 'source', 'summary', 'systems', 'readouts', 'history', 'failures']
const SOURCE_KEYS = ['id', 'label', 'kind']
const SUMMARY_KEYS = ['strip', 'kpis']
const METRIC_KEYS = ['key', 'label', 'value', 'unit', 'source', 'kind']
const SYSTEM_KEYS = ['id', 'label', 'status', 'source', 'updated_at', 'items', 'missing', 'reason', 'note']
const READOUTS_KEYS = ['bars', 'rows']
const BAR_KEYS = ['key', 'label', 'pct', 'source', 'kind']
const ROW_COMMON_KEYS = ['key', 'label', 'source', 'kind', 'enum', 'value', 'unit']
const HISTORY_KEYS = ['window_sec', 'series']
const SERIES_KEYS = ['key', 'label', 'unit', 'source', 'kind', 'points']
const FAILURE_KEYS = ['target', 'reason']

const HISTORY_WINDOW_SEC = 86400
const HISTORY_MAX_POINTS = 288
const MAX_TEXT = 1e12

const isObj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v)
const isNum = (v) => typeof v === 'number' && Number.isFinite(v)

const r3 = (v) => Math.round(v * 1000) / 1000
const clamp01 = (v) => Math.max(0, Math.min(1, v))
const pctOf = (v) => Math.round(clamp01(v) * 1000) / 10

const MOOD_ENUM = {
  兴奋: 'excited', 温柔: 'tender', 愉悦: 'glad', 生气: 'angry',
  委屈: 'aggrieved', 低落: 'low', 紧张: 'tense', 平静: 'calm',
}

function pick(obj, ...keys) {
  let cur = obj
  for (const k of keys) {
    if (cur === null || typeof cur !== 'object') return undefined
    cur = cur[k]
  }
  return cur
}

function numAt(obj, ...keys) {
  const v = pick(obj, ...keys)
  return isNum(v) ? v : null
}

function intAt(obj, ...keys) {
  const v = numAt(obj, ...keys)
  return v === null ? null : Math.round(v)
}

function toIso(v) {
  if (typeof v !== 'string' || !v) return null
  const t = Date.parse(v)
  return Number.isNaN(t) ? null : new Date(t).toISOString()
}

function parseUnixSec(v) {
  if (isNum(v)) return v > 1e12 ? Math.floor(v / 1000) : Math.floor(v)
  if (typeof v !== 'string' || !v) return null
  const t = Date.parse(v)
  return Number.isNaN(t) ? null : Math.floor(t / 1000)
}

function metric(key, label, value, unit, source, kind, integer = false) {
  if (!isNum(value) || Math.abs(value) > MAX_TEXT) return null
  return { key, label, value: integer ? Math.round(value) : r3(value), unit, source, kind }
}

function downsample(points, max) {
  if (points.length <= max) return points
  const out = []
  const last = points.length - 1
  for (let i = 0; i < max; i++) out.push(points[Math.round((i * last) / (max - 1))])
  return out
}

/**
 * 从本地状态根只读组装 xiaolan.state.v1。
 * @param {string} root 状态根（如 ~/.dsh-fish/memory）
 * @param {{now?: Date|string|number}} [opts]
 */
export function buildState(root, opts = {}) {
  const rawNow = opts.now === undefined ? new Date() : new Date(opts.now)
  const now = Number.isNaN(rawNow.getTime()) ? new Date() : rawNow
  const nowSec = Math.floor(now.getTime() / 1000)

  const failures = []
  const M = {}          // key -> metric（供 summary / rows 复用）
  const sample = {}     // 原始样本，用于派生百分比（不直接输出）

  function readJson(rel) {
    try {
      const text = readFileSync(join(root, rel), 'utf8')
      try {
        return { ok: true, data: JSON.parse(text) }
      } catch {
        return { ok: false, reason: 'invalid' }
      }
    } catch (err) {
      if (err && (err.code === 'ENOENT' || err.code === 'ENOTDIR')) return { ok: false, reason: 'missing' }
      return { ok: false, reason: 'unreadable' }
    }
  }

  /** @returns {{state:'ok',data:object}|{state:'locked'|'error'|'unavailable',reason:string}} */
  function loadLayer(rel, target, expectedVersion) {
    const res = readJson(rel)
    if (!res.ok) {
      failures.push({ target, reason: res.reason })
      return { state: res.reason === 'missing' ? 'locked' : 'error', reason: res.reason }
    }
    if (!isObj(res.data)) {
      failures.push({ target, reason: 'invalid' })
      return { state: 'error', reason: 'invalid' }
    }
    if (expectedVersion !== undefined && res.data.version !== expectedVersion) {
      return { state: 'unavailable', reason: 'unsupported' }
    }
    return { state: 'ok', data: res.data }
  }

  function put(bucket, missing, key, label, value, unit, source, kind, integer = false) {
    const m = metric(key, label, value, unit, source, kind, integer)
    if (!m) {
      if (!missing.includes(key)) missing.push(key)
      return null
    }
    bucket.push(m)
    M[key] = m
    return m
  }

  function failedSystem(id, label, source, r) {
    return { id, label, status: r.state, reason: r.reason, source, items: [] }
  }

  function finishSystem(id, label, source, items, missing) {
    const sys = { id, label, source, items }
    if (items.length === 0) {
      sys.status = 'unavailable'
      sys.reason = 'not_reported'
      if (missing.length) sys.missing = missing.slice(0, 16)
    } else if (missing.length) {
      sys.status = 'partial'
      sys.missing = missing.slice(0, 16)
    } else {
      sys.status = 'live'
    }
    return sys
  }

  // ------------------------------------------------------------ brain
  const brainItems = [], brainMissing = []
  let brain
  {
    const r = loadLayer('brain/graph.json', 'brain.graph')
    if (r.state !== 'ok') {
      brain = failedSystem('brain', '大脑', 'brain.graph', r)
    } else {
      const stats = isObj(r.data.stats) ? r.data.stats : {}
      put(brainItems, brainMissing, 'memories', '记忆条数', intAt(stats, 'memories'), '条', 'brain.graph.stats.memories', 'live', true)
      put(brainItems, brainMissing, 'schemas', '念头簇', intAt(stats, 'schemas'), '个', 'brain.graph.stats.schemas', 'live', true)
      put(brainItems, brainMissing, 'avg_strength', '平均强度', numAt(stats, 'avg_strength'), '0–1', 'brain.graph.stats.avg_strength', 'live')
      brain = finishSystem('brain', '大脑', 'brain.graph', brainItems, brainMissing)
      brain.note = '记忆星图统计，不含原文'
      const u = toIso(r.data.generated_at)
      if (u) brain.updated_at = u
    }
  }

  // ------------------------------------------------------------ mind
  const mindItems = [], mindMissing = []
  let mind, moodEnum = null
  {
    const r = loadLayer('mind/state.json', 'mind.state', 3)
    if (r.state !== 'ok') {
      mind = failedSystem('mind', '心', 'mind.state', r)
    } else {
      const a = isObj(r.data.affect) ? r.data.affect : {}
      put(mindItems, mindMissing, 'valence', '情绪效价', numAt(a, 'v'), '0–1', 'mind.state.affect.v', 'live')
      put(mindItems, mindMissing, 'arousal', '激动', numAt(a, 'a'), '0–1', 'mind.state.affect.a', 'live')
      put(mindItems, mindMissing, 'energy', '精力', numAt(a, 'energy'), '0–1', 'mind.state.affect.energy', 'live')
      put(mindItems, mindMissing, 'wm_count', '工作记忆', Array.isArray(r.data.working_memory) ? r.data.working_memory.length : null, '条', 'mind.state.working_memory', 'derived', true)
      sample.energy = numAt(a, 'energy')
      if (typeof a.label === 'string' && a.label) moodEnum = MOOD_ENUM[a.label] || 'unknown'
      mind = finishSystem('mind', '心', 'mind.state', mindItems, mindMissing)
      mind.note = '情绪为概念仿生'
      const u = toIso(r.data.updated_at)
      if (u) mind.updated_at = u
    }
  }

  // ------------------------------------------------------------ neuro
  const neuroItems = [], neuroMissing = []
  let neuro
  {
    const r = loadLayer('mind/neuro/neuro_state.json', 'neuro.state', 1)
    if (r.state !== 'ok') {
      neuro = failedSystem('neuro', '神经电', 'neuro.state', r)
    } else {
      put(neuroItems, neuroMissing, 'neuro_trials', '手动放电', intAt(r.data, 'counts', 'trials'), '次', 'neuro.state.counts.trials', 'live', true)
      put(neuroItems, neuroMissing, 'synapses', '突触', intAt(r.data, 'weights_info', 'synapses'), '条', 'neuro.state.weights_info.synapses', 'live', true)
      put(neuroItems, neuroMissing, 'mean_weight', '平均权重', numAt(r.data, 'weights_info', 'mean'), '0–1', 'neuro.state.weights_info.mean', 'live')
      put(neuroItems, neuroMissing, 'last_spikes', '上次脉冲', intAt(r.data, 'last', 'spikes'), '个', 'neuro.state.last.spikes', 'live', true)
      neuro = finishSystem('neuro', '神经电', 'neuro.state', neuroItems, neuroMissing)
      neuro.note = '手动离线实验台，非实时放电'
      const u = toIso(r.data.updated)
      if (u) neuro.updated_at = u
    }
  }

  // ------------------------------------------------------------ body
  const bodyItems = [], bodyMissing = []
  let body, bodyData = null, sleeping = null
  {
    const r = loadLayer('mind/body/body_state.json', 'body.state', 1)
    if (r.state !== 'ok') {
      body = failedSystem('body', '身体', 'body.state', r)
    } else {
      bodyData = r.data
      const v = isObj(r.data.vitals) ? r.data.vitals : {}
      const clk = isObj(r.data.clock) ? r.data.clock : {}
      sleeping = typeof clk.sleeping === 'boolean' ? clk.sleeping : null
      put(bodyItems, bodyMissing, 'sleep_pressure', '睡眠压力', numAt(r.data, 'sleep_pressure'), '0–1', 'body.state.sleep_pressure', 'live')
      put(bodyItems, bodyMissing, 'heart_rate', '心率', numAt(v, '心率'), '次/分', 'body.state.vitals.heart_rate', 'live')
      put(bodyItems, bodyMissing, 'resp_rate', '呼吸', numAt(v, '呼吸'), '次/分', 'body.state.vitals.respiratory_rate', 'live')
      put(bodyItems, bodyMissing, 'temperature', '体温', numAt(v, '体温'), '℃', 'body.state.vitals.temperature', 'live')
      put(bodyItems, bodyMissing, 'oxygen', '血氧', numAt(v, '血氧'), '%', 'body.state.vitals.oxygen_saturation', 'live')
      sample.sleepy = numAt(r.data, '_sleepy')
      sample.stomach = numAt(r.data, 'stomach')
      sample.water = numAt(r.data, 'water')
      const hunger = sample.stomach === null ? null : clamp01(0.15 + 0.8 * (1 - sample.stomach))
      put(bodyItems, bodyMissing, 'sleepy', '困意', sample.sleepy === null ? null : pctOf(sample.sleepy), '%', 'body.state._sleepy', 'derived')
      put(bodyItems, bodyMissing, 'hunger', '饿', hunger === null ? null : pctOf(hunger), '%', 'body.state.stomach', 'derived')
      put(bodyItems, bodyMissing, 'thirst', '渴', sample.water === null ? null : pctOf(1 - sample.water), '%', 'body.state.water', 'derived')
      body = finishSystem('body', '身体', 'body.state', bodyItems, bodyMissing)
      body.note = '概念仿生，非医学模型'
      const u = toIso(r.data.updated)
      if (u) body.updated_at = u
    }
  }

  // ------------------------------------------------------------ summary
  const strip = []
  if (M.valence) strip.push(M.valence)
  if (M.arousal) strip.push(M.arousal)
  if (M.energy && isNum(sample.energy)) {
    const e = metric('energy_pct', '精力', pctOf(sample.energy), '%', 'mind.state.affect.energy', 'derived')
    if (e) { strip.push(e); M.energy_pct = e }
  }
  if (M.sleepy) strip.push(M.sleepy)
  if (M.hunger) strip.push(M.hunger)
  if (M.thirst) strip.push(M.thirst)
  const kpis = [M.memories, M.avg_strength, M.wm_count, M.neuro_trials].filter(Boolean)

  // ------------------------------------------------------------ readouts
  const bars = []
  if (M.energy_pct) bars.push({ key: 'energy', label: '精力', pct: M.energy_pct.value, source: 'mind.state.affect.energy', kind: 'derived' })
  for (const key of ['sleepy', 'hunger', 'thirst']) {
    const m = M[key]
    if (m) bars.push({ key, label: m.label, pct: m.value, source: m.source, kind: m.kind })
  }
  const rows = []
  if (sleeping !== null) rows.push({ key: 'state', label: '状态', enum: sleeping ? 'asleep' : 'awake', source: 'body.state.clock.sleeping', kind: 'live' })
  if (moodEnum) rows.push({ key: 'mood', label: '心情', enum: moodEnum, source: 'mind.state.affect.label', kind: 'live' })
  for (const key of ['heart_rate', 'resp_rate', 'temperature', 'sleep_pressure']) {
    const m = M[key]
    if (m) rows.push(m)
  }
  if (M.neuro_trials) rows.push(M.neuro_trials)
  if (M.avg_strength) rows.push(M.avg_strength)

  // ------------------------------------------------------------ history
  let history = null
  if (bodyData) {
    const arr = Array.isArray(bodyData.history) ? bodyData.history : []
    const start = nowSec - HISTORY_WINDOW_SEC
    const defs = [
      ['heart_rate', '心率', '次/分', 'hr', 'body.state.history.hr', 'live', false],
      ['sleepy', '困意', '%', 'sleepy', 'body.state.history.sleepy', 'derived', true],
      ['temperature', '体温', '℃', 'temp', 'body.state.history.temp', 'live', false],
    ]
    const series = []
    for (const [key, label, unit, field, source, kind, isPct] of defs) {
      const pts = []
      for (const it of arr) {
        if (!isObj(it)) continue
        const t = parseUnixSec(it.at)
        const val = numAt(it, field)
        if (t === null || val === null) continue
        if (t < start || t > nowSec) continue
        pts.push([t, isPct ? pctOf(val) : r3(val)])
      }
      if (!pts.length) continue
      pts.sort((a, b) => a[0] - b[0])
      series.push({ key, label, unit, source, kind, points: downsample(pts, HISTORY_MAX_POINTS) })
    }
    if (series.length) history = { window_sec: HISTORY_WINDOW_SEC, series }
  }

  const doc = {
    schema: STATE_SCHEMA,
    capability: STATE_CAPABILITY,
    generated_at: now.toISOString(),
    source: { id: 'xiaolan.local', label: '小澜 · 本地只读状态', kind: 'live' },
    summary: { strip: strip.slice(0, 6), kpis: kpis.slice(0, 4) },
    systems: [brain, mind, neuro, body],
    readouts: { bars: bars.slice(0, 6), rows: rows.slice(0, 12) },
    failures,
  }
  if (history) doc.history = history
  return doc
}

// =====================================================================
// 校验器：严格白名单。未知顶层字段整份拒收；未知 system id 忽略 + warning。
// =====================================================================

export function validateState(doc) {
  const errors = []
  const warnings = []
  const fail = (p, msg) => { if (errors.length < 200) errors.push(`${p}: ${msg}`) }
  const warn = (code, target) => warnings.push({ code, target: String(target).slice(0, 64) })
  const forbidden = new Set(FORBIDDEN_KEYS)

  const checkKeys = (obj, allowed, p) => {
    for (const k of Object.keys(obj)) {
      if (allowed.includes(k)) continue
      fail(`${p}.${k}`, forbidden.has(k) ? 'forbidden key' : 'unknown key')
    }
  }
  const checkText = (v, p, min, max) => {
    if (typeof v !== 'string') return fail(p, 'must be a string')
    if (v.length < min || v.length > max) fail(p, `length must be ${min}..${max}`)
    if (CONTROL_RE.test(v)) fail(p, 'control characters are not allowed')
    return undefined
  }
  const checkKey = (v, p) => {
    if (typeof v !== 'string' || !KEY_RE.test(v)) fail(p, 'must match ^[a-z][a-z0-9_]{0,31}$')
  }
  const checkSourceId = (v, p) => {
    if (typeof v !== 'string' || !SOURCE_RE.test(v)) fail(p, 'must be a dotted lowercase source id')
  }
  const checkSource = (s, p) => {
    if (!isObj(s)) return fail(p, 'must be an object')
    checkKeys(s, SOURCE_KEYS, p)
    checkText(s.id, `${p}.id`, 1, 64)
    checkText(s.label, `${p}.label`, 1, 80)
    if (!SOURCE_KINDS.includes(s.kind)) fail(`${p}.kind`, `must be one of ${SOURCE_KINDS.join('|')}`)
  }
  const checkKind = (v, p) => {
    if (!METRIC_KINDS.includes(v)) fail(p, `must be one of ${METRIC_KINDS.join('|')}`)
  }
  const checkMetric = (m, p, seen) => {
    if (!isObj(m)) return fail(p, 'must be an object')
    checkKeys(m, METRIC_KEYS, p)
    checkKey(m.key, `${p}.key`)
    if (typeof m.key === 'string') {
      if (seen.has(m.key)) fail(`${p}.key`, 'duplicate key')
      seen.add(m.key)
    }
    checkText(m.label, `${p}.label`, 1, 24)
    if (!isNum(m.value) || Math.abs(m.value) > MAX_TEXT) fail(`${p}.value`, 'must be a finite number with |value| <= 1e12')
    checkText(m.unit, `${p}.unit`, 0, 12)
    checkSourceId(m.source, `${p}.source`)
    checkKind(m.kind, `${p}.kind`)
  }
  const checkMetricArray = (arr, p, max) => {
    if (!Array.isArray(arr)) return fail(p, 'must be an array')
    if (arr.length > max) fail(p, `at most ${max} items`)
    const seen = new Set()
    arr.forEach((m, i) => checkMetric(m, `${p}[${i}]`, seen))
  }

  if (!isObj(doc)) return { ok: false, errors: ['$: must be an object'], warnings, value: null }

  checkKeys(doc, TOP_KEYS, '$')

  if (doc.schema !== STATE_SCHEMA) fail('$.schema', `must be ${STATE_SCHEMA}`)
  if (doc.capability !== STATE_CAPABILITY) fail('$.capability', `must be ${STATE_CAPABILITY}`)
  if (typeof doc.generated_at !== 'string' || Number.isNaN(Date.parse(doc.generated_at))) fail('$.generated_at', 'must be a parseable time string')
  checkSource(doc.source, '$.source')

  // ---- summary
  if (!isObj(doc.summary)) {
    fail('$.summary', 'must be an object')
  } else {
    checkKeys(doc.summary, SUMMARY_KEYS, '$.summary')
    checkMetricArray(doc.summary.strip, '$.summary.strip', 6)
    checkMetricArray(doc.summary.kpis, '$.summary.kpis', 4)
  }

  // ---- systems
  let systemsValue = []
  const blockedSources = []
  if (!Array.isArray(doc.systems)) {
    fail('$.systems', 'must be an array')
  } else {
    if (doc.systems.length > 8) fail('$.systems', 'at most 8 items')
    const seenIds = new Set()
    doc.systems.forEach((s, i) => {
      const p = `$.systems[${i}]`
      if (!isObj(s)) return fail(p, 'must be an object')
      if (typeof s.id !== 'string' || !s.id) return fail(`${p}.id`, 'must be a non-empty string')
      if (!SYSTEM_IDS.includes(s.id)) { warn('unknown_system', s.id); return undefined }
      if (seenIds.has(s.id)) { warn('duplicate_system', s.id); return undefined }
      seenIds.add(s.id)
      systemsValue.push(s)
      checkKeys(s, SYSTEM_KEYS, p)
      checkText(s.label, `${p}.label`, 1, 24)
      checkSourceId(s.source, `${p}.source`)
      if (!SYSTEM_STATUS.includes(s.status)) fail(`${p}.status`, `must be one of ${SYSTEM_STATUS.join('|')}`)
      if (s.updated_at !== undefined && (typeof s.updated_at !== 'string' || Number.isNaN(Date.parse(s.updated_at)))) fail(`${p}.updated_at`, 'must be a parseable time string')
      if (s.note !== undefined) checkText(s.note, `${p}.note`, 1, 48)
      if (s.reason !== undefined && !SYSTEM_REASONS.includes(s.reason)) fail(`${p}.reason`, `must be one of ${SYSTEM_REASONS.join('|')}`)
      const items = s.items
      if (!Array.isArray(items)) {
        fail(`${p}.items`, 'must be an array')
      } else {
        if (items.length > 8) fail(`${p}.items`, 'at most 8 items')
        const seen = new Set()
        items.forEach((m, j) => checkMetric(m, `${p}.items[${j}]`, seen))
      }
      if (s.missing !== undefined) {
        if (!Array.isArray(s.missing) || s.missing.length > 16) fail(`${p}.missing`, 'must be an array of at most 16 keys')
        else s.missing.forEach((k, j) => checkKey(k, `${p}.missing[${j}]`))
      }
      const itemCount = Array.isArray(items) ? items.length : 0
      if (['locked', 'unavailable', 'error'].includes(s.status)) {
        if (!s.reason) fail(`${p}.reason`, `required when status is ${s.status}`)
        if (itemCount > 0) fail(`${p}.items`, `must be empty when status is ${s.status}`)
        if (typeof s.source === 'string') blockedSources.push(s.source)
      } else if (s.status === 'live') {
        if (itemCount === 0) fail(`${p}.items`, 'live system must report at least one item')
        if (Array.isArray(s.missing) && s.missing.length > 0) fail(`${p}.missing`, 'live system must not list missing keys')
      } else if (s.status === 'partial') {
        if (!Array.isArray(s.missing) || s.missing.length === 0) fail(`${p}.missing`, 'partial system must list missing keys')
        if (itemCount === 0) fail(`${p}.items`, 'partial system must report at least one item')
      }
    })
  }

  // ---- readouts
  if (!isObj(doc.readouts)) {
    fail('$.readouts', 'must be an object')
  } else {
    checkKeys(doc.readouts, READOUTS_KEYS, '$.readouts')
    if (!Array.isArray(doc.readouts.bars)) {
      fail('$.readouts.bars', 'must be an array')
    } else {
      if (doc.readouts.bars.length > 6) fail('$.readouts.bars', 'at most 6 items')
      const seen = new Set()
      doc.readouts.bars.forEach((b, i) => {
        const p = `$.readouts.bars[${i}]`
        if (!isObj(b)) return fail(p, 'must be an object')
        checkKeys(b, BAR_KEYS, p)
        checkKey(b.key, `${p}.key`)
        if (typeof b.key === 'string') { if (seen.has(b.key)) fail(`${p}.key`, 'duplicate key'); seen.add(b.key) }
        checkText(b.label, `${p}.label`, 1, 24)
        if (!isNum(b.pct) || b.pct < 0 || b.pct > 100) fail(`${p}.pct`, 'must be a number in 0..100')
        checkSourceId(b.source, `${p}.source`)
        checkKind(b.kind, `${p}.kind`)
      })
    }
    if (!Array.isArray(doc.readouts.rows)) {
      fail('$.readouts.rows', 'must be an array')
    } else {
      if (doc.readouts.rows.length > 12) fail('$.readouts.rows', 'at most 12 items')
      const seen = new Set()
      doc.readouts.rows.forEach((r, i) => {
        const p = `$.readouts.rows[${i}]`
        if (!isObj(r)) return fail(p, 'must be an object')
        const hasEnum = Object.prototype.hasOwnProperty.call(r, 'enum')
        const hasValue = Object.prototype.hasOwnProperty.call(r, 'value')
        if (hasEnum && hasValue) return fail(p, 'enum and value are mutually exclusive')
        checkKeys(r, ROW_COMMON_KEYS, p)
        checkKey(r.key, `${p}.key`)
        if (typeof r.key === 'string') { if (seen.has(r.key)) fail(`${p}.key`, 'duplicate key'); seen.add(r.key) }
        checkText(r.label, `${p}.label`, 1, 24)
        checkSourceId(r.source, `${p}.source`)
        checkKind(r.kind, `${p}.kind`)
        if (hasEnum) {
          if (!ENUM_VALUES.includes(r.enum)) fail(`${p}.enum`, `must be one of ${ENUM_VALUES.join('|')}`)
          if (Object.prototype.hasOwnProperty.call(r, 'unit')) fail(`${p}.unit`, 'not allowed on enum rows')
        } else if (hasValue) {
          if (!isNum(r.value) || Math.abs(r.value) > MAX_TEXT) fail(`${p}.value`, 'must be a finite number with |value| <= 1e12')
          if (r.unit === undefined) fail(`${p}.unit`, 'required on value rows')
          else checkText(r.unit, `${p}.unit`, 0, 12)
        } else {
          fail(p, 'row must have either enum or value')
        }
      })
    }
  }

  // ---- history (可选)
  if (doc.history !== undefined) {
    if (!isObj(doc.history)) {
      fail('$.history', 'must be an object')
    } else {
      checkKeys(doc.history, HISTORY_KEYS, '$.history')
      if (doc.history.window_sec !== undefined && (!Number.isInteger(doc.history.window_sec) || doc.history.window_sec < 1 || doc.history.window_sec > 604800)) fail('$.history.window_sec', 'must be an integer in 1..604800')
      if (!Array.isArray(doc.history.series)) {
        fail('$.history.series', 'must be an array')
      } else {
        if (doc.history.series.length > 8) fail('$.history.series', 'at most 8 series')
        const seen = new Set()
        doc.history.series.forEach((s, i) => {
          const p = `$.history.series[${i}]`
          if (!isObj(s)) return fail(p, 'must be an object')
          checkKeys(s, SERIES_KEYS, p)
          checkKey(s.key, `${p}.key`)
          if (typeof s.key === 'string') { if (seen.has(s.key)) fail(`${p}.key`, 'duplicate key'); seen.add(s.key) }
          checkText(s.label, `${p}.label`, 1, 24)
          checkText(s.unit, `${p}.unit`, 0, 12)
          checkSourceId(s.source, `${p}.source`)
          checkKind(s.kind, `${p}.kind`)
          if (!Array.isArray(s.points)) return fail(`${p}.points`, 'must be an array')
          if (s.points.length > HISTORY_MAX_POINTS) fail(`${p}.points`, `at most ${HISTORY_MAX_POINTS} points`)
          let prev = -Infinity
          s.points.forEach((pt, j) => {
            const q = `${p}.points[${j}]`
            if (!Array.isArray(pt) || pt.length !== 2) return fail(q, 'must be [unix_sec, value]')
            if (!Number.isInteger(pt[0]) || pt[0] < 0) fail(`${q}[0]`, 'must be a non-negative integer unix second')
            if (!isNum(pt[1]) || Math.abs(pt[1]) > MAX_TEXT) fail(`${q}[1]`, 'must be a finite number with |value| <= 1e12')
            if (Number.isInteger(pt[0])) {
              if (pt[0] < prev) fail(`${q}[0]`, 'timestamps must be non-decreasing')
              prev = pt[0]
            }
          })
        })
      }
    }
  }

  // ---- 交叉检查：locked / unavailable / error 的系统不能再有数值借 summary / readouts / history 回流
  const checkBlocked = (m, p) => {
    if (!isObj(m) || typeof m.source !== 'string') return
    for (const b of blockedSources) {
      if (m.source === b || m.source.startsWith(b + '.')) fail(`${p}.source`, `belongs to ${b}, whose system is locked/unavailable/error`)
    }
  }
  if (isObj(doc.summary)) {
    for (const key of SUMMARY_KEYS) {
      if (Array.isArray(doc.summary[key])) doc.summary[key].forEach((m, i) => checkBlocked(m, `$.summary.${key}[${i}]`))
    }
  }
  if (isObj(doc.readouts)) {
    for (const key of READOUTS_KEYS) {
      if (Array.isArray(doc.readouts[key])) doc.readouts[key].forEach((m, i) => checkBlocked(m, `$.readouts.${key}[${i}]`))
    }
  }
  if (isObj(doc.history) && Array.isArray(doc.history.series)) {
    doc.history.series.forEach((m, i) => checkBlocked(m, `$.history.series[${i}]`))
  }
  if (Array.isArray(doc.systems)) {
    doc.systems.forEach((s, i) => {
      if (isObj(s) && Array.isArray(s.items)) s.items.forEach((m, j) => checkBlocked(m, `$.systems[${i}].items[${j}]`))
    })
  }

  // ---- failures (可选)
  if (doc.failures !== undefined) {
    if (!Array.isArray(doc.failures)) {
      fail('$.failures', 'must be an array')
    } else {
      if (doc.failures.length > 16) fail('$.failures', 'at most 16 items')
      doc.failures.forEach((f, i) => {
        const p = `$.failures[${i}]`
        if (!isObj(f)) return fail(p, 'must be an object')
        checkKeys(f, FAILURE_KEYS, p)
        checkSourceId(f.target, `${p}.target`)
        if (!FAILURE_REASONS.includes(f.reason)) fail(`${p}.reason`, `must be one of ${FAILURE_REASONS.join('|')}`)
      })
    }
  }

  if (errors.length) return { ok: false, errors, warnings, value: null }

  const value = { ...doc }
  if (Array.isArray(doc.systems)) value.systems = systemsValue
  return { ok: true, errors: [], warnings, value }
}

export const STATE_CONSTANTS = {
  SOURCE_KINDS, METRIC_KINDS, SYSTEM_STATUS, SYSTEM_REASONS, ENUM_VALUES, FAILURE_REASONS,
  HISTORY_WINDOW_SEC, HISTORY_MAX_POINTS,
}
