# How we investigate terminal behaviour

For the sixteen [foundational studies](foundations/README.md), run `python3 -I research/foundations/catalogue.py --details`. Add `--tests` for the offline challenges. The [architecture synthesis](../design-docs/11-foundations.md) links the observations to concrete implementation checks.

A useful contribution can be a better question, a more discriminating method, an instrument someone else can run or evidence that overturns a long-standing assumption. Each deserves review and can ship independently. The terminal library is one consumer. A terminal author comparing two releases and a developer reproducing a bug should be able to use this work directly.

## Compare the published evidence

From the repository root, run the [report](report.py) with Python 3.10+ and its standard library. It reads the register, procedure headings, findings and retained records offline. It lists each finding’s inputs and potential uses, unanswered questions, raw observations and source locations. It does not run the collectors or import a detector.

```sh
python3 -I research/report.py
```

| Question | [Procedure](comparisons.md) | Collection | Observations and interpretation |
| --- | --- | --- | --- |
| Detached background | M01.1 and M01.2 | [First recorder](capture.py), [alternate recorder](replicate.py) | [E01–E03 → F01](findings.md#f01) |
| Hyperlinks and style | M02.1 | [Client frames](display/capture.py), [host clicks](display/activate.mjs) | [E04 and E08 → F02 and F03](findings.md#f02) |
| Detector agreement | M04.1 | [Writer measurements](detectors/capture.mjs) | [E05 → F04](findings.md#f04) |
| Responder and text behaviour | M05.1 | [Four PTY paths](responders.py), [headless control](display/probe.mjs) | [E06 and E07 → F05](findings.md#f05), [F09](findings.md#f09) |
| Late responses | [M06.1](comparisons.md#q061--m061) | [PTY and SSH relay](delivery.py), [parser emission](display/sync.mjs) | [E11 and E12 → F06](findings.md#f06) |
| Shared and replaced clients | [M08.1](comparisons.md#q081--m081) and [M08.2](comparisons.md#q081--m082) | [Private tmux session](clients.py), [client grids](display/clients.mjs) | [E13 and E14 → F08](findings.md#f08) |
| Version claims | M07.1 | [Tagged source reader](sources.py) | [E09 → F07](findings.md#f07) |
| Application decisions | M19.1 | [Caller source reader](callers.py) | [E10 → F19](findings.md#f19) |

[Questions](questions.md) precede the methods. [Findings](findings.md) explain the controls, failed attempts and limits. A record can support more than one comparison. A count of raw URL occurrences in the report is deliberately separate from [grid replay](display/replay.mjs) and browser activation. Only the grid reader resolves per-cell link metadata.

## Reproduce the first investigation

[Q01.1](questions.md#q011) asks whether a detached tmux pane can supply its own background colour. [M01.1](#m011) defines the comparison. [E01 and E02](findings.md#f01) preserve two runs and the reasoning behind the answer.

Replay the recorded observations with Python 3.10+ and its standard library from the repository root. Replay needs no terminal, tmux, Node, npm or network.

```sh
python3 -I research/replay.py research/evidence/E01.json
python3 -I research/replay.py research/evidence/E02.json
python3 -B research/test_replay.py
```

To take a **new measurement**, use a POSIX machine with tmux installed. Run in a fresh directory for the output or choose a new file. Inspect the JSON before sharing it.

```sh
python3 -I research/capture.py > my-run.json
python3 -I research/replay.py my-run.json
```

The [recorder](capture.py) makes two private detached servers. Each exits with its only pane. The [reader](replay.py) works from the record alone and never launches the recorder. The [tests](test_replay.py) include counterexamples. A replay checks an interpretation of existing bytes. Only a new capture can tell us what another machine does.

## Replay the other comparisons

Use the following commands from the repository root. The Python suite uses POSIX PTYs for synthetic failures. The detector reader needs Node alone. The display reader needs the locked headless engine. Its URI lookup uses a private xterm.js 6.0.0 interface, so check the reader against the controls before changing that dependency. Node 26.15.0, npm 11.21.3 and Python 3.15.3 were used here.

```sh
python3 -I research/replay.py research/evidence/E03.json
python3 -I research/responders.py --compare research/evidence/E06.json
node research/detectors/replay.mjs research/evidence/E05.json
npm ci --prefix research/display --ignore-scripts
node research/display/replay.mjs research/evidence/E04.json
python3 -I research/read_delivery.py research/evidence/E11.json
python3 -I research/read_clients.py research/evidence/E14.json
node research/display/clients.mjs research/evidence/E13.json
node research/display/clients.mjs research/evidence/E14.json
node --test research/display/replay.test.mjs research/display/clients.test.mjs
python3 -B -m unittest discover -s research
```

[Delivery](read_delivery.py), [generation](read_sync.py) and [client schedules](read_clients.py) are included in the offline report. Client grid replay first checks the same bytes with the Python schedule reader. The earlier [M08.1 recorder](https://github.com/promptctl/terminal-capabilities/blob/6fe65696af46ce30d10bcd034506d9a8d4d41161/research/clients.py) recorded a weaker cleanup check. The [E12 recorder](https://github.com/promptctl/terminal-capabilities/blob/6fe65696af46ce30d10bcd034506d9a8d4d41161/research/display/sync.mjs) predates retention of partial parser logs. The [P08b recorder](https://github.com/promptctl/terminal-capabilities/blob/ae9592bb2d048ad2bff09d1fdb3f43abb40fcbe0/research/clients.py) produced an excluded pilot. For those three files the tests check digests verified at the linked revisions.

## Collect new records

Choose a fresh output directory. Run a collector before any reader or activation check that uses its output. Review the [method](comparisons.md) before running it. The PTY collectors use fresh private sessions. Run from a short path because UNIX socket names are bounded. For the recorded runs the host had tmux 3.8a, Screen 4.00.03 and `infocmp`. Browser activation requires a local Chrome installation and the display dependencies above. Package installation and the source comparison require network access.

For the handoff and client studies use POSIX PTYs with `FIONREAD`, Python 3.13+ and the locked display dependencies. The [AsyncSSH](https://asyncssh.readthedocs.io/en/latest/api.html) recorder uses a local socket pair with temporary keys. The command below uses uv to supply Python and the recorded dependencies. No remote account or user terminal is involved. The tmux recorder needs `infocmp`, a private UNIX socket and permission to check its own server process. Its client labels replace PIDs and TTY names. The files contain only synthetic input, controlled outputs and experiment metadata.

```sh
mkdir new-study
python3 -I research/replicate.py > new-study/background.json
python3 -I research/display/capture.py > new-study/frames.json
node research/display/replay.mjs new-study/frames.json
node research/display/activate.mjs new-study/frames.json new-study/rows.png > new-study/activation.json
npm ci --prefix research/detectors --ignore-scripts
node research/detectors/capture.mjs > new-study/detectors.json
node research/detectors/replay.mjs new-study/detectors.json
python3 -I research/responders.py > new-study/ptys.json
python3 -I research/responders.py --compare new-study/ptys.json
node research/display/probe.mjs > new-study/parser.json
uv run --python 3.13 --with asyncssh==2.24.2 --with cryptography==51.0.1 python -I research/delivery.py > new-study/delivery.json
python3 -I research/read_delivery.py new-study/delivery.json
node research/display/sync.mjs > new-study/sync.json
python3 -I research/read_sync.py new-study/sync.json
python3 -I research/clients.py > new-study/clients.json
python3 -I research/read_clients.py new-study/clients.json
node research/display/clients.mjs new-study/clients.json
python3 -I research/sources.py > new-study/sources.json
python3 -I research/callers.py research/evidence/E10.json
```

Keep partial output from a failed command separate. Record date, question, method, path, failed check, observations still usable, restoration and reason for excluding the run. A missing host leaves activation unobserved. A completed click with an empty handler log is an observed negative. For a source study, inspect the pinned code around every match and check the earlier branch for alternative handling. The reader only locates candidate lines. The final command verifies the pinned caller files over the network. Running `callers.py` without an argument creates a fresh snapshot from the links in the survey.

To publish a run, assign a new E number, add the scoped finding and link both in the [report index](report.py). Preserve the prior instrument in Git. The [corpus tests](test_report.py) verify the recorded digests against current or archived instruments. If a collector changes, check historical digests against the recorded revision before updating that test. Replays continue to operate on historical data.

## What we publish

| Deliverable | What someone else must be able to do | Review independently |
| --- | --- | --- |
| [Questions](questions.md) | Find a caller need, competing explanations, the population in scope and an observation that separates them. | Would a different answer change our understanding or an action? |
| Process | Follow a versioned protocol, including controls, failure criteria, permissions and cleanup, without reading its implementation. | Could a wrong conclusion survive the proposed controls? |
| Implementation | Collect and interpret observations with named tools, fixtures and checks. Substitute another implementation of the same method. | Can it detect a counterexample? Can it run without the product being evaluated? |
| [Evidence and findings](findings.md) | Inspect what happened, repeat the derivation, see contradictory observations and locate what remains unknown. | Is every claim restricted to subjects and conditions the evidence covers? |

An investigation can stop at a documented uncertainty. A useful negative, conflicting run or demonstration that a proposed measurement cannot distinguish two cases is publishable. A preference such as falling back to plain text belongs to a consumer.

## From a question to a finding

1. **Identify the need.** Start with a call site, failure or incompatible reports. Search the register before assigning a stable question ID. Prioritise by harm, number of callers affected, conflicting evidence and the cost of a discriminating check. Write the question before choosing the convenient measurement.
2. **Specify the method.** Name the subject, operation, settings, relevant versions and path in both directions. Write down competing outcomes, a control, the single change under test, the independent observation and invalid-run criteria. For a source comparison pin the two revisions and inspect the changed call path. For a visual effect record the actual surface and a negative control. An advertisement alone cannot prove drawing or delivery.
3. **Implement and challenge the measurement.** Separate collection from interpretation. Include a known counterexample, incomplete data and a failed control. Record instrument versions, invocations, prerequisites and the permissions required. Keep effect generators outside the runtime. Compare an alternative instrument when the detector and the proposed oracle share a parser.
4. **Run and retain.** Give each run an ID. Preserve the question and method revisions, tool identity, timestamp, build, configuration, path, inputs, outputs, timing, observed effect and cleanup. Distinguish a measured value, an explicit negative, silence, a failed setup and an observation never attempted. Use the [record checklist](../design-docs/08-validation.md). Retain redacted bytes or a durable reference to an artefact with its digest. State what was removed and whether replay remains possible.
5. **Interpret and challenge.** Link a finding to its inputs, derivation and limits. Compare with prior results. Recheck a disagreement by changing one plausible cause at a time. Preserve both records. A reviewer should be able to reproduce the conclusion, narrow it or mark it disputed. A failed control is evidence about the method and cannot support a product claim.
6. **Publish and revisit.** Index the records and finding together. Link any catalogue entry, comparison report or user-facing recommendation downstream. New builds, configuration changes, improved instruments and credible counterexamples trigger rechecks. Identify affected findings and consumers. A corrected interpretation can reuse an unchanged record.

### Test the information available at the time

Before the first trial, list the facts the caller can obtain before writing. Make a second list for the observer who can see the consequences. Use [the model comparison](foundations/model/study.md) to try to construct two cases with the same first list and different outcomes. Identify who could supply an extra observation and when. A callback, controller log or eventual reply may explain the outcome without being available to predict it.

Choose a control at each boundary the claim depends on. For an intervention, read back the effective setting. For a visual claim, sample the same locations before the operation and after it. For a handoff, watch the next owner through its first real action. Report each comparison separately when only some controls pass. [E28c](foundations/builds/study.md), [E31c](foundations/input/study.md) and [E30](foundations/widget/study.md) show why those checks matter.

Challenge the reader in two ways. Preserve the controls and change the outcome, then keep the apparent outcome while breaking a control. The first change should yield a different interpretation. The second should withdraw the affected comparison. A checksum can protect the historical record independently of both tests.

## Identity, revisions and corrections

Questions use a stable number and a revision, such as Q01.1. Change the revision when the scope or criterion changes. Create a new question for a distinct phenomenon. Record why a question was selected, split, deferred or retired and link its successor. A method revision changes when its controls, stimulus, observation window or interpretation change. An implementation fix that preserves those semantics changes the tool digest.

Keep earlier revisions accessible by Git commit. Assign new evidence IDs for reruns and cite the exact question, method and tool used. Preserve earlier findings, link any superseding finding and explain the difference. Never quietly widen a point observation to a range of releases. Use a new case for an attached tmux session even if the code is the same.

Keep raw secrets out of the repository. Capture only controlled inputs. Avoid clipboard contents, ordinary keystrokes, arbitrary environment values, machine names and session identifiers. For sensitive effects use an authorised disposable fixture. If a record must be withdrawn, remove the sensitive material, leave its identifier and the reason for withdrawal, and revoke affected findings.

## M01.1

**Question and subject.** [Q01.1](questions.md#q011), the OSC 11 reply from a detached tmux pane. The observational unit is a pair of fresh servers on the same host and tmux build. No client is attached to either.

**Control.** Use a new private socket, empty tmux configuration, a paired child PTY and a minimal launch environment containing the executable search path, `TERM=xterm-256color` and `COLORTERM=truecolor`. Verify both window styles report `default`. In the second fresh server set both `window-style` and `window-active-style` to `bg=#123456`. Read back styles, attached count, pane TERM and version. The pair tests the settings together. It cannot isolate which one mattered.

**Observation.** Save terminal settings, select raw mode, write `1b 5d 31 31 3b 3f 07` once and read the pane for 150 ms. Record every received byte up to the 4096-byte limit, the elapsed window and the configuration. Discard late input only on these disposable PTYs. Restore and compare the original terminal settings. The window is a measurement condition, never a proposed universal timeout.

**Decision rule.** Compare the reply with the configured colour expanded from eight to sixteen bits per component by repeating each byte. A silent control and matching configured reply demonstrate the contrast. A complete different colour or an answering control is a different observation requiring inspection. Silence in the configured case or an unclassified frame leaves this comparison inconclusive. This reader recognises one OSC 11 RGB reply with four hex digits per component and BEL or ST termination. Other valid spellings may need a revised reader.

**Invalid runs.** Reject an attached client, mismatched settings or builds, a short window, wrong stimulus or failed restoration. Abort the capture on an incomplete write, excess input, closed PTY or child failure. Record the failed attempt separately. Never substitute an empty reply for an aborted capture.

The [registered comparisons](comparisons.md) extend this procedure. The [validation programme](../design-docs/08-validation.md) covers further transport, host and multi-client studies.

## Check the library against the studies

The [package boundary](implementation/A1.md), [scoped observations](implementation/A2.md), [version claims](implementation/A3.md) and [writer comparison](implementation/A4.md) record the implementation questions, controls, scripts and results. Replay the installed writers without npm using `python3 -IB research/implementation/read.py research/evidence/E37b.json`. A fresh POSIX measurement needs Node, Chrome, Python 3.10+ and the root development dependencies. Run `npm run test:packed -- --writers /path/to/new.json` with a fresh filename.

[Colour policy](implementation/A5.md) adds the real-pipe and pager comparison. Inspect [E38](evidence/E38.json) or run `npm run test:packed -- --pipes /path/to/new.json` with a POSIX host and less. The original caller measurements are accessible independently of the renderer.

[Explanation and correction](implementation/A6.md) uses the original observations and private synthetic markers to test which facts are visible in the package's diagnostic output.

[Native paths](implementation/B1.md) compares the same six frames in two terminal engines and checks local consumption separately from display delivery.

[Client planning](implementation/B2.md), [framing](implementation/B3.md) and [input ownership](implementation/B4.md) replay client and keyboard evidence. [Session handoff](implementation/B5.md) adds a combined late-reply comparison. Run `python3 -IB research/implementation/handoff_read.py research/evidence/E40.json` to inspect the next line and echoed bytes independently.

[Development effects](implementation/B6.md) compares browser pixels, link callbacks and a foreground picker's next paste. The retained observations [E41](evidence/E41.json) and [E42](evidence/E42.json) have standard-library readers.

[Installed application pilot](implementation/B7.md) connects split writer decisions and the successor's input to [E43](evidence/E43.json). A second comparison follows a common frame to multiple clients in [E44](evidence/E44.json).

[Desktop launch, input and paint](implementation/B7.1.md) compares Warp with its four controls in [E45](evidence/E45.json) and tests window discovery, crop coordinates and cursor timing on two composited Ubuntu desktops in [E46](implementation/B7.1.md#linux-desktop).

[The editor comparison](implementation/B7.2.md) follows the same foreground guest through resize and distinguishes registration from actual callback delivery in [F52](findings.md#f52). Replay with `python3 -IB research/implementation/editor_read.py research/evidence/E47*.json`.

[Host-window resizes](implementation/B7.3.md) compare each writer, API report and marked surface on Windows and WSL in [F53](findings.md#f53). Replay with `python3 -IB research/implementation/windows_read.py research/evidence/E48b.json`.
