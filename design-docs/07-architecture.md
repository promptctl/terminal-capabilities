# Preliminary architecture

The [foundational comparisons](11-foundations.md) test this architecture against actual outcomes. Carry the observer, operation, recipient and period of validity with each fact. Keep evidence available before a write distinct from the subsequent observations that can explain its outcome. A browser provider can be the relevant participant even when the process has no terminal.

## What survives a new API

The project owns a [question register](../research/questions.md), [methods and instruments](../research/README.md), retained records and [findings](../research/findings.md). The boundaries between them allow a new instrument to repeat an old study and a new reader to challenge an old conclusion. We can replace the consumer without changing any of these inputs.

```text
question revision + method revision
                ↓
        independent instrument → retained run + provenance
                                        ↓
                     review and interpretation ← counterexamples
                                        ↓
                                scoped finding
                          ↙                      ↘
              comparison report           catalogue rule
                                              ↓
                       live observations → evaluator ← caller policy
                                              ↓
                                      library advice
```

**Preserve the distinctions.** A retained run records what happened under specified conditions. A finding cites runs or sources and limits the inference. A catalogue rule declares the subjects, builds and conditions where a consumer applies that finding. A live observation is private to the caller. It does not become a research record automatically. A recommendation combines those inputs with intent and failure cost.

**Example.** F01 supports the claim that an unattached tmux 3.8a pane can answer OSC 11 under the tested settings. A comparison report can show the two replies. A future library can use the finding to avoid attributing a pane sample to all clients. Neither consumer can infer the background of an unknown display. A different result on a later build adds evidence to review, without modifying E01 or E02.

**Independence test.** Remove the runtime package. A reader must still be able to locate the question, examine the procedure, replay the records and publish a narrower finding. In the opposite direction, a browser consumer should need only the applicable facts and their references. It never imports the recorder, runs research procedures or bundles the raw corpus. A finding withdrawn after review must be traceable to every rule that used it.

## One possible library

Two callers should get the same explanation from the same evidence. A CLI needs an answer before its first write. A renderer can keep working while better evidence arrives. **Make the result a pure function of a target, observations, the fact catalogue and policy.** A session owns the changing inputs to that function.

The installed package implements the passive writer example below. The later session and probe examples remain proposals. See the [package guide](../README.md) for the current contract. The examples use the same vocabulary as the [policy](06-policy.md) and [probe lifecycle](04-queries.md).

## Start with the calls

### One linked diagnostic on stderr

```ts
import { check } from 'terminal-capabilities'

// [LAW:effects-at-boundaries] The application supplies its actual destination.
const link = check('hyperlink', {output: process.stderr, env: process.env})
const text = link.action.kind === 'use' ? linkedLabel : labelWithUrl
process.stderr.write(text)
```

Here `linkedLabel` and `labelWithUrl` are already formatted by the caller. The linked form includes a readable destination as well. For a shared machine sink, inspect `link.action.text` and reroute the diagnostic before writing. `check` performs no terminal I/O, installs no listeners and reads no process globals. Its default intent is automatic human output. The structural descriptor accepts a Node stream. The evaluator snapshots only the relevant properties. For an explicit browser surface, use a host declaration. A caller can inspect `link.reasons` without invoking detection again.

### An interactive renderer behind two layers

```ts
import { createSession } from 'terminal-capabilities'

// [LAW:no-ambient-temporal-coupling] This connection belongs to one live input owner.
const session = createSession({
  output: host.output,
  env: host.env,
  connection: host.connection,
  path: [
    {kind: 'tmux', passthrough: 'off'},
    {kind: 'screen'},
    {kind: 'display', product: 'kitty'}
  ]
})

try {
  const first = session.snapshot()
  host.render(first.check('hyperlink'), first.check('paste.mode'))

  const update = await session.probe(['identity', 'paste.mode'], {
    timeoutMs: 200, signal: host.signal
  })
  host.report(update.outcomes)
  const next = update.snapshot
  const choice = next.check('hyperlink').action
  if (choice.kind === 'use') {
    host.writeLink(choice.encoding, choice.route)
  } else {
    host.writePlainUrl()
  }
  host.render(next.check('hyperlink'), next.check('paste.mode'))
} finally {
  session.close()
}
```

