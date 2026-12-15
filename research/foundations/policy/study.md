# Weak evidence and actual decisions

## Q19.1

What happens to the recipient when a caller tries a feature with missing or contradictory evidence, and what does a mistake cost?

## M19.2

Classify every caller in the existing practice survey and E10 by action, authority, recipient and cost. Keep source observations distinct from live observations. With installed command-line and interactive callers, compare ordinary and forced output under absent, empty, false-like and conflicting settings, a stale terminal description, explicit denial and silence where applicable. Keep writer type and workload fixed within a pair. Record exact settings under test, versions, chosen action and what reached the recipient. Include ordinary content controls, a negative, and restoration for stateful calls. Use private configurations, terminating synthetic inputs and bounded response windows.

A common signal might dictate the same choice everywhere, or callers may disagree over precedence and the cost of a false positive. Compare to F04 and F20. Exclude a failed launch, missing control content or failed cleanup from the product finding. Separate changes in evidence from changes in the proposed preference policy.

## M19.3 · Controlled installed caller amendment (registered before capture)

M19.2 remains the registered classification method. This operational revision adds two available callers and narrows the live comparison to color preference, because both expose isolated explicit controls while keeping the operation and recipient fixed. The color comparison does not claim to test visual rendering; it observes bytes delivered to the actual stream/PTY. Source claims for every caller in `design-docs/01-current-practice.md` and E10 are classified separately from these live cases.

- **CLI:** installed ripgrep on one private synthetic text file with a matching line, an ordinary neighboring line and a nonmatch. Compare automatic output to a pipe under `NO_COLOR` missing, empty, `0`, and `1`; also `TERM=xterm-256color` versus injected stale `TERM=dumb`. Compare explicit `--color=always` and `--color=never` against those settings while holding the file, arguments and stdout pipe fixed. Retain stdout, exit status, match/control text, and whether SGR escapes arrived.
- **Interactive app:** installed fzf with two synthetic rows, a private home/config location, controlling PTY, separate result pipe and fixed 80×24 size. Accept the same first row in each case. Compare default policy with `NO_COLOR` missing/empty/`0`/`1`, `TERM=xterm-256color`/`dumb`, `FZF_DEFAULT_OPTS=--color=fg:green,hl:red,prompt:blue,info:yellow`, and explicit command-line `--no-color` against that forced default. Record exact PTY bytes, result bytes, observed query bytes, termios before/after, app exit and fixture restoration. The primary outcome is color SGR on the PTY; the selection is the content control. No color conclusion is inferred from the selected value.
- Use fresh temporary homes and isolated environment maps; do not read user configuration, process data, or ordinary terminal input. Do not install tools or answer unobserved terminal queries. Capture for at most 500 ms after the output settles; label an unanswered query as silence, never as denial. If a query, failed control row, missing selection, nonzero exit, or restoration failure prevents interpreting a color case, retain it as a failed setup and exclude it from the color comparison.

Before each capture record the tool version and binary digest. The CLI's recipient is its stdout pipe; the interactive recipient is the actual controlling PTY and selected-result pipe. `TERM=dumb` is an injected stale description, not a claim about the host. `NO_COLOR=0` and empty values are separate observations. A direct terminal reply is not used to justify a preference. This amendment is M19.3 because it fixes the callers, settings matrix, recipient and collection window beyond the general M19.2 protocol.

## M19.4 · PTY observation ownership correction (registered before rerun)

M19.3's color stimuli, settings, recipients, 80×24 grid, Enter action and 500 ms post-settle observation window stay unchanged. The first harness attempt found that Darwin revokes the controlling terminal for parent-side ioctl observation when fzf itself is the session leader and exits. Its results were discarded and the failed setup is retained in [attempt1.json](failed/attempt1.json).

For the rerun, launch a small synthetic wrapper as the private session leader, attach the disposable PTY to that wrapper, and run fzf as its child in the same session. The wrapper keeps the PTY ownership while it reads fzf's exit status and before/after termios, then restores and verifies the disposable PTY before exiting. The parent independently captures the bytes emitted through the PTY master and fzf's selected stdout. No additional terminal response is introduced. The color comparison is valid only when the wrapper reports the expected selection, a clean fzf exit, observable PTY restoration and the independent screen control.

## M19.5 · Interactive stimulus correction (registered before rerun)

