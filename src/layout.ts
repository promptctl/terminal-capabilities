import {detectGeometry, type Geometry, type GeometryWriter} from './geometry.js'
import {calibrateWidth, type CalibratedWidth, type WidthContext, type WidthSample} from './width.js'
import {rendererPlan, type TextRenderer} from './renderer.js'
import type {Capture} from './evidence.js'

type Resize = (event: 'resize', listener: () => void) => unknown
type Writer = GeometryWriter & {on?: Resize; off?: Resize}
export type LayoutProfile = Readonly<{
  context?: WidthContext
  samples?: readonly WidthSample[]
  text?: Capture
  renderer?: TextRenderer
}>
export type Layout = Readonly<{
  geometry: Geometry
  width: CalibratedWidth | undefined
  planText: ReturnType<typeof rendererPlan>
}>

function readLayout(geometry: Geometry, profile: LayoutProfile, previous?: CalibratedWidth) {
  const {context, samples, text} = profile
  if (samples && !context) throw new TypeError('Width samples need a provider context')
  const width = context && (samples ? calibrateWidth(geometry, context, samples)
    : previous?.appliesTo(geometry, context) ? previous : undefined)
  const plan = rendererPlan(geometry, context, text, profile.renderer)
  // Retain provider revisions even when the first measurement is still pending.
  const basis = width ?? (context && calibrateWidth(geometry, context, []))
  return {context, basis, view: Object.freeze({geometry, width, planText: plan})}
}

// [LAW:effects-at-boundaries] Only the live Node path borrows a listener. A framework owns its event source.
export function watchLayout(source: Writer | (() => Geometry), profile: (grid: Geometry) => LayoutProfile = () => ({})) {
  const writer = typeof source === 'function' ? undefined : source
  function read(previous?: CalibratedWidth) {
    const geometry = typeof source === 'function' ? source() : detectGeometry(source)
    return readLayout(geometry, profile(geometry), previous)
  }
  type Listener = (view: Layout) => void
  const listeners = new Set<Listener>()
  let revision = 0
  let current: ReturnType<typeof read> & {revision: number}
  let closed = false
  // [LAW:no-ambient-temporal-coupling] An A → B → A resize also retires A's pending work.
  function publish(expected: number, next: ReturnType<typeof read>) {
    if (closed || revision !== expected) return false
    current = {...next, revision: ++revision}
    const errors = []
    for (const listener of [...listeners]) {
      if (closed || current.view !== next.view || current.revision !== revision) break
      if (!listeners.has(listener)) continue
      try { listener(next.view) } catch (error) { errors.push(error) }
    }
    if (errors.length) throw new AggregateError(errors, 'Layout listener failed')
    return true
  }
  function refresh() {
    if (closed) return false
    // The reader can synchronously complete an older request or trigger another resize.
    const request = ++revision
    const next = read(current?.view.width)
    return publish(request, next)
  }
  function calibrate(expected: Layout, samples: readonly WidthSample[]) {
    const {context, basis, view, revision: request} = current
    if (closed || request !== revision || expected !== view || !context || !basis?.appliesTo(view.geometry, context)) return false
    const width = calibrateWidth(view.geometry, context, samples)
    if (!basis.appliesTo(view.geometry, context)) return false
    return publish(request, {context, basis: width, view: Object.freeze({...view, width})})
  }
  function subscribe(listener: Listener) {
    if (closed) throw new Error('Layout is closed')
    const subscription: Listener = view => listener(view)
    listeners.add(subscription)
    return () => { listeners.delete(subscription) }
  }
  function close() {
    if (closed) return
    closed = true
    listeners.clear()
    if (writer?.on && writer.off) writer.off('resize', refresh)
  }
  try {
    if (writer?.on && writer.off) writer.on('resize', refresh)
    refresh()
  } catch (error) {
    close()
    throw error
  }
  function isCurrent(view: Layout) {
    const {basis, context} = current
    if (closed || current.view !== view) return false
    if (basis && context && !basis.appliesTo(view.geometry, context)) return false
    return !closed && current.view === view && current.revision === revision
  }
  return Object.freeze({get current(): Layout { return current.view }, isCurrent, refresh, calibrate, subscribe, close})
}

export type LiveLayout = ReturnType<typeof watchLayout>
