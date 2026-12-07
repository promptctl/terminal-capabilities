# terminal-capabilities

A program that writes to a terminal needs to know what it may send. Can it use 24-bit colour, a hyperlink, a curly underline, a desktop notification? Which terminal is drawing the cells, and is tmux, screen, zellij or an editor's terminal sitting in between? Today, npm answers this one question per package (`supports-color`, `supports-hyperlinks`, `is-unicode-supported`). Each package reads the environment with its own heuristic, none of them sees the layers in between, and none says why it answered the way it did.

This package answers all of those questions from one model of the terminal and the layers in front of it, and says what each answer rests on.

## Who it is for

- **A CLI author** who wants one call that says whether a feature works here, in place of the `supports-*` packages.
- **A rendering library** that needs the whole picture so it can choose an encoding per feature. `rich-js` is the first of these and will depend on this package (rich-js epic `rich-terminal-capabilities-4spz`).

Design for the first reader without making the second impossible. If the API only makes sense to someone who has read rich-js, the design is wrong.

## Minimum requirements

1. **Every answer carries its reason.** That means the evidence it rests on (an environment variable, a reply from the terminal, a declaration by the caller) and the rule that turned the evidence into the answer. A bare `true` is not an answer this package gives.
2. **Layers count.** The answer for kitty inside tmux is not the answer for kitty alone. Whatever sits between the program and the terminal is part of the model, not a special case handled after it.
3. **The caller can override it.** A user who knows better than the evidence can say so, and the answer reports that it came from that override.
4. **No runtime dependencies.**
5. **Importing it does nothing.** No statement runs at import time, no ambient global (`process`, `navigator`) is read at module scope, and no Node built-in is imported anywhere. rich-js's main entry point is browser-safe and stays that way after adopting this package, and some programs run in a browser terminal (xterm.js) with no `process` at all. The environment it reads arrives as an argument, even if there is also a convenience default.
6. **Its Node floor is no higher than rich-js's.** rich-js computes its published Node floor from its dependency tree (`test/seam/node-floor.test.ts` in rich-js), so a narrower `engines.node` here silently narrows rich-js's. The floor is `>=20`.
7. **It covers everything rich-js decides today.** rich-js must be able to delete its own detection and keep only the code that writes the bytes. The rich-js files that hold those decisions are `src/core/terminal-identity.ts`, `src/core/terminal-capabilities.ts`, `src/core/terminal-requests.ts`, `src/core/style-effects.ts`, `src/core/text-order.ts`, colour-depth detection in `src/core/color.ts`, and XTVERSION parsing in `src/host/terminal-version.ts`. That list sets what must be covered, not how the package is shaped. rich-js is prior art here, and rich-js will change to fit this package, not the other way round.
8. **Each per-terminal fact names its source.** For example, "kitty reads OSC 99" should link to kitty's docs, a changelog, or the version where it was observed. Facts like these go stale, and a fact with no source can't be checked.
9. **A version reaches npm only from a commit tagged on origin.** rich-js has six published versions that no tag can be given now. This package should never get one.

## Questions the design has to answer

These are decisions that change what gets built. They come before the API.

1. **Does it query the terminal, or only read the environment?** A query (XTVERSION, DA1, OSC 11 for the background colour, DECRQM, kitty's keyboard-protocol query) returns real answers where environment variables guess, and works over SSH, where `TERM_PROGRAM` is usually not forwarded. But it makes the answer asynchronous, needs a way to read and write the terminal, and needs a timeout for terminals that never reply. Is there one model that serves both a synchronous environment-only answer and a better asynchronous one?
2. **Does it produce the escape sequences, or only say they are allowed?** A `supports-hyperlinks` user still has to hand-write OSC 8 afterwards. A rendering library wants to own its own encoding. Where does the line fall, and can both readers be served?
3. **Which features ship in the first version?** Colour depth, hyperlinks and Unicode are what the `supports-*` packages cover. Requirement 7 sets a much larger set (titles, clipboard, notifications, progress, underline styles, the pointer shape, semantic prompt marks, text direction). Which of those does a first release need, and in what order?
4. **Are facts keyed by terminal version?** Alacritty gained colon underlines in 0.12. Where does a version come from (`TERM_PROGRAM_VERSION`, an XTVERSION reply), and what is the answer when the version is unknown?
5. **When the evidence is thin, does it say no or guess?** rich-js has a `strict` and a `bestGuess` policy. Which is the default for a CLI author who just wants their output to look right, and how is the choice expressed?
6. **What does a layer change?** tmux passes some sequences through only with `allow-passthrough` on, and rewrites or drops others. Can the package learn tmux's settings, or does it have to assume them? Do SSH and an editor's built-in terminal count as layers in the same sense?
7. **How do its overrides relate to the conventions that already exist?** `NO_COLOR`, `FORCE_COLOR`, `COLORTERM`, terminfo. Which does it honour, which does it ignore, and does it read terminfo at all?
8. **How are the facts tested?** A fact table checked only against itself proves nothing. What evidence that a terminal really does what the table says can live in this repository?
9. **What is the smallest call a CLI author makes,** and what is the full call a rendering library makes? Write both as code before designing anything else.

## Prior art to read before designing

- npm: `supports-color`, `supports-hyperlinks`, `is-unicode-supported`, `is-interactive`, `terminal-link`
- Other languages: termenv (Go), crossterm (Rust), notcurses (C), Textual (Python)
- The terminals' own docs on identifying themselves and on their protocols: kitty, Ghostty, WezTerm, iTerm2, foot, Windows Terminal, VTE
- rich-js: the files listed under requirement 7, and its page `docs/terminal-features.md`
