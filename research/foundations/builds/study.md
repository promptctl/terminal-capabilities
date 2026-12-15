# Version boundaries on installed builds

## Q07.1

Which parts of the source differences in E09 predict what a particular deployed build will do?

## M07.2

Use the paired tmux and Alacritty source locations in F07. Install released tmux builds into temporary prefixes on both sides of a documented boundary. Hold the workload, terminal description and settings constant across builds. Change only an applicable option on the same binary. Compare parsing, registered options and delivered bytes at a real attached client, including a labelled link and control text. Record origin, binary digests, build settings, active descriptions and cleanup. Compare any other installed release with the source expectation. Separate a proven patch from an unexplained difference.

A release number may predict the parser but miss a build setting, a missing description or a policy that suppresses actual forwarding. Require a fresh private server per case, a known frame with a positive neighbouring control and intact bytes on entry. Separate launch failure and invalid description from a feature negative. Keep any source-only comparisons explicit and activation independent of parsing.

## M07.2 protocol amendment before collection

For the tmux boundary, build official 3.2a and 3.3 release tarballs from verified upstream release assets into separate private prefixes. On each build, start a fresh private server with the same controlled `TERM=xterm-256color` and terminfo path. Attach a client through a disposable PTY and capture bytes emitted by the actual tmux client. Send the same synthetic OSC 8 hyperlink frame followed by plain control text from a pane. Record pane input, effective `allow-passthrough` setting, `show -s`/`show-options` results where supported, and exact client output. The positive neighbouring control is the plain text frame, which must arrive intact; a delivered hyperlink is judged from the exact OSC bytes in the client PTY, not from option registration or source parsing.

Use the same common configuration on every build; on builds supporting `allow-passthrough`, vary only that option off/on while keeping executable, description, frame and client path fixed. The pre-option build cannot be assigned either value, so record its observed default path as a separate condition rather than calling it the off control. Keep the older binary's unsupported-option response as an option-availability observation, not a feature-negative. Repeat the delivered-frame check with the already installed 3.8a binary. Inspect the paired 3.3a/3.4 `hyperlinks` source change and Alacritty 0.10.1/0.11.0 change in E09/F07; no installed Alacritty GUI is presumed, so these remain source-only unless an actual host is available. Retain only synthetic frame bytes, controlled option/description values, binary identities and timing. Reject output that lacks intact neighbouring control text, any changed descriptions/settings/build, or incomplete cleanup.

## F33 · Installed-build observations

`E28.json` contains five valid captures. The recorder built official tmux 3.2a and 3.3 source release tarballs in isolated prefixes, and also exercised the installed tmux 3.8a binary. Tarball URLs and SHA-256 digests, binary digests, configure choices, compiler/libevent versions, the outer terminal description, selected terminfo facts, settings, raw client output, capture window, process exit, PTY state and private-server cleanup are recorded. The system tmux build options are not exposed by its installed binary and remain unknown.

The common status/title/default-terminal configuration, workload, explicit `TERMINFO=/usr/share/terminfo`, and 80×24 client geometry were held fixed. The 3.2a release predates the option, so its default is an unavoidable unmatched setting and is reported separately from the 3.3/3.8a off/on interventions. The raw bytes resolve the central comparison. tmux 3.2a rejects `allow-passthrough` as an invalid option, yet its attached-client PTY received the exact synthetic OSC 8 open/close frame. tmux 3.3 has the option, reports its configured value, and delivers the same frame when set to `on` but not `off`. The installed 3.8a binary shows the same off/on contrast as 3.3. The adjacent `SAFE_CONTROL` text outside the passthrough frame arrived in every case. Therefore, in this tested path, a missing option does not mean passthrough is absent; a present option's setting gates delivery on the two later builds. Option registration, release label and delivered bytes are separate evidence.

