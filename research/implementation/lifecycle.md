# C6.5 · Which integration can find the previous command?

[M15.2](C6.md#c65--q151--m152--e71) asks whether the editor can recover a selected prompt and status while the shell retains control of its marks and working directory. A second emitter can insert a spurious stop. A consuming pane can leave ordinary text intact while the outer selector has nothing to navigate.

## Native shell and pane controls

The [F39 reader](../foundations/shell/read.py) accepts the four direct runs of E34a and excludes its failed pane. In E34b and E34c, Zsh 5.9 sent the same OSC 133 payloads through the explicit pre-prompt hook and through an embedded prompt mark. In both cases tmux 3.8a recorded status 7. The hook's previous-prompt command stayed on the empty prompt three times. The embedded mark instead reached `bad`, `good`, then `good`. The outer kitty 0.51.1 selector had no output markers and its reported status remained zero. The double-emitter case produced twice the marks. [F39](../foundations/shell/study.md#f39) found no extra stop for that particular consumer.

## E71 · Integrated widget

The [collector](../foundations/shell/adopt.mjs) ran three synthetic commands with `/bin/sh` in an empty environment and captured their actual output and exit status. The fixture placed OSC 133 or 633 boundaries around each prompt, command, output and completion. The final command exited 7 and its completion mark deliberately omitted the status. An independent Previous button selected the prompt at an xterm.js marker and showed the received status. The observer read back the selection, row and displayed value after each click. OSC 7 carried a synthetic path only in controlled input. The public diagnostic recorded whether a directory was supplied.

[E71](../evidence/E71.json) used Node v26.15.0 on Darwin 27.3.0 arm64 with Chrome 159.0.8154.59, Playwright Core 1.66.0 and xterm.js 6.0.0. Both protocols produced these results. Rows are zero-based.

| Recipient | Received lifecycle marks | Three previous selections | Directory |
| --- | ---: | --- | --- |
| Direct | 14 | unknown at 4, bad at 2, good at 0 | Provided |
| Two copies per mark | 28 | unknown at 4, unknown at 4, bad at 2 | Provided |
| Directory withheld | 14 | unknown at 4, bad at 2, good at 0 | Absent |
| Nested pane | 14 | unknown at 4, bad at 2, good at 0 | Provided |
| Outer widget after consumption | 0 | No selections | Provided |
| Ordinary text control | 0 | No selections | Absent |

Each complete sequence contained four prompt starts, four command-input starts, three output starts and three completions. The displayed status was 0 for `good`, 7 for `bad` and unknown for `unknown`. All eleven widgets displayed the same commands and output and were disposed. Chrome disconnected without page errors.

These are configured editor handlers. The nested relay deliberately removed only lifecycle marks before replay to the outer widget. The duplicate condition repeated each mark. The different duplicate outcomes here and in F39 limit any inference about other consumers. The comparison supplies no product default for VS Code, tmux or another shell.

## Caller decision

The [public comparison](../../test/lifecycle.test.mjs) supplies a prior observation about this recipient, protocol and prompt placement to [planLifecycle](../../src/lifecycle.ts). A new recipient needs its own evidence. The owner declares whether it is the sole emitter. An ordinary writer cannot use either recommendation to send lifecycle or directory marks. An integrated owner can keep the directory private while emitting marks. Directory advice requires an explicit grant and a usable route for OSC 7. The caller supplies no raw path. The absence of an exit status stays distinct from status zero. Advice identifies the supported operation and skip reason. Only the host can observe a later navigation result.

## Replay and challenge

The [reader](lifecycle_read.py) compares raw frames, process outcomes, text, events, selected positions and displayed status. [Counterexamples](test_lifecycle.py) changed a displayed 7 to 3 while retaining the failed process and the D;7 mark. The result changed. Loss of the positive navigation control, missing ordinary text, canary disclosure and failed disposal each invalidated the comparison.

```sh
python3 -IB research/foundations/shell/read.py research/foundations/shell/{E34a,E34b,E34c}.json
python3 -IB research/implementation/lifecycle_read.py research/evidence/E71.json
python3 -B -m unittest discover -s research/implementation -p test_lifecycle.py
```

For a fresh capture use a POSIX host with Chrome and Node. Retain the result under a new evidence ID.

```sh
npm ci --prefix research/foundations --ignore-scripts
node research/foundations/shell/adopt.mjs > fresh-lifecycle.json
python3 -IB research/implementation/lifecycle_read.py fresh-lifecycle.json
```
