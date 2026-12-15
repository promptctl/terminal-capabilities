# C8.4 · WSL process, Windows host and bridge

## Q13.1

**Which observations change between Windows, WSL, native Linux and an embedded terminal?** A host adapter must separate process, bridge and display. This study covers a named Ubuntu 24.04 WSL distribution and named Windows launch paths on the same fresh Windows Server 2025 runner image. A Linux-side marker does not establish which Windows renderer is active.

## M13.4 · Cross native Linux, WSL and Windows host paths

### Subject and scope

The observational unit is one fresh GitHub-hosted `windows-2025` VM, one isolated Ubuntu 24.04 WSL distribution, one exact checked-in POSIX probe, and each frontend path that can be installed and actually launched: Windows Terminal, VS Code connected to WSL, WezTerm, mintty and ConEmu. Compare its WSL child with the same script bytes and CLI used in the native Ubuntu 24.04 run. Then compare a native Windows child and a WSL child under one explicitly held Windows host/ConPTY harness. Record WSL generation/version, distro release/kernel, installation source and digest, launch argv category, host/app version, bridge, handle topology and marker presence. Hosts not successfully exercised remain unmeasured.

### Competing explanations

1. WSL processes inherit enough host identity and terminal behavior to be treated like the Windows frontend, and differences are only Linux-distribution differences.
2. WSL exposes Linux process/TTY semantics across a bridge whose host, launcher, environment forwarding, input, replies and resize can vary independently.

### Fixed workload and provenance

The POSIX child is `research/foundations/linux/probe.py`, invoked as `python3 -I ... --output <path>` from both native Ubuntu and WSL. Record the SHA-256 of that exact file in both records. Do not copy, patch or transform the child between the native and WSL runs. Use controlled inputs only and retain no raw host IDs, arbitrary environment values, usernames, paths, machine names or ordinary keystrokes. Include process, host, bridge, display and per-endpoint results as separate fields. Output files are on the disposable runner or its WSL-mounted workspace and are redacted before retention.

### Procedure and controls

1. In the Windows runner, record OS build/image version and `wsl --version`, `wsl --status`, and installed distro generation. Verify the distro name, WSL 2 generation and Ubuntu release before use. Install the official Ubuntu 24.04.5 WSL archive from `releases.ubuntu.com`, verify it against the matching official `SHA256SUMS`, and retain its digest. Use `curl.exe` for bounded downloads. If the unique distro name already exists, record a conflict and do not unregister it. If installation requires a reboot, fails checksum, network/setup or produces the wrong generation/release, record the failure and stop the WSL comparison; do not reinterpret it as a terminal negative.
2. Run the checked-in POSIX child natively on `ubuntu-24.04` and in the isolated WSL distribution with the same source digest and CLI. Run direct, redirected and pseudo-terminal cases where the actual host path permits them. Compare TTY/termios, per-fd TTY and grid observations, marker presence, exact bounded query replies, input bytes, resize reports and cleanup. Keep native Linux and WSL metadata separate.
3. Pair WSL against the actual retained Ubuntu 24.04 `gnome-terminal-direct` run and its exact `probe.py` digest. Under one Windows host harness and fixed grid/settings, run the native Windows child and WSL child in turn. Use the same synthetic queries, scripted input and one resize from 80×24 to 100×32. Observe the WSL child’s Linux-side dimensions and bytes, Windows host-side size request/response, and independent output writer. Record source and timing for each row/column/pixel measurement; zero, delayed, missing and unavailable are distinct states.
4. Attempt the named frontend paths independently. Windows Terminal can be obtained from its official release distribution; VS Code from its official ZIP; WezTerm from its official portable ZIP; mintty only from the runner’s installed Git for Windows distribution if present; ConEmu from its official portable distribution. Record package digests/version and invocation category. Do not enable extensions, authenticate accounts, install from an untrusted package source or send traffic outside the controlled localhost/child path. For VS Code, the WSL integration must actually start the child remotely; merely opening VS Code or launching a local shell does not count.
5. Where the runner exposes an interactive desktop surface, capture only the named test window and synthetic result. Otherwise record UI effect/activation as unavailable. API/PTY output alone cannot prove frontend drawing or clicking.
6. Unregister the unique WSL distribution and terminate only collector-started processes in `finally`; record cleanup success. Since the entire worker is ephemeral, do not alter a preexisting named distro if one is discovered; choose another unique name or record a setup conflict.

### Decision rule

Attribute a difference to WSL only when the executable bytes, distro release, child input and relevant Windows host are held fixed. Attribute a difference to a Windows frontend only when WSL generation/distro/probe match and the child-to-host path is observed. Environment marker presence is an observation, never proof of the renderer. A controlled reply/input/resize difference can support a scoped finding; a missing marker or blank response alone cannot establish absence. Report UI effects only from a direct UI observation. State which native Ubuntu or native Windows claims remain untested under the other bridge.

### Invalid runs and cleanup

Reject the paired comparison if the probe digest differs; the WSL distro is not the stated release/generation; the Windows build, host version, launch path or endpoint topology is unknown; the control stimulus or resize is not observed; a response is truncated; or cleanup fails. Preserve setup failures separately. An absent frontend, no interactive desktop, unavailable pixel measurement, delayed resize report, or missing marker is not silently dropped and does not generalize to other hosts. No operation may target a local user’s machine; all installations and state changes are confined to this disposable job VM and its uniquely named distro.

## M13.4b · Remote editor host

