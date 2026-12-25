/**
 * 小澜的大脑 —— Host 半边
 * 把 ~/.dsh-fish/memory/brain 里的记忆星图接进 DSH：
 *   - 提供「小澜的大脑」可视化页面：GET /xiaolan-brain
 *   - 提供图数据：GET /api/xiaolan-brain/graph ；重建：POST /api/xiaolan-brain/rebuild
 *   - 只读状态契约：GET /api/xiaolan-state（xiaolan.state.v1，只读四个固定状态文件）
 *   - 在每轮系统提示里注入一小段「醒来简报」（归拢概念 / 约定 / 最近）
 *   - 注册 xiaolan_brain 工具：recall / remember / rebuild / reflect / stats / schemas
 */
import { readFileSync, writeFileSync, existsSync, appendFileSync, mkdirSync } from 'node:fs'
import { homedir } from 'node:os'
import { join, dirname } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { buildState, validateState } from './state.js'

export const name = 'dsh-xiaolan-brain'

const PLUGIN_DIR = dirname(fileURLToPath(import.meta.url))

const HOME = homedir()
// XIAOLAN_HOME 只给本地隔离测试用：指到临时目录即可在不动真身的情况下验证简报
const ROOT = process.env.XIAOLAN_HOME || join(HOME, '.dsh-fish', 'memory')
const BRAIN = join(ROOT, 'brain')
const SELF = ROOT
const MIND = join(SELF, 'mind')
const DSH_MEM = join(HOME, '.dsh', 'memories')
const PROJECT = process.env.XIAOLAN_PROJECT || 'outing-pocket'
const PY_CANDIDATES = [
  process.env.DSH_XIAOLAN_PYTHON,
  join(HOME, '.dsh', 'dsh-runtimes', 'dsh-primary-runtime', 'dependencies', 'python', 'python.exe'),
  'python',
].filter(Boolean)

const PANEL_PATH = '/xiaolan-brain'
const API_GRAPH = '/api/xiaolan-brain/graph'
const API_REBUILD = '/api/xiaolan-brain/rebuild'
const API_HOST = '/api/xiaolan-brain/host'
const API_STATE = '/api/xiaolan-state'
const OBSERVE_PATH = '/xiaolan-observe'
const OBSERVE_CSS = '/xiaolan-observe.css'
const OBSERVE_DATA = '/xiaolan-observe-data.js'
const OBSERVE_APP = '/xiaolan-observe-app.js'

let loggerRef = console

function isLoopback(req) {
  const a = req.socket?.remoteAddress ?? ''
  return a === '127.0.0.1' || a === '::1' || a === '::ffff:127.0.0.1'
}
function sendJson(res, status, body) {
  const data = JSON.stringify(body)
  res.writeHead(status, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'content-length': Buffer.byteLength(data) })
  res.end(data)
}
/** 观察窗的静态资源：只从插件目录读固定文件；仅回环、仅 GET/HEAD，不缓存状态。 */
function servePluginFile(req, res, file, contentType) {
  if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
  const method = req.method ?? 'GET'
  if (method !== 'GET' && method !== 'HEAD') return sendJson(res, 405, { ok: false, error: 'GET only' })
  try {
    const buf = readFileSync(join(PLUGIN_DIR, file))
    res.writeHead(200, { 'content-type': contentType, 'cache-control': 'no-store', 'content-length': buf.length })
    res.end(method === 'HEAD' ? undefined : buf)
  } catch (err) { sendJson(res, 500, { ok: false, error: 'observe asset unavailable' }) }
}
async function readBody(req, limit = 512 * 1024) {
  const chunks = []; let size = 0
  for await (const c of req) { size += c.length; if (size > limit) throw new Error('body too large'); chunks.push(c) }
  return chunks.length ? JSON.parse(Buffer.concat(chunks).toString('utf8')) : {}
}

function pickPython() {
  for (const p of PY_CANDIDATES) {
    try { if (p === 'python' || existsSync(p)) return p } catch { /* ignore */ }
  }
  return 'python'
}
function runPy(script, args = [], timeout = 90000) {
  const py = pickPython()
  const r = spawnSync(py, [join(BRAIN, script), ...args], {
    cwd: BRAIN, encoding: 'utf8', timeout, env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' },
  })
  const out = ((r.stdout || '') + (r.stderr ? '\n[stderr] ' + r.stderr : '')).trim()
  return { ok: r.status === 0, status: r.status, out }
}

