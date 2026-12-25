# Typestate protocols and callbacks

Program stores for [ADR-537](../../../../XAX_DECISIONS.md#adr-537--protocols-and-callbacks-and-an-actuator-interlock-library-issues-458-and-462-release-0062-2026-12-25). The protocol is the
one of [the ADR-508 stores](../../../bootstrap/evolution/native/0060/README.md): one contract-owned
`resource<458, state>` per state, moved only by foreign declarations. Each batch has its store's name.

| Store | Base of the batch | What the program does | `xaxc verify` |
|---|---|---|---|
| `indirect-step` | `request-tool/xax_request.xax` | takes a step through a call-interface pointer | accepts; exit 42 |
| `indirect-wrong-state` | same | calls the pointer with a value in the next state | `INDIRECT-CALL-BOUNDED-CONTRACT` |
| `indirect-other-interface` | same | types the step's address as a callback of another state | `GRAPH-FUNCTION-ADDRESS-INTERFACE` |
| `indirect-value-twice` | same | gives one value to the callback twice | `RESOURCE-LINEAR-CONTINUATION` |
| `indirect-callee-drops` | same | a callee takes the value and returns without it | `RESOURCE-LINEAR-CONTINUATION` |
| `inside-foreign-callback` | `../0056/pe-icon-none.xax` | an `EnumSystemLocalesA` callback runs a whole protocol, then exits | accepts; exit 42 (7 if the callback does not run) |
| `inside-foreign-callback-unfinished` | same | the callback returns with the handle open | `RESOURCE-LINEAR-CONTINUATION` |

A function that takes a protocol value cannot be a foreign callback itself: that is `protocol-callback-address` of the
ADR-508 stores. Run: `python3 -m pytest compiler/tests/test_xax_protocol.py`.