M19.4 preserves the registered workload and outcome. The first wrapper run exposed two implementation errors recorded in [attempt2.json](failed/attempt2.json): Enter was written toward the PTY from its slave instead of injected through the PTY master, and ripgrep's `--color=always` syntax was incorrectly reused for fzf, whose flag accepts a color specification. For this rerun, the parent injects Enter through the master after the fixed 250 ms render interval. The fzf forced-default case uses the supported explicit specification `--color=fg:green,hl:red,prompt:blue,info:yellow`; the conflicting denial appends command-line `--no-color`. The workload, setting categories, recipients, reply policy and observation window remain fixed.

## M19.6 · Query response control and color-byte interpretation (registered before rerun)

M19.5's fzf cases did not consistently accept synthetic Enter while its bracketed-paste status query was unanswered. The query-response factor is now controlled explicitly: in the color matrix, observe the actual `CSI ? 2004 $ p` emitted on the PTY and return the fixed reset report `CSI ? 2004;2 $ y` only after seeing that query. Add one matched silence case with the same fzf settings and stimulus; leave the observed query unanswered for 500 ms, then send Enter. Record the query and exact response bytes separately. This lets the color matrix keep recipient behavior comparable while preserving an independent silence observation. The terminal response does not answer any color question.

Interpret color from actual SGR color parameters only (30–37, 38, 40–47, 48, 58, 90–97, 100–107); bold and reset parameters alone are not color. This corrects the first instrument's conflation of bold SGR with color. The first M19.5 output is excluded as a setup failure; the issue and discarded cases remain in `failed/attempt2.json`.

## M19.7 · Wait for the interactive content control (registered before rerun)

The first M19.6 matrix retained the required reset response and silence case, but several PTY runs received synthetic Enter before both rows were visibly delivered. Those cases lacked the required screen control and are retained in [attempt3.json](failed/attempt3.json), excluded from the comparison. The next capture waits until both literal synthetic rows `alpha` and `beta` are observed in the PTY output after the query policy is applied, then sends Enter. The wait is bounded at 1 second; absence of either row invalidates that case. The 500 ms silence interval remains after the observed query and before the content-control wait. No settings, frame, flags, preference, result recipient, or query response changes.

## M19.8 · Answer fzf's observed cursor-position requests (registered before rerun)

The M19.7 captures showed that fzf requests cursor position twice before drawing the item list. M19.6 controlled its bracketed-paste status query but not those CPR requests; the row control was not available before the key in most cases, so those cases are excluded and preserved in [attempt4.json](failed/attempt4.json). On the fresh isolated PTY the initial cursor is at row 1, column 1. The harness now answers each observed `CSI 6 n` with `CSI 1;1 R`, including in the silence case, then applies the registered bracketed-paste reset response or withholds only that one reply for the matched silence case. Wait for both rows after all requested CPRs have been answered before injecting Enter. Record every query and response in order. If the query count, row control, selection or restoration is incomplete, that case is invalid for the color comparison.

## F34 · Caller decisions, recipient cost and live controls

`E10`/`F19` pin 34 files from 21 repositories for the 19 caller cases in the survey. The rows below classify those source-described decisions; they are not claims that those installed versions ran here. The seven application-owned rules named later in the survey are listed separately. Detector packages in the survey provide evidence to callers and are not independent output recipients. The survey names rich-js, but its implementation was not inspected or inferred under this study's task restriction.