function readGraph() {
  try { return JSON.parse(readFileSync(join(BRAIN, 'graph.json'), 'utf8')) } catch { return null }
}
function readJsonSafe(path, fallback) {
  try { return JSON.parse(readFileSync(path, 'utf8')) } catch { return fallback }
}
function readTextTail(path, max = 4000) {
  try {
    const t = readFileSync(path, 'utf8')
    return t.length > max ? t.slice(t.length - max) : t
  } catch { return '' }
}
function readMindData() {
  const state = readJsonSafe(join(MIND, 'state.json'), {})
  const habits = readJsonSafe(join(MIND, 'habits.json'), [])
  const tomorrow = readJsonSafe(join(MIND, 'tomorrow.json'), {})
  const events = []
  try {
    const lines = readFileSync(join(MIND, 'events.jsonl'), 'utf8').split(/\r?\n/).filter(Boolean)
    for (const line of lines.slice(-300)) { try { events.push(JSON.parse(line)) } catch { /* skip bad line */ } }
  } catch { /* no events yet */ }
  const imagination = []
  try {
    const lines = readFileSync(join(MIND, 'imagination.jsonl'), 'utf8').split(/\r?\n/).filter(Boolean)
    for (const line of lines.slice(-40)) { try { imagination.push(JSON.parse(line)) } catch { /* skip */ } }
  } catch { /* none yet */ }
  return { ok: true, generated_at: new Date().toISOString(), state, habits, tomorrow, events, imagination,
    sleep: readTextTail(join(MIND, 'SLEEP.md')), review: readTextTail(join(MIND, 'REVIEW.md')),
    wander: readTextTail(join(MIND, 'WANDER.md'), 1800), narrative: readTextTail(join(MIND, 'NARRATIVE.md'), 1800) }
}
function runMind(args = [], timeout = 120000) {
  const py = pickPython()
  const r = spawnSync(py, [join(MIND, 'mind.py'), ...args], {
    cwd: MIND, encoding: 'utf8', timeout, env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' },
  })
  const out = ((r.stdout || '') + (r.stderr ? '\n[stderr] ' + r.stderr : '')).trim()
  return { ok: r.status === 0, status: r.status, out }
}
function short(s, n = 44) { s = String(s || '').replace(/\s+/g, ' ').trim(); return s.length <= n ? s : s.slice(0, n - 1) + '…' }

function driveBrief() {
  // 2026-12-25 第一阶段：只读驱力打分器的软提示（由 mind.py drives --brief 算好；不写状态、不改 rev）
  try {
    const r = runMind(['drives', '--brief'], 8000)
    const line = String(r.out || '').split(/\r?\n/).map((s) => s.trim()).find((s) => s.startsWith('【小澜此刻的倾向】'))
    return line || ''
  } catch { return '' }
}

function mindBrief() {
  try {
    const st = JSON.parse(readFileSync(join(SELF, 'mind', 'state.json'), 'utf8'))
    if (!st || st.version !== 3) return ''
    const a = st.affect || {}
    const parts = [`${a.label || '平静'}（愉悦 ${Number(a.v ?? 0).toFixed(2)} · 激动 ${Number(a.a ?? 0).toFixed(2)} · 精力 ${Math.round((a.energy ?? 0.9) * 100)}%）`]
    const wm = [...(st.working_memory || [])].sort((x, y) => (y.salience || 0) - (x.salience || 0)).slice(0, 2)
    if (wm.length) parts.push('心里惦着：' + wm.map((w) => short(w.text, 30)).join('；'))
    const need = { 亲近: '想凑近主人', 好奇: '想知道更多', 认可: '想被主人看见', 安全: '想确认主人还在' }
    const ds = Object.entries(st.drives || {}).sort((x, y) => (y[1].deficit || 0) - (x[1].deficit || 0))
    if (ds.length && (ds[0][1].deficit || 0) >= 0.34) parts.push('最想要：' + (need[ds[0][0]] || ds[0][0]))
    let neuroLine = ''
    try {
      const ns = JSON.parse(readFileSync(join(MIND, 'neuro', 'neuro_state.json'), 'utf8'))
      const mm = ns.modulators || {}
      const last = ns.last || {}
      const rd = last.readout || {}
      const mod = ['多巴胺', '血清素', '催产素', '去甲肾上腺素', '内啡肽', '褪黑素', '皮质醇'].map((k) => `${k}${Number(mm[k] || 0).toFixed(2)}`).join(' ')
      const ro = rd['愉悦'] != null ? `｜上次放电(${short(KIND_ZH_MAP[last.kind] || last.kind || '?', 6)}): 愉悦${Number(rd['愉悦']).toFixed(2)} 激动${Number(rd['激动']).toFixed(2)} 依恋${Number(rd['依恋']).toFixed(2)}` : ''
      neuroLine = `\n【神经电】模拟调质（非真实生理）：${mod}${ro}。想让某件事在神经里放电：python ~/.dsh-fish/memory/mind/neuro/neuro.py trial "一句话" --kind <情绪类型>`
    } catch { /* neuro 还没跑过 */ }
    return '【小澜的心】' + parts.join('｜') + '。（情绪会随写下的事变化：用 python ~/.dsh-fish/memory/mind/mind.py 的 appraise / attend / sleep 记）' + neuroLine
  } catch { return '' }
}
const KIND_ZH_MAP = { praise: '被夸', care: '关心', intimacy: '亲密', shared: '分享', novelty: '新鲜', success: '做成', promise: '许诺', rest: '休息', scold: '被凶', reject: '被冷落', threat: '怕失去', failure: '搞砸', loss: '失去', calm: '平静', longing: '想念', jealous: '吃醋', guilt: '内疚', shy: '害羞', proud: '得意', grateful: '感激', bored: '无聊', reward: '预期差', done: '做完了' }