The fixed outer description was `xterm-256color` in each run. Its installed terminfo record hash and selected extension observations are retained separately: `Ms` was present; `Hls`, `Smulx`, `Sync`, `Tc`, and `RGB` were absent. `Hls` absence did not prevent the raw OSC 8 passthrough in the `on` cases; this experiment exercises tmux's DCS passthrough route, not tmux's native hyperlink feature negotiation. M07.4 below tests native forwarding on 3.3a and 3.4. This passthrough comparison alone cannot test the Hls build condition. The later Alacritty build in E23 could not answer the earlier parser comparison. M07.3 below uses both original releases.

The attached tmux client exited 0 and the private server exited in every case. After client exit the disposable PTY had `PENDIN` set (termios field 3 changed) in all cases. The recorder records this adverse state, flushes only the disposable PTY's synthetic pending input, restores its original termios and verifies restoration before disposing the fixture. It does not claim the application left the PTY byte-for-byte unchanged. No user terminal or ordinary input was involved.

### Reproduction and replay

From the repository root, offline replay and its counterexample tests are:

```sh
python3 -I research/foundations/builds/read.py research/foundations/builds/E28.json
python3 -B -m unittest discover -s research/foundations/builds
```

The reader uses Python's standard library only. It verifies the collector digest, exact case matrix, expected option availability, setting and raw OSC bytes, neighboring control text, terminfo identity, exit, cleanup and the recorded PTY delta. The tests mutate delivered outcomes, raw bytes, neighboring control, case completeness, the old-build option observation and recorder digest; each mutation is rejected.

To reproduce the builds from the repository root on a POSIX host with a C compiler, make, `pkg-config`, libevent, ncurses, `infocmp` and system tmux 3.8a installed:

```sh
mkdir -p .lit/builds/src .lit/builds/prefixes .lit/builds/runs
curl -fL https://github.com/tmux/tmux/releases/download/3.2a/tmux-3.2a.tar.gz -o .lit/builds/src/tmux-3.2a.tar.gz
curl -fL https://github.com/tmux/tmux/releases/download/3.3/tmux-3.3.tar.gz -o .lit/builds/src/tmux-3.3.tar.gz
shasum -a 256 .lit/builds/src/tmux-3.2a.tar.gz .lit/builds/src/tmux-3.3.tar.gz
tar -xzf .lit/builds/src/tmux-3.2a.tar.gz -C .lit/builds/src
tar -xzf .lit/builds/src/tmux-3.3.tar.gz -C .lit/builds/src
(cd .lit/builds/src/tmux-3.2a && ./configure --prefix="$PWD/../../prefixes/tmux-3.2a" && make -j2 && make install)
utf8opt=--disable-utf8proc
if pkg-config --exists libutf8proc; then utf8opt=--enable-utf8proc; fi
(cd .lit/builds/src/tmux-3.3 && ./configure --prefix="$PWD/../../prefixes/tmux-3.3" "$utf8opt" && make -j2 && make install)
python3 -I research/foundations/builds/collect.py > .lit/builds/runs/fresh.json
python3 -I research/foundations/builds/read.py .lit/builds/runs/fresh.json
python3 -B -m unittest discover -s research/foundations/builds
```

The source archives are the official GitHub release assets; their observed SHA-256 values are retained in E28. The 3.2a build omitted optional utf8proc after an explicit enable failed because its header was unavailable. The 3.3 configure required `--disable-utf8proc`; those setup failures and the discarded first cleanup harness are summarized in `.lit/builds/failed/` and in the redacted published copy [failed/setup.json](failed/setup.json), excluded from E28. No third-party or system package was installed.

### Scoped implications

For A3, these observations support only the tested `allow-passthrough` version/settings facts for tmux 3.2a, 3.3 and 3.8a under one fixed client description. They do not justify a version range, native hyperlink support, a backport/fork label, or a rule for other descriptions and hosts. Keep the old version's observed implicit forwarding distinct from the later option gate. For C1.1, the actual `xterm-256color` description and its observed extension facts can be carried as separate host-supplied evidence; they do not alone determine whether the client emitted this OSC 8 frame. A direct observed frame remains necessary to support the delivery claim. The existing E09 Alacritty and tmux source findings remain useful for locating candidate boundaries, but source inspection alone does not verify a delivered effect.

