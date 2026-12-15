# Initial implementation backlog

Review the [questions](../research/questions.md), [procedures](../research/comparisons.md) and [recollected evidence](../research/findings.md) before deriving library behaviour. The [offline report](../research/report.py) traces each candidate use to its inputs. Lit tracks acceptance of the work below.

These are work items for implementation. They do not impose a feature threshold for publishing. Follow [PROJECT.md](../PROJECT.md#releases) from the first change. Ship 0.x immediately. Behaviour changes, including corrected detection, bump the minor version. All other changes bump the patch version. Publish only a commit tagged on origin. No stability or compatibility guarantee applies before 1.0, which requires explicit approval from the project owner.

## R. Publish a repeatable investigation

The [question register](../research/questions.md) and [procedure](../research/README.md) are the starting points. R1–R2 develop the process, R3–R4 the questions, R5–R6 the instruments and R7–R8 the evidence and findings. R9 applies all four to changes of reader or client. R10 challenges those predictions with application outcomes. Each produces a reviewable contribution of its own.

[R11](../research/foundations/README.md) uses the [field comparisons](10-field-study.md) and fresh observations to challenge the proposed architecture. The [implementation checks](11-foundations.md#what-an-observation-has-to-preserve) explain which distinctions survived and how to test them. The corresponding Lit tickets carry the specific cases.

| ID | Deliverable | Needs | Acceptance test |
| --- | --- | --- | --- |
| R1 | A procedure for comparing terminal effects across paths | — | Specify direct and layered controls, competing outcomes, invalid runs, cleanup and independent checks for bytes, grid state and GUI activation. A second observer can follow it from the text. |
| R2 | Independent replication and correction procedure | R1 | Reproduce F01 with a separate observer. Exercise a failed control and a conflicting interpretation. Show how to narrow or withdraw a finding and identify affected consumers while retaining prior records. |
| R3 | Extend and review the question register against caller needs | — | Map the case studies and outstanding gaps to questions. Record why each was selected, deferred or split and what would distinguish competing answers. Preserve previous revisions. |
| R4 | Register the hyperlink and style comparisons | R3, R1 | Specify Q02.1 and Q03.1 scope, observable outcomes and controls before collecting new data. Distinguish retained text, style, link target and actual activation. |
| R5 | Reproducible direct and layered capture tools | R4 | Record fresh controls, both tmux feature sets and Screen with build, path, timing, configuration and cleanup. Prevent partial runs and sensitive inputs from entering usable evidence. |
| R6 | Independent replay and visual checks | R5 | Reproduce grid attributes and URI scope without the detector. Exercise rewritten, missing, malformed and misinterpreted output. Require a separate host observation for activation. |
| R7 | Publish the comparative evidence and scoped findings | R6, R2 | Retain original runs, provenance, failed controls and contrary outcomes. Derive conclusions per operation and build. A reader can rerun the analysis without the package. |
| R8 | An independent comparison report and traceable evidence index | R7 | Generate a report using only the published questions, methods and evidence. Trace a finding back to individual records and forward to every derived claim. Exercise a correction with no public API change. |
| R9.1 | Reply ownership across cancellation and client changes | R8 | Independently replay [delivery and emission](../research/findings.md#f06) and [same-size client changes](../research/findings.md#f08). Distinguish queued input from a later write, compare each client’s grid, and check attribution against the controller’s log. |
| R10.1 | Field comparisons and revisions to the experimental process | R9.1 | Compare [application outcomes](10-field-study.md) with prior predictions. Replay the six findings, including contrary outcomes, through the actual recipient or successor. Feed the discrepancies into the process and adoption checks. |
| R11.1–10 and C8.1–6 | Challenge the evidence model | R10.1 for the first comparison | [Replay the studies](../research/foundations/README.md). Find cases with the same information before dispatch and different outcomes. Identify which facts would help, who could supply them and which questions remain undecidable from the caller’s position. |

**Completion standard for research.** Identify the question and method revisions, changed artefact, independent check, remaining gap and reproduction instructions. Retain the observations needed to audit each inference. A well-supported inconclusive result is admissible. No npm release or product change is required to complete a research contribution.

## A. Get a useful answer with no I/O

| ID | Deliverable | Needs | Acceptance test |
| --- | --- | --- | --- |
| A1 | Package boundary, import tests and release checks | — | Install the packed artifact on Node 20 and a current Node release. Import it in a browser realm with no process and guarded globals. Assert no reads, listeners, timers or writes at import, no Node built-ins in any published entry and zero runtime dependencies. Dry-run a refusal for an untagged commit. |
| A2 | Immutable target observations and typed reasons | A1 | Supply separate stdout and stderr descriptors plus absent, empty and set variables. Facts stay bound to their target. Mutating the input later cannot change an existing answer. Every result has a nonempty reason and evidence source, including missing inputs. |
| A3 | Source-backed catalogue and version comparison | A2, R8 | Trace each applied rule to a scoped finding. Represent the three [checked version boundaries](03-paths-and-versions.md), unparseable versions, VTE packed and dotted forms, a tmux letter suffix and dated WezTerm builds. Detect conflicting overlap and reject unsourced facts. No unsupported range widening. |
| A4 | Synchronous `check` and snapshot for OSC 8 | A2, A3 | The [CLI example](07-architecture.md) runs against the package. Exercise the baseline, split output, unknown version, unknown path and a declared browser endpoint. Return a candidate or a fallback with the decisive reason. No I/O even for an unknown result. |
| A5 | Colour, interaction, Unicode hints and preference resolution | A4 | Convert [the environment rows](../research/findings.md#f04) into a compatibility corpus. Assert the [chosen policy](06-policy.md), including documented deviations from existing detectors. Machine output stays plain. Colour preference cannot switch on motion, links or raw input. |
| A6 | Diagnostic view and explicit corrections | A4 | Display the original evidence, corrected subject, rule, policy and rejected alternatives for the same call. Demonstrate a caller correction without changing the underlying observations. Redaction tests reject raw session IDs, URLs and environment dumps. |

**First demonstration.** Run a small CLI with stdout redirected and stderr interactive, reverse them, then redirect both. Inspect bytes on both channels and ask the same snapshot why the choices differ. Confirm the one-call path and the report agree.

## B. Stress the model with real layers and replies

| ID | Deliverable | Needs | Acceptance test |
| --- | --- | --- | --- |
| B1 | Path model, partial topology and native operations | A3, A4 | Replay [the six client frames](../research/findings.md#f02). Distinguish unknown from blocked, native translation from direct reachability and a missing host from a known direct display. The default client cannot inherit the declared client's result. |
| B2 | Directional passthrough and multiple clients | B1 | Test both tmux/Screen orders, repeated tmux, visible vs invisible panes and off/on/all gates. Check length and terminator constraints. An outward path alone cannot authorise a query. Two different client results remain visible as in [E14](../research/findings.md#f08). |
| B3 | Pure query parsers and independent transcript fixtures | A2 | Parse XTVERSION, DA1 and private DECRPM from [captured replies](../research/findings.md#f05). Distinguish all five statuses from silence. Reject malformed, overlong, unmatched and truncated frames. Test each possible split point and multiple frames per chunk. |
| B4 | Session coordinator with host-owned I/O | B3, A6 | Run both a host-parser adapter and a raw-byte framer against the [same lifecycle suite](04-queries.md). A reply during write is captured. Concurrent identical requests share one exchange. Each subscriber can cancel. A stuck writer and silent endpoint finish by the injected deadline. No timer or claim remains after close. Replay [E11](../research/findings.md#f06) without consuming the pasted reply. |
| B5 | Active refinement and cache invalidation | B1, B4 | Run the [renderer example](07-architecture.md) without delaying the initial frame. A pane reply revises only the pane. Reattach at the same size, deliver an old response, and check that the next client is unaffected. Cover both input already queued by a departed client and a later write by a surviving client. An indistinguishable request remains ambiguous across a local generation change. |
| B6 | Isolated development encoders and paired restoration | B1, B3 | Exercise links, underlines and bracketed paste with independent captures. Assert both the desired effect and the following unstyled text or prior mode after failure. Remove the development encoder directory and build the package successfully. |
| B7 | Live end-to-end pilot | B2, B5, B6 | Reproduce the split-stream, proxy, late reply and two-client cases with real PTYs and an independent emulator. Verify no extra input consumer and no forced terminal query through a pipe. Publish redacted fixture provenance and record any divergence. |

**Architecture checkpoint.** Pass the same scenarios through the simple and advanced APIs. If either client still has to detect a terminal by name, fix the missing fact or route. If the host has to surrender stdin, revise the connection contract before adding more probes.

## C. Extend coverage along independent lines

| ID | Deliverable | Needs | Acceptance test |
| --- | --- | --- | --- |
| C1 | Supplied terminfo and platform adapters | A3, B1 | Exercise missing entry, wrong type, absent extension, stale profile and explicit corrections. Compare native Windows handles, pipes and Linux-side WSL descriptors. Keep filesystem and OS calls outside the package. |
| C2 | Additional queries and latency study | B5 | Add XTGETTCAP, OSC 11, keyboard flags and CPR with scoped matchers. Replay the [detached pane background](02-experiments.md) without assigning its colour to the display. Reproduce a delayed synchronised frame, interleaved paste and a denied or missing answer. Report local and remote [timing distributions](08-validation.md). |
| C3 | Full-screen interaction and geometry | B5, B6, C2 | Cover alternate screen, cursor, scrolling, clearing, margins, synchronised updates, keyboard, mouse, focus and paste. Verify resize and missing pixel dimensions. Restore modes after interruption and on the correct screen. |
| C4 | Text, colour and style variants | A5, B6 | Compare RGB versus quantisation, independent underline attributes, grapheme widths, bidi and shaping. Include a width disagreement between pane and display, a missing glyph and an unavailable palette restore. |
| C5 | Images | B2, B6, C2 | Compare Sixel, kitty and iTerm2, including a rejected medium over SSH. Check placement, resizing, deletion and fallback to text. No implicit file transfer. |
| C6 | Window state, attention and shell integration | B2, B6 | Distinguish title and restore, cursor and pointer, tab controls, badges, status and shell boundaries. Progress must not accidentally become a notification. A notification with actions requires a return route and cleanup. |
| C7 | Sensitive operations | B2, B4 | Separate clipboard write, read, denial and ambiguous empty data. Routine detection neither requests nor stores clipboard data. In an isolated authorised fixture validate effect, rejection and cleanup. |
| C8.1–6 | Independent platform studies | R5 | Run the [platform comparisons](08-validation.md) including native Linux vs WSL, actual GUI hosts, SSH, Zellij, containers and browser integrations. Preserve comparable observations even if the package is unavailable. |
| C8.7–9 | Library adoption trials | B7, C1 | Port one short CLI, one event-loop renderer and one multi-client host as development fixtures. Record every retained workaround and link uncovered needs to the question register. |

The [implementation studies](../research/README.md#check-the-library-against-the-studies) record the A and B comparisons. Use them alongside the [R11 cases](11-foundations.md) when revisiting a rule or prioritising an adoption trial. The table records dependencies and acceptance criteria. Lit tracks current status and order.

## Acceptance checks from the field study

These extend the existing implementation tasks. The [observations](10-field-study.md) describe the failure a new integration should prevent. A port passes by meeting the recipient's need even where an existing caller failed.

| Work | What an adopter must be able to demonstrate |
| --- | --- |
| A2, A4, A5, B1, C8.7 | Declare machine-sink overlap independently of TTY status. Compare direct and escaped hyperlinks. Handle the two zero-valued colour preferences explicitly. Keep the error diagnosis and a parseable report with separate and shared destinations. |
| B4, B5, C2.3, C2.5, C3.3 | Change readiness between planning and write. Distinguish an unsent query from a timed-out one. Exercise early echo, open updates and late answers across an owner change. Test a lookalike before dispatch and a late reply after restoring echo. Measure frame write, caller wait and paint separately. |
| B6, C3.6 | Use the controlling terminal with both data pipes occupied. Compare set, reset and silent entry evidence. Require the correct selection or cancellation and an independently observed next paste, including when entry state is unknown. Check what the returning editor accepts with and without its own mode enable. |
| C3.4, C8.8 | With one existing reader, compare disabled, prompt and delayed responses. Inspect the input hook, actual host flags and printable output. Exit must leave redirected diagnostics free of terminal commands. |

## Completion standard for every behaviour change

1. Attach a real caller or failure case, the previous and new outcomes, the narrowest supporting source and the observations that would disprove the change.
2. Add a positive case, a near miss and an unknown or contradictory input. Exercise the public result and explanation, including the fallback. For I/O include the failure and cleanup paths.
3. Keep the browser and Node 20 checks green. Verify the packed package still excludes the development encoders and all runtime dependencies.
4. Update the capability evidence and consumer examples. Record the appropriate release increment. Unverified host behaviour stays explicitly unverified.
