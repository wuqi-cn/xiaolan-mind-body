#!/usr/bin/env node
/**
 * 校验 xiaolan.state.v1 状态文档。
 *
 *   node tools/validate-state.mjs fixtures/state.valid.json fixtures/state.invalid.json
 *   node tools/validate-state.mjs --build C:\path\to\memory-root   # 只读组装并校验后打印
 *
 * 退出码：0 全部通过；1 有文档被拒收；2 用法错误。
 * 只读取传入的文件 / 状态根，不写任何东西、不访问网络。
 */
import { readFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join, resolve } from 'node:path'
import { buildState, validateState, STATE_SCHEMA } from '../dsh-xiaolan-brain/state.js'

function printResult(label, result) {
  if (result.ok) {
    console.log(`PASS  ${label}  (${result.warnings.length} warning${result.warnings.length === 1 ? '' : 's'})`)
  } else {
    console.log(`FAIL  ${label}  (${result.errors.length} error${result.errors.length === 1 ? '' : 's'})`)
  }
  for (const w of result.warnings) console.log(`  warning: ${w.code} ${w.target}`)
  for (const e of result.errors) console.log(`  error: ${e}`)
}

const args = process.argv.slice(2)
if (args[0] === '--build') {
  const root = resolve(args[1] || process.env.XIAOLAN_HOME || join(homedir(), '.dsh-fish', 'memory'))
  const result = validateState(buildState(root))
  if (result.ok) {
    console.log(JSON.stringify(result.value, null, 2))
  } else {
    console.error(`state built from the given root failed ${STATE_SCHEMA} validation:`)
    for (const e of result.errors) console.error(`  error: ${e}`)
  }
  process.exit(result.ok ? 0 : 1)
}

if (!args.length) {
  console.error(`usage: node tools/validate-state.mjs <state.json> [...]`)
  console.error(`       node tools/validate-state.mjs --build [state-root]`)
  console.error(`validates ${STATE_SCHEMA} documents read-only`)
  process.exit(2)
}

let failed = 0
for (const file of args) {
  const full = resolve(file)
  let doc
  try {
    doc = JSON.parse(readFileSync(full, 'utf8'))
  } catch (err) {
    failed++
    console.log(`FAIL  ${file}`)
    console.log(`  error: cannot read or parse JSON (${err && err.code ? err.code : 'invalid JSON'})`)
    continue
  }
  const result = validateState(doc)
  printResult(file, result)
  if (!result.ok) failed++
}
console.log(`\n${args.length - failed}/${args.length} document(s) passed ${STATE_SCHEMA}.`)
process.exit(failed ? 1 : 0)
