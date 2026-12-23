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
# The checking logic is XAX: harness.batch.in with the target's declarations, and the oracle. This script only puts
# the function handle and widths into the batch, runs the programs and compares their output.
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

"$xaxc" resolve "$bootstrap/oracle/xax_oracle.xax" "$work/oracle.xax" &&
    "$xaxc" build "$work/oracle.xax" "$work/oracle" "$work/oracle.provenance" || die "building the oracle failed"
chmod 755 "$work/oracle"

view() {  # view <handle>: $work/<handle>.view
    [ -f "$work/$1.view" ] && return 0
    echo "$1" > "$work/selector"
    "$xaxc" edit "$store" "$work/selector" "$work/$1.view" || die "no view of $1"
}

# The signature of <handle>: sets arity, widths (one per parameter) and result; fails outside the subset.
signature() {
    view "$1"
    line=$(sed -n 3p "$work/$1.view")
    parameters=$(echo "${line%%->*}" | tr '(),' '   ')
    returns=$(echo "${line##*->}" | tr '(),' '   ')
    arity=0 widths=
    for t in $parameters; do
        w=$(sed -n "s/^$t bits\(8\|16\|32\|64\)\$/\1/p" "$work/$1.view")
        [ -n "$w" ] || return 1
        arity=$((arity + 1)) widths="$widths $w"
    done
    [ "$arity" -ge 1 ] && [ "$arity" -le 4 ] || return 1
    set -- "$1" $returns
    [ $# -eq 2 ] || return 1
    result=$(sed -n "s/^$2 bits\(8\|16\|32\|64\)\$/\1/p" "$work/$1.view")
    [ -n "$result" ]
}

# Whether <handle> or a function it calls names a foreign function, a raw address or a heap view: those are not run.
foreign() {
    queue=$1 seen=" "
    while set -- $queue; [ $# -gt 0 ]; do
        g=$1
        shift
        queue="$*"
        case $seen in *" $g "*) continue ;; esac
        seen="$seen$g "
        view "$g"
        grep -Eq ' (call\.foreign|pointer\.address|pointer\.rebase|heap\.view)( |$)' "$work/$g.view" && return 0
        queue="$queue $(grep -o 'entity=F[0-9]*' "$work/$g.view" | cut -d= -f2 | tr '\n' ' ')"
    done
    return 1
}

# harness <handle>: $work/harness, a program that calls <handle> on one input tuple. Returns 1 with $unbuilt set when
# the compiler rejects the build.
harness() {
    set -- "$1" $widths
    handle=$1
    shift
    w0=${1:-64} w1=${2:-64} w2=${3:-64} w3=${4:-64}
    {
        printf 'R %s\n%s\n' "$root" "$handle"
        cat "$here/$target.batch.in"
        # the template calls F with its four loaded parameters; keep the first $arity
        sed -e "s/@K@/${handle#F}/" -e "s/@E@/${entry#F}/" \
            -e "s/\(^N[0-9]* call\.direct entity=F[0-9]*\( N[0-9]*\)\{$arity\}\)[^-]*->/\1 ->/" \
            -e "s/@W0@/$w0/" -e "s/@W1@/$w1/" -e "s/@W2@/$w2/" -e "s/@W3@/$w3/" -e "s/@WR@/$result/" \
            -e "s/@B0@/$((w0 / 8))/g" -e "s/@B1@/$((w1 / 8))/g" -e "s/@B2@/$((w2 / 8))/g" -e "s/@B3@/$((w3 / 8))/g" \
            -e "s/@BR@/$((result / 8))/g" "$here/harness.batch.in"
    } > "$work/harness.batch"
    "$xaxc" edit "$store" "$work/harness.batch" "$work/harness.xax" || die "the harness batch for $handle was rejected"
    "$xaxc" verify "$work/harness.xax" "$work/record" || die "the harness for $handle does not verify"
    # the harness must hold the very function object that is checked
    "$xaxc" edit "$work/harness.xax" "$work/empty" "$work/harness.list" &&
        grep -q " $cid\( \|\$\)" "$work/harness.list" || die "the harness does not hold $cid"
    XAXC="$xaxc" sh "$bootstrap/evolution/request-tool/request.sh" "$work/harness.xax" "$target_file" "$work/request" &&
        "$xaxc" resolve "$work/request" "$work/resolved" || die "making the build request for $handle failed"
    "$xaxc" build "$work/resolved" "$work/harness" "$work/provenance"
    built=$?
    [ $built -eq 0 ] && { chmod 755 "$work/harness"; return 0; }
    [ $built -eq 1 ] && "$xaxc" edit "$work/resolved" "$work/harness" "$work/rejection" || die "building the harness for $handle failed"
    unbuilt=$(sed -n 's/^rule //p' "$work/rejection")
    return 1
}

sum() { sha256sum "$1" | cut -d' ' -f1; }
skip() { echo "skipped $cid $*"; skipped=$((skipped + 1)); }

: > "$work/empty"
"$xaxc" edit "$store" "$work/empty" "$work/list" || die "cannot list $store"
root=$(sed -n '1s/^R //p' "$work/list")
[ -n "$root" ] || die "cannot read the store's root"
[ $# -gt 0 ] || set -- $(sed -n 's/^\(F[0-9]*\) .*/\1/p' "$work/list" | grep -vx "$entry")

echo "xax-validate $label cases $cases"
echo "compiler $(sum "$xaxc")"
echo "oracle $(sum "$bootstrap/oracle/xax_oracle.xax")"
echo "harness $(cat "$here/$target.batch.in" "$here/harness.batch.in" | sha256sum | cut -d' ' -f1)"
echo "store $(sum "$store") root $root"
status=0 checked=0 skipped=0
for f in "$@"; do
    cid=$(sed -n "s/^$f \([0-9a-f]*\).*/\1/p" "$work/list")
    [ -n "$cid" ] || die "no function $f"
    signature "$f" || { skip signature; continue; }
    foreign "$f" && { skip foreign; continue; }
    reference_store=${XAX_VALIDATE_REFERENCE_STORE:-$store}  # a different reference shows that a difference is caught
    reference_cid=${XAX_VALIDATE_REFERENCE_CID:-$cid}
    harness "$f" || { skip "build $unbuilt"; continue; }
    : > "$work/results"
    : > "$work/differences"
    : > "$work/case"  # its length is the case number the harness reads from standard input
    i=0 agree=0 traps=0 differ=0 unchecked=0 declined=
    while [ $i -lt $cases ]; do
        timeout 10 $run "$work/harness" < "$work/case" > "$work/out" 2>/dev/null
        native=$?
        printf x >> "$work/case"
        i=$((i + 1))
        # the harness writes four input words, then calls the function and writes the result word
        set -- $(od -An -v -tu8 "$work/out")
        if [ $# -lt 4 ]; then
            differ=$((differ + 1))
            echo "mismatch $cid case $((i - 1)) no inputs, native exit $native" >> "$work/differences"
            continue
        fi
        inputs="$1"
        [ $arity -ge 2 ] && inputs="$inputs $2"
        [ $arity -ge 3 ] && inputs="$inputs $3"
        [ $arity -ge 4 ] && inputs="$inputs $4"
        case $native in
            0) value=${5-missing} ;;
            132|133|136) value=trap ;;  # SIGILL, SIGTRAP, SIGFPE: how compiled code traps
            *) value="exit $native" ;;
        esac
        expected=$("$work/oracle" run "$reference_store" "$reference_cid" $inputs)
        oracle=$?
        [ $oracle -eq 2 ] && { declined=$expected; break; }
        echo "$((i - 1)) $inputs $value" >> "$work/results"
        if [ $oracle -eq 0 ] && [ $native -eq 0 ] && [ "$value" = "$expected" ]; then
            agree=$((agree + 1))
        elif [ $oracle -eq 1 ] && [ "$value" = trap ]; then  # both trap; the payloads are not compared
            traps=$((traps + 1))
        elif [ $oracle -eq 3 ]; then  # the oracle ran out of fuel or memory: no verdict for this case
            unchecked=$((unchecked + 1))
        else
            differ=$((differ + 1))
            echo "mismatch $cid case $((i - 1)) inputs $inputs native $value oracle $oracle $expected" >> "$work/differences"
        fi
    done
    [ -n "$declined" ] && { skip "oracle $declined"; continue; }
    echo "function $cid agree $agree trap-agree $traps unchecked $unchecked mismatch $differ results $(sum "$work/results")"
    head -n 5 "$work/differences"
    [ $differ -eq 0 ] || status=1
    checked=$((checked + 1))
done
echo "checked $checked skipped $skipped"
exit $status