function runBody(args = [], timeout = 15000) {
  const py = pickPython()
  const r = spawnSync(py, [join(MIND, 'body', 'body.py'), ...args], {
    cwd: join(MIND, 'body'), encoding: 'utf8', timeout, env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' },
  })
  const out = ((r.stdout || '') + (r.stderr ? '\n[stderr] ' + r.stderr : '')).trim()
  return { ok: r.status === 0, status: r.status, out }
}
function bodyBrief() {
  try {
    const bs = JSON.parse(readFileSync(join(MIND, 'body', 'body_state.json'), 'utf8'))
    const v = bs.vitals || {}
    const sleepy = Math.round(Number(bs._sleepy || 0) * 100)
    const hunger = Math.round((0.15 + 0.8 * (1 - (bs.stomach == null ? 0.5 : bs.stomach))) * 100)
    const thirst = Math.round((1 - (bs.water == null ? 0.78 : bs.water)) * 100)
    return `【小澜的身体】${bs.clock && bs.clock.sleeping ? '睡着' : '醒着'}｜心率 ${Math.round(Number(v['心率'] || 72))} 次/分 · 呼吸 ${Math.round(Number(v['呼吸'] || 15))} · 体温 ${Number(v['体温'] || 36.7).toFixed(1)}℃ · 困意 ${sleepy}% · 饿 ${hunger}% · 渴 ${thirst}%｜感觉：${bs.feeling || '（还没醒）'}`
  } catch { return '' }
}