M13.4 kept all extensions off, which prevents a test of VS Code's remote WSL server. Add a separate arm with the same verified portable editor, a fresh profile and an empty extensions directory. Install only Microsoft's [WSL extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-wsl) via the [editor CLI](https://code.visualstudio.com/docs/configure/command-line) in that directory. Allow the official extension and server downloads for this arm. Retain extension identity, installed version and manifest digest. No account, user project or persistent state is required.

Launch [a remote folder](https://code.visualstudio.com/docs/remote/wsl) in the disposable distribution with a Linux-only terminal profile executing the same probe and arguments. The terminal must start inside the distribution. A local editor window or a Windows-side call to wsl.exe cannot satisfy the marker, PTY, script digest, input and cleanup controls. The alternative is a local launch, a different host, a missing remote server, or a profile that never activates. Retain a failed install, missing marker, absent Windows surface or invalid input as a setup or control failure. Interpret only the scope observed in M13.4. Include the extension and server in the disposable VM and distro cleanup.

### Editor installation and observer correction

Installing the extension by ID and then by verified VSIX both exited 1. For the next arm place the extension from the pinned official VSIX directly in the isolated extensions directory. Verify publisher, name, version and manifest digest, and retain the installation path category. This still requires an observed remote child. Allow 17 seconds to read its output after readiness because M13.4's input capture alone takes 12 seconds. In the [earlier run](https://github.com/promptctl/terminal-capabilities/actions/runs/49440757328) the outer eight-second wait expired even on a focused window. No negative input inference is possible for those attempts.

## F30 · What crossed the Windows bridge

The retained [E25](E25.json) was captured on run [49442387216](https://github.com/promptctl/terminal-capabilities/actions/runs/49442387216) from collector source commit [3e99646](https://github.com/promptctl/terminal-capabilities/commit/3e99646d8772bdf5c5b06fbdd76b46891026970a). Its six source digests match E24 and that revision; the PowerShell and C# sources use CRLF, while the POSIX probe uses LF. The WSL distro was the official Ubuntu 24.04.5 image, checksum-verified, installed as WSL 2 and unregistered after capture.

The WSL ConPTY arm used the 80×24 initial grid, received byte `78`, reported 100×32 after the one controlled resize, restored termios and completed child cleanup. This resize belongs only to the controlled bridge arm. The paired Ubuntu 24.04 `gnome-terminal-direct` probe used the same `probe.py` bytes and reports its own 80×24→120×37 dimensions. The WSL native-fd observations were asymmetric: fd 0 was a TTY at 80×24; fd 1 and fd 2 were not TTYs. The probe still had a controlling TTY, and `WSL_DISTRO_NAME` was present while Windows Terminal markers were absent. Those markers identify environment state only.

Windows Terminal, mintty and ConEmu each launched the child in WSL and delivered the exact synthetic key. Their observed TTY grids remained respectively 80×24, 100×27 and 80×25 over the input window; these are frontend launch observations, not controlled resize tests or a general ranking. WezTerm and the VS Code remote WSL path did not produce a ready child in this capture. No renderer claim follows from their status. All retained OSC 8 numeric IDs are width-preserving redactions; the JSON records the count and verifies output length. Screenshots are content crops, and their retained hashes are checked by the reader.

### What a Linux-side caller could tell

With redirected process streams all three descriptors reported no TTY. The same process had a controlling terminal measuring 120 × 30. Under the controlled ConPTY launcher, stdin was attached to a TTY while stdout and stderr were not. In Windows Terminal and ConEmu all three were attached. The WSL marker appeared on those paths. It cannot establish output topology.

GNOME Terminal on native Ubuntu returned a cursor position, device attributes, a version string and both default colours. The same script under the controlled WSL bridge received none of those five replies within the individual 250 ms windows. The positive cursor control failed there. This is a measured silence with unresolved cause. The two paths also differ in frontend and stream routing. They establish no general WSL limitation.

[Pair the two desktop hosts](paired.md) with the corresponding native Windows launches. The two children received the same response bytes within each host, even though the hosts differed from one another. The separate [mintty crop](mintty-wsl.png) shows part of the stimulus. That launch returned a mintty version reply. Compare it with the [Windows Terminal](windows-terminal-wsl.png) and [ConEmu](conemu-wsl.png) samples under their own recorded conditions. C1.2 and C3.1 should track the writer's descriptor, controlling terminal, host and observation boundary separately.

### Reproduction

Run `python3 -IB research/foundations/catalogue.py wsl --details --tests` to verify the shared probe digest against [native Ubuntu](../linux/evidence/ubuntu-24.04/E23.json), check the WSL and Windows records, and compare the matched desktop pairs. The [pilot log](../windows/pilots.json) includes earlier installation and launch failures. Use the [Windows collection instructions](../windows/study.md#reproduction) to produce both records on the same worker. The [remote launcher](remote.ps1) checks the isolated extension. Installation alone cannot establish a remote terminal.

For a fresh observation run `python3 -IB research/foundations/wsl/read.py /path/to/new/E25.json --pair research/foundations/linux/evidence/ubuntu-24.04/E23.json`. Keep the PNGs beside the record. If both named pairs passed their controls, run `python3 -IB research/foundations/wsl/compare.py /path/to/new/E25.json /path/to/new/E24.json research/foundations/linux/evidence/ubuntu-24.04/E23.json`. Keep the original records. Report a missing pair independently of the usable observations.