## M07.3 · Installed Alacritty comparison

F33 left the earlier Alacritty builds at source level. Download the official macOS disk images for [0.10.1](https://github.com/alacritty/alacritty/releases/tag/v0.10.1) and [0.11.0](https://github.com/alacritty/alacritty/releases/tag/v0.11.0). Run each released executable in a separate temporary directory with the same private configuration, dimensions and ASCII stimulus. Use the built-in reference test to record the bytes from the synthetic child and the final grid [before](https://github.com/alacritty/alacritty/blob/2844606db8201d40462a01b29299ac3c5a52c523/alacritty/src/window_context.rs) and [after](https://github.com/alacritty/alacritty/blob/8dbaa0bbd308a72075910ff32d8ffcca09ae3529/alacritty/src/window_context.rs) the parser change. Compare the sequence `[there] [there]` with OSC 8 around the first word alone. Use a non-URL label, explicit ID, local synthetic destination and no clicking. The two builds may or may not store the link differently despite E09's code difference.

Require the exact PTY stimulus, a clean application exit, equal grid dimensions, both labels in sequence including all brackets and the unlinked duplicate, and a readable cell dump. Record build and image digests, effective TERM/description, source, profile, grid and timing. Retain each cell of the sample including both neighbours. If the fixture cannot run or the controls fail, preserve the failure and exclude that comparison. A change in per-cell URI metadata with intact controls supports only the claim that the engine stored a target there. It cannot establish activation, visible decoration, behaviour in a different build, or the first release that included the change.

### Recording path correction

[The first attempt](failed/missing-recording.json) looked for `recording`. Both builds wrote a grid and the child metadata before exiting, but [the event loop](https://github.com/alacritty/alacritty/blob/8dbaa0bbd308a72075910ff32d8ffcca09ae3529/alacritty_terminal/src/event_loop.rs) calls the byte capture `alacritty.recording`. The collector discarded both private directories on exit, so a new capture is required. Correct only the path. Keep the same measurements and rejection criteria.

### F33 · Release grid comparison

Both official macOS builds passed strict code signature verification and reported the expected E09 revision prefixes, `2844606` and `8dbaa0b`. [E28b](E28b.json) retains the complete 66-byte stimulus and reference recording, the 15 cells in each sample, and the digest of each full grid. Both processes exited zero. The 40 × 8 grid, TERM value, installed description digest and synthetic child write matched on macOS 27.3 arm64.

| Installed build | First label, columns 2–6 | Brackets, separator and second label |
| --- | --- | --- |
| 0.10.1 | No stored target | No stored target |
| 0.11.0 | Every letter stored ID `sample` and URI `https://synthetic.invalid/id` | No stored target |

Thus the E09 parser difference predicted per-cell storage on these builds. Gesture activation remains unmeasured here. For A3, retain the exact release and method with the storage claim. A4 still needs a gesture and edge checks as illustrated by [F27](../macos/study.md#f27).

Run `python3 -IB research/foundations/catalogue.py builds --details` to compare the two grids, five passthrough cases and four native tmux cases. To collect again, put the two release images named `Alacritty-v0.10.1.dmg` and `Alacritty-v0.11.0.dmg` in a private directory. Compare the SHA-256 digests with E28b. Copy each Alacritty.app into that directory as `v0.10.1.app` and `v0.11.0.app` respectively, then eject both images. From the repository root run `python3 -IB research/foundations/builds/alacritty.py /path/to/private-directory > new-grid.json`. This opens two temporary test windows in succession. Check the result with `python3 -IB research/foundations/builds/read.py new-grid.json`.

## M07.4 · Native tmux hyperlink feature

E28 established delivery through the DCS passthrough option. This protocol tests tmux's native OSC 8 feature handling in the E09 3.3a/3.4 boundary. Competing explanations are that the newer client feature table enables forwarding, or that the apparent boundary instead comes from the advertised terminal description, a changed server setting, an altered stimulus, or a setup/cleanup failure.

Build the official 3.3a and 3.4 release assets into separate private prefixes under `.lit/builds`; retain verified source archive digests, configure choices, compiler and libevent versions, and binary digests. Use the same available toolchain, matching configure options, a fresh private server and attached 80×24 client for each run. Fix `TERM=xterm-256color`, terminfo record, server options, pane workload and client settings. Send a literal OSC 8 open/close sequence around synthetic text, outside any tmux passthrough wrapper, with adjacent `SAFE_CONTROL` text. On each exact binary, compare the default client feature set with the single explicit `hyperlinks` client feature enabled (for example, `attach-session -T hyperlinks`). Record the effective client feature list, exact description and geometry reported by that attached client, pane input bytes, exact raw bytes received on its PTY, duration, exit and cleanup. Do not infer delivery from source, option acceptance, or a feature bit alone.

E28c is valid only if all four cells use the same literal frame, `SAFE_CONTROL` arrives intact in every cell, the client actually attaches with the requested 80×24 description, each build has a stable binary identity across its feature settings, the declared feature intervention is read back as applied, and each private server/PTY is cleaned up or its adverse cleanup state is retained. A failure of any control is a setup failure, not a negative forwarding result. Keep release conditions and any changed output explicit; a changed frame with all controls holding supports only this tested version, description and client feature configuration. It says nothing about activation, visual decoration, arbitrary terminal descriptions, or the first release containing the code. The experiment must retain only synthetic text and terminal protocol bytes.

The registered evidence ID is E28c and the finding is the native-feature supplement to F33. After protocol registration, collect to the fresh path `.lit/builds/runs/native-fresh.json` with `python3 -IB research/foundations/builds/native.py > .lit/builds/runs/native-fresh.json`, then replay it with `python3 -IB research/foundations/builds/read_native.py .lit/builds/runs/native-fresh.json`; validate changed outcomes and broken controls with `python3 -B -m unittest discover -s research/foundations/builds`.

### M07.4 evaluation amendment

The first four-cell capture showed that tmux 3.3a accepts `-T hyperlinks` syntactically but does not report `hyperlinks` in the attached client's effective feature list. That requested arm is therefore a feature-recognition/setup contrast, not a feature-enabled delivery condition. Preserve its bytes and report the failure explicitly; do not compare its delivery outcome as if the feature were applied. The `3.3a` default arm and both `3.4` arms remain interpretable if their fixed controls hold. For delivery, recognize OSC 8 from the actual raw output even if tmux rewrites the supplied hyperlink ID. This amendment re-evaluates the existing capture only; it authorizes no repeat live run.

### F33 · Native feature result (E28c)

[E28c](E28c.json) records the four original attached-client captures, build provenance and exact PTY output. Official archives were tmux 3.3a (`e4fd347843bd0772c4f48d6dde625b0b109b7a380ff15db21e97c11a4dcdf93f`) and tmux 3.4 (`551ab8dea0bf505c0ad6b7bb35ef567cdde0ccb84357df142c254f35a23e19aa`), both built with Apple clang 21.0.0, libevent 2.1.13, `--disable-utf8proc`, `make -j2`, and separate isolated prefixes on macOS 27.3 arm64. Both builds used the same synthetic plain OSC 8 frame, `xterm-256color`, 80×24 client, private configuration and actual attached-client PTY. Passthrough was unset. The neighboring `SAFE_CONTROL` text arrived intact in all four captures.

| Build | Request | Feature reported by attached client | Raw OSC 8 delivery |
| --- | --- | --- | --- |
| 3.3a | default | absent | absent |
| 3.3a | `-T hyperlinks` | absent | absent; excluded because the requested control did not apply |
| 3.4 | default | absent | absent |
| 3.4 | `-T hyperlinks` | present | present |

In the 3.4 enabled case the client output contains the OSC 8 open with destination `https://synthetic.invalid/id`, `LINK`, the close, and `SAFE_CONTROL`; tmux rewrote the supplied ID from `sample` to `tmux1`. Therefore the valid evidence supports a bounded result: this tmux 3.4 build forwarded the tested OSC 8 frame when its attached client reported `hyperlinks`, and did not forward it in the tested default condition. The 3.3a default capture is a valid no-feature/no-delivery observation. Its explicit request is preserved as a failed feature-application control, not a negative forwarding result. The evidence does not identify an activation action or appearance, arbitrary terminal descriptions, other builds, or the first supporting release.

Each client exited zero and its private server was cleaned up. The disposable PTY reported termios field 3 changed with `PENDIN` set after each client; the recorder flushed only that fixture, restored its original termios, and verified restoration. The initial JSON summary incorrectly required the unchanged `sample` ID and therefore marked 3.4's rewritten-ID frame absent. It is retained at [failed/native-first.json](failed/native-first.json), SHA-256 `4fe320efbf0940e6a0271be42c149c38d2486ec07ce6e43b9e546eb22c9c2b12`. E28c retains corrected summaries derived from those raw bytes, the initial capture and recorder digests, and the amendment provenance; no live run was repeated.

Replay the published record and controls from the repository root:

```sh
python3 -IB research/foundations/builds/read_native.py research/foundations/builds/E28c.json
python3 -B -m unittest discover -s research/foundations/builds
```

The standard-library reader validates the raw sequence, neighboring text, reported client feature list, applied intervention, identical build/configuration across each pair, and cleanup. It accepts changed valid raw outcomes and feature readbacks, and rejects stale summaries, failed adjacent controls and incomplete cleanup. To collect again on macOS, use the prerequisites from M07.2, with a fresh scratch directory. Check the official archive digests above before extracting. Both builds must use the same toolchain.

```sh
mkdir -p .lit/builds/src .lit/builds/prefixes .lit/builds/runs
for v in 3.3a 3.4; do
  curl -fL "https://github.com/tmux/tmux/releases/download/$v/tmux-$v.tar.gz" -o ".lit/builds/src/tmux-$v.tar.gz"
  shasum -a 256 ".lit/builds/src/tmux-$v.tar.gz"
done
```

Once verified, build both into isolated prefixes and compare their attached clients.

```sh
for v in 3.3a 3.4; do
  tar -xzf ".lit/builds/src/tmux-$v.tar.gz" -C .lit/builds/src
  (cd ".lit/builds/src/tmux-$v" && ./configure --prefix="$PWD/../../prefixes/tmux-$v" --disable-utf8proc && make -j2 && make install) || break
done
python3 -IB research/foundations/builds/native.py > .lit/builds/runs/native-fresh.json
python3 -IB research/foundations/builds/read_native.py .lit/builds/runs/native-fresh.json
```

### F33 replication during A3

The [A3 comparison](../../implementation/A3.md) repeated M07.2 and M07.3 on fresh private fixtures. [E28d](E28d.json) retained both old archive hashes, all three binary hashes and all five delivery outcomes. The clients left PENDIN set and the fixture restored each PTY. [E28e](E28e.json) matched the original images, signed builds, child stimulus, TERM and grid dimensions. The earlier build stored no target. The later build stored the expected target on columns 2–6 alone. These replications add no version interval or activation evidence. The M07.3 collector prints its original E28b identifier. Only that metadata field was relabelled E28e when filing this run.

Run `python3 -IB research/foundations/catalogue.py builds --details` to read the original and new observations together.
