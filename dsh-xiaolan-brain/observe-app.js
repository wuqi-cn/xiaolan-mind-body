/**
 * 小澜 · 观察窗 —— 页面脚本（只读）
 *
 * 只用 GET /api/xiaolan-state 与本页静态资源；不发 POST、不调用 tick/写入接口、
 * 不读写浏览器本地存储、不访问外网、不引入 CDN/远程字体。
 *
 * 界面布局与基础样式移植自 Fisharium（MIT，Copyright (c) 2026 GC7）；
 * 四层映射、槽位/缺值语义、房间与蓝鲸 SVG、sparkline 与详情页是本仓库新增。
 */
import {
  LAYER_IDS, normalizeState, fmtNumber, kindLabel, statusInfo,
} from '/xiaolan-observe-data.js'

const view = document.getElementById('view')
const app = document.getElementById('app')
const API_STATE = '/api/xiaolan-state'

const embed = new URLSearchParams(location.search).has('embed')
document.documentElement.classList.toggle('xlh-embed', embed)

const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))
const attr = esc

// ---------------------------------------------------------------------------
// 静态插画与 SVG：房间 + 蓝鲸大肥鱼 + 源自 Fisharium 的环形 HUD / 轨道符号
// ---------------------------------------------------------------------------

const ROOM_SVG = `<svg class="xlh-roomart" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
<defs>
  <linearGradient id="xlhWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a1626"/><stop offset=".62" stop-color="#08111f"/><stop offset="1" stop-color="#040911"/></linearGradient>
  <linearGradient id="xlhFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b1a2b"/><stop offset="1" stop-color="#04080f"/></linearGradient>
  <linearGradient id="xlhSea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0e2c4b"/><stop offset=".55" stop-color="#164a72"/><stop offset="1" stop-color="#0a1d33"/></linearGradient>
  <radialGradient id="xlhMoon" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#d9f2ff" stop-opacity=".95"/><stop offset=".55" stop-color="#b6e2ff" stop-opacity=".75"/><stop offset="1" stop-color="#a8d8ff" stop-opacity="0"/></radialGradient>
  <radialGradient id="xlhLamp" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#ffd79a" stop-opacity=".55"/><stop offset=".45" stop-color="#ffc777" stop-opacity=".16"/><stop offset="1" stop-color="#ffb35a" stop-opacity="0"/></radialGradient>
  <linearGradient id="xlhTank" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2d77b8" stop-opacity=".28"/><stop offset="1" stop-color="#0c3a63" stop-opacity=".10"/></linearGradient>
</defs>
<rect width="1600" height="900" fill="url(#xlhWall)"/>
<g stroke="#1b3350" stroke-opacity=".35" fill="none"><path d="M0 120 H1600 M0 160 H1600"/><path d="M120 0 V660 M1480 0 V660"/></g>
<g>
  <rect x="70" y="150" width="330" height="430" rx="20" fill="#06101d" stroke="#2a4d70" stroke-width="5"/>
  <rect x="90" y="170" width="290" height="390" rx="10" fill="url(#xlhSea)"/>
  <circle cx="305" cy="245" r="46" fill="url(#xlhMoon)"/><circle cx="305" cy="245" r="22" fill="#d9f3ff" opacity=".8"/>
  <g fill="#c6eaff" opacity=".6"><circle cx="140" cy="215" r="1.4"/><circle cx="180" cy="250" r="1"/><circle cx="235" cy="198" r="1.2"/><circle cx="128" cy="310" r="1.1"/><circle cx="352" cy="320" r="1.3"/></g>
  <path d="M90 470 C150 440 200 462 250 452 C300 442 340 460 380 448 V560 H90 Z" fill="#06172a" opacity=".8"/>
  <path d="M90 500 C160 480 230 492 300 480 C340 474 360 480 380 476" fill="none" stroke="#5ea6d9" stroke-opacity=".28" stroke-width="2"/>
  <path d="M235 150 V580 M70 365 H400" stroke="#2a4d70" stroke-width="5"/>
</g>
<g>
  <rect x="1190" y="150" width="330" height="20" rx="6" fill="#162b42"/><rect x="1190" y="330" width="330" height="16" rx="6" fill="#162b42"/><rect x="1190" y="510" width="330" height="16" rx="6" fill="#162b42"/>
  <g opacity=".9"><rect x="1215" y="210" width="22" height="120" fill="#1b4a6e"/><rect x="1242" y="226" width="18" height="104" fill="#2a648f"/><rect x="1265" y="198" width="26" height="132" fill="#274c7e"/><rect x="1297" y="218" width="16" height="112" fill="#3a7398"/><rect x="1318" y="236" width="24" height="94" fill="#223f66"/><rect x="1348" y="204" width="20" height="126" fill="#2f678e"/></g>
  <g fill="#23435e"><rect x="1420" y="390" width="68" height="120" rx="8"/><rect x="1428" y="372" width="52" height="22" rx="6"/></g><circle cx="1454" cy="446" r="7" fill="#8fd6ff" opacity=".5"/>
  <g><rect x="1205" y="388" width="150" height="12" rx="4" fill="#2c5d7e"/><rect x="1218" y="400" width="124" height="110" fill="#173750" opacity=".7"/><rect x="1218" y="548" width="110" height="10" rx="4" fill="#16324a" opacity=".8"/></g>
</g>
<circle cx="1050" cy="170" r="260" fill="url(#xlhLamp)" opacity=".55"/>
<g><path d="M1050 70 V150" stroke="#35506a" stroke-width="3"/><path d="M1000 150 H1100 L1085 196 H1015 Z" fill="#1d3148" stroke="#4d7ba4" stroke-opacity=".4"/><ellipse cx="1050" cy="196" rx="34" ry="7" fill="#ffd79a" opacity=".55"/></g>
<g>
  <rect x="0" y="640" width="1600" height="260" fill="url(#xlhFloor)"/><rect x="0" y="640" width="1600" height="2" fill="#22425f" opacity=".6"/>
  <g opacity=".8"><rect x="1020" y="650" width="330" height="16" rx="6" fill="#152b42"/><rect x="1048" y="666" width="16" height="130" fill="#0e1e31"/><rect x="1306" y="666" width="16" height="130" fill="#0e1e31"/></g>
  <g opacity=".7"><rect x="190" y="650" width="300" height="16" rx="6" fill="#152b42"/><rect x="220" y="666" width="14" height="120" fill="#0e1e31"/><rect x="446" y="666" width="14" height="120" fill="#0e1e31"/></g>
</g>
<g opacity=".55">
  <circle cx="800" cy="430" r="330" fill="url(#xlhTank)" stroke="#3d7aa9" stroke-opacity=".22" stroke-width="2"/>
  <circle cx="800" cy="430" r="360" fill="none" stroke="#3d7aa9" stroke-opacity=".14" stroke-width="1" stroke-dasharray="2 12"/>
  <ellipse cx="800" cy="790" rx="500" ry="42" fill="#1d6497" opacity=".14"/>
</g>
<g fill="#12384b" opacity=".8"><path d="M470 650 C480 600 500 570 520 548 C512 586 518 616 532 650 Z"/><path d="M470 650 C462 612 450 592 432 574 C446 602 442 628 438 650 Z"/></g>
</svg>`