| Caller | Source-described decision and authority | Recipient and likely consequence if wrong |
| --- | --- | --- |
| Chalk | Per-writer color level from its detector and explicit level | Text stream; poor palette or escape codes in redirected data |
| terminal-link | Target stream's link-support boolean; OSC 8 or label/URL fallback | Human text; a caller that strips the fallback can lose the destination |
| Ora | Chosen output stream and separate spinner/glyph choices | Progress display; animation noise or less legible fallback |
| GitHub CLI | Stream, pager, theme, size and flags | Human or structured CLI output; escape contamination, ignored opt-out, or prompt/input interference |
| ripgrep | stdout TTY, `NO_COLOR`, flags and hyperlink format | Search output; display degradation or escape bytes in a downstream consumer |
| pip | Rich console and CI interactivity policy | Build log; repeated progress updates or loss of useful progress |
| HTTPie | Descriptor-specific state and curses-derived profile | HTTP response output; wrong formatting or pager handoff |
| Bubble Tea | Injected/detected profile, revised by terminal capability messages | First and later UI frames; transient wrong palette or missed update |
| Lip Gloss | Renderer destination, cached profile and overrides | Styled application output; colors chosen for the wrong writer |
| tview | Screen size plus mouse/paste mode lifecycle | Keyboard/mouse input; events lost or terminal state left enabled |
| Helix | Terminfo, user setting, version hint and keyboard probe | Editor styling and key input; underline degradation or wrong input interpretation |
| Ratatui | Grid and pixel dimensions supplied by its backend | Layout; clipping or geometry based on another handle |
| viu / viuer | Kitty/iTerm/Sixel/image-path checks | Image output; unsupported encoding, missing image or wrong scaling |
| Codex CLI | Stream, environment, terminfo, geometry and host facts | Diagnostic text; wrong explanation or unnecessary exposure of environment details |
| Textual | Forced console profile plus driver-owned mode/query lifecycle | Interactive screen/input; parser mismatch or failed restoration |
| IPython | Explicit color setting, prompt-toolkit depth and cursor replies | Prompt/render stream; stale palette or a late reply in the next prompt |
| htop | curses color availability and configured theme | Process monitor screen; low contrast or illegible colors |
| fzf | Renderer, theme/settings and terminal mode handling | Picker screen and line-editor input; visual change, lost paste framing or altered accepted edit |
| k9s | Forked tcell implementation and configured mouse preference | Resource-management UI; missing or misrouted mouse action |

Additional application rules in the survey are source observations: Git selects color around its pager and stdout; Node exposes per-stream TTY/environment behavior; Ink ties keyboard negotiation to its input lifecycle; btop has a TTY override and virtual-console heuristic; tmux overlays named feature rules on terminfo; Vim supplements built-ins with replies; Neovim combines terminfo, overrides and selective queries. Their recipients range from a pager to an interactive screen and input reader, so their costs range from ugly output to misrouted or stale terminal state. No installed behavior for these seven was measured here.

### What the installed programs did

E29 records ripgrep 16.0.0 writing to a stdout pipe and fzf 0.75.0 writing its screen to a controlling PTY. The same synthetic content and matching controls were retained in each matrix. Ripgrep `--color=auto` emitted no SGR under absent, empty, `0`, or `1` `NO_COLOR`, nor under `TERM=dumb`; the pipe already selected the plain path in this test. `--color=always` emitted color escapes even with `NO_COLOR=1` and with `TERM=dumb`. `--color=never` stayed plain. The match and neighboring `SAFE_CONTROL` text arrived each time. This proves actual escape bytes can be sent into a pipe when the caller forces them. It does not show a JSON parse failure: the fixture was text, not JSON.

In the fzf PTY cases the same `alpha` result was selected, both rows reached the PTY, the app exited zero, and the wrapper restored the isolated terminal attributes. With `NO_COLOR` absent or empty, SGR color parameters appeared. With `NO_COLOR=0` or `1`, only bold/reset styling remained. The injected stale `TERM=dumb` did not suppress color. A forced color specification produced colors, while command-line `--no-color` removed color parameters despite that forced default. Thus these two installed callers read superficially similar evidence differently: ripgrep's automatic output to a pipe was already plain, while fzf's interactive output distinguished an empty variable from nonempty false-like strings.

fzf sent two cursor-position requests and one bracketed-paste mode query in every case. The synthetic terminal returned row 1, column 1 for each observed cursor request. It returned a mode-2004 reset report in the color matrix; in the matched `silent-query` case it withheld only that mode report. The same row was selected and the same color output occurred in both. This is one bounded observation on the installed fzf build, not a claim that all missing terminal replies are harmless. The app enabled and reset mode 2004 in its output. The PTY's `PENDIN` flag remained set after the app exited; the wrapper recorded it, flushed only synthetic queued bytes, restored its initial termios and verified that fixture cleanup. It does not establish cleanup on a user's terminal.

### Consequence classes and policy implications

| Cost if wrong | Evidence in this programme | What it supports |
| --- | --- | --- |
| Cheap visual degradation | Source cases for Chalk, Ora, htop, Lip Gloss; live fzf SGR changes | A fallback palette or monochrome mode changes appearance; color presence is not permission for other protocols |
| Lost link destination | terminal-link fallback in F19; separate frame/click evidence in F02/F03 | Keep an actionable text URL when automatic link confidence is weak; source inspection alone does not establish a click |
| Damaged machine output | Live ripgrep `--color=always` bytes in a pipe | A forced text renderer can place escapes in a pipe; a machine-output contract must be explicit |
| State affecting later input | tview, Textual and fzf source lifecycles; E29's mode bytes and PTY delta; E30's accepted-buffer contrast | Query ownership, a direct reply and restoration evidence belong to the specific input path; a mode report or source check alone does not prove the next editor's accepted input |

