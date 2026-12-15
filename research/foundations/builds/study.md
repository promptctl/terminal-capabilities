# Version boundaries on installed builds

## Q07.1

Which parts of the source differences in E09 predict what a particular deployed build will do?

## M07.2

Use the paired tmux and Alacritty source locations in F07. Install released tmux builds into temporary prefixes on both sides of a documented boundary. Hold the workload, terminal description and settings constant across builds. Change only an applicable option on the same binary. Compare parsing, registered options and delivered bytes at a real attached client, including a labelled link and control text. Record origin, binary digests, build settings, active descriptions and cleanup. Compare any other installed release with the source expectation. Separate a proven patch from an unexplained difference.

A release number may predict the parser but miss a build setting, a missing description or a policy that suppresses actual forwarding. Require a fresh private server per case, a known frame with a positive neighbouring control and intact bytes on entry. Separate launch failure and invalid description from a feature negative. Keep any source-only comparisons explicit and activation independent of parsing.

## M07.2 protocol amendment before collection

For the tmux boundary, build official 3.2a and 3.3 release tarballs from verified upstream release assets into separate private prefixes. On each build, start a fresh private server with the same controlled `TERM=xterm-256color` and terminfo path. Attach a client through a disposable PTY and capture bytes emitted by the actual tmux client. Send the same synthetic OSC 8 hyperlink frame followed by plain control text from a pane. Record pane input, effective `allow-passthrough` setting, `show -s`/`show-options` results where supported, and exact client output. The positive neighbouring control is the plain text frame, which must arrive intact; a delivered hyperlink is judged from the exact OSC bytes in the client PTY, not from option registration or source parsing.

On the first build that supports `allow-passthrough`, repeat with the option off and on while keeping the executable, description, frame and client path fixed. Keep the older binary's unsupported-option response as an option-availability observation, not a feature-negative. Repeat the delivered-frame check with the already installed 3.8a binary. Inspect the paired 3.3a/3.4 `hyperlinks` source change and Alacritty 0.10.1/0.11.0 change in E09/F07; no installed Alacritty GUI is presumed, so these remain source-only unless an actual host is available. Retain only synthetic frame bytes, controlled option/description values, binary identities and timing. Reject output that lacks intact neighbouring control text, any changed descriptions/settings/build, or incomplete cleanup.
