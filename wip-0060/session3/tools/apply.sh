# apply.sh <worktree> <recdir> <expected driver> : driver transactions in order
cd $1; for f in $2/*.batch; do sh compiler/bootstrap/evolution/evolve.sh apply $f xax_compiler_driver_general.xax || exit 1; done
cmp compiler/bootstrap/xax_compiler_driver_general.xax $3 && echo APPLIED
