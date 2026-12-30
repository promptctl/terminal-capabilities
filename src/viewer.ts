import type {Connection, TerminalView} from './connection.js'
import {textDecision} from './decision.js'
import {copyScope, reason, sameScope, type Reasons, type Scope} from './evidence.js'
import {selectGeometry} from './geometry.js'
import {detectGraphics, type Graphics, type GraphicsObservation, type ImageOperation} from './graphics.js'
import {selectTransfer, type ImageCandidate} from './image-transfer.js'

export type Tile = Readonly<{row: number; column: number; columns: number; rows: number}>
type Placement = Readonly<{kind: 'place' | 'repaint'; bounds: Tile; index: number}>
type Otherwise = Readonly<{kind: 'text' | 'skip'}>
export const placementGraphics = 'placementGraphics'
export type PreviewPlan = Readonly<{
  scope: Scope
  transfer: ReturnType<typeof selectTransfer>
  action: Placement | Otherwise
  reasons: Reasons<string>
  current(): boolean
  [placementGraphics](): Readonly<{graphics: Graphics; owns(): boolean}> | undefined
}>
export type PreviewRemoval = Readonly<{
  kind: 'remove'
  scope: Scope
  operation: 'image.kitty.delete'
  current(): boolean
} | {kind: 'skip'; reasons: Reasons<string>}>

function grid({session, geometry}: TerminalView) {
  if (session.status !== 'attached') return
  const {path} = session.input
  if (path === 'direct' ||
      geometry.target === 'widget' && geometry.recipient && geometry.recipient === session.input.scope?.recipient) {
    return geometry.cells.value
  }
  // [LAW:domain-language] An inner writer's dimensions do not describe a passed-through placement.
  if (typeof path === 'object' && 'hops' in path && path.end === 'display') {
    return selectGeometry(session,'client',{responder:path.hops.length}).cells.value
  }
  return undefined
}

// [LAW:effects-at-boundaries] Reposition the whole tile. A different extent needs freshly encoded frames.
function fit({row,column,rows,columns}: Tile, size: ReturnType<typeof grid>) {
  if (![row,column,rows,columns].every(n => Number.isSafeInteger(n) && n > 0)) throw new TypeError('Invalid tile extent')
  if (!size || columns > size.columns || rows > size.rows) return
  return Object.freeze({columns,rows,row:Math.min(row,size.rows-rows+1),column:Math.min(column,size.columns-columns+1)})
}

function why(rule: string): Reasons<string> {
  return Object.freeze([reason(rule)])
}

function sameDisplay({session}: TerminalView, scope: Scope, attachment: symbol) {
  return session.status === 'attached' && session.attachmentId === attachment &&
    session.input.scope !== undefined && sameScope(session.input.scope,scope)
}

