# After 0.15.0 · What can an application stop detecting?

**Who uses it?** A command, renderer or interactive host that needs to decide what it can send to a particular recipient.

**What can it do first?** D1.1 lets a command supply its writers and find one that can carry a human diagnosis alongside a machine report.

**What stays with the application?** Its stream handles, display encoder, permissions, input dispatcher and clock.

**What moves into the library?** Detection from available evidence, so each caller can delete a local capability check. The [delivery map](#delivery-map) groups those checks into usable releases.

The first detector fixes a concrete disagreement. In [seven installed comparisons](../research/findings.md#f82), a writer rejecting text got a reroute from the prose planner and a plain URL, text preview or in-band progress from three other paths. D1.1 gives all four paths a common answer about text delivery.

## What the release can do

This assessment uses [the 0.15.0 source](https://github.com/promptctl/terminal-capabilities/tree/c0f5d7ae0556ccdf59e020350eea7b3d047ea9d7), its verified npm archive and the project's pinned [caller survey](01-current-practice.md). The release has 32 registered question revisions and 71 indexed findings, including 16 [foundational studies](../research/foundations/README.md). An index entry locates evidence. Each independent reader determines which comparisons hold. The [two new findings](../research/findings.md#f81) below follow the release.

| [Founding requirement](../PROJECT.md#minimum-requirements-for-the-detection-library) | Working in 0.15.0 | Remaining burden or limit |
| --- | --- | --- |
| 1 · Reasons and corrections | [Snapshots](../src/snapshot.ts) share advice, explanations and scoped corrections across five basic checks and [14 attributes](../src/operations.ts). | A curly-to-single fallback lists the observation that enabled it among the discarded indices. Separate planners have different ways to explain alternatives. |
| 2 · Passive and live evidence | [Capture](../src/evidence.ts) takes host facts. [Nine query kinds](../src/replies.ts) share a bounded dispatcher. Mode and grid plans consume replies. | [Session views](../src/session.ts) store readings alongside base advice. The host still decides which identity, advertisement or colour reading should refine a check. |
| 3 · Whole path | [Routes](../src/routes.ts) distinguish consumption, translation and gaps. [Audience planning](../src/audience.ts) checks envelopes and return paths. | The host supplies hop behaviour, membership and responder pairing. A supported endpoint can sit behind a destructive formatter. The transport plan alone cannot settle intent or permission. |
| 4 · Versions | [Five product forms](../src/versions.ts) parse. [22 exact built-in rules](../src/facts.ts) concern Alacritty and tmux under F07 and F33. | Only [the link decision](../src/links.ts) consults that catalogue in a snapshot check, for parser support. Delivery, paint and activation need separate evidence. Many findings inform other logic outside the catalogue. |
| 5 · Independent rendering | The [installed caller](../research/implementation/adopters.mjs) controls its own frames and the host keeps input ownership. | Give callers enough evidence to choose and recover a sequence of operations without transferring their encoders or dispatcher. |
| 6 · Browser-safe entry | The [guarded browser check](../scripts/browser.mjs) loads the shipped graph without process. | Preserve it when adding host information. Put OS access in the host, retain passive use without I/O. |
| 7 · Node 20+, zero runtime dependencies | The [packed check](../scripts/packed.mjs) verifies contents, declarations, dependencies and an installed consumer. [C8](../research/implementation/C8.md) exercised Node 20 and 26. | Compare cold import, first answer and first paint separately as the evidence grows. Keep these checks for each behavioural release. |

## Where adoption stops

The [CLI](../research/implementation/adopt-cli.mjs), [renderer and server](../research/implementation/adopters.mjs) are project-owned ports. They demonstrate integration. External use is unmeasured. All three supply positive link support. The CLI knows sink overlap and writes directly to stderr. In the [actual npm logger](../research/findings.md#f20), all five tested error variants escaped the link. CI and pager coincided with pipes in the port. Those arms cannot isolate CI or paging.

The renderer supplies a build, a colour hint and support for two styles. Its [grid observer](../research/implementation/adopters_read.py) checks the frame and paste transitions. E78 records the chosen style but the application never draws a styled diagnostic. The server combines measured paths with controlled replacement. A live callback after a provider swap is a different observation.

We [registered two comparisons](../research/comparisons.md#q271--m271) before collecting from the actual 0.15.0 archive. These are decisions on controlled inputs. They make no terminal-effect claim.

| Renderer facts before the first write | Link | Foreground | Curly requested | Underline colour |
| --- | --- | --- | --- | --- |
| C8 declarations, Alacritty 0.11.0, truecolour hint | OSC 8 + URL | RGB | Single | Use |
| Remove all three support declarations | OSC 8 + URL | RGB | Plain | Plain |
| Also remove build | Plain URL, unknown | RGB | Plain | Plain |
| Keep build alone | OSC 8 + URL | Plain | Plain | Plain |
| Substitute 0.10.1 with the hint | Plain URL, unsupported | RGB | Plain | Plain |
| Neither build nor hint nor declarations | Plain URL, unknown | Plain | Plain | Plain |

[E80](../research/evidence/E80.json) also restores each declaration individually. Restoring just single underline recovers the fallback. Restoring its colour recovers only that attribute. [E81](../research/evidence/E81.json) exposes the text disagreement and a keyboard ambiguity. With raw support but no grant, the direct check chose cooked input while mouse planning called its keyboard alternative available. A cooked shortcut may work. An adopter needs to know which kind of access is available. [Replay both without installing the library.](../research/README.md#replay-the-0150-delegation-assessment)

## Evidence for each shipped capability

Use sound existing evidence first. Where the detector needs a new distinction, register and run that comparison within the feature ticket before encoding the rule. Record limits even when the answer is unknown. A completed investigation alone cannot close a delivery ticket.

1. **Questions.** Keep [Q29–32](../research/questions.md#q291) visible before results exist. Their discriminators cover independent reproduction, checks removed at adoption, stale activation and competing owners. The report test now checks published findings for missing traces and permits unanswered questions.
2. **Process.** Register the incumbent behaviour, scope, costs of each error and which information exists before dispatch. Give each new comparison a versioned method. Capture failed pilots and contradictory effects. Revise the interpretation separately from the run.
3. **Instruments.** Give an investigator a way to run the relevant comparison and its counterexamples offline. The existing [foundation catalogue](../research/foundations/catalogue.py) pairs readers with inputs. Distinguish a negative result from a control failure and from an unavailable observer.
4. **Evidence.** Bind the exact record path and digest to its registration, reader, controls, finding and affected rules. [Tmux delivery](../research/foundations/builds/study.md#m072) and [the PTY lookup](../research/implementation/C1.1.md) both have Q07.1/M07.2. Two [Ubuntu directories](../research/foundations/linux/evidence/README.md) have E23.json. Keep historical files intact. A corrected observation should show which answers change and leave the earlier interpretation reproducible.

## Direction for the library

- **Start from facts a caller can supply.** Take writer roles, measured handle modes, installed descriptions, available handler registrations and ordered path fragments. Preserve the source, time, build, scope and missing parts. A launcher can know two descriptors alias. A detector seeing two pipes cannot recover that fact reliably.
- **Make every alternative accountable.** Evaluate eligibility of the actual encoding, fallback, exit and return route on the same recipient. Show what enabled the chosen action and which evidence lost. Keep intent, permissions, support, current state and observed effect separate. A user turning off colour should leave the evidence intact.
- **Refine the next frame.** Keep the initial decision synchronous. Attribute replies to the answering hop. Apply only what the reply demonstrates. A pane can answer about its background without measuring the display. Preserve earlier snapshots. Replacing a provider or changing the active client can invalidate facts at the same size.
- **Return ownership cleanly.** Leave scheduling, actual bytes and restoration with the host. Make incomplete acquisition, lost attribution and failed cleanup visible to the next owner. Two histories with identical observable inputs may require the same conservative plan. Keep that limit as a publishable result.

## Delivery map

An application identifies the writer, checks what will arrive, chooses an encoding, refines the next frame and releases the state it acquired. The same writer and path evidence should serve a command that exits after one line and an application that remains attached for hours.

In Lit, **every D epic ships a detector through the public package**. Each starts with that detector. Additional delivery tickets ship usable detection or integration tools. Each epic has at most one separate supporting ticket for research, replay, measurement, corrections, fallbacks or explanations combined. The final column lists that ticket where one exists.

| Epic | What an installed caller can detect or use | Workflow | Separate supporting work |
| --- | --- | --- | --- |
| D1 | Reachable diagnostic writer and cooked or raw keyboard access | W1, W8 | D1.3 · Evidence behind a fallback |
| D2 | OSC 8 parser support and native or wrapped delivery through tmux | W1, W3, W4 | D2.3 · Replay and correct hyperlink rules |
| D3 | Per-output colour depth through a logger, pager or quantising layer | W1, W4 | — |
| D4 | VT processing on Windows and terminal controls on POSIX, WSL and browser writers | W1 | D4.4 · Foreground host checks |
| D5 | Underline shape, colour, reset and the active link provider for a span | W4 | D5.5 · Provider replacement in VS Code and xterm.js |
| D6 | Foreground, background, palette readback and reversible appearance changes | W5 | D6.5 · Competing owners and actual paint |
| D7 | Current grid, text advance and width provider changes during resize | W6 | — |
| D14 | Cursor movement, erase and alternate-screen capabilities for a renderer choosing a redraw strategy | W1, W4–6 | D14.3 · Caller checks removed at handoff |
| D8 | Keyboard events, synchronised frames, paste, focus and mouse delivery in an existing dispatcher | W2, W7, W8 | — |
| D9 | Native, wrapped, private and common delivery through changing clients | W3 | D9.4 · Remote timing |
| D10 | Inline graphics protocols, effective frame size and placement after resize | W9 | — |
| D11 | Host progress, terminal animation and actionable notifications | W10 | D11.4 · Native Windows and WSL progress |
| D12 | Shell mark consumer, command status, directory reporting and decorations | W11 | — |
| D13 | Clipboard access by direction and selection, effective capacity and matched exchange | W12 | — |

**First release path.** D1.1 can ship on its own. D2.1 and D3.1 can proceed independently. The logger integration in D4.3 combines writer, colour and link decisions. Its real formatter check covers the escape transformation that [the C8 port missed](../research/findings.md#f20).

**Renderer handoff.** D14 is ranked after D7 so the first consumer can use the results early. D14.1 needs the writer adapters in D4.2. D14.2 combines that detector with D4.3, D5.3, D6.4 and D7.3. Use the [high-level renderer inventory](01-current-practice.md#where-applications-still-write-their-own-rules) for the independent example. Keep actual downstream integration and feedback distinct from first-party demonstrations.

**Interactive and remote applications.** D8 and D9 connect the existing dispatcher and live client membership. D10–13 use the applicable writer, route and session capabilities for their own operations. Lit records the specific dependencies. No feature depends on completion of a separate supporting ticket.

## Twelve workflows

W1–3 revisit the three [C8 trials](../research/findings.md#f68) under stronger checks. W4–12 add nine jobs across the six capability families. The applications are sources of needs and controls. Their inclusion implies no adoption or endorsement. Order follows the consequences of a mistake, recurrence in the [19-caller sample](01-current-practice.md), and which facts several callers can reuse.

| Job and source of need | What to vary while holding the caller fixed | What an independent observer must establish |
| --- | --- | --- |
| W1 · Dependency diagnosis beside JSON, npm, GitHub CLI, pip | Real formatter vs direct writer, aliasing, CI, actual pager, redirected stderr and force settings independently. [F20](../research/findings.md#f20) | Parse one complete report, inspect exit status, visible diagnosis, URL, actual handler and stray control bytes. |
| W2 · First interactive frame, Ink and Bubble Tea | Probe outside or during an update, delay past cancellation, redirect cleanup. [F22–24](../research/findings.md#f22) | Time first paint, inspect actual echo, keys, mode changes and successor input under one existing dispatcher. |
| W3 · Multi-client host, tmux and embedded terminals | Change a real client without resizing, withhold membership and delay an old reply. [F70](../research/findings.md#f70) | Capture each display, private versus common choices, intended destination and unaffected client. Ambiguous routing cannot grant an inquiry. |
| W4 · Styled diagnostic, renderer authors and Helix | Direct, tmux feature switches and Screen. Change underline shape and colour separately, with silent or stale descriptions. [F44](../research/findings.md#f44), [F55](../research/findings.md#f55) | Compare cells, actual pixels, URL callbacks, inverse video and adjacent unstyled spans before and after reset. |
| W5 · Theme preview, Lip Gloss and editors | Pane vs display defaults, palette rollback, reverse video and a parent changing the same value. [F41](../research/foundations/colour/study.md), [F59](../research/findings.md#f59) | Calibrate foreground and background patches, inspect final custom entry, title or cursor, and preserve a later owner's change. |
| W6 · Aligned table with logical copy, Ratatui and renderers | Hold out new emoji, ambiguous-width and mixed-direction rows. Delay resize, change grid or provider, omit the cursor probe. [F56](../research/findings.md#f56), [F60–62](../research/findings.md#f60) | Measure next printable position, clipping, selected string and logical copy separately. Record where width cannot generalise. |
| W7 · Picker returning to a shell, fzf and zsh | Inherit, change, interrupt or fail restoration, then vary editor repair. [F25](../research/findings.md#f25), [F47](../research/findings.md#f47) | Inspect selected record, flags, next raw paste and the actual line accepted by the returning editor. |
| W8 · Keyboard-accessible mouse editor, tview and Helix | Cell vs pixel events, reserved gestures, replacement and absent raw grant. [F65–66](../research/findings.md#f65), [F82](../research/findings.md#f82) | Compare wire events, public callbacks, target cell, keyboard alternative and next click after exit. |
| W9 · Remote image preview, viu | Receiver access, frame limit, reassembly, scroll and delete with Sixel, kitty and iTerm2 where measured. [F76–78](../research/findings.md#f76) | Check placement and disappearance after redraw, count transfers, inspect the fallback when advertising succeeds but display fails. |
| W10 · Progress without alerts, Ora and build tools | Change OSC 9 handler, CI, foreground and cancellation. [F71–72](../research/findings.md#f71) | Observe bar update and clear, count alerts and log lines. Check requested notifications separately from background progress. |
| W11 · Command navigation, shells and VS Code | Sole, duplicate or nested emitter, absent status and changed working directory grant. [F75](../research/findings.md#f75) | Confirm navigation stops and exit attribution with no unintended path disclosure or leftover decorations. |
| W12 · Remote copy, terminal editors | Switch selection, direction, size, permission, wrapping and late response in disposable providers. [F79–80](../research/findings.md#f79) | Verify only the intended provider changed. Separate application, pane and outside clipboard. Check no incidental read or retained content. |

## When a workflow counts

Run the same task with **the incumbent**, **the installed package using ordinary pre-write facts**, then **the package with additional host evidence**. Keep grants, preferences, topology and observations labelled by supplier. Change one factor at a time. Remove a declared answer and try a stale or contradictory substitute. Keep the outcome observer independent of the recommendation. Compare a useful positive, a near miss and uncertainty with the relevant cleanup. Record failures in all arms.

Count one job once, across all versions and platforms, after replay verifies its recipient controls. Report how many of the twelve meet the stronger standard, which have only controlled evidence, and which have a native observation. The three earlier ports are the breadth baseline. They still need the stronger comparison.

For each job publish the caller's before and after decision code, product branches and support declarations removed, remaining necessary host inputs, wrong positive choices, avoidable fallbacks and unresolved cases. Compare time to first usable output and extra requests on the same setup. Count a removed rule only if the host did not have to reimplement it elsewhere and the recipient checks still pass. A justified unknown can complete an investigation. It earns no removed rule. Track external integrations separately.

## Shipping and field checks

Use the [behaviour checks](09-backlog.md#completion-standard-for-every-behaviour-change) on the installed public entry. Demonstrate a positive result from facts the host can supply before dispatch, a near miss, and an unknown or conflicting case. A caller passing the desired support verdict straight back to the detector cannot establish detection. Ship experimental [0.x releases](../PROJECT.md#releases) as useful changes land. Record the version and installed example against the relevant tickets.

Run platform comparisons where the observation can discriminate. Start with installed macOS and native Ubuntu hosts from [F27–28](../research/foundations/README.md), compare the same Windows Terminal host across native Windows and WSL, and keep VS Code and standalone xterm.js distinct. Record actual builds, backend, foreground writer and effective settings. Treat local SSH, a delayed fixture and a real remote link as separate evidence. A missing live environment leaves that specific check outstanding.

The twelve workflows expand the breadth of [C8's three application trials](../research/implementation/C8.md) fourfold. Report progress from the evidence collected alongside the shipped capabilities. A release need not wait for the full comparison.
