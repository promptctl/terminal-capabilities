# Foundational terminal comparisons

**Start with [the counterexamples](model/study.md).** Each pair asks whether a caller could have predicted the result before acting. Then follow one operation across the studies below. The [design synthesis](../../design-docs/11-foundations.md) separates the changes we propose from what the instruments actually observed.

## Replay without a terminal

From the repository root, use Python 3.10 or newer with the standard library. Each command reads retained evidence. No terminal application, account, Node installation or network is needed for replay.

```sh
python3 -IB research/foundations/catalogue.py
python3 -IB research/foundations/catalogue.py model input --details
python3 -IB research/foundations/catalogue.py --tests
```

The first command checks the question and method references and runs each study’s reader. The second shows what the reader derived. The third also substitutes missing evidence, failed controls or changed outcomes in memory. Its Linux serialization test needs a POSIX system for a private PTY. Select any combination of study folders. [The project report](../report.py) traces these results alongside the earlier research. A trace says a comparison exists. It does not imply complete coverage.

## Find a question, method, instrument and result

Each study starts with its question and registered procedure, followed by amendments and the evidence behind its finding. Open the folder for the recorder, independent reader, tests and retained data. The IDs identify comparisons across revisions. A suffix on an evidence ID distinguishes captures. The study states which arms are usable.

| Question | Comparison and method | Evidence | Boundary tested |
| --- | --- | --- | --- |
| Q26.1 | [M26.1 • Model](model/study.md) | [E21](model/E21.json), E26, E32 → F26 | Which circumstances can the writer distinguish? |
| Q13.1 | [M13.1 • macOS](macos/study.md) | [E22](macos/E22.json) → F27 | Native replies, underline pixels and actual link scope |
| Q13.1 | [M13.2 and M13.2b • Native Linux](linux/study.md) | [E23, two Ubuntu builds](linux/evidence/README.md), [E23b](linux/evidence/E23b.json) → F28 | Native applications on Xvfb, VTE policy, screen restoration and kernel console memory |
| Q13.1 | [M13.3 • Windows](windows/study.md) | [E24](windows/E24.json) → F29 | Console devices, standard handles, redirected streams and ConPTY |
| Q13.1 | [M13.4 • WSL](wsl/study.md) | [E25](wsl/E25.json), [desktop pairs](wsl/paired.md) → F30 | Which observations cross the bridge between the two operating systems? |
| Q13.1 | [M13.5 • Browser](browser/study.md) | [E26](browser/E26.json), [products](browser/products.json) → F31 | Handler replacement, callback history and resize propagation |
| Q16.1 | [M16.1 • Transport](transport/study.md) | [E27a–c](transport/), [clicks](transport/clicks.json), [container](transport/container.json) → F32 | Writer, pane and client dimensions, local replies and activation |
| Q07.1 | [M07.2–4 • Installed builds](builds/study.md) | [E28](builds/E28.json), [E28b](builds/E28b.json), [E28c](builds/E28c.json) → F33 | tmux passthrough, Alacritty cell targets and native tmux links |
| Q19.1 | [M19.2 • Caller policy](policy/study.md) | [E29](policy/E29.json) → F34 | Defaults, overrides, failure costs and observed decisions |
| Q14.1 | [M14.1 • Shell widget](widget/study.md) | [E30](widget/E30.json) → F35 | What the returning editor actually accepted |
| Q17.1 | [M17.1 • Input](input/study.md) | [E31c](input/E31c.json) → F36 | Who received the answer, which key arrived and when the picker appeared |
| Q11.1 | [M11.1 • Clipboard](clipboard/study.md) | [E32](clipboard/E32.json) → F37 | Independent grants, response content and a synthetic provider’s state |
| Q12.1 | [M12.1 • Progress](progress/study.md) | [E33](progress/E33.json) → F38 | Visible bar, alert count, ignored messages and dismissal |
| Q15.1 | [M15.1 • Shell](shell/study.md) | [E34a–c](shell/) → F39 | Prompt location, command status, navigation and duplicate emitters |
| Q10.1 | [M10.1 • Images](images/study.md) | [E35a–b](images/) → F40 | File visibility at the resolver and placement after refresh, resize and deletion |
| Q18.1 | [M18.1 • Colour](colour/study.md) | [E36](colour/E36.json) → F41 | Reported defaults and the effective colours of specific cells |

## How to challenge a result

