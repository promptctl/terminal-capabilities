// STUB D9.2 · promptctl-multi-client-b9b.a4b · chooseDelivery
// F49/F70 · C8.md. Derive Client inputs from detectDelivery. planAudience owns
// common eligibility. A set of private successes does not establish a broadcast.
import type {Transmission} from './audience.js'
import type {Destination} from './layers.stub.js'
import type {Reasons} from './evidence.js'
import type {Forwarder} from './routes.js'

// [LAW:single-enforcer] Extract measureEnvelope inside audience.ts from its forwarding
// loop. Keep FrameSize with that helper. D10.2 and D13.2 supply framing counts only.
// Apply wrappers inside out, checking each hop. Keep gate policy in audience.ts.
export type FrameSize = Readonly<{bytes: number; escapes: number; containsST: boolean}>
export type MeasureEnvelope = (frame: FrameSize, hops: readonly (Forwarder | 'unknown')[]) => Readonly<{
  steps: readonly Readonly<{at: number; bytes: number; limit: number}>[]
  outcome: 'fits' | 'too-large' | 'nested-terminator' | 'unknown'
  reasons: Reasons<string>
}>

export type Recipient = Readonly<{
  destination: Destination
  channel: 'paired' | 'unpaired' | 'unknown'
  privateWriter?: number
}>
export type Audience = Readonly<{members: readonly Recipient[]; complete: boolean}>
type Encoding = 'native' | 'wrapped' | 'text'
export type ChooseDelivery = (request: Transmission, audience: Audience) => Readonly<{
  reasons: Reasons<string>
  action: Readonly<
    | {kind: 'common'; encoding: Encoding}
    | {kind: 'private'; writes: readonly Readonly<{index: number; encoding: Encoding}>[]}
    | {kind: 'decline'}
  >
}>
// Keep indexes local to the caller. Explanations omit private identifiers. Check mixed
// routes, blocked formatters, incomplete membership and multiple possible responders.