The caller supplied the order because it knows the topology. The queries target the adjacent pane. An XTVERSION reply identifying tmux and a 2004 reset report refine pane knowledge. They do not prove OSC 8 survives Screen. With the evidence above, the renderer falls back. Disabling opaque passthrough alone does not disprove a native tmux route. A confirmed native route for each hop could change the result without changing the renderer. The renderer owns enabling paste and undoing it.

The snapshot is immutable. A CLI can discard it immediately. A framework can subscribe through its own loop, share a session with another library, or pass a snapshot into a pure render pass. A server creates a separate session per remote terminal client. For an application that already parses terminal replies, an adapter supplies the same scoped observations without a second parser or listener on stdin.

## Boundaries and data flow

```text
 For every check
   output + environment + host facts + replies so far
                         ↓
               snapshot of observations
                         ↓
       versioned facts → evaluate operations and routes
                         ├── unresolved claims → possible queries
                         ↓
   intent + failure costs → recommendation + reasons → caller

 Only when the application requests a probe
   requested queries → session coordinator ↔ host's input owner and writer
                              ↓
                  outcomes + new observations → next snapshot
```

| Responsibility | Owns | Must remain independent of |
| --- | --- | --- |
| Observation adapters | Parse supplied environment, OS facts, terminal descriptions, declared path and control replies into scoped facts. | Policy, writing to a terminal, application conventions outside the adapter |
| Catalogue | Operation and encoding definitions, predicate data, sources, version parsers, query vocabulary and known exceptions. | Process state, I/O and user preferences |
| Evaluator | Match observations to facts, compose paths and expose alternatives, contradictions and missing prerequisites. | Timers, lifecycle, producing output strings |
| Policy | Reconcile input intent and failure cost, choose a usable candidate or fallback, name the deciding rule. | Reading environment or probing a second time |
| Session | Own target generation, request ledger, subscriptions, deadlines and immutable snapshots. Coordinate the caller-provided connection. | Owning OS raw mode, assuming stdin, interactive rendering |
| Development tools | Generate effect bytes, apply and restore state, record transcripts and inspect outcomes in disposable fixtures. | Runtime imports by the package |

The dependency direction is inward. Adapters and the coordinator use the evaluator. The evaluator never calls an adapter to fill a gap. A plan describes the missing observations. The caller decides whether to execute it. A newly arrived reply produces a new snapshot and a new evaluation. No hidden retry loop.

## Shape of a result

A finding has a **subject** (target, generation, hop or client), a **claim** (operation, encoding and property), and **evidence** (source and observation). Facts about a name, a supported operation, its current mode and the observed effect are different claims. This prevents a device name from winning a vote against a direct mode result.

The following small declaration tests the two calls above. It intentionally shows just two operations and the query surface they require. Product facts and custom transports can grow without a boolean per feature. Public names are provisional.

