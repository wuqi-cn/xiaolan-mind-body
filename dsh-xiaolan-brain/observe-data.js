/**
 * 小澜 · 观察窗 —— 纯数据映射（xiaolan.state.v1 → 页面模型）
 *
 * 只做只读转换：把 /api/xiaolan-state 返回的白名单状态整理成槽位、标签、
 * 短历史和 sparkline 几何数据。不访问 DOM、不 fetch、不读写存储。
 * 缺失值一律保留为 '?'；数值 0 是真实值（显示 "0"），不能与缺值混淆。
 */

export const STATE_SCHEMA = 'xiaolan.state.v1'

/** 四层固定顺序与静态展示信息（颜色是界面固定配色，不来自状态数据）。 */
export const LAYERS = [
  { id: 'brain', code: 'L1', name: '大脑', en: 'BRAIN', tag: 'MEMORY STAR MAP', color: '#8bd6ff', source: 'brain.graph', note: '记忆星图统计，不含原文' },
  { id: 'mind', code: 'L2', name: '心', en: 'MIND', tag: 'AFFECT / DRIVES', color: '#ff9fc7', source: 'mind.state', note: '情绪为概念仿生' },
  { id: 'neuro', code: 'L3', name: '神经电', en: 'NEURO', tag: 'LIF / MODULATORS', color: '#c3a6ff', source: 'neuro.state', note: '手动离线实验台，非实时放电' },
  { id: 'body', code: 'L4', name: '身体', en: 'BODY', tag: 'HOMEOSTASIS', color: '#8fe3c2', source: 'body.state', note: '概念仿生，非医学模型' },
]
export const LAYER_IDS = LAYERS.map((l) => l.id)

export const STATUS_META = {
  live: { label: '在线', en: 'LIVE', color: '#7ee8ae', rank: 0 },
  partial: { label: '部分', en: 'PARTIAL', color: '#ffd08a', rank: 1 },
  locked: { label: '未接入', en: 'LOCKED', color: '#9ab0c4', rank: 4 },
  unavailable: { label: '不可用', en: 'UNAVAILABLE', color: '#a6bdd1', rank: 3 },
  error: { label: '读取失败', en: 'ERROR', color: '#ff9c9c', rank: 2 },
}

export const REASON_LABEL = {
  missing: '状态文件未找到',
  invalid: '状态文件无法解析',
  unreadable: '状态文件读取失败',
  unsupported: '状态版本不支持',
  not_reported: '该层未上报任何字段',
}

export const ENUM_LABEL = {
  awake: '醒着', asleep: '睡着',
  excited: '兴奋', tender: '温柔', glad: '愉悦', angry: '生气',
  aggrieved: '委屈', low: '低落', tense: '紧张', calm: '平静', unknown: '未知',
}

/** 首屏固定槽位：状态文档缺这一项时显示 ?，而不是把后面的项往前挤。 */
export const STRIP_SLOTS = [
  { key: 'valence', label: '情绪效价' },
  { key: 'arousal', label: '激动' },
  { key: 'energy_pct', label: '精力' },
  { key: 'sleepy', label: '困意' },
  { key: 'hunger', label: '饿' },
  { key: 'thirst', label: '渴' },
]
export const KPI_SLOTS = [
  { key: 'memories', label: '记忆条数' },
  { key: 'avg_strength', label: '平均强度' },
  { key: 'wm_count', label: '工作记忆' },
  { key: 'neuro_trials', label: '手动放电' },
]
export const BAR_SLOTS = [
  { key: 'energy', label: '精力', color: '#5ab8ff' },
  { key: 'sleepy', label: '困意', color: '#8f9dff' },
  { key: 'hunger', label: '饿', color: '#ffb869' },
  { key: 'thirst', label: '渴', color: '#70d7cf' },
]
const HISTORY_COLORS = { heart_rate: '#7ed5ff', sleepy: '#a8a4ff', temperature: '#ffbe84' }

const isObj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v)
export const isFiniteNumber = (v) => typeof v === 'number' && Number.isFinite(v)

/** 有限数字格式；绝不是有限数字就返回 '?'。0 会显示为 "0"。 */
export function fmtNumber(v, digits = 3) {
  if (!isFiniteNumber(v)) return '?'
  if (Number.isInteger(v)) return String(v)
  const d = Math.max(0, Math.min(6, digits))
  const f = 10 ** d
  return String(Math.round(v * f) / f)
}

export function enumLabel(v) {
  return Object.prototype.hasOwnProperty.call(ENUM_LABEL, v) ? ENUM_LABEL[v] : '未知'
}

