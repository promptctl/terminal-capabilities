# Questions worth investigating

These questions outlive a particular API. Give a proposed question a reader, a reason it matters and an observation that could change our understanding. Preserve the wording and revision used by a study. The [method](README.md) explains how to change or retire one.

The first question has retained, replayable records. The remaining entries are research leads with starting evidence where available. An entry in this list makes no claim of universal coverage. A proposal can become a study once its control and interpretation criteria are explicit.

## Q01.1

**Can a detached tmux pane supply a configured background colour in response to OSC 11 when no display is attached?**

A theme detector could mistake this colour for a measurement of a remote user’s display. An answer requiring an attached renderer and an answer computed from pane settings predict different outcomes. Compare fresh detached servers with default and configured styles. Keep the input bytes, environment and build fixed. A reply encoding the test colour in the second case would demonstrate that an attached display is unnecessary in that configuration. An answering control would challenge the explanation for the difference. Silence alone cannot establish lack of support.

Selected first because it tests attribution with a cheap controlled pair, needs no GUI or access to user data and exposes a mistake that would affect every colour consumer. The original lead was a [detached session observation](../design-docs/02-experiments.md). [M01.1](README.md#m011) specifies the procedure. [F01](findings.md#f01) reports what it established.

## Next comparisons

| ID | Question | Who needs it and why | Discriminating observation and present evidence |
| --- | --- | --- | --- |
| Q02.1 | When does a labelled OSC 8 link survive a tmux redraw? | A CLI can lose its only visible destination. | Compare direct, default and declared client features with the same non-URL label. Check re-emitted URI, cell metadata and actual activation separately. [Bytes measured, activation open](../design-docs/02-experiments.md). |
| Q03.1 | When does a style request change a different attribute? | Editors need to avoid turning a diagnostic underline into inverse video. | Compare plain and curly underline, colour and the following reset across Screen builds. [One build observed](../design-docs/02-experiments.md). |
| Q04.1 | When do two writers in one process need different recommendations? | Machine output can be corrupted while stderr remains interactive. | Reverse redirection, then hold the writers constant and change CI, pager and colour preferences. Inspect output bytes and independent library answers. [Partial comparison](../design-docs/06-policy.md). |
| Q05.1 | Which identity and mode replies originate in a pane? | An editor can incorrectly enable a keyboard or paste mode. | Reverse the order of two multiplexers and vary the outer host. Compare reply families, disabled versus unknown modes and delivered events. [Partial transcripts](../design-docs/02-experiments.md). |
| Q06.1 | When do replies arrive late enough to become input? | A shell can receive a previous program’s reply. | Delay one response across cancellation, a synchronised update and an SSH round trip. Count unrelated keys lost or duplicated and measure latency distributions. [Reported failures](../design-docs/04-queries.md). |
| Q07.1 | When does a published capability disagree with an installed build? | Maintainers need to correct version rules without guessing ranges. | Compare adjacent source tags, installed terminfo, configuration and observed behaviour on both sides. [Three source boundaries](../design-docs/03-paths-and-versions.md). |
| Q08.1 | Which client controls redraw and return traffic in a shared pane? | A host must avoid applying one client’s permissions or state to another. | Attach different clients, detach and reattach at the same size. Compare per-client outputs and route a delayed reply. [Topology study](../design-docs/03-paths-and-versions.md). |
| Q09.1 | When do pane and renderer disagree about width or order? | A text renderer must wrap, select and copy the intended content. | Compare cursor advances, edge wraps, glyphs and logical copy order for the same clusters and mixed-direction strings. [Headless sample only](../design-docs/02-experiments.md). |
| Q10.1 | Which image transport and placement survive SSH and a proxy redraw? | Image viewers must avoid silent loss or unintended transfers. | Contrast in-band and file-backed samples, independent placement, resize and deletion for each protocol. [Mechanisms](../design-docs/05-operations.md). |
| Q11.1 | Can a clipboard write succeed while reading is forbidden? | An application must not infer permission or expose user data. | In an authorised isolated fixture compare independent read and write controls, explicit denial and ambiguous emptiness. [Policy sources](../design-docs/06-policy.md). |
| Q12.1 | When does progress produce an unintended notification? | A CLI can repeatedly interrupt its user. | Compare OSC 9 variants with a real progress surface and a notification-only control. Count notifications and check dismissal. [Protocol overlap](../design-docs/05-operations.md). |
| Q13.1 | Which observations change between Windows, WSL, native Linux and an embedded terminal? | A host adapter must separate process, bridge and display. | Hold the host constant across processes, then hold the program constant across hosts. Record handles, modes, injection, replies, geometry and visible outcomes. [Source study](../design-docs/03-paths-and-versions.md). |
| Q14.1 | Which state survives interruption and which owner can safely restore it? | An embedded application can break its parent shell. | Check palette, cursor, alternate screen, modes and titles from known initial states through an abort. Observe actual post-exit state independently. [Caller failures](../design-docs/01-current-practice.md). |
| Q15.1 | Which integrations are consumed by the shell, the pane or the host UI? | A command runner can duplicate marks or announce the wrong status. | Vary the lifecycle owner. Compare navigation, exit status and visible session decorations on direct and layered paths. [Operations](../design-docs/05-operations.md). |

Q02.1 is the next priority because an independent reader must distinguish a rewritten link from a lost one. Q03.1 can reuse the same display fixture. Q11.1 stays limited to synthetic cases until the isolated permission controls exist. Extend this list from [the broader questions](../PROJECT.md) and actual counterexamples. Preserve useful questions even when a product has no immediate use for the answer.
