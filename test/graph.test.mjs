import assert from 'node:assert/strict'
import test from 'node:test'
import {dependencies} from '../scripts/graph.mjs'

test('shipped imports are local, static and inert', () => {
  assert.deepEqual(dependencies("export {check} from './links.js'"), ['links.js'])
  for (const source of [
    "import 'node:fs'", "export * from 'os'", "function f(){return import('node:os')}",
    "function f(){return require('tty')}", 'const x = {name: navigator.userAgent}',
    'export const x = [{[process.env.TERM]: true}]', 'const x = document', 'globalThis.x = location', 'setTimeout(f)', 'class C { static { f() } }'
  ]) assert.throws(() => dependencies(source), assert.AssertionError, source)
})
