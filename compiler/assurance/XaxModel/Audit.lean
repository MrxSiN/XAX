import XaxModel.Soundness

/-! The axioms every main theorem depends on. `#guard_msgs` fails the build when the output differs, so this file is
the committed `#print axioms` record: only Lean's own `propext`,
`Classical.choice` and `Quot.sound`: no `sorryAx`, nothing declared here. -/

/-- info: 'Xax.sound' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Xax.sound

/-- info: 'Xax.no_out_of_bounds' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Xax.no_out_of_bounds

/-- info: 'Xax.no_permission_violation' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Xax.no_permission_violation

/-- info: 'Xax.no_use_after_lifetime' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Xax.no_use_after_lifetime

/-- info: 'Xax.no_uninitialized_read' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Xax.no_uninitialized_read

/-- info: 'Xax.no_linear_violation' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Xax.no_linear_violation

/-- info: 'Xax.tokens_consumed_exactly_once' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Xax.tokens_consumed_exactly_once