F04's E05 is a detector result, not a live application effect: its redirected and PTY rows diverged, `NO_COLOR=1` left supports-color at level 3, and an empty force value changed the detector/Node answers differently. E29 narrows this picture to actual callers and recipients. It supports the existing design in [06-policy.md](../../../design-docs/06-policy.md) that destination, explicit intent, evidence and recommendation stay separate. For A5, retain the raw preference value and its source instead of collapsing empty, `0`, `1` and absent into one boolean; resolve it per target and operation. For A6, show the winning flag/config/environment source alongside the evidence it overrode. These observations do not establish a new global preference default; no universal default is proposed from this study.

F20 supplies an installed npm comparator from its separate [E15 study at the 0620b05 revision](https://github.com/promptctl/terminal-capabilities/blob/0620b05dee5efc16f881b160009d8c42885ffd58/research/findings.md#f20). npm 11.21.3 on Node 26.15.0 kept clean `npm ls --json` output parseable on separate pipes; when plain diagnostic lines shared stdout's pipe with JSON, the recipient parse failed even without color. With JSON piped and stderr on a PTY, npm emitted fourteen stderr SGR sequences under automatic color, `NO_COLOR=0` and `FORCE_COLOR=0`, but none under `--no-color` or `NO_COLOR=1`. This differs from fzf's E29 behavior, where `NO_COLOR=0` removed SGR from its interactive PTY, and from ripgrep's auto mode, which was plain on a pipe while `--color=always` added SGR there. The three results make the recipient and caller's override rules visible; they do not imply that one app's variable semantics should be copied by another. The npm shared-pipe failure was caused by stream sharing and plain diagnostic text, separate from E29's forced-color bytes.

### Replay and correction provenance

From the repository root:

```sh
python3 -I research/foundations/policy/read.py research/foundations/policy/E29.json
python3 -B -m unittest discover -s research/foundations/policy
```

For a fresh measurement on the same macOS build with Python 3.11 or newer, ripgrep and fzf on PATH, run `python3 -I research/foundations/policy/collect.py > new.json`, then `python3 -I research/foundations/policy/read.py new.json`. A fresh run reports its own post-exit flags. Only the archived file gets the additional identity and correction checks.

The tests include an altered but internally consistent valid color outcome that the reader accepts, plus broken content controls, missing interactive rows, false silence, failed cleanup and metadata tampering that it rejects. E29's original recorder digest is `f01f28aa52a3fb09b197034bafbc9a86bf5d9daa66e98cb06a11748e1d1bb1db`. After collection, its top-level `no_terminal_responses` summary was corrected because the actual cases include CPR and mode replies. The original record and collector are preserved under `corrections/`; [E29-metadata.json](corrections/E29-metadata.json) (SHA-256 `669ed231512be465ce728d3a1d60f2158b00dace53f6d1cb94a2ae669f092054`) binds the original record SHA-256 `e6ca17b388d9940706f2b2f157f4798daaf9cd733dbbc0c88f16c960a15bbef8`, corrected record SHA-256 `f66016a447f8951ebf2e6707e626500d5ef17509279a6ccc6bca1f22f0c97c62`, original recorder SHA-256 `f01f28aa52a3fb09b197034bafbc9a86bf5d9daa66e98cb06a11748e1d1bb1db`, and corrected collector SHA-256 `7fbe80058c6ca134eae61edc84693f7e9d283099e4f944be8533af7a0f614d88`. The raw terminal observations were not rerun or rewritten.

### M19.8 timing bounds recorded in E29

For precision, the final collector's bounded schedule is: 250 ms initial PTY observation; up to 200 ms to process observed query replies; 500 ms with the DECRQM 2004 answer withheld in the silence case; up to 1 second for both item rows to appear; then Enter and up to 3 seconds for fzf to exit. Each case's total monotonic elapsed time is recorded. The CLI commands have a 5 second subprocess timeout. This schedule supersedes M19.3's generic 500 ms post-settle observation wording; it is the actual M19.8 control used for E29.
