#!/bin/sh
# sh run.sh: the behavioural-obligation conformance fixtures (README.md; ADR-452).
# Applies obligations.batch to the ledger tool's seed store, verifies the result, runs every harness row on the native
# oracle and compares the transcript with expected.txt byte for byte. The logic is XAX (the batch and the oracle); this
# script only starts processes, which no XAX host function can do, and the oracle's fuel bound allows one row per run.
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

if cmp -s "$work/transcript" "$here/expected.txt"; then
    echo "obligations: $(wc -l < "$work/transcript") rows match expected.txt"
else
    echo "obligations: transcript differs from expected.txt" >&2
    diff "$here/expected.txt" "$work/transcript" | head -20 >&2
    exit 1
fi