const WHALE_SVG = `<svg viewBox="0 0 600 330" role="img" aria-label="蓝鲸大肥鱼">
<defs>
  <radialGradient id="xlhGlow" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#8fd6ff" stop-opacity=".42"/><stop offset="55%" stop-color="#4c8fd8" stop-opacity=".12"/><stop offset="100%" stop-color="#0a1a2e" stop-opacity="0"/></radialGradient>
  <linearGradient id="xlhBody" x1="0" y1="0" x2=".25" y2="1"><stop offset="0%" stop-color="#a7defd"/><stop offset="42%" stop-color="#5a9fe0"/><stop offset="100%" stop-color="#28558f"/></linearGradient>
  <linearGradient id="xlhBelly" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#e3f6ff" stop-opacity=".96"/><stop offset="100%" stop-color="#a9d5ee" stop-opacity=".7"/></linearGradient>
  <linearGradient id="xlhFin" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#4f90d8"/><stop offset="100%" stop-color="#1e4377"/></linearGradient>
</defs>
<ellipse cx="300" cy="170" rx="245" ry="150" fill="url(#xlhGlow)"/>
<g opacity=".85">
  <circle class="xlh-bubble" cx="238" cy="72" r="5" fill="none" stroke="#a9e6ff" stroke-opacity=".55"/>
  <circle class="xlh-bubble" cx="262" cy="52" r="3.2" fill="none" stroke="#a9e6ff" stroke-opacity=".45"/>
  <circle class="xlh-bubble" cx="218" cy="40" r="2.2" fill="#bdeeff" fill-opacity=".5"/>
</g>
<path d="M430 160 C472 140 494 108 522 78 C512 112 516 150 548 178 C516 180 496 198 480 232 C458 198 442 182 420 176 Z" fill="url(#xlhFin)" opacity=".96"/>
<path d="M250 70 C258 44 278 28 304 20 C292 42 292 56 298 74 Z" fill="url(#xlhFin)"/>
<path d="M88 170 C88 104 146 66 250 66 C352 66 420 108 442 164 C454 196 446 224 418 240 C382 260 322 256 292 242 C250 256 186 248 140 224 C108 208 88 192 88 170 Z" fill="url(#xlhBody)" stroke="rgba(208,240,255,.45)" stroke-width="1.2"/>
<path d="M112 190 C152 222 220 232 288 224 C326 240 366 244 404 232 C380 252 322 256 292 242 C250 256 186 248 140 224 C126 217 116 204 112 190 Z" fill="url(#xlhBelly)" opacity=".82"/>
<path d="M286 218 C306 244 330 262 360 272 C344 246 340 224 342 204 Z" fill="url(#xlhFin)" opacity=".92"/>
<g fill="#dff5ff" opacity=".26"><circle cx="312" cy="118" r="5"/><circle cx="342" cy="138" r="3.6"/><circle cx="366" cy="118" r="2.6"/><circle cx="286" cy="140" r="2.8"/></g>
<circle cx="170" cy="154" r="9.5" fill="#07182d"/><circle cx="166.5" cy="150.5" r="3" fill="#f2fcff"/>
<path d="M138 181 C148 194 166 199 183 193" fill="none" stroke="#0b2544" stroke-width="3.4" stroke-linecap="round"/>
<ellipse cx="210" cy="180" rx="18" ry="9" fill="#ff9fc7" opacity=".32"/>
<ellipse cx="250" cy="88" rx="7" ry="3" fill="#163c65" opacity=".7"/>
</svg>`