export function statusInfo(status) {
  return Object.prototype.hasOwnProperty.call(STATUS_META, status) ? STATUS_META[status] : STATUS_META.locked
}

export function kindLabel(kind) {
  switch (kind) {
    case 'live': return '实时读取'
    case 'derived': return '由实时值推算'
    case 'simulated': return '模拟推算'
    case 'demo': return '演示样本'
    case 'fixture': return '样例'
    default: return kind ? String(kind) : '未上报'
  }
}

export function sourceKindLabel(kind) {
  switch (kind) {
    case 'live': return '本地实时运行状态'
    case 'adapter': return '外部适配器'
    case 'replay': return '回放'
    case 'demo': return '演示样本'
    case 'fixture': return '样例'
    default: return kind ? String(kind) : '未上报'
  }
}

export function timeText(v) {
  if (typeof v !== 'string' || !v) return '—'
  const d = new Date(v)
  if (Number.isNaN(d.getTime())) return String(v)
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

export function windowLabel(sec) {
  if (!Number.isFinite(sec) || sec <= 0) return '—'
  if (sec % 86400 === 0) return `${sec / 86400} 天`
  if (sec % 3600 === 0) return `${sec / 3600} 小时`
  return `${Math.round(sec / 60)} 分钟`
}

/** 单条 metric → 显示模型。value 不是有限数字时 display 为 '?'（保留缺值语义）。 */
export function fmtMetric(m, fallbackLabel = '未上报') {
  if (!isObj(m)) {
    return { key: '', label: fallbackLabel, display: '?', unit: '', source: '', kind: '', title: '未上报', missing: true, value: null }
  }
  const has = isFiniteNumber(m.value)
  const label = typeof m.label === 'string' && m.label ? m.label : fallbackLabel
  const source = typeof m.source === 'string' ? m.source : ''
  const kind = typeof m.kind === 'string' ? m.kind : ''
  return {
    key: typeof m.key === 'string' ? m.key : '',
    label,
    display: has ? fmtNumber(m.value, 3) : '?',
    unit: has && typeof m.unit === 'string' ? m.unit : '',
    source, kind,
    title: has ? `${source} · ${kindLabel(kind)}` : '未上报',
    missing: !has,
    value: has ? m.value : null,
  }
}

/**
 * 把点列变成 sparkline 几何。点格式必须是 [unix_sec, number]；
 * 没有可用点时返回 null（调用方不得画图）。等值序列画中线，不会除零。
 */
export function sparkline(points, opts = {}) {
  const width = Math.max(20, Number(opts.width) || 260)
  const height = Math.max(12, Number(opts.height) || 46)
  const pad = Math.max(0, Math.min(Number(opts.pad) || 4, Math.min(width, height) / 2 - 1))
  const clean = (Array.isArray(points) ? points : [])
    .filter((p) => Array.isArray(p) && p.length === 2 && Number.isFinite(p[0]) && Number.isFinite(p[1]))
    .map((p) => [p[0], p[1]])
    .sort((a, b) => a[0] - b[0])
  if (!clean.length) return null
  const n = clean.length
  const vals = clean.map((p) => p[1])
  const min = Math.min(...vals)
  const max = Math.max(...vals)
  const span = max - min
  const xs = (i) => (n === 1 ? width / 2 : pad + (i / (n - 1)) * (width - 2 * pad))
  const ys = (v) => (span === 0 ? height / 2 : height - pad - ((v - min) / span) * (height - 2 * pad))
  let line = ''
  clean.forEach((p, i) => {
    line += `${i ? ' L' : 'M'}${xs(i).toFixed(2)} ${ys(p[1]).toFixed(2)}`
  })
  const area = `${line} L${xs(n - 1).toFixed(2)} ${(height - pad).toFixed(2)} L${xs(0).toFixed(2)} ${(height - pad).toFixed(2)} Z`
  return {
    width, height, line, area, min, max,
    first: vals[0], last: vals[n - 1], count: n,
    lastPoint: { x: xs(n - 1), y: ys(vals[n - 1]) },
    single: n === 1,
  }
}

/**
 * 主映射。成功返回 { ok:true, ...模型 }；文档不是 xiaolan.state.v1 时
 * ok:false 且不返回任何数字槽位（页面显示「未接入」）。
 */
export function normalizeState(raw) {
  const warnings = []
  const base = {
    ok: false, error: '', warnings, source: null,
    generatedAt: '', generatedText: '—',
    strip: [], kpis: [], bars: [], rows: [], systems: [], failures: [], history: null,
    statusCounts: {}, missingSystems: 0,
  }
  if (!isObj(raw)) return { ...base, error: '状态文档不是对象' }
  if (raw.schema !== STATE_SCHEMA || raw.capability !== STATE_SCHEMA) {
    return { ...base, error: '状态文档的 schema / capability 不是 xiaolan.state.v1' }
  }

  // ---- systems：只保留四层规范 id；未知 id 软忽略 + warning；缺层给 locked 占位
  const systemsRaw = Array.isArray(raw.systems) ? raw.systems : []
  const canonical = new Map()
  for (const s of systemsRaw) {
    if (!isObj(s)) continue
    const id = typeof s.id === 'string' ? s.id : ''
    if (!LAYER_IDS.includes(id)) { warnings.push({ code: 'unknown_system', target: id || '?' }); continue }
    if (!canonical.has(id)) canonical.set(id, s)
    else warnings.push({ code: 'duplicate_system', target: id })
  }
  const systems = LAYERS.map((def) => {
    const s = canonical.get(def.id)
    if (!s) {
      return {
        ...def, label: def.name, status: 'locked', statusLabel: STATUS_META.locked.label, statusInfo: STATUS_META.locked,
        reason: 'missing', reasonLabel: REASON_LABEL.missing, items: [], missing: [],
        note: '状态文档中没有这一层', updatedAt: '', updatedText: '—', rawSource: def.source, placeholder: true,
      }
    }
    const status = Object.prototype.hasOwnProperty.call(STATUS_META, s.status) ? s.status : 'unavailable'
    const blocked = status === 'locked' || status === 'unavailable' || status === 'error'
    // 防御：即使有人绕过校验器塞了数值，非 live/partial 的层也一律不显示 items
    const items = blocked ? [] : (Array.isArray(s.items) ? s.items.map((m) => fmtMetric(m)) : [])
    const missing = Array.isArray(s.missing) ? s.missing.filter((x) => typeof x === 'string').slice(0, 16) : []
    const reason = typeof s.reason === 'string' ? s.reason : ''
    return {
      ...def,
      label: typeof s.label === 'string' && s.label ? s.label : def.name,
      status, statusLabel: STATUS_META[status].label, statusInfo: STATUS_META[status],
      reason, reasonLabel: REASON_LABEL[reason] || '',
      items, missing,
      note: typeof s.note === 'string' && s.note ? s.note : def.note,
      updatedAt: typeof s.updated_at === 'string' ? s.updated_at : '',
      updatedText: timeText(s.updated_at),
      rawSource: typeof s.source === 'string' ? s.source : def.source,
      placeholder: false,
    }
  })
  const statusCounts = {}
  for (const s of systems) statusCounts[s.status] = (statusCounts[s.status] || 0) + 1

  // ---- summary：首屏槽位固定 6 / 4，按已知 key 对齐；缺这一项保留 '?'，不把后面的项往前挤
  const slotsFrom = (rawArr, knownSlots, max) => {
    const arr = Array.isArray(rawArr) ? rawArr : []
    const byKey = new Map()
    for (const m of arr) {
      if (isObj(m) && typeof m.key === 'string' && !byKey.has(m.key)) byKey.set(m.key, m)
    }
    const used = new Set()
    const out = knownSlots.map((slot, i) => {
      const m = byKey.get(slot.key)
      if (m) used.add(slot.key)
      const mapped = fmtMetric(m, slot.label)
      return { ...mapped, key: mapped.key || slot.key, label: mapped.label || slot.label, index: i }
    })
    for (const m of arr) {
      if (out.length >= max) break
      if (!isObj(m) || typeof m.key !== 'string' || used.has(m.key)) continue
      used.add(m.key)
      out.push({ ...fmtMetric(m, '未上报'), index: out.length })
    }
    return out.slice(0, max)
  }
  const stripRaw = isObj(raw.summary) ? raw.summary.strip : []
  const kpiRaw = isObj(raw.summary) ? raw.summary.kpis : []
  const strip = slotsFrom(stripRaw, STRIP_SLOTS, 6)
  const kpis = slotsFrom(kpiRaw, KPI_SLOTS, 4)

  // ---- bars：固定四个已知槽位 + 最多 2 个额外已上报槽位（≤6）
  const rawBars = isObj(raw.readouts) && Array.isArray(raw.readouts.bars) ? raw.readouts.bars : []
  const barMap = new Map()
  for (const b of rawBars) if (isObj(b) && typeof b.key === 'string' && !barMap.has(b.key)) barMap.set(b.key, b)
  const barFrom = (key, label, color, b) => {
    if (!b || !isFiniteNumber(b.pct)) {
      return { key, label, pct: null, display: '?', source: '', kind: '', title: '未上报', missing: true, color }
    }
    const pct = Math.max(0, Math.min(100, b.pct))
    return {
      key, label: typeof b.label === 'string' && b.label ? b.label : label,
      pct, display: `${fmtNumber(pct, 1)}%`,
      source: typeof b.source === 'string' ? b.source : '',
      kind: typeof b.kind === 'string' ? b.kind : '',
      title: `${typeof b.source === 'string' ? b.source : ''} · ${kindLabel(b.kind)}`,
      missing: false, color,
    }
  }
  const bars = BAR_SLOTS.map((slot) => barFrom(slot.key, slot.label, slot.color, barMap.get(slot.key)))
  for (const b of rawBars) {
    if (bars.length >= 6) break
    if (!isObj(b) || typeof b.key !== 'string' || BAR_SLOTS.some((s) => s.key === b.key)) continue
    bars.push(barFrom(b.key, typeof b.label === 'string' && b.label ? b.label : '未上报', '#7fd5ff', b))
  }

  // ---- rows
  const rawRows = isObj(raw.readouts) && Array.isArray(raw.readouts.rows) ? raw.readouts.rows : []
  const rows = rawRows.slice(0, 12).filter(isObj).map((r) => {
    const isEnum = Object.prototype.hasOwnProperty.call(r, 'enum')
    const hasValue = isFiniteNumber(r.value)
    return {
      key: typeof r.key === 'string' ? r.key : '',
      label: typeof r.label === 'string' ? r.label : '—',
      isEnum,
      display: isEnum ? enumLabel(r.enum) : (hasValue ? fmtNumber(r.value, 3) : '?'),
      unit: isEnum || !hasValue ? '' : (typeof r.unit === 'string' ? r.unit : ''),
      source: typeof r.source === 'string' ? r.source : '',
      kind: typeof r.kind === 'string' ? r.kind : '',
      title: `${typeof r.source === 'string' ? r.source : ''} · ${kindLabel(r.kind)}`,
      missing: !isEnum && !hasValue,
    }
  })

  // ---- history：只有真的有可用点列时才给出；没有就 null
  let history = null
  if (isObj(raw.history) && Array.isArray(raw.history.series)) {
    const windowSec = Number.isInteger(raw.history.window_sec) && raw.history.window_sec > 0 ? raw.history.window_sec : 86400
    const series = []
    for (const s of raw.history.series.slice(0, 8)) {
      if (!isObj(s)) continue
      const points = (Array.isArray(s.points) ? s.points : [])
        .filter((p) => Array.isArray(p) && p.length === 2 && Number.isFinite(p[0]) && Number.isFinite(p[1]))
        .map((p) => [p[0], p[1]])
        .sort((a, b) => a[0] - b[0])
        .slice(-288)
      if (!points.length) continue
      const vals = points.map((p) => p[1])
      const key = typeof s.key === 'string' ? s.key : ''
      series.push({
        key, label: typeof s.label === 'string' ? s.label : '—',
        unit: typeof s.unit === 'string' ? s.unit : '',
        source: typeof s.source === 'string' ? s.source : '',
        kind: typeof s.kind === 'string' ? s.kind : '',
        color: HISTORY_COLORS[key] || '#9fe6ff',
        points, count: points.length,
        first: vals[0], last: vals[vals.length - 1],
        min: Math.min(...vals), max: Math.max(...vals),
        lastText: fmtNumber(vals[vals.length - 1], 3),
        geometry: sparkline(points, { width: 260, height: 46, pad: 4 }),
      })
    }
    if (series.length) history = { windowSec, windowText: windowLabel(windowSec), series }
  }

  const failures = (Array.isArray(raw.failures) ? raw.failures : []).filter(isObj).slice(0, 16).map((f) => ({
    target: typeof f.target === 'string' ? f.target : '',
    reason: typeof f.reason === 'string' ? f.reason : '',
    reasonLabel: REASON_LABEL[f.reason] || String(f.reason || '未知'),
  }))

  const src = isObj(raw.source) ? raw.source : {}
  const source = {
    id: typeof src.id === 'string' ? src.id : '',
    label: typeof src.label === 'string' && src.label ? src.label : '未上报来源',
    kind: typeof src.kind === 'string' ? src.kind : '',
    kindLabel: sourceKindLabel(src.kind),
  }

  return {
    ok: true, error: '', warnings, source,
    generatedAt: typeof raw.generated_at === 'string' ? raw.generated_at : '',
    generatedText: timeText(raw.generated_at),
    strip, kpis, bars, rows, systems, failures, history, statusCounts,
    missingSystems: systems.filter((s) => s.status === 'locked' || s.status === 'unavailable' || s.status === 'error').length,
  }
}
