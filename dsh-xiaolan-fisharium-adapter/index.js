/**
 * 小澜心脑 → Fisharium 的只读适配器（Host 半边）。
 *
 * 只提供一条只读 GET：/api/xiaolan-fisharium/state
 * 每次请求运行本地的 mind/fisharium_state.py（它只读 state/body/neuro/星图四个文件），
 * 输出 fisharium.state.v2。不写核心状态、不 tick、不调模型、不访问外网。
 */
import { execFileSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'

const HOME = homedir()
const MIND = join(HOME, '.dsh-fish', 'memory', 'mind')
const SCRIPT = join(MIND, 'fisharium_state.py')
const STATE_PATH = '/api/xiaolan-fisharium/state'
const PY_CANDIDATES = [
  process.env.DSH_XIAOLAN_PYTHON,
  join(HOME, '.dsh', 'dsh-runtimes', 'dsh-primary-runtime', 'dependencies', 'python', 'python.exe'),
  'python', 'python3',
].filter(Boolean)
const PY = PY_CANDIDATES.find((p) => p === 'python' || p === 'python3' || existsSync(p)) || 'python'

function isLoopback(req) {
  const a = req.socket?.remoteAddress ?? ''
  return a === '127.0.0.1' || a === '::1' || a === '::ffff:127.0.0.1'
}
function sendJson(res, status, body) {
  const data = JSON.stringify(body)
  res.writeHead(status, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'content-length': Buffer.byteLength(data) })
  res.end(data)
}
function buildState() {
  const out = execFileSync(PY, ['-X', 'utf8', SCRIPT], {
    cwd: MIND, encoding: 'utf8', timeout: 20000, windowsHide: true,
    maxBuffer: 16 * 1024 * 1024, env: { ...process.env, PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8' },
  })
  return JSON.parse(out)
}

export function apply(ctx) {
  if (typeof ctx.inject === 'function') {
    ctx.inject(['webServer'], (scope) => {
      const ws = scope.webServer
      if (!ws?.register) return
      scope.effect(() => ws.register({
        kind: 'exact', path: STATE_PATH,
        handler: (req, res) => {
          if (!isLoopback(req)) return sendJson(res, 403, { ok: false, error: 'loopback only' })
          if ((req.method ?? 'GET') !== 'GET') return sendJson(res, 405, { ok: false, error: 'GET only' })
          try {
            sendJson(res, 200, buildState())
          } catch (err) {
            sendJson(res, 500, { ok: false, error: 'xiaolan fisharium state unavailable' })
          }
        },
      }), 'xiaolan-fisharium: state')
    })
  }
}
