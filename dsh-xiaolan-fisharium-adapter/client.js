/**
 * 小澜心脑 → Fisharium 的只读适配器（Client 半边）。
 * 等 window.Fisharium 出现后注册 external.xiaolan.mind 适配器（fisharium.state.v2）；
 * read() 只向本机同源的 /api/xiaolan-fisharium/state 发 GET（Host 半边只读四个状态文件）。
 * 不写核心状态、不接通话/麦克风/摄像头；卸载时 cleanup 注销。
 */
window.__ModuleLoader__.load({
  id: 'dsh-xiaolan-fisharium-adapter',
  factory() {
    const ADAPTER = {
      id: 'external.xiaolan.mind',
      label: '小澜心脑 · 只读',
      capability: 'fisharium.state.v2',
    }
    const STATE_URL = '/api/xiaolan-fisharium/state'

    return {
      apply(ctx) {
        let unregister = null
        let timer = null
        let stopped = false
        let tries = 0

        const onReady = () => {
          if (stopped) return
          const f = window.Fisharium
          if (!f || typeof f.registerAdapter !== 'function') {
            tries += 1
            if (tries <= 60) timer = setTimeout(onReady, 1000) // 最多等 60 秒；卸载/停止会清掉
            return
          }
          try {
            unregister = f.registerAdapter({
              ...ADAPTER,
              read: async () => {
                const r = await fetch(STATE_URL, { credentials: 'same-origin', cache: 'no-store' })
                if (!r.ok) throw new Error('xiaolan-fisharium-state ' + r.status)
                return r.json()
              },
            })
          } catch (err) {
            console.warn('[xiaolan-fisharium-adapter] 注册适配器失败:', err && err.message)
          }
        }

        ctx.effect(() => {
          onReady()
          return () => {
            stopped = true
            if (timer) { clearTimeout(timer); timer = null }
            if (typeof unregister === 'function') {
              try { unregister() } catch { /* ignore */ }
            }
            unregister = null
          }
        })
      },
    }
  },
})
