#!/bin/sh
# Differential validation of compiled functions against the native oracle (README.md, ADR-510).
#
#   sh validate.sh <store> <entry> [<function>...]
#
# <store> is a verified XAX store whose functions are to be checked, <entry> the handle (F<n>, from
# `xaxc edit <store> <empty file> <out>`) of a function the harness may replace (its process entry), and the
# <function>s the handles to check (default: every other function). XAX_VALIDATE_TARGET is x86_64-linux (default) or
# aarch64-linux, run under qemu-aarch64 (emulation, not device evidence). The transcript goes to standard output.
# Exit 0: no difference; 1: a difference; 3: usage or a tool failed.
#
# The checking logic is XAX: xax_validate.xax (the subset, the harness batch and the tally), harness.batch.in with the
# target's declarations, and the oracle. This script is shell because XAX has no way yet to start a process: it runs
# those programs and passes files between them, as ../evolution/evolve.sh does.
set -u
die() { echo "validate.sh: $*" >&2; exit 3; }
[ $# -ge 2 ] || die "usage: validate.sh <store> <entry> [<function>...]"
here=$(cd "$(dirname "$0")" && pwd)
bootstrap=$(dirname "$here")
xaxc=${XAXC:-$bootstrap/seed/xaxc-linux-x86_64}
target=${XAX_VALIDATE_TARGET:-x86_64-linux}
case $target in
    x86_64-linux) target_file=$bootstrap/evolution/request-tool/x86_64-linux-elf-exec-v1.target; run= label=$target ;;
    aarch64-linux) target_file=$here/aarch64-linux-elf-exec-v1.target; run=qemu-aarch64 label="$target (emulated)" ;;
    *) die "unknown target $target" ;;
esac
store=$1 entry=$2
shift 2
cases=512  # 256 combinations of 16 edge values, then 256 pseudo-random tuples (harness.batch.in)
work=$(mktemp -d "${TMPDIR:-/tmp}/xax-validate.XXXXXX")
trap 'rm -rf "$work"' EXIT

build() {  # build <store> <name>: the program $work/<name>
    "$xaxc" resolve "$1" "$work/$2.xax" && "$xaxc" build "$work/$2.xax" "$work/$2" "$work/$2.provenance" ||
        die "building the $2 failed"
    chmod 755 "$work/$2"
}
build "$bootstrap/oracle/xax_oracle.xax" oracle
build "$here/xax_validate.xax" validator

view() {  # view <handle>: $work/<handle>.view
    [ -f "$work/$1.view" ] && return 0
    echo "$1" > "$work/selector"
    "$xaxc" edit "$store" "$work/selector" "$work/$1.view" || die "no view of $1"
}

# check <handle>: sets verdict and detail to "run <arity>" or "skip signature|foreign". The validator asks ("need")
# for the view of each function that the ones it has refer to; $work/views collects them.
check() {
    view "$1"
    cat "$work/$1.view" > "$work/views"
    while :; do
        "$work/validator" check "$work/views" "$1" "$work/verdict" || die "cannot check the views for $1"
        read -r verdict detail < "$work/verdict" || die "no verdict for $1"
        [ "$verdict" = need ] || return 0
        while read -r _ g; do
            view "$g"
            cat "$work/$g.view" >> "$work/views"
        done < "$work/verdict"
    done
}