// Fisharium client-template.js 的 550W 环形 HUD 几何（MIT）；水印文字改为 XIAOLAN。
const RING_SVG = `<div class="fh-wm" aria-hidden="true">XIAOLAN</div>
<div class="fh-ringwrap fh-anim-ring" aria-hidden="true">
  <svg class="fh-ring" viewBox="0 0 800 800" focusable="false">
    <circle class="fh-r-base" cx="400" cy="400" r="292"/>
    <circle class="fh-r-base" cx="400" cy="400" r="324"/>
    <circle class="fh-r-ticks" cx="400" cy="400" r="340"/>
    <g class="fh-ring-rot"><path class="fh-r-arc" d="M400 60 A340 340 0 0 1 695 218"/><circle class="fh-r-dot" cx="695" cy="218" r="3"/><path class="fh-r-arc-soft" d="M700 420 A300 300 0 0 1 640 560"/></g>
    <g class="fh-ring-rot-rev"><path class="fh-r-arc-soft" d="M400 740 A340 340 0 0 1 105 582"/><path class="fh-r-arc" d="M170 150 A330 330 0 0 1 300 95"/></g>
    <circle class="fh-r-base" cx="400" cy="400" r="228"/>
  </svg>
</div>`

// Fisharium client-template.js 的 .fh-orb 轨道符号（MIT）；用作左侧生命信号纹章。
const ORB_SVG = `<div class="fh-orb" aria-hidden="true"><svg viewBox="0 0 120 120" focusable="false"><g class="fh-orb-rot">
  <circle class="fh-orbline" cx="60" cy="60" r="51"/><ellipse class="fh-orbline" cx="60" cy="60" rx="52" ry="20"/><ellipse class="fh-orbline" cx="60" cy="60" rx="22" ry="52"/><path class="fh-orbline" d="M15 47C34 58 86 74 106 63"/>
  <circle class="fh-orbdot" cx="34" cy="30" r="1.4"/><circle class="fh-orbdot" cx="72" cy="19" r="1.1"/><circle class="fh-orbdot" cx="93" cy="41" r="1.5"/><circle class="fh-orbdot" cx="79" cy="72" r="1.2"/><circle class="fh-orbdot" cx="46" cy="84" r="1.4"/><circle class="fh-orbdot" cx="21" cy="64" r="1.1"/>
</g></svg></div>`

// ---------------------------------------------------------------------------
// 动效开关
// ---------------------------------------------------------------------------
const motionQuery = window.matchMedia('(prefers-reduced-motion: no-preference)')
let motionOn = motionQuery.matches
function applyMotion() {
  app.classList.toggle('fh-motion-on', motionOn)
  for (const btn of document.querySelectorAll('[data-action="motion"]')) {
    btn.setAttribute('aria-pressed', String(motionOn))
    btn.textContent = motionOn ? '动效 · 开' : '动效 · 关'
  }
}
if (motionQuery.addEventListener) motionQuery.addEventListener('change', (e) => { motionOn = e.matches; applyMotion() })

// ---------------------------------------------------------------------------
// 读取与路由
// ---------------------------------------------------------------------------
let model = null
let errorText = ''
let loading = true

