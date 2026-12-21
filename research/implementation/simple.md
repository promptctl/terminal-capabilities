# Reading defaults before the first prompt

[Q01.4](../questions.md#q014) asks whether a short CLI can select a theme without acquiring an input dispatcher of its own. [D6.1](D6.1.md) and [D6.2](D6.2.md) already cover an attributed session and updates. A one-call CLI can see a reply on its stream. It cannot identify the responding layer.

## Policy and practice

[Termenv](https://github.com/muesli/termenv/blob/368a3572b8146cc038b3f240da6792003d7e42c5/termenv_unix.go#L78-L118) asks for defaults and falls back to the first and last COLORFGBG fields. [Pi](https://github.com/earendil-works/pi/blob/aaf8155f3761760cc1b475c1c37e5f8382572de0/packages/coding-agent/src/modes/interactive/theme/theme.ts#L608-L636) treats 0–6 and 8 as dark and other basic indices as light. We use those hints when OSC 11 supplies no background. Only the boolean defaults to dark. A reported RGB uses the session brightness calculation before rounding for hex. The 100 ms shared wait is a startup policy. It does not guarantee reply delivery or bound OS scheduling.

## Pilot and first comparison

[E119](../evidence/E119.json) retained the completed PTY arms. The second private terminal reference failed the input grammar before the application ran. The excluded bytes cannot tell us why. [M01.5](../comparisons.md#q014--m015) reused the established cursor warmup and ST-terminated reference queries. Both [E120](../evidence/E120.json) and [E121](../evidence/E121.json) captured the PTY replies and expected next line. The installed call in E120 also agreed with both independent kitty controls. In these first runs only the cases with a successor held the child at the handoff. An exiting process could have repaired an input mode in the other cases.

| Node | 0.35.0 candidate archive SHA-256 | Record |
| --- | --- | --- |
| v26.15.0 | `e74b40e87af25b74efbd88d8c49323c478571ae6c30e142fdf67b2f154eb0658` | E119, E120 |
| v20.20.2 | `dca2bfa21d6d39a45f3d28069dfb8f53d61526fbe38f17153514969dcc43d39d` | E121 |
