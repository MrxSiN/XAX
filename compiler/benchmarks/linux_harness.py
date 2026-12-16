"""Shared measurement harness for Linux XAX-versus-baseline workloads (tooling only).

Baselines are optimized C (gcc, clang) and, per the multi-language rule
(``XAX_BENCHMARKS.md`` §15.0), at least one implementation outside C/C++:
an optimized ``rustc`` twin from ``rust_twins/``.  Every arm is timed by ``linux_filestat_c/runner.c`` (fork/exec/wait4 with
``CLOCK_MONOTONIC`` and ``ru_maxrss``); outputs are compared untimed.
"""

from __future__ import annotations

import os
import platform
import shutil
import statistics
import subprocess
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent
RUNNER_SOURCE = HERE / "linux_filestat_c" / "runner.c"
# Optimized baselines; every arm links the same libraries.
BASELINES = (
    ("gcc-O2", "gcc", ("-O2",)),
    ("gcc-O3", "gcc", ("-O3",)),
    ("clang-O2", "clang", ("-O2",)),
    ("gcc-O2-static", "gcc", ("-O2", "-static")),
)
RUST_TWINS = HERE / "rust_twins"
# ADR-430 (1): the null arm, timed in the same rounds; it is neither a baseline nor validated against the output.
NULL_ARM, NULL_SOURCE, NULL_FLAGS = "null", HERE / "null_c" / "null.c", ("-O2", "-static")
RUST_FLAGS = ("-C", "opt-level=3", "-C", "panic=abort", "-C", "codegen-units=1")
# XAX_BENCHMARKS.md §15.0 (ADR-207): R4 needs XAX median <= 0.9999x the fastest non-XAX median.
# The label is informational; bootstrap/verdict-tool recomputes the verdict (with a noise test) from raw samples.
R4_TARGET = 0.9999


def classify(ratio_vs_fastest_competitor: float) -> str:
    return "meets-r4-target" if ratio_vs_fastest_competitor <= R4_TARGET else "unmet"


def tool_version(command: list[str]) -> str:
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout.splitlines()[0]


def run_output(program: Path, cwd: Path, stdin_path: Path | None = None) -> tuple[bytes, int]:
    if stdin_path is None:
        completed = subprocess.run([str(program)], cwd=cwd, capture_output=True, check=False)
    else:
        with open(stdin_path, "rb") as stdin:
            completed = subprocess.run([str(program)], cwd=cwd, stdin=stdin, capture_output=True, check=False)
    return completed.stdout, completed.returncode


def build_arms(work: Path, name: str, xax_bytes: bytes, c_source: Path, libraries: tuple[str, ...] = ()) -> tuple[dict[str, Path], dict[str, int]]:
    """Write the XAX artifact and compile every C and Rust baseline; return paths and stripped sizes."""
    artifacts = {"xax": work / f"{name}-xax"}
    artifacts["xax"].write_bytes(xax_bytes)
    artifacts["xax"].chmod(0o755)
    for arm, compiler, flags in BASELINES:
        subprocess.run([compiler, *flags, "-o", str(work / arm), str(c_source), *libraries], check=True)
        artifacts[arm] = work / arm
    rust_source = RUST_TWINS / f"{name}.rs"
    if not rust_source.exists() or shutil.which("rustc") is None:
        raise RuntimeError(f"the multi-language rule needs rustc and {rust_source}")
    subprocess.run(["rustc", *RUST_FLAGS, "-o", str(work / "rustc-O3"), str(rust_source)], check=True)
    artifacts["rustc-O3"] = work / "rustc-O3"
    subprocess.run(["gcc", *NULL_FLAGS, "-o", str(work / NULL_ARM), str(NULL_SOURCE)], check=True)
    artifacts[NULL_ARM] = work / NULL_ARM
    stripped = {}
    for arm, path in artifacts.items():
        copy = work / f"{arm}.stripped"
        shutil.copyfile(path, copy)
        # The XAX image has no section table, so there is nothing to strip.
        stripped_ok = subprocess.run(["strip", "-s", str(copy)], check=False, capture_output=True).returncode == 0
        stripped[arm] = copy.stat().st_size if stripped_ok else path.stat().st_size
    return artifacts, stripped


