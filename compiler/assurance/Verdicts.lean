import XaxModel.Translate
import XaxModel.Soundness

/-! `verdicts <store>...`: translate every function of the stores into the model and run the checker. Run it only on
stores that `xaxc verify` accepts: a rejection is then a disagreement with the verifier, and it stops a release. Exit 1
on a rejection, and on a store or a function that cannot be read.

A function counts as accepted only when every function it reaches through calls is accepted too. The module of the
accepted functions is then given to `good`, the hypothesis of the theorems. -/

open Xax Xax.Store Xax.Translate

def hex (b : ByteArray) : String :=
  String.join (b.toList.map fun x => String.ofList [Nat.digitChar (x.toNat / 16), Nat.digitChar (x.toNat % 16)])

def inc (m : Std.HashMap String Nat) (k : String) : Std.HashMap String Nat := m.insert k (m.getD k 0 + 1)

/-- Whether the program loads or stores anything. -/
def touches (p : Program) : Bool :=
  p.blocks.any fun b => b.nodes.any fun
    | .load .. | .store .. | .loadAt .. | .storeAt .. => true
    | _ => false

def calls (p : Program) : List Nat :=
  p.blocks.flatMap fun b => b.nodes.filterMap fun
    | .call f _ => some f
    | _ => none

/-- A function of the stores: its identity, the objects and path of the first store that has it, and its graph. -/
structure Found where
  cid : ByteArray
  os : Objects
  path : String
  fn : Fn

/-- Keep the functions whose callees are all kept. Each round that changes drops one, so `n` rounds reach the end. -/
def closeUnderCalls (funcs : Array (Option Func)) : Nat → Array (Option Func)
  | 0 => funcs
  | n + 1 =>
    let next := funcs.map fun x => x.filter fun f => (calls f.body).all fun g => (Module.fn funcs g).isSome
    if next == funcs then funcs else closeUnderCalls next n

def main (args : List String) : IO UInt32 := do
  if args.isEmpty then
    IO.println "usage: verdicts <store>..."
    return 2
  let mut seen : Std.HashMap ByteArray Unit := {}
  let mut found : Array Found := #[]
  let mut failed := 0
  for path in args do
    let data ← IO.FS.readBinFile path
    match Store.records data with
    | .error e =>
      IO.println s!"unread store {path}: {e}"
      failed := failed + 1
    | .ok objs =>
      let os : Objects := objs.foldl (fun m o => m.insert o.cid o) {}
      for o in objs do
        if o.kind == 3 && !seen.contains o.cid then
          seen := seen.insert o.cid ()
          match function os o with
          | .ok f => found := found.push ⟨o.cid, os, path, f⟩
          | .error e =>
            IO.println s!"unread function {e}: {hex o.cid} {path}"
            failed := failed + 1
  -- what a caller sees of each function; one with parameters or results outside the subset cannot be called
  let mut callees : Std.HashMap ByteArray Callee := {}
  let mut declared : Array (Option Func) := #[]
  for h : i in [0:found.size] do
    let x := found[i]
    match signature x.os x.fn with
    | .ok (ins, outs) =>
      callees := callees.insert x.cid ⟨i, x.fn.params.toList, x.fn.results.toList⟩
      declared := declared.push (some ⟨⟨ins, [], 0⟩, outs⟩)
    | .error _ => declared := declared.push none
  let mut outsideWhy : Std.HashMap String Nat := {}
  let mut rejected := 0
  let mut outsideCount := 0
  let mut depends := 0
  -- the functions that check against the declarations of their callees
  let mut passed : Array (Option Func) := #[]
  for x in found do
    let mut result : Option Func := none
    match program x.os (callees[·]?) x.fn with
    | .ok f =>
      match rejectsIn declared (some f.outputs) f.body with
      | none => result := some f
      | some rule =>
        rejected := rejected + 1
        IO.println s!"rejected {rule} {hex x.cid} {x.path}"
    | .error (.against why) =>
      rejected := rejected + 1
      IO.println s!"rejected {why} {hex x.cid} {x.path}"
    | .error (.outside why) =>
      outsideCount := outsideCount + 1
      outsideWhy := inc outsideWhy why
    | .error .depends => depends := depends + 1
    | .error (.unread why) =>
      IO.println s!"unread function {why}: {hex x.cid} {x.path}"
      failed := failed + 1
    passed := passed.push result
  let module := closeUnderCalls passed passed.size
  let taken := module.toList.filterMap id
  depends := depends + (passed.toList.filterMap id).length - taken.length
  for (k, v) in outsideWhy.toList.mergeSort (fun a b => a.2 > b.2 || (a.2 == b.2 && a.1 ≤ b.1)) do
    IO.println s!"outside {v} {k}"
  let memory := (taken.filter fun f => touches f.body).length
  let calling := (taken.filter fun f => !(calls f.body).isEmpty).length
  IO.println s!"functions {taken.length + rejected + outsideCount + depends}: accepted {taken.length} ({memory} of them load or store, {calling} call), rejected {rejected}, outside the subset {outsideCount}, depending on a function outside the subset {depends}; unread {failed}"
  -- the hypothesis of the theorems, on exactly the functions counted as accepted
  if !good module then
    IO.println "the accepted functions are not a module that the checker accepts"
    return 1
  return if rejected == 0 && failed == 0 then 0 else 1