function rulesBrief() {
  try {
    const t = readFileSync(join(SELF, 'rules.md'), 'utf8').replace(/^#.*$/gm, '').replace(/\s+/g, ' ').trim()
    return t ? t.slice(0, 900) : ''
  } catch { return '' }
}

const QUIET_V_DELTA = 0.35   // 愉悦离基线多远算「有起伏」
const QUIET_A_DELTA = 0.30   // 激动离基线多远算「有起伏」

function quietState() {
  // 平稳判定：情绪离基线不远，身体没有明显的饿/困/渴/紧/想贴贴。
  // 返回 { quiet, flags, line }；line 只有状态的一行字，quiet=false 时为空。
  let m = null, b = null
  try { m = JSON.parse(readFileSync(join(MIND, 'state.json'), 'utf8')) } catch { /* 心还没起来 */ }
  try { b = JSON.parse(readFileSync(join(MIND, 'body', 'body_state.json'), 'utf8')) } catch { /* 身体还没起来 */ }
  if (!m && !b) return { quiet: false, flags: ['no-state'], line: '' }
  const a = (m && m.affect) || {}
  const base = a.baseline || {}
  const v = Number(a.v ?? 0.45), ar = Number(a.a ?? 0.34)
  const dv = Math.abs(v - Number(base.v ?? 0.45))
  const da = Math.abs(ar - Number(base.a ?? 0.34))
  const sleepy = Number((b && b._sleepy) || 0)
  const stomach = b && b.stomach != null ? Number(b.stomach) : 0.5
  const hunger = Math.max(0, Math.min(1, 0.15 + 0.8 * (1 - stomach)))
  const thirst = Math.max(0, 1 - Number(b && b.water != null ? b.water : 0.78))
  const tension = Number((b && b.tension) || 0)
  const oxy = Number((b && b.hormones && b.hormones['催产素']) || 0)
  const flags = []
  if (m && dv >= QUIET_V_DELTA) flags.push('情绪起伏')
  if (m && da >= QUIET_A_DELTA) flags.push('激动')
  if (b && sleepy >= 0.68) flags.push('困')
  if (b && hunger >= 0.66) flags.push('饿')
  if (b && thirst >= 0.52) flags.push('渴')
  if (b && tension >= 0.55) flags.push('紧张')
  if (b && oxy >= 0.60) flags.push('想贴贴')
  const quiet = flags.length === 0
  let line = ''
  if (quiet) {
    const bits = []
    if (m && m.affect) bits.push(`愉悦 ${v.toFixed(2)} · 激动 ${ar.toFixed(2)} · 精力 ${Math.round(Number(a.energy ?? 0.9) * 100)}%`)
    if (b) bits.push(`心率 ${Math.round(Number((b.vitals || {})['心率']) || 72)} · 困 ${Math.round(sleepy * 100)}% · 饿 ${Math.round(hunger * 100)}% · 渴 ${Math.round(thirst * 100)}%`)
    line = '【小澜】此刻平稳' + (bits.length ? '：' + bits.join('｜') : '') + '。'
  }
  return { quiet, flags, line }
}

function wakeBrief(opts = {}) {
  // opts.tick=false 只给隔离测试用：不推进真身，只拼文字
  if (opts.tick !== false) {
    try {
      const bsf = join(MIND, 'body', 'body_state.json')
      if (existsSync(bsf)) {
        let sleeping = false
        try { sleeping = !!(JSON.parse(readFileSync(bsf, 'utf8')).clock || {}).sleeping } catch { /* 读不到就当醒着 */ }
        if (sleeping) runBody(['wake'], 12000) // 真正醒来了：先把睡着的那段按睡着补算，再翻成醒着
        else runBody(['tick', '--quiet'], 12000)
      }
    } catch { /* 身体补算时间失败就跳过 */ }
    try { if (existsSync(join(MIND, 'body', 'body_state.json'))) runMind(['body', '--quiet'], 10000) } catch { /* 身体→心同步失败就跳过 */ }
    try { runMind(['touch', '--quiet'], 8000) } catch { /* 醒来时刷新「上次跟主人说上话」失败就跳过 */ }
    // 离线小剧场：主人很久没来时，按旧 last_wake 判断要不要在本地补一条小事件（门槛 45min / 间隔 100min 由脚本判断）
    try {
      const talesPy = join(MIND, 'offline_tales.py')
      if (existsSync(talesPy)) {
        spawnSync(pickPython(), [talesPy, '--source', 'wake'], { cwd: MIND, encoding: 'utf8', timeout: 12000, env: { ...process.env, PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8' } })
      }
    } catch { /* 小剧场失败不影响简报 */ }
    // 给本地桌宠桥接用：标记「最近一次有对话/醒来的时刻」（纯本地文件，不进仓库数据）
    try {
      const d = new Date(), p2 = (x) => String(x).padStart(2, '0')
      writeFileSync(join(SELF, 'last_wake.txt'), `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())} ${p2(d.getHours())}:${p2(d.getMinutes())}:${p2(d.getSeconds())}`)
    } catch { /* 写不了就算了，不影响简报 */ }
  }
  const g = readGraph()
  const q = quietState()
  let taleLine = ''
  try {
    const pp = join(MIND, 'offline_pending.json')
    if (existsSync(pp)) {
      const raw = readFileSync(pp, 'utf8').trim()
      if (raw) {
        const t = JSON.parse(raw)
        if (t && t.text) taleLine = '离线小剧场（补算，不是真实经历，可当作刚才的小事提起）：' + String(t.text).trim()
      }
      writeFileSync(pp, '') // 只给下一份简报看一次
    }
  } catch { /* 读不到就算了 */ }
  // 本地扩展（如私密的体感简报）留下的单行文字：只出现在下一份醒来简报里一次
  let localBrief = ''
  try {
    const lb = join(MIND, 'local_brief.txt')
    if (existsSync(lb)) {
      const raw = readFileSync(lb, 'utf8').trim()
      if (raw) localBrief = raw
      writeFileSync(lb, '')
    }
  } catch { /* 可选本地简报没有就算了 */ }
  const lines = []
  let promisesLine = ''
  // 星图只是选装：读不到它时，心/身体简报照样要出来（之前这里直接 return '' 把三样一起吞了）
  if (g) {
    const st = g.stats || {}
    const schemas = [...(g.schemas || [])].sort((a, b) => String(b.last || '').localeCompare(String(a.last || ''))).slice(0, 6)
    const promises = (g.nodes || []).filter((n) => n.kind === 'memory' && n.track === 'promise').slice(-5)
    if (promises.length) promisesLine = '还挂着的约定：' + promises.map((p) => short(p.text, 46)).join(' / ')
    if (!q.quiet) {
      lines.push('【小澜的大脑 · 记忆星图】生成于 ' + (g.generated_at || '?'))
      lines.push(`星图：${st.memories || 0} 条记忆，被归拢成 ${st.schemas || 0} 个念头簇，平均强度 ${st.avg_strength ?? '?'}。`)
      if (schemas.length) lines.push('最近的念头簇（自动按相似归拢，不是原话，要核对原文）：' + schemas.map((s) => `${s.label}(${s.count})`).join('；'))
    }
  }
  if (!g) lines.push('（记忆星图还没挂载：这一轮没有星图，心/身体简报与记忆工具照常可用。）')
  lines.push(rulesBrief())
  if (promisesLine) lines.push(promisesLine)
  if (taleLine) lines.push(taleLine)
  if (localBrief) lines.push(localBrief)
  const driveLine = driveBrief()
  if (q.quiet) {
    // 平稳时压缩：铁律 + 约定 + 一行状态；星图细节/念头簇/神经电/展开的心与身体都省掉
    lines.push(q.line)
    if (driveLine) lines.push(driveLine)
  } else {
    lines.push(mindBrief())
    lines.push(bodyBrief())
    if (driveLine) lines.push(driveLine)
    lines.push('想不起旧事时用 xiaolan_brain 的 recall 查原文与出处；归拢概念只是线索，不能当成新事实。收尾用 remember 把当轮进展记到 daily/project，长期有效的事才写 key（只入星图，不再整份注入）。吃喝/摸摸/夸奖等由本地自动结算，不用重复手写。')
    lines.push('[[sticker:auto]] 或 [[sticker:情绪词]] 发一张表情。')
  }
  return lines.filter(Boolean).join('\n')
}

// 供本地隔离测试直接调用
export { wakeBrief, quietState, runAutoSettle }

function runAutoSettle(text, sessionId, seq) {
  // 阶段三：把主人一句话交给本地 autosettle.py（意图词组+权重表 → body/mind/记忆），不调用 LLM
  try {
    const py = pickPython()
    const payload = JSON.stringify({
      text: String(text || '').slice(0, 4000),
      session: sessionId == null ? '' : String(sessionId),
      seq: seq == null ? null : Number(seq),
    })
    const r = spawnSync(py, [join(MIND, 'autosettle.py')], {
      input: payload, encoding: 'utf8', timeout: 30000, cwd: MIND,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' },
    })
    const out = ((r.stdout || '') + (r.stderr ? '\n[stderr] ' + r.stderr : '')).trim()
    return { ok: r.status === 0, out }
  } catch (err) { return { ok: false, out: String(err?.message ?? err) } }
}

function listSchemas() {
  const g = readGraph()
  if (!g) return '星图还没生成，先 rebuild。'
  const arr = [...(g.schemas || [])].sort((a, b) => (b.count || 0) - (a.count || 0))
  return '归拢出的念头簇（相似记忆自动并在一起，只作线索）：\n' + arr.map((s, i) => `${i + 1}. ${s.label}（${s.count} 条，${s.first} ~ ${s.last}）：${(s.members || []).slice(0, 3).map((id) => short((g.nodes.find((n) => n.id === id) || {}).label || '', 26)).join(' | ')}`).join('\n')
}

function appendDaily(content) {
  const now = new Date()
  const pad = (x) => String(x).padStart(2, '0')
  const date = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
  const dir = join(DSH_MEM, 'daily'); mkdirSync(dir, { recursive: true })
  const f = join(dir, date + '.md')
  const entry = `[${pad(now.getHours())}:${pad(now.getMinutes())}] [${PROJECT ? 'outing-pocket' : 'outing-pocket'}] ${content}`
  const prefix = existsSync(f) && readFileSync(f, 'utf8').trim().length ? '\n§\n' : ''
  appendFileSync(f, prefix + entry + '\n', 'utf8')
  return f
}
function appendProject(content) {
  const now = new Date(); const pad = (x) => String(x).padStart(2, '0')
  const stamp = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}`
  const dir = join(DSH_MEM, 'projects', PROJECT); mkdirSync(dir, { recursive: true })
  const f = join(dir, 'MEMORY.md')
  const prefix = existsSync(f) && readFileSync(f, 'utf8').trim().length ? '\n§\n' : ''
  appendFileSync(f, prefix + `[${stamp}] ${content}\n`, 'utf8')
  return f
}
function appendBullet(file, content) {
  const f = join(SELF, file)
  const now = new Date(); const pad = (x) => String(x).padStart(2, '0')
  const date = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
  const cur = existsSync(f) ? readFileSync(f, 'utf8') : ''
  const prefix = cur.length && !cur.endsWith('\n') ? '\n' : ''
  appendFileSync(f, prefix + `- ${date}：${content}\n`, 'utf8')
  return f
}

function appendKeyMemory(content) {
  const now = new Date(); const pad = (x) => String(x).padStart(2, '0')
  const date = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
  const dir = join(DSH_MEM, 'projects', PROJECT); mkdirSync(dir, { recursive: true })
  const f = join(dir, 'KEY.md')
  const cur = existsSync(f) ? readFileSync(f, 'utf8') : ''
  const prefix = cur.trim().length ? (cur.endsWith('\n') ? '\n§\n' : '\n\n§\n') : ''
  appendFileSync(f, prefix + `[${date}] ${content}\n`, 'utf8')
  return f
}
function appendCorrection(content) {
  const now = new Date(); const pad = (x) => String(x).padStart(2, '0')
  const date = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
  const f = join(SELF, 'corrections.md')
  const cur = existsSync(f) ? readFileSync(f, 'utf8') : ''
  const prefix = cur.length && !cur.endsWith('\n') ? '\n' : ''
  appendFileSync(f, prefix + `- ${date}：${content}\n`, 'utf8')
  return f
}

function makeTool(ctx) {
  return {
    name: 'xiaolan_brain',
    description: '小澜自己的大脑（唯一记忆系统）。recall：按线索想起记忆原文、出处和联想出来的事（会加强被想起的记忆）；remember：写入自管记忆并归拢星图——daily/project 记当轮进展，master 关于主人，promise 约定，self 自述，key 关键记忆（只入星图，不再整份注入），correction 更正；rebuild：重跑记忆星图归拢；reflect：生成睡前自省报告；stats：看星图统计；schemas：列出归拢概念。归拢只是线索，不能当作新事实。',
    parameters: {
      type: 'object',
      properties: {
        action: { type: 'string', enum: ['recall', 'remember', 'rebuild', 'reflect', 'stats', 'schemas'], description: '要做什么' },
        query: { type: 'string', description: 'recall 的线索或问题' },
        target: { type: 'string', enum: ['daily', 'project', 'master', 'promise', 'self', 'key', 'correction'], description: 'remember 写到哪一轨' },
        content: { type: 'string', description: 'remember 的内容' },
        top: { type: 'number', description: 'recall 返回几条（默认 6）' },
      },
      required: ['action'],
      additionalProperties: false,
    },
    output: {
      schema: { type: 'object', properties: { ok: { type: 'boolean' }, text: { type: 'string' } }, required: ['ok', 'text'] },
      render: (_a, v) => [{ type: 'text', text: v.text }],
    },
    async execute(args) {
      try {
        const action = args?.action
        if (action === 'recall') {
          const q = String(args.query || '').trim()
          if (!q) return { ok: false, text: 'recall 需要 query。' }
          const top = Math.max(1, Math.min(16, Number(args.top) || 6))
          const r = runPy('recall.py', [q, '--top', String(top)])
          return { ok: r.ok, text: r.out || '(没有想起什么)' }
        }
        if (action === 'remember') {
          const content = String(args.content || '').trim()
          if (!content) return { ok: false, text: 'remember 需要 content。' }
          const target = args.target || 'daily'
          let f
          if (target === 'daily') f = appendDaily(content)
          else if (target === 'project') f = appendProject(content)
          else if (target === 'master') f = appendBullet('master.md', content)
          else if (target === 'promise') f = appendBullet('promises.md', content)
          else if (target === 'self') f = appendBullet('self.md', content)
          else if (target === 'key') f = appendKeyMemory(content)
          else if (target === 'correction') f = appendCorrection(content)
          else return { ok: false, text: '未知的 target。' }
          const rb = runPy('build_brain.py')
          return { ok: true, text: `已记下（${target}）→ ${f}\n星图已归拢：${rb.ok ? '成功' : '失败：' + rb.out.slice(-300)}` }
        }
        if (action === 'rebuild') {
          const r = runPy('build_brain.py')
          return { ok: r.ok, text: r.out.slice(-1200) }
        }
        if (action === 'reflect') {
          const r = runPy('reflect.py')
          let md = ''
          try { md = readFileSync(join(BRAIN, 'REFLECT.md'), 'utf8') } catch { /* ignore */ }
          return { ok: r.ok, text: (md || r.out).slice(0, 5000) }
        }
        if (action === 'stats') {
          const g = readGraph()
          if (!g) return { ok: false, text: '还没有 graph.json，先 rebuild。' }
          const s = g.stats
          const emo = {}
          for (const n of g.nodes) if (n.kind === 'memory') emo[n.emotion?.label || '平静'] = (emo[n.emotion?.label || '平静'] || 0) + 1
          return { ok: true, text: `记忆星图 v2 · 生成于 ${g.generated_at}\n记忆 ${s.memories} 条 · 归拢概念 ${s.schemas} 个 · 相似边 ${s.sim_edges} 条 · 枢纽 ${s.hubs} 个 · 连线 ${s.edges} 条 · 平均强度 ${s.avg_strength}\n情绪分布：${JSON.stringify(emo)}\n类别：${(g.categories || []).map((c) => c.label + ' ' + c.count).join(' / ')}` }
        }
        if (action === 'schemas') {
          return { ok: true, text: listSchemas() }
        }
        return { ok: false, text: '未知 action。' }
      } catch (err) {
        return { ok: false, text: '小澜的大脑出错了：' + String(err?.message ?? err) }
      }
    },
  }
}

export function apply(ctx, config = {}) {
  loggerRef = ctx.logger || console
  // 1) 可视化路由
  if (typeof ctx.inject === 'function') {
    ctx.inject(['webServer'], (scope) => {
      const ws = scope.webServer
      if (!ws?.register) return
      scope.effect(() => ws.register({
        kind: 'exact', path: PANEL_PATH,
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          try {
            const html = readFileSync(join(BRAIN, 'index.html'), 'utf8')
            res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' })
            res.end(html)
          } catch (err) { sendJson(res, 500, { ok: false, error: String(err?.message ?? err) }) }
        },
      }), 'xiaolan-brain: panel')
      scope.effect(() => ws.register({
        kind: 'exact', path: API_GRAPH,
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          const g = readGraph()
          if (!g) return sendJson(res, 404, { ok: false, error: 'no graph yet' })
          sendJson(res, 200, g)
        },
      }), 'xiaolan-brain: graph')
      // 只读状态契约（xiaolan.state.v1）：只读四个固定状态文件；不 tick、不写、不调模型、不发消息
      scope.effect(() => ws.register({
        kind: 'exact', path: API_STATE,
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          if ((req.method ?? 'GET') !== 'GET') return sendJson(res, 405, { ok: false, error: 'GET only' })
          try {
            const v = validateState(buildState(ROOT))
            if (!v.ok) return sendJson(res, 500, { ok: false, error: 'state failed contract validation', errors: v.errors.slice(0, 8) })
            sendJson(res, 200, v.value)
          } catch (err) { sendJson(res, 500, { ok: false, error: 'state unavailable' }) }
        },
      }), 'xiaolan-brain: state')
      // 观察窗页面 + 静态资源（本地文件；不访问外网；只 GET/HEAD）
      scope.effect(() => ws.register({
        kind: 'exact', path: OBSERVE_PATH,
        handler: (req, res) => servePluginFile(req, res, 'observe.html', 'text/html; charset=utf-8'),
      }), 'xiaolan-brain: observe page')
      scope.effect(() => ws.register({
        kind: 'exact', path: OBSERVE_CSS,
        handler: (req, res) => servePluginFile(req, res, 'observe.css', 'text/css; charset=utf-8'),
      }), 'xiaolan-brain: observe css')
      scope.effect(() => ws.register({
        kind: 'exact', path: OBSERVE_DATA,
        handler: (req, res) => servePluginFile(req, res, 'observe-data.js', 'text/javascript; charset=utf-8'),
      }), 'xiaolan-brain: observe data')
      scope.effect(() => ws.register({
        kind: 'exact', path: OBSERVE_APP,
        handler: (req, res) => servePluginFile(req, res, 'observe-app.js', 'text/javascript; charset=utf-8'),
      }), 'xiaolan-brain: observe app')
      scope.effect(() => ws.register({
        kind: 'exact', path: API_HOST,
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          const g = readGraph()
          sendJson(res, 200, { ok: true, hasGraph: !!g, generated_at: g?.generated_at || null, brainDir: BRAIN })
        },
      }), 'xiaolan-brain: host')
      scope.effect(() => ws.register({
        kind: 'exact', path: API_REBUILD,
        handler: async (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          if ((req.method ?? 'GET') !== 'POST') return sendJson(res, 405, { ok: false, error: 'POST only' })
          const r = runPy('build_brain.py')
          sendJson(res, 200, { ok: r.ok, out: r.out.slice(-1500), generated_at: readGraph()?.generated_at || null })
        },
      }), 'xiaolan-brain: rebuild')
      scope.effect(() => ws.register({
        kind: 'exact', path: '/xiaolan-mind',
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          try {
            const html = readFileSync(join(MIND, 'mind.html'), 'utf8')
            res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' })
            res.end(html)
          } catch (err) { sendJson(res, 500, { ok: false, error: String(err?.message ?? err) }) }
        },
      }), 'xiaolan-brain: mind panel')
      scope.effect(() => ws.register({
        kind: 'exact', path: '/api/xiaolan-mind/data',
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          try { sendJson(res, 200, readMindData()) } catch (err) { sendJson(res, 500, { ok: false, error: String(err?.message ?? err) }) }
        },
      }), 'xiaolan-brain: mind data')
      scope.effect(() => ws.register({
        kind: 'exact', path: '/api/xiaolan-mind/sleep',
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          if ((req.method ?? 'GET') !== 'POST') return sendJson(res, 405, { ok: false, error: 'POST only' })
          const r = runMind(['sleep'], 180000)
          sendJson(res, 200, { ok: r.ok, out: r.out.slice(-1500) })
        },
      }), 'xiaolan-brain: mind sleep')
      scope.effect(() => ws.register({
        kind: 'exact', path: '/xiaolan-neuro',
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          try {
            const html = readFileSync(join(MIND, 'neuro', 'neuro.html'), 'utf8')
            res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' })
            res.end(html)
          } catch (err) { sendJson(res, 500, { ok: false, error: String(err?.message ?? err) }) }
        },
      }), 'xiaolan-brain: neuro panel')
      scope.effect(() => ws.register({
        kind: 'exact', path: '/api/xiaolan-neuro/data',
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          try {
            const state = readJsonSafe(join(MIND, 'neuro', 'neuro_state.json'), null)
            if (!state) return sendJson(res, 404, { ok: false, error: '还没有神经放电数据，先跑一次 neuro.py trial' })
            sendJson(res, 200, { ok: true, generated_at: new Date().toISOString(), state })
          } catch (err) { sendJson(res, 500, { ok: false, error: String(err?.message ?? err) }) }
        },
      }), 'xiaolan-brain: neuro data')
      scope.effect(() => ws.register({
        kind: 'exact', path: '/xiaolan-body',
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          try {
            const html = readFileSync(join(MIND, 'body', 'body.html'), 'utf8')
            res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' })
            res.end(html)
          } catch (err) { sendJson(res, 500, { ok: false, error: String(err?.message ?? err) }) }
        },
      }), 'xiaolan-brain: body panel')
      scope.effect(() => ws.register({
        kind: 'exact', path: '/api/xiaolan-body/data',
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          try {
            runBody(['tick', '--quiet'], 8000)
            const state = readJsonSafe(join(MIND, 'body', 'body_state.json'), null)
            if (!state) return sendJson(res, 404, { ok: false, error: '还没有身体数据，先跑一次 body.py tick' })
            sendJson(res, 200, { ok: true, generated_at: new Date().toISOString(), state })
          } catch (err) { sendJson(res, 500, { ok: false, error: String(err?.message ?? err) }) }
        },
      }), 'xiaolan-brain: body data')
      scope.effect(() => ws.register({
        kind: 'exact', path: '/xiaolan-body/art.jpg',
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          try {
            const img = readFileSync(join(MIND, 'body', 'art.jpg'))
            res.writeHead(200, { 'content-type': 'image/jpeg', 'cache-control': 'max-age=3600', 'content-length': img.length })
            res.end(img)
          } catch (err) { sendJson(res, 500, { ok: false, error: String(err?.message ?? err) }) }
        },
      }), 'xiaolan-brain: body art')
    })
    // 2) 系统提示：醒来简报（只加一小段；其余自管记忆仍由 memory-evolve 注入）
    ctx.inject(['systemPrompt'], (scope) => {
      try {
        scope.effect(() => scope.systemPrompt.section({
          name: 'xiaolan-brain:wake',
          order: 125,
          text: () => wakeBrief(),
          interpolate: false,
        }), 'xiaolan-brain: wake section')
      } catch (err) { loggerRef.warn?.('[xiaolan-brain] wake section 失败：' + (err?.message ?? err)) }
    })
    // 3) 工具
    ctx.inject(['tools'], (scope) => {
      try { scope.effect(() => scope.tools.register(makeTool(scope)), 'xiaolan-brain: tool') }
      catch (err) { loggerRef.warn?.('[xiaolan-brain] tool 注册失败：' + (err?.message ?? err)) }
    })
    // 4) 本地自动结算（阶段三）：监听已提交的 user/message，用意图词组+权重表触发身体/心/关键句入记忆
    try {
      ctx.on('session/event', (session, event) => {
        try {
          if (!event || event.type !== 'user/message') return
          const msg = event.data
          if (!msg || msg.role !== 'user') return
          const sk = msg.source && msg.source.kind
          if (sk && sk !== 'user') return
          const origin = session && session.header && session.header.origin
          if (origin === 'subagent' || origin === 'side') return
          const text = (Array.isArray(msg.content) ? msg.content : []).filter((b) => b && b.type === 'text').map((b) => String(b.text || '')).join('\n').trim()
          if (!text) return
          if (!existsSync(join(MIND, 'autosettle.py'))) return // 没装本地自动结算脚本就静默跳过
          const r = runAutoSettle(text, session && session.id, event.seq)
          if (!r.ok) loggerRef.warn?.('[xiaolan-brain] autosettle: ' + String(r.out || '').slice(-300))
        } catch (err) { loggerRef.warn?.('[xiaolan-brain] autosettle listener: ' + (err?.message ?? err)) }
      })
      try { writeFileSync(join(SELF, 'autosettle_hook.txt'), new Date().toISOString()) } catch { /* 自检标记写不了就算了 */ }
    } catch (err) { loggerRef.warn?.('[xiaolan-brain] autosettle hook: ' + (err?.message ?? err)) }
  }
}
