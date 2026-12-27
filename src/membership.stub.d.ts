// STUB D9.3 · promptctl-multi-client-b9b.20z · watchAudience
// W3 · C8.md E66/E79. The host enumerates members and reports settings changes.
// [LAW:no-ambient-temporal-coupling] Change the affected attachment generation before
// dispatching further input, even on a same-grid replacement. Keep unrelated sessions live.
import type {Connection} from './connection.stub.js'
import type {Audience, ChooseDelivery, Recipient} from './delivery.stub.js'
import type {Transmission} from './audience.js'
import type {Scope} from './evidence.js'

type Member = Readonly<{scope: Scope; recipient: Recipient; connection: Connection}>
export type Membership = Readonly<{members: readonly Member[]; complete: Audience['complete']}>
export type WatchAudience = (initial: Membership) => Readonly<{
  update(next: Membership): void
  choose: (request: Transmission) => ReturnType<ChooseDelivery>
  subscribe(notify: () => void): () => void
  close(): void
}>
// Compare both physical outputs, old callback and successor input during a gated query.
// On detach or a changed relay withdraw affected keyboard, screen and link answers.
// Withhold membership once. Never infer that all clients are known from a pane size.
