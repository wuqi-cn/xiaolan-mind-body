/**
 * 小澜的大脑 —— Client 半边
 * 左侧栏一枚小脑图标（sidebar.panellist），点开中间栏（main）看「小澜 · 记忆星图」。
 * 面板本体是同源的 /xiaolan-brain（记忆星图 v2：归拢概念、情绪、强度、联想）；这里负责把它装进 DSH 原生布局。
 */
window.__ModuleLoader__.load({
  id: 'dsh-xiaolan-brain',
  factory(require) {
    const React = require('react')
    const h = React.createElement
    const PANEL_ID = 'xiaolan-brain-panel'
    const PANEL_PATH = '/xiaolan-brain'
    const LABEL = '小澜的大脑'
    const TITLE = '小澜的大脑 · 记忆星图'

    const CSS = `
      .xlb-root{position:relative;height:100%;min-height:0;box-sizing:border-box;display:flex;flex-direction:column;
        background:var(--dsw-alias-bg-base,#0b1220);color:var(--dsw-alias-label-primary,#e6ecf7);
        font:13px/1.4 "Segoe UI","Microsoft YaHei",system-ui,sans-serif}
      .xlb-bar{display:flex;align-items:center;gap:8px;flex:none;height:44px;padding:0 12px;
        border-bottom:1px solid var(--dsw-alias-border-l1,rgba(38,49,74,.9));
        background:var(--dsw-specific-sidebar-fill,var(--dsw-alias-bg-layer-1,#0f172a))}
      .xlb-brand{display:flex;align-items:center;gap:8px;min-width:0;font-weight:600;letter-spacing:.2px}
      .xlb-brand svg{flex:none}
      .xlb-brand span{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
      .xlb-grow{flex:1}
      .xlb-btn{font:12.5px/1 inherit;padding:5px 11px;border-radius:8px;cursor:pointer;flex:none;
        border:1px solid var(--dsw-alias-border-l1,#22314c);background:transparent;
        color:var(--dsw-alias-label-secondary,#93a1bb);transition:.15s}
      .xlb-btn:hover{color:var(--dsw-alias-label-primary,#e6ecf7);
        border-color:var(--dsw-alias-border-l2,#33507a);background:var(--dsw-alias-bg-layer-2,rgba(19,34,57,.6))}
      .xlb-btn:disabled{opacity:.5;cursor:default}
      .xlb-frame{flex:1;display:block;width:100%;min-height:0;border:0;background:#02060f}
      .xlb-msg{font-size:12px;color:var(--dsw-alias-label-secondary,#93a1bb);margin-left:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:240px}
    `

    function BrainIcon(props) {
      const size = Math.max(12, Number(props && props.size) || 18)
      return h('svg', {
        width: size, height: size, viewBox: '0 0 24 24', fill: 'none',
        stroke: 'currentColor', strokeWidth: 1.6, strokeLinecap: 'round', strokeLinejoin: 'round',
        'aria-hidden': true, style: { display: 'block' },
      },
      h('path', { d: 'M9.2 4.2c-1.6 0-2.9 1-3.1 2.4-1.4.3-2.3 1.4-2.3 2.7 0 .8.3 1.5.9 2-.4.5-.6 1.1-.6 1.9 0 1.6 1.2 2.8 2.9 3 .2 1.5 1.4 2.6 3 2.6 1.2 0 2.3-.6 2.9-1.6V5.8c-.6-1-1.8-1.6-3.1-1.6Z' }),
      h('path', { d: 'M14.8 4.2c1.6 0 2.9 1 3.1 2.4 1.4.3 2.3 1.4 2.3 2.7 0 .8-.3 1.5-.9 2 .4.5.6 1.1.6 1.9 0 1.6-1.2 2.8-2.9 3-.2 1.5-1.4 2.6-3 2.6-1.2 0-2.3-.6-2.9-1.6V5.8c.6-1 1.8-1.6 3.1-1.6Z' }),
      h('path', { d: 'M12 8.2c1.4.2 2.4 1.1 2.6 2.2M12 12c1 .1 1.8.7 2.1 1.5M12 15.8c.7.1 1.2.5 1.5 1' }))
    }

    function BrainPanel() {
      const [nonce, setNonce] = React.useState(0)
      const [busy, setBusy] = React.useState(false)
      const [msg, setMsg] = React.useState('')
      const src = PANEL_PATH + '?embed=1' + (nonce ? '&v=' + nonce : '')
      const rebuild = async () => {
        setBusy(true); setMsg('正在重新归拢…')
        try {
          const r = await fetch('/api/xiaolan-brain/rebuild', { method: 'POST' })
          const j = await r.json().catch(() => ({}))
          setMsg(j.ok ? '星图已刷新' : '刷新失败')
          if (j.ok) setNonce((n) => n + 1)
        } catch (e) { setMsg('刷新失败：' + String(e && e.message || e)) }
        setBusy(false)
      }
      return h('div', { className: 'xlb-root' },
        h('style', null, CSS),
        h('div', { className: 'xlb-bar' },
          h('span', { className: 'xlb-brand' }, h(BrainIcon, { size: 18 }), h('span', null, TITLE)),
          msg ? h('span', { className: 'xlb-msg' }, msg) : null,
          h('span', { className: 'xlb-grow' }),
          h('button', { type: 'button', className: 'xlb-btn', disabled: busy, title: '重新跑一遍记忆归拢', onClick: rebuild }, busy ? '归拢中…' : '重新归拢'),
          h('button', { type: 'button', className: 'xlb-btn', title: '重新加载面板', onClick: () => setNonce((n) => n + 1) }, '重新加载'),
          h('button', { type: 'button', className: 'xlb-btn', title: '在新窗口打开', onClick: () => { try { window.open(PANEL_PATH, '_blank', 'noopener') } catch { /* ignore */ } } }, '新窗口')),
        h('iframe', { key: nonce, className: 'xlb-frame', src, title: TITLE, allow: 'clipboard-write' }))
    }

    const MIND_ID = 'xiaolan-mind-panel'
    const MIND_PATH = '/xiaolan-mind'
    const MIND_LABEL = '小澜的心'
    const MIND_TITLE = '小澜的心 · 此刻'

    const CSS_MIND = CSS + `
      .xlb-root.xlm .xlb-brand svg{color:#ff8fc7}
    `

    function HeartIcon(props) {
      const size = Math.max(12, Number(props && props.size) || 18)
      return h('svg', {
        width: size, height: size, viewBox: '0 0 24 24', fill: 'none',
        stroke: 'currentColor', strokeWidth: 1.6, strokeLinecap: 'round', strokeLinejoin: 'round',
        'aria-hidden': true, style: { display: 'block' },
      },
      h('path', { d: 'M12 20.4c-4.6-2.8-8.4-5.8-8.4-9.9 0-2.4 1.8-4.1 4-4.1 1.7 0 3.1.9 4.4 2.6 1.3-1.7 2.7-2.6 4.4-2.6 2.2 0 4 1.7 4 4.1 0 4.1-3.8 7.1-8.4 9.9Z' }),
      h('path', { d: 'M8.6 9.6c.3-.9 1-1.4 1.8-1.4M15.4 9.6c-.3-.9-1-1.4-1.8-1.4' }))
    }

    function MindPanel() {
      const [nonce, setNonce] = React.useState(0)
      const src = MIND_PATH + '?embed=1' + (nonce ? '&v=' + nonce : '')
      return h('div', { className: 'xlb-root xlm' },
        h('style', null, CSS_MIND),
        h('div', { className: 'xlb-bar' },
          h('span', { className: 'xlb-brand' }, h(HeartIcon, { size: 18 }), h('span', null, MIND_TITLE)),
          h('span', { className: 'xlb-grow' }),
          h('button', { type: 'button', className: 'xlb-btn', title: '重新加载面板', onClick: () => setNonce((n) => n + 1) }, '重新加载'),
          h('button', { type: 'button', className: 'xlb-btn', title: '在新窗口打开', onClick: () => { try { window.open(MIND_PATH, '_blank', 'noopener') } catch { /* ignore */ } } }, '新窗口')),
        h('iframe', { key: nonce, className: 'xlb-frame', src, title: MIND_TITLE, allow: 'clipboard-write' }))
    }

    const NEURO_ID = 'xiaolan-neuro-panel'
    const NEURO_PATH = '/xiaolan-neuro'
    const NEURO_LABEL = '小澜的神经电'
    const NEURO_TITLE = '小澜的神经电 · LIF 脉冲网络'

    function NeuroIcon(props) {
      const size = Math.max(12, Number(props && props.size) || 18)
      return h('svg', {
        width: size, height: size, viewBox: '0 0 24 24', fill: 'none',
        stroke: 'currentColor', strokeWidth: 1.6, strokeLinecap: 'round', strokeLinejoin: 'round',
        'aria-hidden': true, style: { display: 'block' },
      },
      h('path', { d: 'M13 2.5 5.5 13.2h5.2L9.6 21.5l7.9-11h-5.3L13 2.5Z' }),
      h('path', { d: 'M3.2 9.4h2.2M18.6 15.1h2.2M17.2 5.2l1.5-1.5M5.2 19.8l1.4-1.4' }))
    }

    function NeuroPanel() {
      const [nonce, setNonce] = React.useState(0)
      const src = NEURO_PATH + '?embed=1' + (nonce ? '&v=' + nonce : '')
      return h('div', { className: 'xlb-root xlm' },
        h('style', null, CSS_MIND),
        h('div', { className: 'xlb-bar' },
          h('span', { className: 'xlb-brand' }, h(NeuroIcon, { size: 18 }), h('span', null, NEURO_TITLE)),
          h('span', { className: 'xlb-grow' }),
          h('button', { type: 'button', className: 'xlb-btn', title: '重新加载面板', onClick: () => setNonce((n) => n + 1) }, '重新加载'),
          h('button', { type: 'button', className: 'xlb-btn', title: '在新窗口打开', onClick: () => { try { window.open(NEURO_PATH, '_blank', 'noopener') } catch { /* ignore */ } } }, '新窗口')),
        h('iframe', { key: nonce, className: 'xlb-frame', src, title: NEURO_TITLE, allow: 'clipboard-write' }))
    }

    const BODY_ID = 'xiaolan-body-panel'
    const BODY_PATH = '/xiaolan-body'
    const BODY_LABEL = '小澜的身体'
    const BODY_TITLE = '小澜的身体 · 数据里的活身体'

    function BodyIcon(props) {
      const size = Math.max(12, Number(props && props.size) || 18)
      return h('svg', {
        width: size, height: size, viewBox: '0 0 24 24', fill: 'none',
        stroke: 'currentColor', strokeWidth: 1.6, strokeLinecap: 'round', strokeLinejoin: 'round',
        'aria-hidden': true, style: { display: 'block' },
      },
      h('circle', { cx: 12, cy: 6.2, r: 3.2 }),
      h('path', { d: 'M5.2 21c.4-4.6 3-7.2 6.8-7.2s6.4 2.6 6.8 7.2' }),
      h('path', { d: 'M12 13.8v3.4M9.4 15.5h5.2' }))
    }

    function BodyPanel() {
      const [nonce, setNonce] = React.useState(0)
      const src = BODY_PATH + '?embed=1' + (nonce ? '&v=' + nonce : '')
      return h('div', { className: 'xlb-root xlm' },
        h('style', null, CSS_MIND),
        h('div', { className: 'xlb-bar' },
          h('span', { className: 'xlb-brand' }, h(BodyIcon, { size: 18 }), h('span', null, BODY_TITLE)),
          h('span', { className: 'xlb-grow' }),
          h('button', { type: 'button', className: 'xlb-btn', title: '重新加载面板', onClick: () => setNonce((n) => n + 1) }, '重新加载'),
          h('button', { type: 'button', className: 'xlb-btn', title: '在新窗口打开', onClick: () => { try { window.open(BODY_PATH, '_blank', 'noopener') } catch { /* ignore */ } } }, '新窗口')),
        h('iframe', { key: nonce, className: 'xlb-frame', src, title: BODY_TITLE, allow: 'clipboard-write' }))
    }

    const OBSERVE_ID = 'xiaolan-observe-panel'
    const OBSERVE_PATH = '/xiaolan-observe'
    const OBSERVE_LABEL = '小澜 · 观察窗'
    const OBSERVE_TITLE = '小澜 · 观察窗 · 四层只读状态'

    function ObserveIcon(props) {
      const size = Math.max(12, Number(props && props.size) || 18)
      return h('svg', {
        width: size, height: size, viewBox: '0 0 24 24', fill: 'none',
        stroke: 'currentColor', strokeWidth: 1.6, strokeLinecap: 'round', strokeLinejoin: 'round',
        'aria-hidden': true, style: { display: 'block' },
      },
      h('path', { d: 'M2.6 12c2.1-4.1 5.4-6.2 9.4-6.2s7.3 2.1 9.4 6.2c-2.1 4.1-5.4 6.2-9.4 6.2s-7.3-2.1-9.4-6.2Z' }),
      h('circle', { cx: 12, cy: 12, r: 2.7 }),
      h('path', { d: 'M4.2 4.6 3 3.4M19.8 4.6 21 3.4' }))
    }

    function ObservePanel() {
      const [nonce, setNonce] = React.useState(0)
      const src = OBSERVE_PATH + '?embed=1' + (nonce ? '&v=' + nonce : '')
      return h('div', { className: 'xlb-root xlo' },
        h('style', null, CSS_MIND + `
          .xlb-root.xlo .xlb-brand svg{color:#7ed5ff}
        `),
        h('div', { className: 'xlb-bar' },
          h('span', { className: 'xlb-brand' }, h(ObserveIcon, { size: 18 }), h('span', null, OBSERVE_TITLE)),
          h('span', { className: 'xlb-grow' }),
          h('button', { type: 'button', className: 'xlb-btn', title: '重新加载只读观察窗', onClick: () => setNonce((n) => n + 1) }, '重新加载'),
          h('button', { type: 'button', className: 'xlb-btn', title: '在新窗口打开', onClick: () => { try { window.open(OBSERVE_PATH, '_blank', 'noopener') } catch { /* ignore */ } } }, '新窗口')),
        h('iframe', { key: nonce, className: 'xlb-frame', src, title: OBSERVE_TITLE, allow: 'clipboard-write' }))
    }

    return {
      inject: ['slots'],
      apply(ctx) {
        try {
          ctx.slots.inject('sidebar.panellist', () => ctx.slots.register({
            name: 'sidebar.panellist', id: PANEL_ID, order: 38, label: () => LABEL,
          }, BrainIcon))
        } catch (err) { console.warn('[dsh-xiaolan-brain] 侧栏入口注册失败:', err && err.message) }
        try {
          ctx.slots.inject('main', () => ctx.slots.register({
            name: 'main', key: PANEL_ID,
          }, BrainPanel))
        } catch (err) { console.warn('[dsh-xiaolan-brain] 主面板注册失败:', err && err.message) }
        try {
          ctx.slots.inject('sidebar.panellist', () => ctx.slots.register({
            name: 'sidebar.panellist', id: MIND_ID, order: 39, label: () => MIND_LABEL,
          }, HeartIcon))
        } catch (err) { console.warn('[dsh-xiaolan-brain] 心侧栏入口注册失败:', err && err.message) }
        try {
          ctx.slots.inject('main', () => ctx.slots.register({
            name: 'main', key: MIND_ID,
          }, MindPanel))
        } catch (err) { console.warn('[dsh-xiaolan-brain] 心主面板注册失败:', err && err.message) }
        try {
          ctx.slots.inject('sidebar.panellist', () => ctx.slots.register({
            name: 'sidebar.panellist', id: NEURO_ID, order: 41, label: () => NEURO_LABEL,
          }, NeuroIcon))
        } catch (err) { console.warn('[dsh-xiaolan-brain] 神经电侧栏入口注册失败:', err && err.message) }
        try {
          ctx.slots.inject('main', () => ctx.slots.register({
            name: 'main', key: NEURO_ID,
          }, NeuroPanel))
        } catch (err) { console.warn('[dsh-xiaolan-brain] 神经电主面板注册失败:', err && err.message) }
        try {
          ctx.slots.inject('sidebar.panellist', () => ctx.slots.register({
            name: 'sidebar.panellist', id: BODY_ID, order: 42, label: () => BODY_LABEL,
          }, BodyIcon))
        } catch (err) { console.warn('[dsh-xiaolan-brain] 身体侧栏入口注册失败:', err && err.message) }
        try {
          ctx.slots.inject('main', () => ctx.slots.register({
            name: 'main', key: BODY_ID,
          }, BodyPanel))
        } catch (err) { console.warn('[dsh-xiaolan-brain] 身体主面板注册失败:', err && err.message) }
        try {
          ctx.slots.inject('sidebar.panellist', () => ctx.slots.register({
            name: 'sidebar.panellist', id: OBSERVE_ID, order: 43, label: () => OBSERVE_LABEL,
          }, ObserveIcon))
        } catch (err) { console.warn('[dsh-xiaolan-brain] 观察窗侧栏入口注册失败:', err && err.message) }
        try {
          ctx.slots.inject('main', () => ctx.slots.register({
            name: 'main', key: OBSERVE_ID,
          }, ObservePanel))
        } catch (err) { console.warn('[dsh-xiaolan-brain] 观察窗主面板注册失败:', err && err.message) }
      },
    }
  },
})