```ts
type Operation = 'hyperlink' | 'paste.mode'
type Query = 'identity' | 'paste.mode'
type Reason = {readonly rule: string; readonly evidence: readonly [string, ...string[]]}
type Reasons = readonly [Reason, ...Reason[]]
type Step =
  | {kind: 'native'; at: number}
  | {kind: 'translate'; at: number; into: string}
  | {kind: 'wrap'; at: number; format: 'tmux' | 'screen'}
type Route = readonly [Step, ...Step[]]

// [LAW:types-are-the-program] Only a usable candidate carries a usable route.
type Fallback = {kind: 'fallback'; cause: 'intent' | 'unavailable' | 'uncertain' | 'blocked'}
type Assessment<E extends string> =
  | {support: 'supported'; action: {kind: 'use'; encoding: E; route: Route} | Fallback}
  | {support: 'unknown'; action: {kind: 'use'; encoding: E; route: Route; forced: true} | Fallback}
  | {support: 'conflict' | 'unsupported'; action: Fallback}
type Advice<K extends Operation> = Readonly<{operation: K; reasons: Reasons} &
  (K extends 'paste.mode'
    ? Assessment<'dec2004'> & {mode: 'set' | 'reset' | 'permanent-set' | 'permanent-reset' | 'unknown'}
    : Assessment<'osc8'>)>

type Target = {
  output: {readonly isTTY?: boolean}
  env: Readonly<Record<string, string | undefined>>
  intent?: {kind: 'machine'} | {kind: 'human'; links: 'auto' | 'always' | 'never'}
  path?: readonly Hop[]
  declarations?: readonly {operation: Operation; at: number; supported: boolean; source: string}[]
}
type Hop =
  | {kind: 'tmux'; passthrough: 'on' | 'off' | 'all' | 'unknown'}
  | {kind: 'screen'}
  | {kind: 'display'; product: string}
type Snapshot = {
  readonly generation: number
  check<K extends Operation>(operation: K): Advice<K>
}
type Outcome =
  | {query: Query; kind: 'reply'; evidenceId: string}
  | {query: Query; kind: 'skipped' | 'timeout' | 'cancelled' | 'failed'; reason: string}

// [LAW:single-enforcer] One owner offers complete frames and retains unclaimed input.
type Connection = {
  claim(accept: (frame: Uint8Array) => boolean): () => void
  write(bytes: Uint8Array, signal: AbortSignal): Promise<void>
  now(): number
  schedule(deadline: number, expire: () => void): () => void
}
type Session = {
  snapshot(): Snapshot
  probe(queries: readonly Query[], options: {timeoutMs: number; signal: AbortSignal}):
    Promise<{snapshot: Snapshot; outcomes: readonly Outcome[]}>
  close(): void
}
declare function check<K extends Operation>(operation: K, target: Target): Advice<K>
declare function createSession(target: Target & {connection: Connection}): Session
```

The sketch leaves runtime invariants to the boundary parser. Reject an unusable route, a stale generation, a mode report for the wrong subject or a display placed before a layer. A declaration's `at` indexes the supplied application-to-display path starting at zero. Preserve partially known paths with explicit unknown spans. In the full model use operation-specific payloads for grids, colours and bitmasks. Expose candidate-level evidence and a lookup for the reason IDs in the detailed view. A compact convenience result should carry the deciding reasons even without that lookup.

**Connection contract.** The host offers only complete candidate control frames, outside paste, in order. False leaves the frame with the host. The returned function unregisters the claim. A byte-stream adapter implements the same contract with a bounded incremental framer. The host controls raw mode, flushing and restoration. `now` is monotonic. The production scheduler must also provide cancellable timers for deterministic tests. The session must be able to settle on deadline even when a writer never resolves. Report partial delivery and retire the affected exchange.

## How facts and rules work

Use stable operation keys independent of encodings. A notification might have several encodings, while an underlying sequence can collide with progress. The evidence record needs enough structure to reproduce a decision without retaining terminal contents.

| Record | Minimum information | Example |
| --- | --- | --- |
| Observation | Stable ID, target, generation, subject, typed value, method, source, freshness and scope | Adjacent responder returned status 2 for mode 2004 during exchange 7. |
| Catalogue rule | Stable ID, operation, encoding, subject match, version predicate, required settings, effect or limitation, finding reference, source locator and evidence type | [tmux 3.4 source](03-paths-and-versions.md) defines a hyperlink feature. Client support remains a separate predicate. |
| Candidate | Operation, encoding, requirements, route per client, return path if required, risks and contrary evidence | A native OSC 8 consumer must re-emit a link for the outer client. |
| Assessment | Support, current state or value when applicable, unknowns, route status, applicable and rejected reasons | Pane understands paste mode but reports it reset. |
| Recommendation | Use one encoding with a route, or fallback with cause, policy rule and deciding evidence | User disabled colour. Report inferred RGB independently. |

