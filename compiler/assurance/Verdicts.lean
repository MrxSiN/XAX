import XaxModel.Translate

/-! `verdicts <store>...`: translate every function of the stores into the model and run `check`. Run it only on stores
that `xaxc verify` accepts: a rejection is then a disagreement with the verifier, and it stops a release. Exit 1 on a
rejection, and on a store or a function that cannot be read. -/

open Xax Xax.Store Xax.Translate

def hex (b : ByteArray) : String :=
  String.join (b.toList.map fun x => String.ofList [Nat.digitChar (x.toNat / 16), Nat.digitChar (x.toNat % 16)])

def inc (m : Std.HashMap String Nat) (k : String) : Std.HashMap String Nat := m.insert k (m.getD k 0 + 1)

/-- Whether the program loads or stores anything. -/
def touches (p : Program) : Bool :=
  p.blocks.any fun b => b.nodes.any fun
    | .load .. | .store .. | .loadAt .. | .storeAt .. => true
    | _ => false

def main (args : List String) : IO UInt32 := do
  if args.isEmpty then
    IO.println "usage: verdicts <store>..."
    return 2
  let mut seen : Std.HashMap ByteArray Unit := {}
  let mut outsideWhy : Std.HashMap String Nat := {}
  let mut accepted := 0
  let mut rejected := 0
  let mut outsideCount := 0
  let mut failed := 0
  let mut memory := 0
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
          let f ← match function os o with
            | .ok f => pure f
            | .error e =>
              IO.println s!"unread function {e}: {hex o.cid} {path}"
              failed := failed + 1
              continue
          let verdict : Except Refusal (Option String × Bool) := do
            let p ← program os f
            pure (rejects p, touches p)
          match verdict with
          | .ok (none, m) =>
            accepted := accepted + 1
            if m then memory := memory + 1
          | .ok (some rule, _) =>
            rejected := rejected + 1
            IO.println s!"rejected {rule} {hex o.cid} {path}"
          | .error (.against why) =>
            rejected := rejected + 1
            IO.println s!"rejected {why} {hex o.cid} {path}"
          | .error (.outside why) =>
            outsideCount := outsideCount + 1
            outsideWhy := inc outsideWhy why
          | .error (.unread why) =>
            IO.println s!"unread function {why}: {hex o.cid} {path}"
            failed := failed + 1
  for (k, v) in outsideWhy.toList.mergeSort (fun a b => a.2 > b.2 || (a.2 == b.2 && a.1 ≤ b.1)) do
    IO.println s!"outside {v} {k}"
  IO.println s!"functions {accepted + rejected + outsideCount}: accepted {accepted} ({memory} of them load or store), rejected {rejected}, outside the subset {outsideCount}; unread {failed}"
  return if rejected == 0 && failed == 0 then 0 else 1
