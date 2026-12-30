// STUB D9.2 · promptctl-multi-client-b9b.a4b · chooseDelivery
// F49/F70 · C8.md. Derive Client inputs from detectDelivery. planAudience owns
// common eligibility. A set of private successes does not establish a broadcast.
import type {Transmission} from './audience.js'
import type {Destination} from './layers.js'
import type {Reasons} from './evidence.js'

// [LAW:single-enforcer] D9.1 supplies detectDelivery(destination, request.operation).
// Use delivery.client(channel) as the input to planAudience. It retains native and
// wrapped candidates. Reuse measureFrame and measureEnvelope from audience.ts for counts.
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
