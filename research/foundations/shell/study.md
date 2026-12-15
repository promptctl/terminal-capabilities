# Who records a shell command?

## Q15.1

Which participants emit command boundaries, consume them and let a person navigate to the right output and status?

## M15.1

Use a disposable interactive shell, stable prompt, two harmless commands with distinct output markers and successful and failing exits. Compare no integration, explicit shell integration and host-provided integration, then introduce a private pane and a controlled duplicate. Hold the visible workload fixed. Observe marks leaving the shell and reaching the host separately. Check an actual command consumer’s marks, navigation, selection, exit status and duplicates against the independently recorded command output. A second emitter might create extra entries or be deduplicated by the host.

Require correct command outcomes, identifiable rows, initial and final prompts, a working positive navigation control and session cleanup. A missing observer or bad command invalidates that comparison. A missing mark after an intact control is an observation about that route. Attribute status, navigation and decoration separately to the participating components.
