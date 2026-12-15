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
