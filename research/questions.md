# Questions worth investigating

[Foundations](foundations/README.md) applies the questions below to particular builds, participants and recipients. Each study states the narrower comparison under the relevant question ID. See the [field questions](#field-questions) for Q20–Q25.

These questions outlive a particular API. Give a proposed question a reader, a reason it matters and an observation that could change our understanding. Preserve the wording and revision used by a study. The [method](README.md) explains how to change or retire one.

The [findings](findings.md) distinguish measured contrasts from source comparisons. Each result answers part of a question under named conditions. The [original register](https://github.com/promptctl/terminal-capabilities/blob/6563b7834a1c7364144eaf4acd8a7631be750a55/research/questions.md) preserves the first selection and wording.

## Q01.1

**Can a detached tmux pane supply a configured background colour in response to OSC 11 when no display is attached?**

A theme detector could mistake this colour for a measurement of a remote user’s display. An answer requiring an attached renderer and an answer computed from pane settings predict different outcomes. Compare fresh detached servers with default and configured styles. Keep the input bytes, environment and build fixed. A reply encoding the test colour in the second case would demonstrate that an attached display is unnecessary in that configuration. An answering control would challenge the explanation for the difference. Silence alone cannot establish lack of support.

Selected first because it tests attribution with a cheap controlled pair, needs no GUI or access to user data and exposes a mistake that would affect every colour consumer. The original lead was a [detached session observation](../design-docs/02-experiments.md). [M01.1](README.md#m011) specifies the procedure. [F01](findings.md#f01) reports what it established.

## Q01.2

**Does the detached reply track different configured colours?** A fixed answer could pass the first comparison. Repeat it with a second configured pair and compare the exact components. This extends Q01.1 while preserving its control. [M01.2](comparisons.md#q012--m012) and [F01](findings.md#f01) cover the replication. Vary the active style alone next to distinguish the two options.

## Comparisons

| ID | Question | Who needs it and why | Discriminating observation and present evidence |
| --- | --- | --- | --- |
| Q02.1 | When does a labelled OSC 8 link survive a tmux redraw? | A CLI can lose its only visible destination. | Compare direct, default and declared client features with the same non-URL label. Check re-emitted URI, cell metadata and actual activation separately. [Six paths and browser activation](findings.md#f02). |
| Q03.1 | When does a style request change a different attribute? | Editors need to avoid turning a diagnostic underline into inverse video. | Compare plain and curly underline, colour and the following reset across Screen builds. [One Screen build and independent tmux flags](findings.md#f03). |
| Q04.1 | When do two writers in one process need different recommendations? | Machine output can be corrupted while stderr remains interactive. | Reverse redirection, then hold the writers constant and change CI, pager and colour preferences. Inspect output bytes and independent library answers. [Sixteen detector cases](findings.md#f04). |
| Q05.1 | Which identity and mode replies originate in a pane? | An editor can incorrectly enable a keyboard or paste mode. | Reverse the order of two multiplexers and vary the outer host. Compare reply families, disabled versus unknown modes and delivered events. [Four PTYs and a parser control](findings.md#f05). |
| Q05.2 | Can a visible style survive a missing or negative named advertisement? | Renderers need a fallback without treating absence as rejection. | Pair the named reply with a calibrated mark in the same writer and pane. |
| Q06.1 | When do replies arrive late enough to become input? | A shell can receive a previous program’s reply. | Delay one response across cancellation, a synchronised update and an SSH round trip. Count unrelated keys lost or duplicated and measure latency distributions. [Reported failures](../design-docs/04-queries.md) and [controlled handoff and parser observations](findings.md#f06). |
| Q07.1 | When does a published capability disagree with an installed build? | Maintainers need to correct version rules without guessing ranges. | Compare adjacent source tags, installed terminfo, configuration and observed behaviour on both sides. [Three paired source checks](findings.md#f07). |
| Q08.1 | Which client controls redraw and return traffic in a shared pane? | A host must avoid applying one client’s permissions or state to another. | Attach different clients, detach and reattach at the same size. Compare per-client outputs and route a delayed reply. [Topology study](../design-docs/03-paths-and-versions.md) and [shared pane comparison](findings.md#f08). |
| Q09.1 | When do pane and renderer disagree about width or order? | A text renderer must wrap, select and copy the intended content. | Compare cursor advances, edge wraps, glyphs and logical copy order for the same clusters and mixed-direction strings. [Headless cursor sample](findings.md#f09). |
| Q09.2 | Can a logical selection preserve text whose visual order, shaping or coverage is uncertain? | Text authors need exact copied content and a fallback for critical symbols. | Compare marked selections, copied Unicode and adjacent raster controls through a pane and directly. |
| Q10.1 | Which image transport and placement survive SSH and a proxy redraw? | Image viewers must avoid silent loss or unintended transfers. | Contrast in-band and file-backed samples, independent placement, resize and deletion for each protocol. [Mechanisms](../design-docs/05-operations.md). |
| Q11.1 | Can a clipboard write succeed while reading is forbidden? | An application must not infer permission or expose user data. | In an authorised isolated fixture compare independent read and write controls, explicit denial and ambiguous emptiness. [Policy sources](../design-docs/06-policy.md). |
| Q12.1 | When does progress produce an unintended notification? | A CLI can repeatedly interrupt its user. | Compare OSC 9 variants with a real progress surface and a notification-only control. Count notifications and check dismissal. [Protocol overlap](../design-docs/05-operations.md). |
| Q12.2 | Does an alert reach exactly the intended recipient and return activation or dismissal? | A host must route the action once and recover its UI. | Vary permission, number of clients, callback delivery and close support. Count presentations and inspect identifiers. [Controlled notifications](implementation/C6.md). |
| Q13.1 | Which observations change between Windows, WSL, native Linux and an embedded terminal? | A host adapter must separate process, bridge and display. | Hold the host constant across processes, then hold the program constant across hosts. Record handles, modes, injection, replies, geometry and visible outcomes. [Source study](../design-docs/03-paths-and-versions.md). |
| Q14.1 | Which state survives interruption and which owner can safely restore it? | An embedded application can break its parent shell. | Check palette, cursor, alternate screen, modes and titles from known initial states through an abort. Observe actual post-exit state independently. [Caller failures](../design-docs/01-current-practice.md). |
| Q15.1 | Which integrations are consumed by the shell, the pane or the host UI? | A command runner can duplicate marks or announce the wrong status. | Vary the lifecycle owner. Compare navigation, exit status and visible session decorations on direct and layered paths. [Operations](../design-docs/05-operations.md). |
| Q16.1 | Which endpoint supplies reliable dimensions after resize? | Layout and image clients need cells and sometimes pixels. | Compare the writer, controlling terminal, pane and window before and after a resize. Record zero or unavailable pixel dimensions separately. [Geometry](../design-docs/05-operations.md). |
| Q16.2 | What position does the reporting grid expose at margins and pending wrap? | A layout engine needs a scoped coordinate. | Vary origin and the next printable character, and compare pane and outer positions. |
| Q17.1 | When does an enabled input mode deliver the event the caller needs? | An editor may lose paste boundaries, keys or mouse coordinates. | Generate the same known events before and after enablement on direct and proxied paths. Compare raw input and decoded events. [Input](../design-docs/04-queries.md). |
| Q18.1 | Can a reported palette or background predict readable contrast? | A theme can hide important text. | Compare queried values with rendered foreground and background patches, including transparency and reverse video. [Colour cases](../design-docs/05-operations.md). |
| Q18.2 | Can a palette mutation restore the actual starting value after interruption? | A theme must survive an aborted preview. | Compare a verified custom entry with a changed entry, stack recovery and independent reset on a disposable host. |

## Why these questions

The [19 call sites and applications with their own rules](../design-docs/01-current-practice.md) supply the leads below. These are tests to run against the named callers. Evidence about an installed detector alone covers only that component.

| Callers | Question and next observation |
| --- | --- |
| Chalk, terminal-link, Ora | Q04.1, Q02.1, Q09.1. Capture numeric colour levels, fallback text, spinner motion and glyphs separately. A colour level cannot settle all four. |
| GitHub CLI, ripgrep, pip, Git | Q04.1. Put a pager, JSON writer and CI log behind the same command. Check for escapes or repeated progress when colour is forced. |
| HTTPie, IPython, Node | Q04.1, Q07.1. Separate unspecified preferences, a missing numeric capability, failed lookup and explicit denial. Compare the resulting output. |
| Bubble Tea, Lip Gloss, htop | Q01.2, Q08.1, Q18.1. Compare the initial frame and a delayed answer, then switch writers. A stale palette can make a valid colour unreadable. |
| tview, k9s, fzf | Q17.1, Q14.1. Record the linked backend or fork, requested states, delivered mouse and paste events and state after exit. Compare both fzf renderers. |
| Helix, Textual, Ink | Q03.1, Q05.1, Q06.1, Q17.1. Contrast a missing description, a late reply and an explicit negative. Inspect editor marks and keys during startup. |
| Ratatui, viu | Q16.1, Q10.1. Redirect the writer while retaining a controlling PTY. Check image scale and fallback when geometry or remote file access changes. |
| Codex CLI, btop | Q13.1, Q04.1. Compare diagnostic conclusions on a virtual console, a bridge and a redirected handle using only controlled metadata. |
| tmux, Vim, Neovim | Q07.1, Q08.1, Q14.1. Hold the description fixed, change overrides and reattach. Look for cached capabilities surviving a change of client. |

**Order.** Start with the cheap counterexamples to mistaken attribution and data loss. Split Q02.1 and Q03.1 because link survival and style can vary independently on the same frame. Q04.1 and Q05.1 check how much the writer and nearest responder explain. Q07.1 checks the source basis for version claims. Q09.1 shares the parser control.

We paired Q06.1 with Q08.1 because an old answer can reach another reader or cross a client change. The controlled cases distinguish delayed release from delayed reading. The [field questions](#field-questions) follow this into a live input loop and native desktop responses. The [input study](foundations/input/study.md#f36) now contrasts an early matching answer with a delayed real one in an interactive program. The [host-only OpenSSH guest comparison](implementation/D9.4.md) measures a separate peer and explicitly held replies. Long-distance network delays still need independent observations. Q14.1 and Q17.1 require independent control of initial state and event delivery. Q13.1 and Q16.1 require paired hosts and geometry observations. Q18.1 needs the actual display. Q10.1, Q12.1 and Q15.1 need a visible surface, a controlled transfer or the shell lifecycle. Q11.1 requires disposable clipboard contents and separate read and write permissions. The [operation catalogue](../design-docs/05-operations.md) gives the individual effects to check within those comparisons.

## Q19.1

**Where do the surveyed applications change what a detector recommends?** The same dependency can feed two different decisions. Compare what a detector returns with what each caller caches, overrides, presents or leaves to the host. Trace actual uses before attributing behaviour to a package. [M19.1](comparisons.md) revisits the source behind the caller table and [F19](findings.md#f19) records the scope of that check.

## Field questions

See [F20–F25](findings.md#f20) for the first observations. Q21.1 and Q23.1 narrow parts of Q14.1 and Q17.1 to specific workflows. Those broader questions still need screen transitions, other input modes and additional paths. The field questions start at the recipient. A result at an earlier boundary is a prediction to check against the later one. Each builds on an existing question without changing its scope.

### Q20.1

**Can automation consume the report while a person can still diagnose a broken dependency?** A CLI author has a machine format and a human error on the same invocation. Compare separate and aliased sinks even when their TTY bits match. Follow a link through the application's formatter. This extends Q04.1 and Q19.1 beyond the detector return value. [Method](comparisons.md#q201--m201).

### Q21.1

**Does a shell widget return the selected record and leave the next paste usable?** The picker can receive candidates on a pipe and write a pipe while owning a third endpoint. A selection can succeed even when the next reader inherits the wrong mode. Compare the next paste after success and cancellation with the entry behaviour, including when an answer is withheld. This joins Q14.1, Q16.1 and Q17.1. [Method](comparisons.md#q211--m211).

### Q22.1

**Does a real keyboard detector give the same answer during first-frame rendering as at a quiet prompt?** A framework can mistake an exchange delayed by its own frame for a lack of support. Compare real library results, completion time and later input with the native host's response to the same operation. This extends Q06.1 beyond a single parser and a scripted relay. [Method](comparisons.md#q221--m221).

### Q23.1

**Does an interactive JavaScript framework keep keyboard detection out of the user's input and release the mode it enabled?** After the late native responses in [Q22.1](#q221), check a different caller on the same build. Observe its own query schedule, the mode the host actually applies, a key delivered through its public input hook and the state left for the next owner. [Method](comparisons.md#q231--m231).

### Q24.1

**Can a keyboard reply reach the screen path even when the framework delivers only the expected key?** [E18](evidence/E18.json) recorded printable `^[[?0u` between delivery and Ink's first frame. The public hook never reported it. Test terminal echo against an application writing those characters independently. [Method](comparisons.md#q241--m241).

### Q25.1

**Does a shell editor inherit the broken paste behaviour seen by the raw successor?** [F21](findings.md#f21) observed the next bytes on either side of a withheld report. A shell editor can set its own mode when it resumes. Inspect the line it accepts after the recorded handoff with and without its normal startup writes. [Method](comparisons.md#q251--m251).

## Q26.1

**Which real outcomes collapse to one prediction when a caller uses only the proposed observations?** A recommendation can look correct in retrospect if its inputs include effects the caller could learn only afterward. For each pair hold the caller’s evidence fixed and identify who could supply the smallest distinguishing fact before dispatch. Where both histories are indistinguishable, retain the alternatives. Begin with the [retained contrasts](foundations/model/study.md) and challenge the result on an endpoint without a PTY. A failure here changes the design of every operation that relies on that distinction.

## Delegating a decision

### Q27.1

**Which first-frame choices survive when a renderer stops supplying the answers?** A renderer author deciding whether to remove a detector needs to separate what the package infers from decisions the integration already made. Start with the [C8 renderer](implementation/C8.md). Withdraw scoped link and style support while retaining the build and environment, then vary those inputs independently. Inspect the selected encoding or fallback and its explanation. A label that remains clickable in a display would need a separate observer. [M27.1](comparisons.md#q271--m271) is first because later adoption trials depend on this distinction.

### Q28.1

**Can a caller obey the recommended fallback on this same destination?** A build tool may replace a failed preview or progress display with text. A picker may offer keyboard access after losing mouse tracking. Compare each alternative with asking about that action directly. Keep the preferred feature unavailable while varying only support, permission or conflict for the alternative. A difference matters when the caller sends text to a rejected sink or relies on raw input it cannot own. Start with the [text and keyboard contrasts](comparisons.md#q281--m281) before testing recipient effects.

### Q29.1

**Can a maintainer locate and challenge one claim without replaying unrelated work?** A shared method number can identify distinct comparisons. Start with [tmux delivery](foundations/builds/study.md#m072) and the [local description](implementation/C1.1.md). Swap a reference while keeping Q07.1 and M07.2 intact. Then change a valid outcome or withdraw one control. Compare what another reader can still reproduce and which downstream decisions it can identify as affected. Resolve this before expanding automatic rules.

### Q30.1

**Which detector work can an adopter actually delete?** Compare an incumbent caller, an installed package given pre-write facts, and the same package with the host's additional evidence. A decision may need a host fact, a local heuristic or neither. Record which branches disappear and whether the recipient still gets the intended effect and recovery. Challenge the distinction with the smallest omitted, stale or conflicting input. Start with [the twelve caller jobs](../design-docs/12-next-stage.md#twelve-workflows).

The [renderer handoff](implementation/D14.3.md) adds a discriminator to Q30.1 and [Q14.1](comparisons.md#q141--m148b). Can a delivery change leave the same text and next marker while changing scroll margins? Compare the sender's reset with the bytes after the formatter. Check recovery at the recipient before another control write. Compare a current and a cached formatter declaration against the same changed path.

### Q31.1

**When does a once-correct action point at the wrong recipient without a resize or reconnect?** In a [widget](findings.md#f52), replace the activation provider or destination under the same stationary pointer. Vary pointer motion and redraw separately. An integration needs to know whether the current label still opens the intended destination. Compare actual intercepted callbacks on the span and both neighbours with fresh-widget controls. A registration list alone cannot distinguish a cached old target.

### Q32.1

**When would a successful restore overwrite a newer choice?** A preview can save the right original and remain attached while a second owner changes the same palette entry, title or cursor. Compare interruption with and without the other write. Observe original, preview, later choice and final result independently. Replay what the owner could know just before cleanup. This extends [the single-owner recovery comparison](findings.md#f59) to an embedded renderer returning to its parent.

### Q01.3

**Whose foreground and background are known independently?** A renderer needs a pane theme even if only one channel is configured. Compare foreground-only, background-only, paired and silent detached panes. Keep the same reply bytes while varying the known responder, then check the outer display separately. E36's inversion distinguishes reported defaults from appearance.

### Q01.4

**Can a short CLI read the defaults before its first write and then hand stdin to a normal prompt?** A session can already interpret replies. At startup the application has no dispatcher. Compare the same installed call with and without a responder, with a conflicting palette hint, with keys beside the last reply and with a different owner. Observe the bytes a second reader actually gets and whether the process exits.

### Q05.3

**Which layer handles this particular operation on this attachment?** A renderer needs to decide whether to use a native repaint, wrap the encoded payload, print a destination or decline a query. A link can survive where the same pane answers a cursor request locally. Compare both layer orders, feature readbacks, gate, visibility, budget and terminator while keeping the label and request fixed. Check the outgoing bytes, exact linked cells, response at each observed boundary and bytes reaching the writer. Challenge a stale environment, absent version and unknown relay. Build on [Q05.1](findings.md#f05), [Q08.1](findings.md#f08) and [Q16.1](foundations/transport/study.md#f32).
