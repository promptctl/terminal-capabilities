import {readFileSync} from 'node:fs'
import {createSession} from 'terminal-capabilities'

const [cursor] = JSON.parse(readFileSync(0,'utf8'))
const rows = cursor.cases[0].rows
const colour = row => /12;(#[0-9a-f]{6})/i.exec(row.request)[1]
const operation = 'cursor.colour'
const scope = {target:'child',generation:1,recipient:'direct'}
const request = {operation,scope,ownership:'exclusive',saved:{scope,operation,value:colour(rows[0])}}
const {appearance} = createSession({scope,output:{kind:'tty'},observations:[
  {scope,operation,source:'measurement',kind:'support',when:'before',value:rows[1].pixels !== rows[2].pixels}]})
const preview = appearance.acquire(request)
const set = preview.next()
const initial = colour(rows[0])
const changed = colour(rows[2])
set.report('written')
preview.release()
const restore = preview.next()
restore.report('not-written')
const [receipt] = appearance.handoff()
const blocked = appearance.acquire(request).cause
const copied = appearance.resolved({...receipt})
const stillBlocked = appearance.acquire(request).cause
const repaired = receipt.savedValue
const resolved = appearance.resolved(receipt)
const again = appearance.acquire(request)
again.release()
console.log(JSON.stringify({initial,changed,set:set.kind,restore:restore.kind,expected:restore.savedValue,
  receipt,blocked,copied,stillBlocked,repaired,resolved,again:again.kind,
  repeated:appearance.resolved(receipt),remaining:appearance.handoff()}))
