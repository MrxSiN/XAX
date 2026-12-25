#!/bin/sh
# sh run.sh: the behavioural-obligation conformance fixtures (README.md; ADR-452).
# Applies obligations.batch, edges.batch, poly.batch and limits.batch to the ledger tool's seed store and verifies the results. Then:
# every harness row on the native oracle, compared with expected.txt, every obligation in the oracle's check mode (one
# process per obligation), compared with check-expected.txt, and the oracle's own limits, at and past each one, compared
# with limits-expected.txt; all byte for byte. The logic is XAX (the batches and the oracle); this script only starts processes, which no XAX host function can do.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
bootstrap=$(cd "$here/../../../bootstrap" && pwd)
case $(uname -s) in
    MINGW*|MSYS*|CYGWIN*) seed=$bootstrap/windows/xaxc-windows-x86_64.exe; oracle=xax_oracle_windows.xax; exe=.exe ;;
    *) seed=$bootstrap/seed/xaxc-linux-x86_64; oracle=xax_oracle.xax; exe= ;;
esac
xaxc=${XAXC:-$seed}
work=$(mktemp -d "${TMPDIR:-/tmp}/xax-obligations.XXXXXX")
trap 'rm -rf "$work"' EXIT

"$xaxc" edit "$bootstrap/evolution/ledger-tool/seed.xax" "$here/obligations.batch" "$work/fx.xax"
"$xaxc" verify "$work/fx.xax" "$work/verify.record"
"$xaxc" edit "$bootstrap/evolution/ledger-tool/seed.xax" "$here/edges.batch" "$work/edges.xax"
"$xaxc" verify "$work/edges.xax" "$work/edges.record"
"$xaxc" edit "$bootstrap/evolution/ledger-tool/seed.xax" "$here/limits.batch" "$work/limits.xax"
"$xaxc" verify "$work/limits.xax" "$work/limits.record"
"$xaxc" edit "$bootstrap/evolution/ledger-tool/seed.xax" "$here/poly.batch" "$work/poly.xax"
"$xaxc" verify "$work/poly.xax" "$work/poly.record"
# Not verified: xaxc verify declines a call of 62 or more values (exit 2) and a stack.alloc this large, and the oracle
# reads a store without verifying it.
"$xaxc" edit "$bootstrap/evolution/ledger-tool/seed.xax" "$here/limits-unverified.batch" "$work/limits-unverified.xax"
"$xaxc" resolve "$bootstrap/oracle/$oracle" "$work/oracle.xax"
"$xaxc" build "$work/oracle.xax" "$work/xax_oracle$exe" "$work/provenance"
chmod 755 "$work/xax_oracle$exe"

# One line per row: <tag> <a> <exit> <results...>, as expected.txt holds them.
harness() {  # <tag> <cid> <out>
    a=0
    while [ "$a" -lt 256 ]; do
        st=0; "$work/xax_oracle$exe" run "$work/fx.xax" "$2" "$a" > "$3.row" 2>&1 || st=$?
        echo "$1 $a $st $(tr -d '\r' < "$3.row" | tr '\n' ' ')" >> "$3"
        a=$((a + 1))
    done
}

# One line per obligation: <tag> <exit> <report>, as check-expected.txt and limits-expected.txt hold them (a trap
# payload is long, so lines are cut). A list line is <tag> <subject CID> <post CID> [<pre CID>].
checks() {  # <store> <list> <out>
    while read -r tag subject post pre; do
        st=0; "$work/xax_oracle$exe" check "$work/$1.xax" "$subject" "$post" $pre > "$3.row" 2>&1 || st=$?
        echo "$tag $st $(tr -d '\r' < "$3.row" | cut -c1-100)" >> "$3"
    done < "$here/$2.txt"
}

# Every refuting input of a list is executed again with run: the line holds what the subject returns for it and what the
# postcondition returns for the input and those results (0, or the refutation is wrong).
replay() {  # <store> <list> <report file> <out>
    while read -r tag code word in rest; do
        [ "$word $in" = "refuted in" ] || continue
        inputs=${rest% out *}
        set -- "$1" "$2" "$3" "$4" $(grep "^$tag " "$here/$2.txt")
        results=$("$work/xax_oracle$exe" run "$work/$1.xax" "$6" $inputs | tr -d '\r' | tr '\n' ' ')
        verdict=$("$work/xax_oracle$exe" run "$work/$1.xax" "$7" $inputs $results | tr -d '\r')
        echo "$tag replay $inputs -> ${results}post $verdict" >> "$4"
    done < "$3"
}

# The limits, direct runs (<tag> <store> <function> <argument>): a line is <tag> <exit> <output bytes> <start of it>.
runs() {  # <list> <out>
    while read -r tag store cid a; do
        st=0; "$work/xax_oracle$exe" run "$work/$store.xax" "$cid" "$a" > "$2.row" 2>&1 || st=$?
        tr -d '\r' < "$2.row" > "$2.text"
        echo "$tag $st $(($(wc -c < "$2.text"))) $(tr '\n' ' ' < "$2.text" | cut -c1-60)" >> "$2"
    done < "$here/$1.txt"
}

# Every part writes its own file, so the parts run side by side, at most one harness per processor at a time. A part
# that fails leaves lines out, which the comparison reports.
checks fx checks "$work/c1" & checks edges edges "$work/c2" &
{ checks poly poly "$work/c3"; replay poly poly "$work/c3" "$work/r3"; } &
checks limits limits "$work/l1" & checks limits-unverified limits-unverified "$work/l2" & runs limits-run "$work/l3" &
jobs=${NUMBER_OF_PROCESSORS:-$(nproc)} n=0 parts=
while read -r tag cid; do
    n=$((n + 1)); parts="$parts $work/h$n"
    harness "$tag" "$cid" "$work/h$n" &
    pids="${pids:-} $!"
    if [ "$n" -ge "$jobs" ]; then set -- $pids; wait "$1" || :; shift; pids=$*; fi
done < "$here/harnesses.txt"
wait
cat $parts > "$work/transcript"
cat "$work/c1" "$work/c2" "$work/c3" "$work/r3" > "$work/checks"
cat "$work/l1" "$work/l2" "$work/l3" > "$work/limits"

failed=0
compare() {  # <transcript> <expected file>
    if cmp -s "$1" "$here/$2"; then
        echo "obligations: $(wc -l < "$1") lines match $2"
    else
        echo "obligations: transcript differs from $2" >&2
        diff "$here/$2" "$1" | head -20 >&2
        failed=1
    fi
}
compare "$work/transcript" expected.txt
compare "$work/checks" check-expected.txt
compare "$work/limits" limits-expected.txt
exit "$failed"