1. **Find the exact comparison.** Begin with the question and procedure in the study. Check the original [question register](../questions.md), [method requirements](../README.md#what-we-publish) and [field evidence](https://github.com/promptctl/terminal-capabilities/tree/0620b05dee5efc16f881b160009d8c42885ffd58/research) if the result relies on earlier work. The initial plans preceded collection. A pilot log distinguishes exploratory changes from controls registered in advance.
2. **Try a different explanation.** For example, read E34b and E34c with `python3 -IB research/foundations/catalogue.py shell --details`. Compare the explicit hook to the embedded mark. Check the shell payloads, the host payloads, status and navigation independently. The mark stream alone cannot distinguish the outcomes.
3. **Change the outcome while keeping the controls.** In a copy of a record, change the callback, placement, accepted value or rendering. The relevant reader should report the different outcome. Remove the ordinary-key control, positive link or calibration instead and the comparison loses its basis. Published-record checks can still detect changes to the historical evidence.
4. **Collect only for a new observation.** Each study gives prerequisites and a fresh-output command. Collectors open private PTYs, application windows or disposable hosted jobs. Some require screen access or targeted input. Inspect the procedure before use. Supply a new record name, preserve the original, inspect for personal data and identify what changed. A fresh result has its own scope even if the bytes match.

[The shared browser harness](chrome.mjs), [native window observer](surface.py) and [SSH channel](channel.py) belong to the research instruments. The library need not bundle them. Their controls establish particular effects in a private fixture. A script-generated key does not measure a physical keyboard, an in-page alert does not measure OS notification delivery and an unavailable host supplies no negative capability evidence.

## Recover the registration history

The merged tree is sufficient for offline replay. For the sequence of registrations, pilots and corrections, fetch the [field study](https://github.com/promptctl/terminal-capabilities/pull/4) and [foundations](https://github.com/promptctl/terminal-capabilities/pull/5) pull request histories. A squash merge preserves their final file contents in one commit. The original commit order is available through the pull request refs.

```sh
git fetch origin refs/pull/4/head refs/pull/5/head
git log --reverse --oneline c0964da79435d5f1d7dc0e1215a8be591059de24..91cbb9b -- research/foundations/builds
git show e24afe4:research/foundations/builds/study.md
```

| Initial registration | Scope |
| --- | --- |
| [a7d564c](https://github.com/promptctl/terminal-capabilities/commit/a7d564cfdc83aeb3c756fdb71eb906d6476fd791) | Which past observations the proposed model confuses |
| [371a0ba](https://github.com/promptctl/terminal-capabilities/commit/371a0ba06028a2154d426e271d283cc253158cf7) | Shell widget and the returning input owner |
| [9c382ba](https://github.com/promptctl/terminal-capabilities/commit/9c382bafc95709b93e98585e000736f2457d3f97) | Windows and WSL, followed by [3954fd8](https://github.com/promptctl/terminal-capabilities/commit/3954fd86910cc3ffc19e5a8ad5d867145d97f78c) for the remote editor |
| [67d6fd0](https://github.com/promptctl/terminal-capabilities/commit/67d6fd0789b0d06e4bf61f0ff750524da3ded3b4) | macOS, browser, transport, input, clipboard, progress, shell, images and colour |
| [75c92e1](https://github.com/promptctl/terminal-capabilities/commit/75c92e19035ba146690a7760ce00e21fd3af3a00) | Installed builds and caller policy, followed by [e24afe4](https://github.com/promptctl/terminal-capabilities/commit/e24afe45aa41d98c0d05d0c8a99b882c98d44498) for Alacritty and [91cbb9b](https://github.com/promptctl/terminal-capabilities/commit/91cbb9bb62ede4a670230d9badf886b75ffa214d) for native tmux links |
| [bb64a9d](https://github.com/promptctl/terminal-capabilities/commit/bb64a9d8c90609472ae141a6d4e723fe526b5e5e) | Native Linux applications, followed by [a54d50c](https://github.com/promptctl/terminal-capabilities/commit/a54d50ce0c4e9e7152769be7cf8a7242be5b40d0) for the isolated kernel console |

The method sections describe the changes after registration. For example, the [Linux pilot log](linux/pilot-log.md) identifies exploratory changes to the observation method. An existing field outcome that motivated the [model comparison](model/study.md) is a known case, even when the projection was registered before extraction.
