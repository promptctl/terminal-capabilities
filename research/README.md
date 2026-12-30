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
| Machine reports and diagnostics | M20.1 | [npm](npm_field.py), [Display](npm-display.mjs), [reader](read_npm.py) | [E15 → F20](findings.md#f20) |
| Selection and subsequent paste | M21.1 | [fzf](fzf_field.py), [browser](display/fzf.mjs), [reader](read_fzf.py) | [E16 → F21](findings.md#f21) |
| Keyboard query during rendering | M22.1 | [Native host](native.py), [Crossterm](keyboard/src/main.rs), [reader](read_native.py) | [E17 → F22](findings.md#f22) |
| Framework input and cleanup | M23.2 | [Ink](ink/app.mjs), [relay](ink_field.py), [reader](read_ink.py) | [E18 → F23](findings.md#f23) |
| Echo before the first frame | M24.1 | [Echo contrast](ink_field.py), [reader](read_ink.py) | [E19 → F24](findings.md#f24) |
| Shell editor after fzf | M25.1 | [ZLE](editor.py), [reader](read_editor.py) | [E16 and E20 → F25](findings.md#f25) |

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

## Reproduce the application studies

For offline replay use the [combined report](report.py) and run these readers on the original inputs. The final command also challenges the interpretations with missing controls and contrary outcomes. These checks require no Git history, GUI, Node packages or runtime library.

```sh
python3 -IB research/read_npm.py research/evidence/E15.json
python3 -IB research/read_fzf.py research/evidence/E16.json
python3 -IB research/read_native.py research/evidence/E17.json
python3 -IB research/read_ink.py research/evidence/E18.json
python3 -IB research/read_ink.py research/evidence/E19.json
python3 -IB research/read_editor.py research/evidence/E20.json research/evidence/E16.json
python3 -B -m unittest discover -s research
```

The registrations precede the corresponding observations in the [field branch history](https://github.com/promptctl/terminal-capabilities/commits/0620b05dee5efc16f881b160009d8c42885ffd58). Review the [three initial comparisons](https://github.com/promptctl/terminal-capabilities/commit/a18324977e381d546a085be48d5f23f63fb1521f), [Ink on the native host](https://github.com/promptctl/terminal-capabilities/commit/5ad358e29fa5e6aa7136b74c2daee08f6bbfcddf), [revised stderr control](https://github.com/promptctl/terminal-capabilities/commit/66dd38b22e5fab08ae1ac356cd89cd4a229cff8e), [echo intervention](https://github.com/promptctl/terminal-capabilities/commit/1de5ec69e69d409bece148e20e63b01b0620ff53) and [editor handoff](https://github.com/promptctl/terminal-capabilities/commit/c6ad6e1117653fd0b0c67a3159c72b5cbea7782b). The [corpus tests](test_report.py) check the inputs reused by the [evidence model](foundations/model/study.md) and the [npm colour comparison](implementation/A5.md).

### Collect new observations

Use Python 3.11+ on POSIX with Node on PATH. The installed npm must resolve to `npm-cli.js` with its bundled modules. The adapter uses private npm interfaces. The fixture uses an empty home, offline mode and controlled manifests. For fzf install Chrome and fzf and use the locked browser dependencies. The page loads the local engine and does not use the system clipboard. Run from the checkout with a fresh output directory.

```sh
mkdir field-run
python3 -I research/npm_field.py > field-run/npm.json
python3 -I research/read_npm.py field-run/npm.json
npm ci --prefix research/display --ignore-scripts
python3 -I research/fzf_field.py > field-run/fzf.json
python3 -I research/read_fzf.py field-run/fzf.json
python3 -I research/editor.py research/evidence/E16.json > field-run/editor.json
python3 -I research/read_editor.py field-run/editor.json research/evidence/E16.json
```

The last pair uses installed zsh and the original fzf histories. To change the histories, supply the new selector record to both commands. The [E20 recorder](https://github.com/promptctl/terminal-capabilities/blob/9cd576b287746b7ff2d09b7fb17d4721e3b00d84/research/editor.py) received prompt and paste enable in one read in every case. The current collector also waits for the enable if the prompt arrives first.

The native studies open dedicated WezTerm windows on a macOS desktop. Use a short checkout path for the GUI's UNIX socket. Do not type into the windows. The fixture uses private configuration, enables Kitty keyboard support, requests WebGPU and runs only the observer as its child. The Rust caller needs Cargo and rustc. Install the locked JavaScript app separately. Set `STABLE_APP` and `NIGHTLY_APP` to the extracted `WezTerm.app` paths after verifying the downloads, signatures and build identities.

| Measured distribution | SHA-256 of downloaded archive |
| --- | --- |
| [20240203-110809-5046fc22](https://github.com/wezterm/wezterm/releases/download/20240203-110809-5046fc22/WezTerm-macos-20240203-110809-5046fc22.zip) | `e77388cad55f2e9da95a220a89206a6c58f865874a629b7c3ea3c162f5692224` |
| [Nightly](https://github.com/wezterm/wezterm/releases/download/nightly/WezTerm-macos-nightly.zip) 20261121-002403-ee6f3044 | `b617e93bcca4fa8d7492bbcbf485d122589f413387c72adb83c746ec9192723a` |

The nightly URL moves. A different build is a new comparison. Check the GUI executable digests in each record before comparing callers. Collecting the dependencies can require network access. The Python readers work independently of those downloads.

```sh
cargo build --locked --manifest-path research/keyboard/Cargo.toml -j 2
python3 -I research/native.py research/keyboard/target/debug/keyboard-observer "$STABLE_APP" "$NIGHTLY_APP" > field-run/native.json
python3 -I research/read_native.py field-run/native.json
npm ci --prefix research/ink --ignore-scripts
python3 -I research/ink_field.py "$NIGHTLY_APP" > field-run/ink.json
python3 -I research/read_ink.py field-run/ink.json
python3 -I research/ink_field.py --echo "$NIGHTLY_APP" > field-run/echo.json
python3 -I research/read_ink.py field-run/echo.json
```

The [original npm protocol](https://github.com/promptctl/terminal-capabilities/blob/eb855731ca38322cf084eae67d8f66e3b2c4f4d4/research/read_npm.py) predates stricter link and shared-stream replay checks. The [E18 recorder](https://github.com/promptctl/terminal-capabilities/blob/71efa1c81a7934bb2011a8ecc3c72bd53c96bf24/research/ink_field.py) predates the ECHO option. The excluded [fzf pilot](https://github.com/promptctl/terminal-capabilities/tree/04088d22f004690a50495e0174c34fce2c0c01c2/research) and [Ink pilot](https://github.com/promptctl/terminal-capabilities/tree/6304d0db84a93c840a7ed153a8a495242cffcdff/research) retain the instruments that failed. Use the current readers for the published records.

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

## Checking a prediction against an application

Before turning a finding into advice, name the recipient and predict an outcome it could disprove. Keep the earlier measurement. Register a narrower comparison for the first boundary the earlier method could not see.

1. **Follow the task.** Run an installed program or a minimal caller of the real library. Record the difference. Use a positive control and a consequential failure or interruption. Demonstrate that the input matters, for example by omitting the paste needed to select the right record.
2. **Map the actual route.** Draw each writer through formatters to final sinks, including destinations shared by multiple descriptors. Identify the interactive endpoint and input owner separately. Check the machine document, human diagnosis, hook or next interaction at its recipient. Preserve each complete sink through exit.
3. **Record when it happened.** Distinguish a request, native response, relay hold, release, caller return, frame write, visible paint and successor read. State the observer and clock for each. Label induced delay or silence. Observe line discipline and mode state independently where the two can interact. A mode command, a mode report and an effect may disagree.
4. **Follow the handoff.** Let the endpoint process the last writes. Test the next real action without flushing. If the observer is a raw reader, compare it with an application that can establish its own state on return, as [ZLE did](findings.md#f25). Observe the application's restoration before restoring the fixture. A clean fixture after reset says nothing about the state the program left.
5. **Act on a mismatch.** If an outcome failed with controls intact, retain the failure. If the instrument discarded the observation, exclude that attempt, revise the procedure and collect new evidence. Change one plausible cause, check the contrary outcome, then revise the affected design assumption and acceptance test. Keep separate findings for effects that can vary independently.

[The field study](../design-docs/10-field-study.md) follows this sequence from the native delay to a new caller, a failed capture, a revised instrument and an echo comparison.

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

[Remote PTY delivery](implementation/D9.4.md) pairs a direct PTY with an actual OpenSSH guest and records first visible paint, return origin and late input. Replay the paired evidence with `python3 -IB research/implementation/remote_pty_read.py`. The reader uses no remote system or detector.

[Ordered layers](implementation/D9.1.md) compares an installed renderer with private tmux and Screen PTYs, including reversed nesting, and with the [transport controls](foundations/transport/study.md). Replay the wire, grid, responder and four forwarding choices using `python3 -IB research/implementation/layers_read.py`. The study includes the commands for fresh collection and reader challenges.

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

[Installed descriptions](implementation/C1.1.md) separate lookup from delivery in [F54](findings.md#f54). [Endpoint comparisons](implementation/C1.2.md) separate the handle, console mode, bridge and visible grid. Both include offline replay commands.

[C2 live queries](implementation/C2.md) compares named reports with pixels, responder defaults with selected cells, flags with actual input, and grid reports with the next printable character. The timing comparison separates host deadlines, first useful output and calibrated paint.

[C4 colour and text](implementation/C4.md) compares parser attributes and palette recovery with visible marks, grid positions and exact copied text.

[C3 interactive callers](implementation/C3.md) pair resized grids, screen transitions and independent frame scheduling with keyboard, mouse, focus and paste handoffs.

[C3 interaction](implementation/C3.md) separates the grid, screen, synchronized paint and input handoff. [C6 host effects](implementation/C6.md) checks recovery, notifications and shell navigation. [C8 adoption](implementation/C8.md) follows each installed caller to the next reader.

[C5 previews](implementation/C5.md) compares Sixel, Kitty and inline transport with independent pixels. [C7 selections](implementation/C7.md) checks tmux policy and isolated clipboard grants without using desktop data.

## Replay the 0.15.0 delegation assessment

[Q27 and Q28](questions.md#delegating-a-decision) compare first-frame choices and the eligibility of alternatives against the [release control](implementation/C8.md). [F81 and F82](findings.md#f81) describe the limits. Replay and challenge the records offline with Python alone.

```sh
python3 -IB research/implementation/delegation_read.py research/evidence/E78.json research/evidence/E80.json research/evidence/E81.json
python3 -B -m unittest discover -s research/implementation -p test_delegation.py
```

For fresh collection use Node 26.15.0 and the published archive. The [recorder](implementation/delegation.py) installs the archive offline in a temporary project and runs the [caller](implementation/delegation.mjs) there. Supply two unused output paths. The reader checks the archive against E78. A new version needs its own control.

```sh
trial=$(mktemp -d)
npm pack terminal-capabilities@0.15.0 --pack-destination "$trial" --ignore-scripts
python3 -IB research/implementation/delegation.py "$trial/terminal-capabilities-0.15.0.tgz" "$trial/span.json" "$trial/fallback.json"
python3 -IB research/implementation/delegation_read.py research/evidence/E78.json "$trial/span.json" "$trial/fallback.json"
```

## Replay hyperlink detection

[Display identity](implementation/D2.1.md) joins two executable observations to the source and cell comparisons and two actual XTVERSION replies to independent widget controls.

[tmux client delivery](implementation/D2.2.md) compares direct repaint and DCS passthrough at two positions on the same client and checks the installed caller separately.

[Replay one rule or audit the full catalogue](implementation/D2.3.md) with Python. Try `python3 -IB research/implementation/claims.py tmux/3.8a/native.delivery/on/true` for the installed switch from native delivery to wrapping.

## Replay colour decisions

[Colour per writer](implementation/D3.1.md) compares the same environment at two PTYs, typed descriptions, raw bit counts and user preferences. Run `python3 -IB research/implementation/depth_read.py research/evidence/E91e.json` to compare the public advice with each stream.

[Following a diagnostic](implementation/D3.2.md) compares an incumbent CLI, bare pipe and installed stage-aware caller using the same converter. Run `python3 -IB research/implementation/colour_path_read.py research/evidence/E92d.json` to check both sides of each transformation and the receiving cells.

[Windows writer processing](implementation/D4.1.md) replays the foreground masks and handle controls. Run `python3 -IB research/implementation/vt_writer_read.py research/evidence/E93f.json`.

[Writer adapters](implementation/D4.2.md) compare descriptors and widget frames. Run `python3 -IB research/implementation/adapters_read.py`.

[Logger beside JSON](implementation/D4.3.md) crosses CI, real paging, logger and descriptor. Replay with `python3 -IB research/implementation/logger_read.py`.

[Foreground writer validation](implementation/D4.4.md) pairs four displays with their measured writers and the installed caller. Replay F94 with `python3 -IB research/implementation/foreground_read.py`.

[F95 · Underline shapes on four paths](implementation/D5.1.md) · Replay with `python3 -IB research/implementation/shapes_read.py`.

[F96 · Independent line colour and reset](implementation/D5.2.md) · Replay with `python3 -IB research/implementation/tint_read.py`.

[F97 · A linked diagnostic and its clean neighbours](implementation/D5.3.md) · Replay with `python3 -IB research/implementation/spans_read.py`.

[F98 · Current registration and displayed link](implementation/D5.4.md) · Replay with `python3 -IB research/implementation/dispatch_read.py`.

[F99 · Competing actions under a stationary pointer](implementation/D5.5.md) · Replay with `python3 -IB research/implementation/overlap_read.py`.

[F100 · Independent defaults on each surface](implementation/D6.1.md) · Replay with `python3 -IB research/implementation/defaults_read.py`.

[F101 · Theme selection on the current surface](implementation/D6.2.md) · Replay with `python3 -IB research/implementation/theme_read.py`.

[F102 · Indexed palette readback and explicit recovery](implementation/D6.3.md) · Replay with `python3 -IB research/implementation/entries_read.py`.

[F103 · Ownership and interrupted appearance changes](implementation/D6.4.md) · Replay with `python3 -IB research/implementation/ownership_read.py`.

[F104 · Preview paint and a competing owner](implementation/D6.5.md) · Replay with `python3 -IB research/implementation/paint_read.py`.

[F105 · One-call CLI defaults and input handoff](implementation/simple.md) · Replay with `python3 -IB research/implementation/simple_read.py`.

## Replay layout decisions

[Coverage by recipient](coverage.md) · [F106 · Which grid?](implementation/D7.1.md) · `python3 -IB research/implementation/grids_read.py`

[F107 · Calibrate interior advance separately from edge behaviour](implementation/D7.2.md) · `python3 -IB research/implementation/calibration_read.py`

[F108 · Shared layout and logical copy through resize](implementation/D7.3.md) · `python3 -IB research/implementation/live_layout_read.py`

[F109 · Font coverage, shaping, display order and logical text](implementation/D7.4.md) · `python3 -IB research/implementation/glyphs_read.py`

[F110 · Detect reversible cursor and screen controls](implementation/D14.1.md) · `python3 -IB research/implementation/redraw_read.py`

[F111 · Scroll regions and retained history](implementation/D14.1a.md) · `python3 -IB research/implementation/regions_read.py`

[F112 · Nested attributes and selective resets](implementation/D14.1b.md) · `python3 -IB research/implementation/nested_read.py`

[F113 · Renderer frame decisions and recovery](implementation/D14.2.md) · `python3 -IB research/implementation/frames_read.py`

[F114 · Renderer adoption and remaining host checks](implementation/D14.3.md) · `python3 -IB research/implementation/adoption_read.py`

[F115 · Keyboard bindings from delivered events](implementation/D8.1.md) · `python3 -IB research/implementation/bindings_read.py`

[F116 · One dispatcher through a reader change](implementation/D8.2.md) · `python3 -IB research/implementation/input_loop_read.py`

[F117 · First paint and the next probe window](implementation/D8.3.md) · `python3 -IB research/implementation/frame_window_read.py`

[F118 · Picker ownership and the next accepted line](implementation/D8.4.md) · `python3 -IB research/implementation/picker_read.py`

[F119 · Pointer events at the editor target](implementation/D8.5.md) · `python3 -IB research/implementation/gestures_read.py`

[F120 · One connection across input, repaint and replacement](implementation/D8.6.md) · `python3 -IB research/implementation/connection_read.py`
