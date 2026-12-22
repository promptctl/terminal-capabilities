import {detectGeometry, type Geometry, type GeometryWriter} from './geometry.js'
import {calibrateWidth, type CalibratedWidth, type WidthContext, type WidthSample} from './width.js'
import {planText} from './text.js'
import type {Capture} from './evidence.js'

type Resize = (event: 'resize', listener: () => void) => unknown
type Writer = GeometryWriter & {on?: Resize; off?: Resize}
export type LayoutProfile = Readonly<{
  context?: WidthContext
  samples?: readonly WidthSample[]
  text?: Capture
}>
export type Layout = Readonly<{
  geometry: Geometry
  width: CalibratedWidth | undefined
  planText: ((sample: string, critical?: {ascii: string}) => ReturnType<typeof planText>) | undefined
}>

function readLayout(geometry: Geometry, profile: LayoutProfile, previous?: CalibratedWidth) {
  const {context, samples, text} = profile
  if (samples && !context) throw new TypeError('Width samples need a provider context')
  const width = context && (samples ? calibrateWidth(geometry, context, samples)
    : previous?.appliesTo(geometry, context) ? previous : undefined)
  const plan = text && ((sample: string, critical?: {ascii: string}) => planText(text, sample, critical))
  return {context, view: Object.freeze({geometry, width, planText: plan})}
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
  let current = read()
  let closed = false
  // [LAW:no-ambient-temporal-coupling] An A → B → A resize also retires A's pending work.
  function publish(expected: Layout, next: typeof current) {
    if (closed || current.view !== expected) return false
    current = next
    const errors = []
    for (const listener of [...listeners]) {
      if (closed || current !== next) break
      if (!listeners.has(listener)) continue
      try { listener(next.view) } catch (error) { errors.push(error) }
    }
    if (errors.length) throw new AggregateError(errors, 'Layout listener failed')
    return true
  }
  function refresh() {
    return !closed && publish(current.view, read(current.view.width))
  }
  function calibrate(expected: Layout, samples: readonly WidthSample[]) {
    const {context, view} = current
    if (closed || expected !== view || !context) return false
    const width = calibrateWidth(view.geometry, context, samples)
    return publish(expected, {context, view: Object.freeze({...view, width})})
  }
  function subscribe(listener: Listener) {
    if (closed) throw new Error('Layout is closed')
    const subscription: Listener = view => listener(view)
    listeners.add(subscription)
    return () => { listeners.delete(subscription) }
  }
  if (writer?.on && writer.off) writer.on('resize', refresh)
  function close() {
    if (closed) return
    closed = true
    listeners.clear()
    if (writer?.on && writer.off) writer.off('resize', refresh)
  }
  return Object.freeze({get current(): Layout { return current.view }, refresh, calibrate, subscribe, close})
}

export type LiveLayout = ReturnType<typeof watchLayout>
