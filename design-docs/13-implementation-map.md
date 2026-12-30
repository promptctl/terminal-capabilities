# Implementation map for D8–D13

Use `lit next` to locate the current ticket. The [coverage table](../research/coverage.md) records what the released package already does. This map assigns a home to each remaining ticket in the [delivery plan](12-next-stage.md#delivery-map). Lit owns order, state and acceptance.

## How to fill one stub

1. Read the Lit ID on the first line, its parent and the named study. Check the existing behaviour in the test file below. Each stub describes a proposed contract and a counterexample. Revise the contract when the evidence requires it.
2. Use the [research skill](../.agents/skills/terminal-capabilities-research/SKILL.md). Reuse a sound control or [register a comparison](../research/README.md#from-a-question-to-a-finding) before collecting. A host can supply facts like a registration, a mode reply or a measured width. Derive the verdict in the library.
3. Use the [implementation skill](../.agents/skills/terminal-capabilities-implementation/SKILL.md). Rename the ticket's `*.stub.d.ts` file to `*.ts` and implement the call in its header. Keep types needed by later tickets. Update the corresponding type imports from `.stub.js` to `.js`. TypeScript resolves these NodeNext specifiers to source files.
4. Export completed, tested calls and their public types through [src/index.ts](../src/index.ts). Keep helpers internal. Existing modules own the rules listed below. Extend them when an inference belongs there. See [the behaviour checks](09-backlog.md#completion-standard-for-every-behaviour-change) for tests, installed consumers and releases.
5. Replace the stub link in this map with the implementation or completed study. Record the measured scope and the installed example in [coverage](../research/coverage.md), then update Lit with the evidence and release.

The `src/*.stub.d.ts` files contain types only. The normal build checks them without emitting code or declarations into `dist/`. A live module must be reachable from the public entry point for [the packed check](../scripts/packed.mjs) to pass. Field studies have collection and replay plans under `research/implementation/` instead of runtime modules.

## Shared responsibilities

| Owner | What crosses the boundary |
| --- | --- |
| [evidence.ts](../src/evidence.ts), [operations.ts](../src/operations.ts), [decision.ts](../src/decision.ts) | Scoped observations, operation names, reasons and policy. Keep support, permission, current state and measured effects separate. Introduce new operations here only when they can fail independently. |
| [framer.ts](../src/framer.ts), [coordinator.ts](../src/coordinator.ts), [session.ts](../src/session.ts) | One host input loop feeds D8.2. The coordinator shares the write and retains unresolved shapes. Each session associates readings with an attachment and responder. Disconnecting a subscriber must leave the host reader alive. |
| [layout.ts](../src/layout.ts), [frame.ts](../src/frame.ts), D8.6 | First answer from supplied facts, then explicit optional probes. A selector reads an immutable view. A caller can subscribe to changes without recreating the session. Distinguish a changed formatter or registration from a resized grid. |
| [routes.ts](../src/routes.ts), [audience.ts](../src/audience.ts) | D9.1 derives ordered hops and exposes `measureFrame` and `measureEnvelope` in `audience.ts`. D10.2 and D13.2 supply protocol framing counts. Check each limit after escaping at that hop. |
| [appearance.ts](../src/appearance.ts), [surfaces.ts](../src/surfaces.ts) | Record successful acquisitions and release them on the original surface. D11 and D12 use handler registrations and ownership changes to avoid clearing a successor's work. |
| [examples](../examples/), [research/implementation](../research/implementation/) | The application owns encoding, scheduling and actual writes. Keep independent observers, development encoders, private providers and native harnesses outside the shipped graph. |

## Ticket map

Read each group top to bottom. The test column names an existing suite to extend. Use a focused sibling suite when adding a distinct workflow. Check the installed [TypeScript caller](../test/consumer.mts) and [browser caller](../scripts/browser.mjs) through the public entry.

### D8 · Input and live connections

[D8.1](../research/implementation/D8.1.md) follows a single key from [the keyboard report](../src/keyboard.ts) through the received bytes to the actual callback. The [current strategy](../src/key-events.ts) takes a preclassified encoding, phase and delivery flags. D8.1 derives those observations from paired trials. An editor should be able to ask whether Ctrl+C release is usable even when the press succeeds and a layer swallows the release.

| Ticket and source | Reuse and extend | Existing tests | Observation that matters |
| --- | --- | --- | --- |
| D8.1 [key-bindings](../src/key-bindings.ts) | `keyboard.ts`, `key-events.ts` | [key events](../test/key-events.test.mjs) | Which binding, modifiers and phases survive a protocol change at the [application callback](../research/implementation/key-events.md)? |
| D8.2 [dispatcher](../src/dispatcher.ts) | Framer, coordinator, session and live layout | [coordinator](../test/coordinator.test.mjs) | One subscriber cancels during a split reply. Check the survivor, pasted bytes and [next reader](../research/implementation/C8.md). |
| D8.3 [synchronised-frame](../src/synchronised-frame.ts) | D8.2, `interaction.ts`, D14 frame | [interaction](../test/interaction.test.mjs) | Separate [2026 status](../research/implementation/C3.md), first visible paint and the time a probe can be committed. |
| D8.4 [picker](../src/picker.ts) | D8.2, `input.ts`, `interaction.ts` | [input](../test/input.test.mjs) | Check selection, focus events, paste boundaries and both the raw handoff and [accepted shell line](../research/findings.md#f25). |
| D8.5 [gestures](../src/gestures.ts) | D8.1–2, `mouse.ts`, live layout | [mouse](../test/mouse.test.mjs) | Follow a [pixel or cell event](../research/implementation/mouse.md) to the same target across resize. Check the independent keyboard option. |
| D8.6 [connection](../src/connection.ts) | D8.1–5, `endpoint.ts`, session, frame and layout | [session](../test/session.test.mjs) | Replace the [formatter](../research/implementation/D14.3.md) at fixed size. Check scoped withdrawals, listener release and unrelated subscriptions without colour. |

### D9 · Routes and clients

| Ticket and source | Reuse and extend | Existing tests | Observation that matters |
| --- | --- | --- | --- |
| D9.1 [layers](../src/layers.ts) | [observations](../src/relays.ts), `tmux.ts`, `routes.ts` | [layers](../test/layers.test.mjs) | [E158c and E159](../research/implementation/D9.1.md) separate native replies from the outer query, wrapper size and linked cells. |
| D9.2 [delivery](../src/delivery.ts) | D9.1, `audience.ts` | [delivery](../test/delivery.test.mjs) | [D9.2 study](../research/implementation/D9.2.md) compares common and private representations, limits and ambiguous input. |
| D9.3 [membership](../src/membership.ts) | D8.6, D9.2 | [membership](../test/membership.test.mjs) | [D9.3 study](../research/implementation/D9.3.md) replaces a client at fixed size and scores both recipients and the borrowed input dispatcher. |
| D9.4 [remote PTY study](../research/implementation/D9.4.md) | [Latency controls](../research/implementation/latency.md) | [remote replay](../research/implementation/test_remote_pty.py) | Match local and dedicated OpenSSH PTYs. Observe paint, response origin and controlled handoff separately. |

1. **D9.2**. Follow the [installed caller](../research/implementation/delivery.mjs). Use `chooseDelivery` for a common representation or distinct private writes. Contrast E86b clients with opposite feature and gate settings. Two private successes may rely on different wrappers. Include an incomplete membership and two indistinguishable returns from [E14](../research/evidence/E14.json).
2. **D9.3**. Start with the [D8.6 replacement controls](../research/implementation/D8.6.md). Compare [E79b](../research/evidence/E79b.json) and [E79c](../research/evidence/E79c.json). Gate a query across same-size replacement and a settings-only change. Check each affected connection, the unaffected subscriber and successor input.
3. **D9.4**. Use [E27a](../research/foundations/transport/E27a.json) for local SSH and [E158c](../research/evidence/E158c.json) for the pane answer. Measure both peers on a dedicated remote PTY and pair each reply with an observed request before timing it.

### D10 · Image viewers

| Ticket and source | Reuse and extend | Existing tests | Observation that matters |
| --- | --- | --- | --- |
| D10.1 [graphics](../src/graphics.ts) | D9.1, `replies.ts`, `operations.ts`, `preview.ts` | [graphics](../test/graphics.test.mjs) | Compare [receiver placement, scrolling and removal](../research/implementation/D10.1.md) with advertisements and acknowledgements. |
| D10.2 [image-transfer](../src/image-transfer.ts) | D9.1 envelope sizing, D10.1 and `planPreview` | [image transfer](../test/image-transfer.test.mjs) | Check the limiting frame, decoder assembly and [receiver file visibility](../research/implementation/D10.2.md). |
| D10.3 [viewer](../src/viewer.ts) | D8.6, D10.1–2, live layout | [viewer](../test/viewer.test.mjs) | Observe [tile bounds and removal](../research/implementation/D10.3.md) through scroll, resize and replacement. |
| D10.4 [image-animation](../src/image-animation.ts) | D10.1 and D10.3, `kittyFeatures` | [animation](../test/image-animation.test.mjs) | Compare [frame progression, composition and placeholders](../research/implementation/D10.4.md) and verify static and text fallbacks. |

### D11 · Progress and attention

| Ticket and source | Reuse and extend | Existing tests | Observation that matters |
| --- | --- | --- | --- |
| D11.1 [progress-handler](../src/progress-handler.stub.d.ts) | `planProgress`, D9 routes | [surfaces](../test/surfaces.test.mjs) | Reverse [OSC 9 handler order](../research/implementation/C6.md). Count bars and alerts on update and clear. |
| D11.2 [build-progress](../src/build-progress.stub.d.ts) | D8.6, D11.1, `writers.ts`, `screen.ts`, `text.ts` | [writers](../test/writers.test.mjs) | Check bar, spinner and bounded output after [formatter and pager changes](../research/implementation/D4.3.md). Preserve JSON. |
| D11.3 [notifications](../src/notifications.stub.d.ts) | D11.1 registrations and `planAttention` | [surfaces](../test/surfaces.test.mjs) | Check one [intentional notice](../research/findings.md#f72), activation and dismissal independently. Observe bell effects separately. |
| D11.4 [Windows and WSL study](../research/implementation/D11.4.stub.md) | [D4.4](../research/implementation/D4.4.md) and D11.1 | [Windows controls](../research/implementation/test_windows.py) | Check native progress and alert surfaces on matched Windows Terminal builds. |

### D12 · Shell and editor surfaces

| Ticket and source | Reuse and extend | Existing tests | Observation that matters |
| --- | --- | --- | --- |
| D12.1 [shell-marks](../src/shell-marks.stub.d.ts) | D9.1, `lifecycle.ts` | [lifecycle](../test/lifecycle.test.mjs) | Locate the [actual navigation consumer](../research/implementation/lifecycle.md) for OSC 133 and 633. |
| D12.2 [commands](../src/commands.stub.d.ts) | D8.6, D12.1 and `planLifecycle` | [lifecycle](../test/lifecycle.test.mjs) | One stop per command after nesting, status 7 versus missing status and ownership after interruption. |
| D12.3 [decorations](../src/decorations.stub.d.ts) | `planLifecycle`, `planAppearance`, session ownership | [appearance](../test/appearance.test.mjs) | Verify directory permission separately from marks and [surface restoration](../research/implementation/D6.4.md) separately from reset. |
| D12.4 [indicators](../src/indicators.stub.d.ts) | D8.6, D12.3, `appearance.ts` | [appearance](../test/appearance.test.mjs) | Compare [cursor shape, colour and pointer](../research/findings.md#f74) through focus, replacement and handoff. |

### D13 · Editor clipboard

| Ticket and source | Reuse and extend | Existing tests | Observation that matters |
| --- | --- | --- | --- |
| D13.1 [selection-access](../src/selection-access.stub.d.ts) | D9.1, `tmuxClipboard`, `planClipboard` | [transfers](../test/transfers.test.mjs) | Identify [the changed provider](../research/implementation/C7.md) and prove routine inspection made no read. |
| D13.2 [selection-size](../src/selection-size.stub.d.ts) | D9.1 envelope arithmetic, D13.1 | [transfers](../test/transfers.test.mjs) | Exact fit and first overflow after framing and escaping. Retain counts only. |
| D13.3 [selection-exchange](../src/selection-exchange.stub.d.ts) | D8.2, D8.6, D13.1–2 and `clipboardOutcome` | [transfers](../test/transfers.test.mjs) | Revoke a grant and replace a provider mid-request. Verify one handoff, [ambiguous emptiness](../research/findings.md#f80) and intact user input. |