# harness <handle>: $work/harness, a program that calls <handle> on one input tuple. Returns 1 with $unbuilt set when
# the compiler rejects the build.
harness() {
    "$work/validator" batch "$work/views" "$1" "$entry" "$here/$target.batch.in" "$here/harness.batch.in" \
        "$work/harness.batch" || die "making the harness batch for $1 failed"
    "$xaxc" edit "$store" "$work/harness.batch" "$work/harness.xax" || die "the harness batch for $1 was rejected"
    "$xaxc" verify "$work/harness.xax" "$work/record" || die "the harness for $1 does not verify"
    # the harness must hold the very function object that is checked
    "$xaxc" edit "$work/harness.xax" "$work/empty" "$work/harness.list" &&
        grep -q " $cid\( \|\$\)" "$work/harness.list" || die "the harness does not hold $cid"
    XAXC="$xaxc" sh "$bootstrap/evolution/request-tool/request.sh" "$work/harness.xax" "$target_file" "$work/request" &&
        "$xaxc" resolve "$work/request" "$work/resolved" || die "making the build request for $1 failed"
    "$xaxc" build "$work/resolved" "$work/harness" "$work/provenance"
    built=$?
    [ $built -eq 0 ] && { chmod 755 "$work/harness"; return 0; }
    [ $built -eq 1 ] && "$xaxc" edit "$work/resolved" "$work/harness" "$work/rejection" || die "building the harness for $1 failed"
    unbuilt=$(sed -n 's/^rule //p' "$work/rejection")
    return 1
}

sum() { sha256sum "$1" | cut -d' ' -f1; }
skip() { echo "skipped $cid $*"; skipped=$((skipped + 1)); }

: > "$work/empty"
"$xaxc" edit "$store" "$work/empty" "$work/list" || die "cannot list $store"
# the first line names the store's root, each other line a function to check and its CID
"$work/validator" select "$work/list" "$entry" "$work/selected" "$@" ||
    die "cannot select from $store: no such function, or none to check"
exec 3< "$work/selected"
read -r _ root <&3 || die "cannot read the store's root"

echo "xax-validate $label cases $cases"
echo "compiler $(sum "$xaxc")"
echo "oracle $(sum "$bootstrap/oracle/xax_oracle.xax")"
echo "harness $(cat "$here/$target.batch.in" "$here/harness.batch.in" | sha256sum | cut -d' ' -f1)"
echo "store $(sum "$store") root $root"
status=0 checked=0 skipped=0
while read -r f cid <&3; do
    check "$f"
    case "$verdict $detail" in
        "run "[1-4]) arity=$detail ;;
        "skip signature" | "skip foreign") skip "$detail"; continue ;;
        *) die "unknown verdict for $f: $verdict $detail" ;;
    esac
    reference_store=${XAX_VALIDATE_REFERENCE_STORE:-$store}  # a different reference shows that a difference is caught
    reference_cid=${XAX_VALIDATE_REFERENCE_CID:-$cid}
    harness "$f" || { skip "build $unbuilt"; continue; }
    echo "cases $cases $arity" > "$work/cases"
    : > "$work/case"  # its length is the case number the harness reads from standard input
    i=0
    while [ $i -lt $cases ]; do
        timeout 10 $run "$work/harness" < "$work/case" > "$work/out" 2>/dev/null
        native=$?
        printf x >> "$work/case"
        # the harness writes four input words, then calls the function and writes the result word
        set -- $(od -An -v -tu8 "$work/out")
        line="$i $native${1+ $*}" oracle=
        i=$((i + 1))
        if [ $# -ge 4 ]; then
            inputs="$1"
            [ $arity -ge 2 ] && inputs="$inputs $2"
            [ $arity -ge 3 ] && inputs="$inputs $3"
            [ $arity -ge 4 ] && inputs="$inputs $4"
            expected=$("$work/oracle" run "$reference_store" "$reference_cid" $inputs)
            oracle=$?
            line="$line ; $oracle $expected"
        fi
        printf '%s\n' "$line" >> "$work/cases"
        [ "$oracle" = 2 ] && break  # the oracle declines the function, not this case
    done
    echo end >> "$work/cases"
    "$work/validator" tally "$cid" "$work/cases" "$work/summary" "$work/results" "$work/differences"
    case $? in
        0) ;;
        1) status=1 ;;
        2) skip "$(cat "$work/summary")"; continue ;;
        *) die "the tally of $f failed" ;;
    esac
    echo "$(cat "$work/summary") $(sum "$work/results")"
    cat "$work/differences"
    checked=$((checked + 1))
done
echo "checked $checked skipped $skipped"
exit $status
