# C2.3 · Keyboard flags and delivery

## Method and boundary

Use the already registered [C2 method](C2.md#c23--mode-observation-versus-delivery) and the shared input owner. A keyboard query and DA1 are separate interests and separate writes. `interpretKeyboard` reports an ordered flags reply, a flags reply with uncertain origin, an absence before an independently host-confirmed DA1 fence, or an uninformative outcome. Zero is a received mask. Neither the mask nor a DA1 marker certifies that a particular key reaches the application.

The fence can support absence only when the host confirms that the complete keyboard request was committed before DA1, both answers came from the same responder, and the response path preserves that order. A matching DA1 frame alone supplies none of those facts. Timeout without a completed write, a skipped request, an incomplete write, an uncertain marker, or an unknown responder remains unknown.

A host that has verified request and response ordering can interpret the two results together.

```ts
const flags = await session.probe({kind: 'keyboard'})
const marker = await session.probe({kind: 'attributes'})
const result = interpretKeyboard(flags.outcome, {
  result: marker.outcome,
  keyboardWrite: 'complete',
  pathOrder: 'keyboard-before-da1',
  responder: 'same'
})
```

Supply the fence attestations only when the host can establish them. The library does not append DA1 to the keyboard write, enable keyboard modes, or infer key-event support.

## Retained controls

The offline records establish separate facts the public interpretation must preserve:

- **E18 / F23:** Ink received the same zero-flags reply in the prompt and delayed arms. The active terminal mode was flags 1 in the prompt arm and 0 in the held arm; the hook reported the same ordinary `x`. A received reply and an applied mode are different observations.
- **E19 / F24:** The flags reply and active mode matched with PTY echo on and off. The echo-on arm exposed printable `^[[?0u` before the frame; the echo-off arm did not. Both hooks received the same `x`. A clean callback does not establish that reply bytes were hidden from other input readers.
- **E31c / F36:** `direct-late` and `direct-stale` contain the same genuine zero-flags answer and the same successor input `ESC[?0uNEXT`. The active mask differed (0 versus 1), as did host Ctrl+A encoding (`01` versus `ESC[97;5u`), while the subscriber reported the same key. The stale answer changes negotiation but cannot establish which read consumed it.

Sources: [F23](../findings.md#f23), [F24](../findings.md#f24), [F36](../foundations/input/study.md#f36), [E18](../evidence/E18.json), [E19](../evidence/E19.json), and [E31c](../foundations/input/E31c.json).

## Checks and next reader

`test/keyboard.test.mjs` exercises ordered zero flags, uncertain origin, committed versus partial writes, independent DA1 ordering, echo and paste preservation with `fixture()`, and the retained E18/E19/E31c facts. The library test suite and installed consumer still need to be run by the integration owner.

Replay the retained Ink records with `python3 -IB research/read_ink.py research/evidence/E18.json` and the corresponding E19 path. Replay the input study with `python3 -IB research/foundations/input/read.py research/foundations/input/E31c.json`. The next reader should compare these records with the public interpreter while keeping flags, echo, event encoding, reply origin, and successor input as separate outputs.
