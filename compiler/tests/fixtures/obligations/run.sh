#!/bin/sh
# sh run.sh: the behavioural-obligation conformance fixtures (README.md; ADR-452).
# Applies obligations.batch, edges.batch and limits.batch to the ledger tool's seed store and verifies the results. Then:
# every harness row on the native oracle, compared with expected.txt, every obligation in the oracle's check mode (one
# process per obligation), compared with check-expected.txt, and the oracle's own limits, at and past each one, compared
# with limits-expected.txt; all byte for byte. The logic is XAX (the batches and the
# oracle); this script only starts processes, which no XAX host function can do.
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
# Not verified: xaxc verify declines a call of 62 or more values (exit 2) and a stack.alloc this large, and the oracle
# reads a store without verifying it.
"$xaxc" edit "$bootstrap/evolution/ledger-tool/seed.xax" "$here/limits-unverified.batch" "$work/limits-unverified.xax"
"$xaxc" resolve "$bootstrap/oracle/$oracle" "$work/oracle.xax"
"$xaxc" build "$work/oracle.xax" "$work/xax_oracle$exe" "$work/provenance"
chmod 755 "$work/xax_oracle$exe"

# One line per row: <tag> <a> <exit> <results...>, as expected.txt holds them.
while read -r tag cid; do
    a=0
    while [ "$a" -lt 256 ]; do
        st=0; "$work/xax_oracle$exe" run "$work/fx.xax" "$cid" "$a" > "$work/row" 2>&1 || st=$?
        echo "$tag $a $st $(tr -d '\r' < "$work/row" | tr '\n' ' ')" >> "$work/transcript"
        a=$((a + 1))
    done
done < "$here/harnesses.txt"

# One line per obligation: <tag> <exit> <report>, as check-expected.txt holds them. A list line is
# <tag> <subject CID> <post CID> [<pre CID>].
for list in fx:checks edges:edges; do
    while read -r tag subject post pre; do
        st=0; "$work/xax_oracle$exe" check "$work/${list%:*}.xax" "$subject" "$post" $pre > "$work/row" 2>&1 || st=$?
        echo "$tag $st $(tr -d '\r' < "$work/row")" >> "$work/checks"
    done < "$here/${list#*:}.txt"
done

# The limits: check mode first, then direct runs (<tag> <store> <function> <argument> in limits-run.txt), a run's line
# being <tag> <exit> <output bytes> <start of the output>. A trap payload is long, so lines are cut.
for list in limits limits-unverified; do
    while read -r tag subject post; do
        st=0; "$work/xax_oracle$exe" check "$work/$list.xax" "$subject" "$post" > "$work/row" 2>&1 || st=$?
        echo "$tag $st $(tr -d '\r' < "$work/row" | cut -c1-100)" >> "$work/limits"
    done < "$here/$list.txt"
done
while read -r tag store cid a; do
    st=0; "$work/xax_oracle$exe" run "$work/$store.xax" "$cid" "$a" > "$work/row" 2>&1 || st=$?
    tr -d '\r' < "$work/row" > "$work/text"
    echo "$tag $st $(($(wc -c < "$work/text"))) $(tr '\n' ' ' < "$work/text" | cut -c1-60)" >> "$work/limits"
done < "$here/limits-run.txt"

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