**Derivation.** Parse once at the boundary. Reject invalid versions as version evidence while preserving bounded unknown tokens. Match product and version using a family-specific comparator. Evaluate the operation's possible encodings in stable order. Walk each client path from the application out. A native handler may finish the operation or emit a transformed request that needs its own outer evaluation. For opaque forwarding, record the wrapping step and keep evaluating the payload. Check the return path separately. Record the first blocking hop and retain alternative routes. Choose among eligible candidates by semantics and failure cost, then by stable preference. The same records produce the terse answer and detailed explanation.

**One worked derivation.** Target stderr is a human PTY. The app asks about OSC 8. A tmux pane has an explicit native hyperlink feature and the client behind it is known to accept the link. No opaque route is needed. Return use, OSC 8, the native steps and both sources. Replace the client's feature record with an unknown profile. The evidence for the pane is unchanged, but end-to-end use now falls back with “client re-emission unknown”. If the caller explicitly requests plain output, the cause becomes intent while the path assessment is preserved. No product-specific condition is needed at the call site.

## State, extension and packaging

* **Lifetimes.** Keep static facts immutable by catalogue revision. Snapshot descriptors and environment at creation. Scope observations to a connection generation and keep them out of module-global state. Resize invalidates geometry, theme events invalidate sampled colours, mode transitions invalidate those modes, and replacement or reattachment retires the old client path. An unknown continuity boundary requires a fresh generation. A generation protects local state. The [reader handoff](../research/findings.md#f06) and [shared pane](../research/findings.md#f08) show why outstanding reply shapes belong to the lifetime of the input path. Retain that knowledge across a change in the set of displays.
* **Extensions.** Accept supplied observations, a typed terminfo provider result, supplemental versioned facts, preference interpretation and a custom connection as separate inputs. Validate provenance and bound payloads at entry. Conflicting supplied facts appear in the result. No registration side effects or global plug-in registry.
* **Runtime.** Preserve Node ≥20, no runtime dependencies, no Node built-ins anywhere in the published package, and import-time silence. No ambient `process`, `navigator`, timer setup or environment snapshots at module scope. Host wrappers pass values in. Keep the synchronous entry usable with no event loop. Active queries are opt-in. Query encoding belongs to detection. Feature emission stays in separately extractable development tools.
* **Diagnostics.** One bounded trace per evaluation links the target, requested operation, applicable catalogue revision, relevant observations, discarded conflicts, route, policy and reason IDs. Record probe durations and terminal outcomes without keys, clipboard contents, URLs, session IDs or whole environments. No telemetry leaves the process. A caller chooses whether to log the explanation.
* **Validation.** Start with a uniform catalogue record and pure rules. Introduce specialised parsers only when the data requires them. Check duplicate IDs, missing provenance, incompatible overlap, unreachable predicates and comparator boundaries at build time. A new host satisfying an existing rule should usually add data and fixtures. A new query grammar needs a bounded parser and tests.

## Alternatives considered

| Alternative | Benefit | Reason to choose the proposed boundary |
| --- | --- | --- |
| A flat product-to-features table | Small lookup, predictable cost | Cannot express the same tmux version producing different output per client or interpret a mode that is currently off. |
| Query everything on startup | More current data in a cooperative TUI | No answer for many features, costly on silent paths and unsafe when the application does not own input. |
| Separate passive and active detectors | Each can be implemented independently | Produces two precedence systems and no reliable way to explain why a later answer changed. |
| An all-in-one terminal driver | Can fully control reads, writes and cleanup | Competes with existing event loops, complicates browser adoption and ties detection to rendering. |

The highest-risk assumption is that a shared frame-claim contract fits both a renderer with its own parser and a byte-stream host. Prototype both before expanding the query vocabulary. If a host cannot preserve unclaimed input, keep passive evaluation and accept externally collected observations instead.