def measure_arms(
    work: Path,
    artifacts: dict[str, Path],
    stripped: dict[str, int],
    repetitions: int,
    warmup: int,
    validate: Callable[[str, Path], bytes],
    stdin_path: Path | None = None,
) -> tuple[dict, bytes, int]:
    """Validate each arm (``validate`` returns its output), then time it; outputs must agree."""
    runner = work / "runner"
    subprocess.run(["gcc", "-O2", "-o", str(runner), str(RUNNER_SOURCE)], check=True)
    reference_rss = int(subprocess.run([str(runner), "/bin/true"], capture_output=True, text=True, check=True).stdout.split()[2])
    results, outputs = {}, set()
    for arm, path in artifacts.items():
        if arm != NULL_ARM:
            outputs.add(validate(arm, path))

    def timed(arm: str, path: Path) -> tuple[float, int]:
        command = [str(runner), str(path)] + ([str(stdin_path)] if stdin_path is not None else [])
        measured = subprocess.run(command, cwd=work, capture_output=True, text=True, check=True).stdout.split()
        if int(measured[1]) != 0:
            raise AssertionError(f"{arm} exited {measured[1]}")
        return int(measured[0]) / 1e9, int(measured[2])

    # Interleaved rounds with a rotating arm order: every arm sees the same
    # host conditions (drift and noise on a shared machine), not a time slice of its own.
    arms = list(artifacts.items())
    for _ in range(warmup):
        for arm, path in arms:
            timed(arm, path)
    samples: dict[str, list[tuple[float, int]]] = {arm: [] for arm, _path in arms}
    for repetition in range(repetitions):
        shift = repetition % len(arms)
        for arm, path in arms[shift:] + arms[:shift]:
            samples[arm].append(timed(arm, path))
    for arm, path in arms:
        times = [item[0] for item in samples[arm]]
        results[arm] = {
            "file_bytes": path.stat().st_size,
            "stripped_bytes": stripped[arm],
            "wall_seconds_median": round(statistics.median(times), 6),
            "wall_seconds_min": round(min(times), 6),
            "wall_seconds_stdev": round(statistics.stdev(times), 6) if len(times) > 1 else 0.0,
            "wall_seconds_samples": times,
            "peak_rss_kib_max": max(item[1] for item in samples[arm]),
        }
    if len(outputs) != 1:
        raise AssertionError(f"outputs differ: {outputs}")
    baseline = results["gcc-O2"]["wall_seconds_median"]
    competitors = {name: item for name, item in results.items() if not name.startswith("xax") and name != NULL_ARM}
    best = min(item["wall_seconds_median"] for item in competitors.values())
    fastest = min(item["wall_seconds_median"] for name, item in results.items() if name != NULL_ARM)
    for arm, item in results.items():
        item["time_ratio_vs_gcc_O2"] = round(item["wall_seconds_median"] / baseline, 3)
        item["time_ratio_vs_best_baseline"] = round(item["wall_seconds_median"] / best, 3)
        item["time_ratio_vs_fastest"] = round(item["wall_seconds_median"] / fastest, 3)
        if arm.startswith("xax"):
            exact = statistics.median(item["wall_seconds_samples"]) / min(
                statistics.median(other["wall_seconds_samples"]) for other in competitors.values())
            item["time_ratio_vs_fastest_competitor"] = round(exact, 6)
            item["performance_class"] = classify(exact)
    return results, outputs.pop(), reference_rss


def host_info(**extra: str) -> dict:
    return {
        "machine": platform.machine(),
        "cpu": next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")), "unknown"),
        "kernel": platform.release(),
        "logical_cpus": os.cpu_count(),
        "python": platform.python_version(),
        "gcc": tool_version(["gcc", "--version"]),
        "clang": tool_version(["clang", "--version"]),
        "rustc": tool_version(["rustc", "--version"]),
        **extra,
    }


def method_info(warmup: int, repetitions: int, reference_rss: int, link: str = "") -> dict:
    return {
        "warmup_runs": warmup,
        "repetitions": repetitions,
        "schedule": "warmup rounds, then repetition rounds; each round runs every arm once, the arm order rotating by one per round",
        "timer": "CLOCK_MONOTONIC around fork/exec/wait4 in runner.c; peak RSS from wait4 ru_maxrss",
        "reference_dynamic_bin_true_rss_kib": reference_rss,
        "rss_note": "ru_maxrss of the exec'd image; the dynamically linked /bin/true reference shows loader+libc residency under the same runner",
        "c_flags": {arm: f"{compiler} {' '.join(flags)}{' ... ' + link if link else ''}" for arm, compiler, flags in BASELINES},
        "rust_flags": {"rustc-O3": "rustc " + " ".join(RUST_FLAGS)},
        "null_arm": f"{NULL_ARM}: null_c/null.c, gcc {' '.join(NULL_FLAGS)}, the same runner and stdin (ADR-430 (1))",
        "performance_rule": "XAX_BENCHMARKS.md §15.0 (ADR-207): XAX median over the fastest non-XAX median; R4 needs <= 0.9999x and a significant advantage, recomputed from wall_seconds_samples",
    }
