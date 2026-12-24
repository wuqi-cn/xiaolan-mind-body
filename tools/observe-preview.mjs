#!/usr/bin/env node
/**
 * 观察窗本地预览服务器（只用于开发 / 截图 / 版式核对）。
 *
 *   node tools/observe-preview.mjs [--port 8765] [--fixture fixtures/state.valid.json] [--art <jpg path>]
 *   → http://127.0.0.1:8765/xiaolan-observe
 *
 * 它不读取 ~/.dsh-fish/memory，不碰 live 状态：/api/xiaolan-state 的响应来自
 * 仓库里的 fixture（传给 validateState 校验后返回），静态文件来自本仓库插件目录。
 * 仅供预览；真正的只读数据仍由插件的 GET /api/xiaolan-state 提供。
 *
 * --art <path>（可选，仅本地预览/截图用）把指定 JPEG 作为 /xiaolan-body/art.jpg
 * 返回（GET/HEAD，Content-Type: image/jpeg），用来核对观察窗的主视觉立绘。
 * 不传 --art 时该路由固定 404，页面走「立绘未加载」降级；默认绝不读取 ~/.dsh-fish。
 * 豆包 AI 生成立绘是本地私有图（带可见水印），不要复制进仓库。
 */
import http from 'node:http'
import { readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { validateState } from '../dsh-xiaolan-brain/state.js'

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const PLUGIN = join(ROOT, 'dsh-xiaolan-brain')
const args = process.argv.slice(2)
function arg(name, fallback) {
  const i = args.indexOf(name)
  return i >= 0 && args[i + 1] ? args[i + 1] : fallback
}
const port = Number(arg('--port', '8765'))
const fixtureArg = arg('--fixture', 'fixtures/state.valid.json')
const failState = args.includes('--fail-state') // 仅给“接口失败”版式截图用：/api/xiaolan-state 返回 500
const artArg = arg('--art', '') // 不传就不碰任何私有立绘文件
const fixture = resolve(ROOT, fixtureArg)
const raw = JSON.parse(readFileSync(fixture, 'utf8'))
const checked = validateState(raw)
if (!checked.ok) {
  console.error(`fixture rejected by xiaolan.state.v1 validator: ${fixture}`)
  for (const e of checked.errors) console.error('  ' + e)
  process.exit(1)
}
let art = null
if (artArg) {
  try {
    art = readFileSync(resolve(artArg))
  } catch (err) {
    console.error(`--art is not readable: ${resolve(artArg)}`)
    process.exit(1)
  }
}

const STATIC = {
  '/xiaolan-observe': ['observe.html', 'text/html; charset=utf-8'],
  '/xiaolan-observe.css': ['observe.css', 'text/css; charset=utf-8'],
  '/xiaolan-observe-data.js': ['observe-data.js', 'text/javascript; charset=utf-8'],
  '/xiaolan-observe-app.js': ['observe-app.js', 'text/javascript; charset=utf-8'],
}
const server = http.createServer((req, res) => {
  const method = req.method || 'GET'
  if (method !== 'GET' && method !== 'HEAD') {
    res.writeHead(405, { 'content-type': 'application/json; charset=utf-8' })
    return res.end(JSON.stringify({ ok: false, error: 'GET only' }))
  }
  const url = new URL(req.url || '/', `http://127.0.0.1:${port}`)
  const body = send
  function send(status, type, buf) {
    res.writeHead(status, { 'content-type': type, 'cache-control': 'no-store', 'content-length': buf.length })
    res.end(method === 'HEAD' ? undefined : buf)
  }
  if (url.pathname === '/api/xiaolan-state') {
    if (failState) return send(500, 'application/json; charset=utf-8', Buffer.from(JSON.stringify({ ok: false, error: 'preview: simulated state failure' })))
    const buf = Buffer.from(JSON.stringify(checked.value))
    return send(200, 'application/json; charset=utf-8', buf)
  }
  if (url.pathname === '/xiaolan-body/art.jpg') {
    if (!art) return send(404, 'text/plain; charset=utf-8', Buffer.from('no local art: start the preview with --art <path>'))
    return send(200, 'image/jpeg', art)
  }
  const entry = STATIC[url.pathname]
  if (!entry) return send(404, 'text/plain; charset=utf-8', Buffer.from('not found'))
  try { send(200, entry[1], readFileSync(join(PLUGIN, entry[0]))) }
  catch (err) { send(500, 'text/plain; charset=utf-8', Buffer.from('asset unavailable')) }
})
server.listen(port, '127.0.0.1', () => {
  console.log(`observe preview: http://127.0.0.1:${port}/xiaolan-observe`)
  console.log(`fixture: ${fixtureArg} (validated; NOT live state)`)
  console.log(art ? `art: ${artArg} (local preview only; NOT committed)` : 'art: none → /xiaolan-body/art.jpg returns 404 (fallback UI)')
})
