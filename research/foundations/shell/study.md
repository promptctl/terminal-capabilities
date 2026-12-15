# Who records a shell command?

## Q15.1

Which participants emit command boundaries, consume them and let a person navigate to the right output and status?

## M15.1

Use a disposable interactive shell, stable prompt, two harmless commands with distinct output markers and successful and failing exits. Compare no integration, explicit shell integration and host-provided integration, then introduce a private pane and a controlled duplicate. Hold the visible workload fixed. Observe marks leaving the shell and reaching the host separately. Check an actual command consumer’s marks, navigation, selection, exit status and duplicates against the independently recorded command output. A second emitter might create extra entries or be deduplicated by the host.

Require correct command outcomes, identifiable rows, initial and final prompts, a working positive navigation control and session cleanup. A missing observer or bad command invalidates that comparison. A missing mark after an intact control is an observation about that route. Attribute status, navigation and decoration separately to the participating components.

## M15.1b

The initial pane arm failed before its first prompt. In the isolated environment `infocmp xterm-kitty` could not find the outer description. Supply the host's bundled description to the new tmux client and record its digest. Gate the pipe observer on the shell entering its private startup file. Keep the direct observations and compare them with this separate pane series. The description and pane now change together. Attribute loss only where both sides of the same pane can be observed.

## M15.1c

The [first pane observer](failed/host-navigation.json) reached the last prompt and timed out before it could pair the first outer navigation with a selection. Read kitty's last output and status as before. Compare **tmux's own** OSC 133 status and copy-mode `previous-prompt` operation with the no-integration case. Inspect the selected line after each jump and compare with commands already validated by their markers and exit statuses. Verify the reader can reach both command prompts with a positive emitter. Keep the final terminal’s scroll and selection through the alternate screen unmeasured when they cannot be paired. The shell-to-pane recording and the pane-to-host recording still refer to the same prompts. Verify the private session exited.

## M15.1d

The explicit emitter supplied the correct failure status to tmux but its prompt jumps stayed at the final empty prompt. The bundled emitter supplied status **and** navigable prompts. One difference was where they wrote the prompt marker. Another was the command metadata. Repeat the explicit pane with the same bare C and D marks, moving only A from the pre-prompt hook to the start of the prompt string. Compare both output streams, status and three jumps with the explicit pane in E34b. Preserve the same marker sequence and visible commands. Discard a comparison whose workload, emitted mark content, description or geometry differs. A change would implicate prompt placement without establishing a particular parser mechanism.

## F39

**Moving the prompt mark changed which commands tmux could find.** With the explicit Zsh hook the last recorded status was 7, but three jumps stayed on the empty prompt. With A in the prompt string instead, jumps reached `bad`, `good`, then stayed at `good`. The OSC 133 payloads in both cases were A, C, D;0, A, C, D;7, A. The visible workload, description and status matched. A recorder that counted marks would miss the difference. We did not retain intervening cursor bytes, so the exact erasure or parsing mechanism is unresolved.

| Zsh 5.9 emitter | kitty 0.51.1 direct, last status and selected output | tmux 3.8a status and previous prompts | Marks entering outer host from pane |
| --- | --- | --- | --- |
| Disabled | 0 and both commands mixed | Empty, no movement | None |
| Shell pre-prompt hook | 7 and BETA only | 7, no movement | None |
| Host-supplied Zsh module | 7 and BETA only | 7, bad then good | None |
| Both | 7 and BETA only | 7, bad then good | None |
| Shell mark embedded in prompt | Unmeasured | 7, bad then good | None |

The host-supplied module ran inside the disposable shell as described by [kitty's manual integration](https://sw.kovidgoyal.net/kitty/shell-integration/). Automatic injection was disabled. [E34a](E34a.json) observes four direct launches. The first pane failed and is excluded. The direct selector after the failing command returned 32 BETA markers with either emitter, 64 mixed markers without integration. Two simultaneous emitters doubled the marks without adding an observable navigation stop. The first two jumps selected BETA then ALPHA, 32 markers each. The third stayed on ALPHA. That bounds what the tested selector exposed. It does not establish global deduplication.

[E34b](E34b.json) and [E34c](E34c.json) compare `pipe-pane` at shell output with the tmux client's PTY, kitty's [last command output](https://sw.kovidgoyal.net/kitty/remote-control/) and the [tmux status and navigation controls](https://man.openbsd.org/tmux). Kitty kept status 0 and selected no markers in every pane case, including the actual failure. Its reported `at_prompt` stayed false even on direct paths with working navigation. The relay itself occupied the foreground, limiting interpretation of that flag. All nine retained shells reached their prompts and exited normally. The pane sessions ended. No ordinary shell history, paths, credentials or input are needed for replay.

A2, B1 and C6.5 should name the shell session, emitter, prompt redraw, intervening pane and consumer. A writer contemplating additional marks needs the current emitter's cooperation. The outer consumer's silence is consistent with working integration one hop earlier. Record relative placement when testing prompt editing. Keep navigation, status and decoration separate.

### Reproduction

```sh
python3 -I research/foundations/shell/read.py research/foundations/shell/E34a.json research/foundations/shell/E34b.json research/foundations/shell/E34c.json
python3 -B -m unittest discover -s research/foundations/shell
python3 -I research/foundations/shell/collect.py /path/to/kitty.app --direct > fresh0.json
python3 -I research/foundations/shell/collect.py /path/to/kitty.app  > fresh1.json
python3 -I research/foundations/shell/collect.py /path/to/kitty.app --embedded > fresh2.json
python3 -I research/foundations/shell/read.py fresh0.json fresh1.json fresh2.json
```

Use the [same private host build](../colour/study.md#reproduction) with /bin/zsh and tmux in /opt/homebrew/bin. The [first instrument](https://github.com/promptctl/terminal-capabilities/blob/8477fe3366da4b96e6effac2038297879b8e831d/research/foundations/shell/collect.py) proceeded from the four direct arms into the failed pane. The [second](https://github.com/promptctl/terminal-capabilities/blob/e9c47d73ea1dad308a0431f82d48dbc78d4c9d53/research/foundations/shell/collect.py) measured the pane. The current script runs each series independently.