function route() {
  const h = decodeURIComponent((location.hash || '').replace(/^#\/?/, '').trim())
  if (h === 'about') return { name: 'about' }
  if (LAYER_IDS.includes(h)) return { name: 'layer', id: h }
  return { name: 'overview' }
}
function go(hash) {
  const target = hash ? '#/' + hash : ''
  if (location.hash === target) renderCurrent()
  else location.hash = target
}

async function loadState() {
  loading = true
  errorText = ''
  model = null                 // 失败时不保留旧模型
  renderCurrent()
  try {
    const res = await fetch(API_STATE, { cache: 'no-store', headers: { Accept: 'application/json' } })
    if (!res.ok) throw new Error('只读状态接口返回 HTTP ' + res.status)
    const raw = await res.json()
    const next = normalizeState(raw)
    if (!next.ok) throw new Error(next.error || '状态文档无法读取')
    model = next
    loading = false
    renderCurrent()
  } catch (err) {
    model = null
    loading = false
    errorText = String(err && err.message ? err.message : err)
    renderCurrent()
  }
}

// ---------------------------------------------------------------------------
// 小组件
// ---------------------------------------------------------------------------
function badge(status) {
  const m = statusInfo(status)
  return `<span class="fh-st" data-s="${esc(status)}" style="color:${m.color}"><i class="fh-st-dot"></i>${esc(m.label)}</span>`
}
function sparkSvg(geo, color) {
  if (!geo) return ''
  return `<svg viewBox="0 0 ${geo.width} ${geo.height}" preserveAspectRatio="none" aria-hidden="true" style="--c:${color}"><path class="xlh-spark-area" d="${geo.area}"></path><path class="xlh-spark-line" d="${geo.line}"></path>${geo.single ? `<circle class="xlh-spark-dot" cx="${geo.lastPoint.x.toFixed(2)}" cy="${geo.lastPoint.y.toFixed(2)}" r="2.2"></circle>` : ''}</svg>`
}
function failuresHtml(m) {
  if (!m.failures.length) return ''
  const list = m.failures.map((f) => `<code>${esc(f.target)}</code> ${esc(f.reasonLabel)}`).join('；')
  return `<div class="xlh-alert" role="status"><b>读取异常</b>${list}。对应层不显示数值，也不回填旧值。</div>`
}
function legendHtml() {
  return `<div class="fh-legend">${['live', 'partial', 'unavailable', 'locked', 'error'].map((s) => badge(s)).join('')}<span><b>?</b> 未上报 / 缺失</span><span>来源 id 指向状态文件里的真实字段；kind 标 live / derived。</span></div>`
}
function sourceChip(m, ok = true) {
  const kind = ok ? m.source.kind : 'error'
  const label = ok ? m.source.label : '只读状态接口'
  return `<span class="fh-src xlh-src" data-kind="${esc(kind)}" title="${attr(ok ? m.source.id + ' · ' + m.source.kindLabel : '读取失败')}"><i class="fh-src-dot"></i><b>${esc(label)}</b></span>`
}

// ---------------------------------------------------------------------------
// 视图：加载 / 错误 / 总览 / 层详情 / 关于
// ---------------------------------------------------------------------------
function renderLoading() {
  return `<div class="xlh-loading"><div><div class="xlh-spinner"></div>正在读取只读状态（xiaolan.state.v1）…</div></div>`
}

function renderError() {
  return `<div class="fh-detail xlh-detail"><div class="xlh-errorbox" role="alert">
    <p class="fh-kicker"><span class="fh-code">LINK LOST</span> READ-ONLY OBSERVATORY</p>
    <h2>未接入 · 观察窗暂时读不到状态</h2>
    <p>GET /api/xiaolan-state 没有返回可用的 xiaolan.state.v1 文档。这里不会显示旧值、缓存或演示数字。</p>
    <p><code>${esc(errorText || '未知错误')}</code></p>
    <div class="xlh-error-actions"><button type="button" class="fh-btn fh-btn-primary" data-action="refresh">重试读取</button><button type="button" class="fh-btn" data-go="about">关于与出处</button></div>
  </div></div>`
}

function overviewHeader(m) {
  return `<header class="fh-hudtop xlh-hudtop fh-anim-drop">
    <div class="fh-lifebrand">
      <div class="fh-eye" aria-hidden="true"><i></i></div>
      <div><h1>大肥鱼观察窗 <small>XIAOLAN</small></h1><p>DEEP-SEA LIFE OBSERVATORY · READ ONLY</p></div>
    </div>
    <div class="fh-sysname"><span class="fh-sys-tag">L0 — OVERVIEW</span><strong>四层生命</strong><span class="fh-sys-day">// ${esc(m.generatedText)}</span></div>
    <div class="fh-hudright">
      ${sourceChip(m)}
      <button type="button" class="fh-hudbtn" data-action="refresh" title="重新只读获取 /api/xiaolan-state">刷新</button>
      <button type="button" class="fh-hudbtn" data-action="motion" aria-pressed="${motionOn}">动效 · ${motionOn ? '开' : '关'}</button>
      <button type="button" class="fh-hudbtn" data-go="about" title="关于与出处">关于</button>
    </div>
  </header>`
}

function renderOverview() {
  const m = model
  if (!m) return renderError()
  const moodRow = m.rows.find((r) => r.key === 'mood')
  const moodText = moodRow ? moodRow.display : '未上报'
  const anyLive = m.systems.some((s) => s.status === 'live')

  const stripCells = m.strip.map((slot) => {
    const barKey = slot.key.replace(/_pct$/, '')
    const bar = m.bars.find((b) => b.key === barKey)
    const barHtml = bar && !bar.missing ? `<i class="fh-bar" aria-hidden="true"><i style="width:${bar.pct}%"></i></i>` : ''
    return `<div class="fh-cell${slot.missing ? ' xlh-cell-missing' : ''}" title="${attr(slot.title)}" data-source="${attr(slot.source)}">
      <span>${esc(slot.label)}${slot.kind ? `<i class="xlh-cell-kind">${esc(slot.kind)}</i>` : ''}</span>
      <b class="${slot.missing ? 'xlh-missing' : ''}">${esc(slot.display)}${slot.unit ? `<small>${esc(slot.unit)}</small>` : ''}${barHtml}</b>
    </div>`
  }).join('')

  const kpiHtml = m.kpis.map((k) => `<div class="fh-kpi${k.missing ? ' xlh-kpi-missing' : ''}" title="${attr(k.title)}" data-source="${attr(k.source)}"><span>${esc(k.label)}</span><b class="${k.missing ? 'xlh-missing' : ''}">${esc(k.display)}${k.unit ? `<em>${esc(k.unit)}</em>` : ''}</b></div>`).join('')

  const layersHtml = m.systems.map((s) => `<button type="button" class="xlh-layerrow" data-go="${s.id}" style="--c:${s.statusInfo.color}" title="进入 ${attr(s.name)} 详情 · ${attr(s.statusLabel)}${s.reasonLabel ? ' · ' + attr(s.reasonLabel) : ''}">
    <i class="xlh-dot"></i><span class="xlh-layer-code">${esc(s.code)}</span><span class="xlh-layer-name">${esc(s.name)}</span><span class="xlh-layer-en">${esc(s.en)}</span><span class="xlh-layer-status">${esc(s.statusLabel)}</span>
  </button>`).join('')

  const barsHtml = m.bars.map((b) => `<div class="fh-reading" title="${attr(b.title)}" data-source="${attr(b.source)}">
    <div class="fh-reading-top"><span>${esc(b.label)}</span><b class="${b.missing ? 'xlh-missing' : ''}">${esc(b.display)}</b></div>
    <div class="fh-readingtrack"><i class="fh-readingfill" style="--v:${b.missing ? 0 : b.pct}%;--c:${b.color}"></i></div>
  </div>`).join('')

  const rowsHtml = m.rows.length
    ? m.rows.map((r) => `<div class="fh-row" title="${attr(r.title)}" data-source="${attr(r.source)}"><span>${esc(r.label)}</span><b class="${r.missing ? 'xlh-missing' : ''}">${esc(r.display)}${r.unit ? `<small class="xlh-unit">${esc(r.unit)}</small>` : ''}</b></div>`).join('')
    : `<div class="xlh-history-missing">这一屏没有状态读数 · 未上报</div>`

  let footHtml
  if (!m.history || !m.history.series.length) {
    footHtml = `<div class="fh-hudfoot xlh-hudfoot"><div class="xlh-nohist">HISTORY · 没有可用的真实历史序列（不画折线）</div></div>`
  } else {
    footHtml = `<div class="fh-hudfoot xlh-hudfoot">${m.history.series.slice(0, 6).map((s) => `<div class="xlh-mini" title="${attr(s.source + ' · ' + kindLabel(s.kind))}">
      <div class="xlh-mini-head"><span>${esc(s.label)} · ${esc(m.history.windowText)}</span><b>${esc(s.lastText)}<small>${esc(s.unit)}</small></b></div>
      ${sparkSvg(s.geometry, s.color)}
      <div class="xlh-mini-meta">${esc(s.source)} · ${s.count} 点</div>
    </div>`).join('')}</div>`
  }

  return `<section class="fh-stage xlh-stage fh-anim-fade" aria-label="小澜观察窗总览：深色房间、蓝鲸大肥鱼与四层只读状态">
    ${ROOM_SVG}
    <div class="fh-veil" aria-hidden="true" style="--fh-veil-extra:.16"></div>
    <div class="xlh-roomshade" aria-hidden="true"></div>
    <div class="fh-stars" aria-hidden="true"></div>

    ${overviewHeader(m)}
    ${failuresHtml(m)}

    <div class="fh-strip fh-anim-drop" style="--i:1" aria-label="首屏摘要">${stripCells}</div>

    <div class="fh-main">
      <aside class="fh-left fh-anim-rise" style="--i:1" aria-label="观察者与分层">
        <div class="xlh-obs"><i class="xlh-obs-dot" aria-hidden="true"></i><div><b>观察者 · OBSERVER</b><span>只读 · 无写入 · 无模型调用</span></div></div>
        <div class="xlh-orbrow">${ORB_SVG}<div class="xlh-sig"><b>LIFE SIGNAL / 生命信号</b><span>概念仿生，不是医学模型；数据只取白名单数值与短标签。</span></div></div>
        <div class="fh-block">
          <div class="fh-blockh"><span>KPI · 首屏核心</span><i>${anyLive ? '本次读取' : '未上报'}</i></div>
          <div class="fh-kpis">${kpiHtml}</div>
        </div>
        <div class="fh-block">
          <div class="fh-blockh"><span>LAYERS · 四层</span><i>点击进入</i></div>
          <div class="xlh-layerlist">${layersHtml}</div>
        </div>
      </aside>

      <div class="fh-center xlh-center">
        <div class="fh-art xlh-art">
          ${RING_SVG}
          <span class="fh-wincode" aria-hidden="true">XIAOLAN // OBSERVATION WINDOW // ${esc(m.generatedText)}</span>
          <i class="fh-scanline" aria-hidden="true"></i>
          <div class="fh-pethalo" aria-hidden="true"></div>
          <div class="xlh-whale">${WHALE_SVG}</div>
        </div>
        <div class="fh-caption xlh-caption">
          <div class="fh-capname"><b>大肥鱼</b><span class="xlh-capmood">${esc(moodText)}</span></div>
          <div class="fh-capsub">XIAOLAN // FOUR-LAYER LIFE OBSERVATORY</div>
          <div class="fh-capmeta"><span>概念仿生 · 非医学模型</span><span class="xlh-sep">/</span><span>只读 · 本地</span><span class="xlh-sep">/</span><span>${esc(m.source.kindLabel)}</span></div>
        </div>
      </div>

      <aside class="fh-right fh-anim-rise" style="--i:2" aria-label="读数与状态行">
        <div class="fh-readings">
          <div class="fh-rechead"><span>READOUTS · 百分比读数</span><i>${anyLive ? '本次读取' : '未上报'}</i></div>
          ${barsHtml}
          <div class="fh-rechead" style="margin-top:12px"><span>STATE · 状态行</span><i>${anyLive ? '本次读取' : '未上报'}</i></div>
          <div class="fh-rows">${rowsHtml}</div>
        </div>
      </aside>
    </div>

    <nav class="fh-dock fh-anim-rise" style="--i:2" aria-label="四层入口">
      <span class="fh-docklabel">LAYERS · 四层</span>
      <div class="fh-dockitems">
        ${m.systems.map((s) => `<button type="button" class="fh-dockchip xlh-dockchip" data-go="${s.id}" style="--c:${s.statusInfo.color}" title="进入 ${attr(s.name)} 详情 · ${attr(s.statusLabel)}${s.reasonLabel ? ' · ' + attr(s.reasonLabel) : ''}"><span class="fh-dockdot" aria-hidden="true"></span><b>${esc(s.code)}</b><span>${esc(s.name)}</span>${s.status !== 'live' ? `<span class="xlh-dockstate" style="--c:${s.statusInfo.color}">${esc(s.statusLabel)}</span>` : ''}</button>`).join('')}
      </div>
      <div class="fh-dockmore"><button type="button" data-go="about">关于与出处</button></div>
    </nav>

    ${footHtml}

    <div class="xlh-credit">界面借鉴自 <b>Fisharium</b>（WLXB-GC7 / GC7，MIT；Copyright (c) 2026 GC7）· 数据来自小澜本地只读状态 <b>xiaolan.state.v1</b> · 概念仿生，非医学模型</div>
  </section>`
}

function layerMetricsHtml(s) {
  if (['locked', 'unavailable', 'error'].includes(s.status) || !s.items.length) {
    return `<div class="fh-plain"><h3>? ${esc(s.statusLabel)}${s.reasonLabel ? ' · ' + esc(s.reasonLabel) : ''}</h3><p>这一层现在没有可显示的读数。缺失不补数，也不拿旧值或演示值代替。</p></div>`
  }
  return `<div class="fh-metrics">${s.items.map((m) => `<div class="fh-metric" title="${attr(m.title)}" data-source="${attr(m.source)}">
    <span>${esc(m.label)}</span>
    <b class="${m.missing ? 'xlh-missing' : ''}">${esc(m.display)}${m.unit ? `<small>${esc(m.unit)}</small>` : ''}</b>
    <i>${esc(m.source)} · ${esc(kindLabel(m.kind))}</i>
  </div>`).join('')}</div>`
}

function layerHistoryHtml(s) {
  const h = model.history
  if (!h || !h.series.length) {
    return `<div class="fh-section"><div class="fh-section-head"><h2>HISTORY <span>NO SERIES</span></h2></div><div class="xlh-history-missing">没有可用的真实历史序列；这一页不画折线。</div></div>`
  }
  if (s.id !== 'body') {
    return `<div class="fh-section"><div class="fh-section-head"><h2>HISTORY <span>${esc(h.windowText)}</span></h2></div><div class="xlh-history-missing">这一层没有自己的历史序列。真实序列只来自身体层的 history（心率 / 困意 / 体温），在「身体」详情里查看。</div></div>`
  }
  const charts = h.series.map((ser) => `<div class="xlh-chart" title="${attr(ser.source + ' · ' + kindLabel(ser.kind))}">
    <div class="xlh-chart-top"><b>${esc(ser.label)}</b><span>${esc(h.windowText)} · ${ser.count} 点</span></div>
    <div class="xlh-chart-val">${esc(ser.lastText)}<small>${esc(ser.unit)}</small></div>
    ${sparkSvg(ser.geometry, ser.color)}
    <div class="xlh-chart-meta"><span>min ${esc(fmtNumber(ser.min, 3))} / max ${esc(fmtNumber(ser.max, 3))}</span><span>${esc(ser.source)} · ${esc(kindLabel(ser.kind))}</span></div>
  </div>`).join('')
  return `<div class="fh-section"><div class="fh-section-head"><h2>HISTORY <span>${esc(h.windowText)} · 最多 288 点</span></h2><p>只画 body_state.history 里真实存在的序列；没有心情历史就不画心情折线。</p></div><div class="xlh-charts">${charts}</div></div>`
}

function renderLayer(id) {
  const s = model.systems.find((x) => x.id === id)
  if (!s) return renderError()
  const metaParts = [
    `<span class="fh-statline"><i class="fh-dot" style="color:${s.statusInfo.color}"></i>${esc(s.statusLabel)}</span>`,
    `<span class="fh-statline">来源 <code>${esc(s.rawSource)}</code></span>`,
    `<span class="fh-statline">更新 ${esc(s.updatedText)}</span>`,
  ]
  if (s.reasonLabel) metaParts.push(`<span class="fh-statline">原因 ${esc(s.reasonLabel)}</span>`)
  if (s.missing.length) metaParts.push(`<span class="fh-statline">missing <code>${esc(s.missing.join(', '))}</code></span>`)
  return `<article class="fh-detail xlh-detail" aria-label="${attr(s.name)} 详情">
    <div class="xlh-backrow"><button type="button" class="fh-btn" data-go="">← 返回观察窗</button><button type="button" class="fh-btn" data-action="refresh">刷新</button></div>
    <div class="fh-dhead">
      <div class="fh-dhead-main">
        <p class="fh-kicker"><span class="fh-code">${esc(s.code)}</span> ${esc(s.tag)} <span>/</span> ${esc(s.en)}</p>
        <h1 class="fh-dtitle">${esc(s.name)} <small>${esc(s.en)}</small></h1>
        <div class="xlh-layer-title">${badge(s.status)}<span class="fh-card-tag">${esc(s.reasonLabel || s.statusLabel)}</span></div>
        <p class="fh-dsub">${esc(s.note)}</p>
      </div>
    </div>
    <div class="fh-meta-row">${metaParts.join('')}</div>
    <div class="fh-section">
      <div class="fh-section-head"><h2>ITEMS <span>${s.items.length} 项 · 来自 xiaolan.state.v1</span></h2><p>状态缺失时显示 ?；未接入 / 读取失败时不列出任何数值。</p></div>
      ${layerMetricsHtml(s)}
      ${s.missing.length ? `<p class="fh-note">missing 字段（未上报）：<code>${esc(s.missing.join(', '))}</code>。这些槽位按缺失显示，不在页面上补数。</p>` : ''}
    </div>
    ${layerHistoryHtml(s)}
    ${legendHtml()}
    <div class="fh-footline-note"><span>数据来自小澜本地只读状态 <b>xiaolan.state.v1</b>。</span><span>界面借鉴自 Fisharium（WLXB-GC7 / GC7，MIT；Copyright (c) 2026 GC7）。</span></div>
  </article>`
}

function renderAbout() {
  return `<article class="fh-detail xlh-detail xlh-about" aria-label="关于与出处">
    <div class="xlh-backrow"><button type="button" class="fh-btn" data-go="">← 返回观察窗</button><button type="button" class="fh-btn" data-action="refresh">刷新</button></div>
    <p class="fh-kicker"><span class="fh-code">ABOUT</span> OBSERVATION WINDOW</p>
    <h1 class="fh-dtitle">关于这扇观察窗</h1>
    <p class="fh-dsub">这页把 Fisharium 的观察室界面语言套到小澜自己的只读状态契约 <b>xiaolan.state.v1</b> 上：四层 brain / mind / neuro / body，不硬凑 15 器官 / 37 小系统，也不显示契约以外的任何原文。</p>
    <div class="xlh-about-grid">
      <section class="fh-panel"><h3>界面借鉴与出处</h3>
        <ul>
          <li><b>Fisharium</b> — 大肥鱼状态面板（预览版 0.12.1），WLXB-GC7（上游 LICENSE 当前署名为 GC7）。MIT License，Copyright (c) 2026 GC7。</li>
          <li>基础样式直接复用 Fisharium <code>src/styles.css</code>（MIT），再追加小澜自己的 <code>.xlh-*</code> 适配样式。</li>
          <li>550W 环形 HUD 的 SVG 几何与 <code>.fh-orb</code> 轨道形状改写自它的模板；主舞台、首屏条、读数栏、系统 dock 与详情页沿用它的布局语言。</li>
          <li>没有使用它的房间照片、dsh-pet 动作视频、微信二维码、字体或任何素材；没有安装 Fisharium，也没有改 DSH profile。</li>
        </ul>
      </section>
      <section class="fh-panel"><h3>我们自己的部分</h3>
        <ul>
          <li>四层映射与槽位/缺值语义：<code>observe-data.js</code>（纯数据，不碰 DOM）。</li>
          <li>页面渲染、hash 路由与只读获取：<code>observe-app.js</code>。</li>
          <li>房间与蓝鲸大肥鱼是本页自绘 SVG 插画（未取自任何第三方素材）。</li>
          <li>数据只来自 <code>GET /api/xiaolan-state</code>；不调用 tick、写入或模型接口，不读写浏览器存储。</li>
        </ul>
      </section>
    </div>
    <div class="xlh-about-credit"><b>数据与边界</b><br>数据来自小澜本地只读状态 <b>xiaolan.state.v1</b>。缺失槽位显示 <b>?</b>，未接入的层显示「未接入」，读取失败显示原因；不缓存旧值、不生成演示数字。神经电是手动离线实验台，部分激素只是仪表读数；整套是概念仿生，不是医学模型。<br><br>完整许可全文与素材说明：仓库根目录 <code>THIRD_PARTY_NOTICES.md</code>。</div>
    ${legendHtml()}
    <div class="fh-footline-note"><span>界面借鉴自 Fisharium（WLXB-GC7 / GC7，MIT；Copyright (c) 2026 GC7）· 数据来自小澜本地只读状态 xiaolan.state.v1。</span></div>
  </article>`
}

function renderCurrent() {
  if (loading) { view.innerHTML = renderLoading(); applyMotion(); return }
  if (!model) { view.innerHTML = renderError(); applyMotion(); return }
  const r = route()
  if (r.name === 'about') view.innerHTML = renderAbout()
  else if (r.name === 'layer') view.innerHTML = renderLayer(r.id)
  else view.innerHTML = renderOverview()
  applyMotion()
}

// ---------------------------------------------------------------------------
// 事件
// ---------------------------------------------------------------------------
view.addEventListener('click', (event) => {
  const goEl = event.target.closest('[data-go]')
  if (goEl) { go(goEl.getAttribute('data-go') || ''); return }
  const act = event.target.closest('[data-action]')
  if (!act) return
  const action = act.getAttribute('data-action')
  if (action === 'refresh') loadState()
  else if (action === 'motion') { motionOn = !motionOn; applyMotion() }
})
for (const [id, fn] of [['page-refresh', loadState], ['page-about', () => go('about')]]) {
  const el = document.getElementById(id)
  if (el) el.addEventListener('click', fn)
}
window.addEventListener('hashchange', renderCurrent)

loadState()