// [LAW:effects-at-boundaries] The host retains its image identifier, writes bytes, and reports completed effects.
export function createViewer(connection: Connection) {
  type Job = {plan: PreviewPlan; observation: GraphicsObservation; attachment: symbol; family: ImageOperation | 'kitty' | undefined}
  let next: Job | undefined
  let owned: Job | undefined
  let cleanup: PreviewRemoval | undefined
  let writing: {candidate: PreviewPlan | PreviewRemoval; job: Job} | undefined
  let closed = false
  let revision = 0
  // [LAW:no-ambient-temporal-coupling] A host scroll can invalidate placement without changing the grid.
  const detach = connection.subscribe({
    select: () => ({status:'available',result:undefined,reasons:why('viewer.viewport')}),
    equal: () => false,
  }, () => { revision++ })

  function plan(observed: GraphicsObservation, candidates: readonly ImageCandidate[], target: Tile): PreviewPlan {
    const view = connection.current()
    const intended = revision
    const {session} = view
    const {attachmentId, input, observationSequence} = session
    const scope = copyScope(input.scope ?? observed.scope)
    const size = grid(view)
    const bounds = fit(target,size)
    const graphics = detectGraphics(session,observed)
    const local = owned && sameDisplay(view,owned.plan.scope,owned.attachment) ? owned : undefined
    const transfer = selectTransfer(input,graphics,bounds && !closed ? candidates : [])
    const answer = transfer.plan.action
    const family = answer.kind === 'preview' ? answer.operation.startsWith('image.kitty.') ? 'kitty' : answer.operation : undefined
    let action: PreviewPlan['action']
    let reasons: Reasons<string>
    if (!closed && answer.kind === 'preview' && bounds && (!local || local.family === family)) {
      action = {kind:local ? 'repaint' : 'place',bounds,index:answer.index}
      reasons = transfer.plan.choices[answer.index]!.transfer.reasons
    } else {
      const text = textDecision(input).advice.action
      action = {kind:closed || session.status !== 'attached' || text.kind === 'reroute' ? 'skip' : 'text'}
      reasons = why(closed ? 'viewer.closed' : session.status !== 'attached' ? 'viewer.inactive' :
        text.kind === 'reroute' ? text.cause : !size ? 'viewer.grid-unknown' : !bounds ? 'viewer.tile-too-large' :
        answer.kind !== 'preview' ? answer.cause : 'viewer.remove-before-switching')
    }

    function current() {
      if (closed || revision !== intended || next?.plan !== result) return false
      const fresh = connection.current()
      const freshSize = grid(fresh)
      return fresh.session.status === 'attached' && fresh.session.attachmentId === attachmentId &&
        fresh.session.input === input && fresh.session.observationSequence === observationSequence &&
        fresh.layout === view.layout && size?.columns === freshSize?.columns && size?.rows === freshSize?.rows
    }
    function binding(this: PreviewPlan) {
      if (this !== result || !current()) return
      return Object.freeze({graphics,owns:() => current() && owned?.plan === result && !writing})
    }
    const result = {scope,transfer,action:Object.freeze(action),reasons,current,[placementGraphics]:binding}
    Object.defineProperty(result,placementGraphics,{enumerable:false})
    Object.freeze(result)
    next = {plan:result,attachment:attachmentId,
      observation:{scope:graphics.scope,trials:graphics.evidence.trials},family}
    return result
  }

  function commit(candidate: PreviewPlan | PreviewRemoval) {
    const view = connection.current()
    if (writing && sameDisplay(view,writing.job.plan.scope,writing.job.attachment)) return false
    if ('action' in candidate) {
      if (!next || owned === next || candidate !== next.plan || !('bounds' in candidate.action) || !candidate.current()) return false
      writing = {candidate,job:next}
    } else {
      if (!owned || candidate.kind !== 'remove' || candidate !== cleanup || !candidate.current()) return false
      writing = {candidate,job:owned}
    }
    return true
  }

  function cancel(candidate: PreviewPlan | PreviewRemoval) {
    if (writing?.candidate !== candidate) return false
    writing = undefined
    return true
  }

  // [LAW:domain-language] A completed write still belongs to its display after a resize.
  function complete(candidate: PreviewPlan | PreviewRemoval) {
    const job = writing?.job
    if (!job || !cancel(candidate)) return
    if (sameDisplay(connection.current(),job.plan.scope,job.attachment)) return job
    return undefined
  }

  function placed(candidate: PreviewPlan) {
    const done = complete(candidate)
    if (!done) return false
    if (next !== done) revision++
    owned = done
    cleanup = undefined
    return true
  }

  function remove(): PreviewRemoval {
    const placement = owned
    if (!placement || closed) return Object.freeze({kind:'skip',reasons:why(closed ? 'viewer.closed' : 'viewer.no-placement')})
    const {plan:{scope}, attachment, observation, family} = placement
    const view = connection.current()
    if (!sameDisplay(view,scope,attachment)) return Object.freeze({kind:'skip',reasons:why('viewer.retired-placement')})
    if (family !== 'kitty') return Object.freeze({kind:'skip',reasons:why('viewer.cleanup-unknown')})

    const operation = 'image.kitty.delete'
    function allow(current: TerminalView) {
      // Planning publishes a fresh scoped observation without changing ownership of a painted tile.
      const recent = next && next.attachment === attachment && sameScope(next.observation.scope,scope) ?
        next.observation : observation
      return detectGraphics(current.session,recent).check(operation)
    }
    const deletion = allow(view)
    if (!deletion.usable) return Object.freeze({kind:'skip',reasons:deletion.reasons})
    function current() {
      if (closed || cleanup !== result || placement !== owned) return false
      const now = connection.current()
      return sameDisplay(now,scope,attachment) && allow(now).usable
    }
    const result = Object.freeze({kind:'remove',scope,operation,current} as const)
    cleanup = result
    return result
  }

  function removed(receipt: PreviewRemoval) {
    if (receipt.kind !== 'remove' || !complete(receipt)) return false
    owned = next = cleanup = undefined
    return true
  }

  /** Reports an externally cleared tile, such as an erase of the host's own widget. */
  function cleared(candidate: PreviewPlan) {
    if (closed || writing || owned?.plan !== candidate ||
        !sameDisplay(connection.current(),candidate.scope,owned.attachment)) return false
    owned = next = cleanup = undefined
    return true
  }

  function close() {
    if (closed) return
    closed = true
    owned = next = cleanup = undefined
    writing = undefined
    detach()
  }

  return Object.freeze({plan,commit,cancel,placed,remove,removed,cleared,close})
}

export type CreateViewer = typeof createViewer
