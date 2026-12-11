#!/usr/bin/env python3
"""
--- Day 11: Sprawling Warehouse ---

The warehouse logistics software runs on a single-register (`acc`) assembly
language with two instructions:
  - `acc = acc + X`
  - `acc = X - acc`
each optionally followed by a condition:
  - `if acc < Y`
  - `if acc > Y`

Initialize `acc = 2026` (the item number for pi) and execute each instruction
from top to bottom.

Example: item 2026 -> location ID 3545.

What location ID does the logistics software report for item number 2026?


--- Part Two ---

The logistics software actually takes a location ID (any integer, possibly
negative) and returns the item number stored there.

Count how many distinct integer location IDs produce item number 2026.

Example: 40 location IDs produce 2026.

How many location IDs produce item number 2026?
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import traceback
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from colorama import Fore, Style, init

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

init(autoreset=True)


# ==============================================================================
# Configuration
# ==============================================================================

PUZZLE_YEAR = 2026
PUZZLE_DAY = 11
PUZZLE_TITLE = "Sprawling Warehouse"

# Expected solutions:
#   - int / str : validated against computed result (PASSED / FAILED)
#   - "N/A"     : solution not yet known (IN_PROGRESS)
#   - None      : part does not apply to this file (NOT_APPLICABLE)
TEST_SOLUTIONS: dict[str, dict[str, int | str | None]] = {
    "test_I.txt": {
        "part1": 3545,
        "part2": 40,
    },
    "input_I.txt": {
        "part1": 11308179,
        "part2": 195379483428990,
    },
}


# ==============================================================================
# Models & Statuses
# ==============================================================================

class TestStatus(Enum):
    PASSED = ("PASSED", "✓", Fore.GREEN)
    FAILED = ("FAILED", "✗", Fore.RED)
    IN_PROGRESS = ("IN PROGRESS", "…", Fore.YELLOW)
    NOT_APPLICABLE = ("N/A", "–", Fore.LIGHTBLACK_EX)
    EMPTY = ("NO INPUT", "○", Fore.LIGHTBLACK_EX)
    ERROR = ("ERROR", "!", Fore.RED)

    def __init__(self, label: str, icon: str, color: str) -> None:
        self.label = label
        self.icon = icon
        self.color = color

    @property
    def badge(self) -> str:
        return f"{self.icon} {self.label}"


@dataclass
class PartResult:
    value: Any = None
    execution_time: float = 0.0
    status: TestStatus = TestStatus.IN_PROGRESS
    expected: Any = "N/A"
    metrics: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


# ==============================================================================
# Puzzle Logic
# ==============================================================================

@dataclass(frozen=True)
class Instruction:
    op: str                 # "add" (acc + x) or "sub" (x - acc)
    x: int
    cond_op: str | None     # "<", ">", or None
    cond_y: int | None


RE_ADD = re.compile(
    r"^acc = acc \+ ([+-]?\d+)(?: if acc ([<>]) ([+-]?\d+))?$"
)
RE_SUB = re.compile(
    r"^acc = ([+-]?\d+) - acc(?: if acc ([<>]) ([+-]?\d+))?$"
)


def parse_input(content: str) -> list[Instruction]:
    """Parse warehouse assembly instructions."""
    program: list[Instruction] = []
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        if m := RE_ADD.match(line):
            x_s, cop, cy_s = m.groups()
            program.append(
                Instruction("add", int(x_s), cop, int(cy_s) if cy_s is not None else None)
            )
        elif m := RE_SUB.match(line):
            x_s, cop, cy_s = m.groups()
            program.append(
                Instruction("sub", int(x_s), cop, int(cy_s) if cy_s is not None else None)
            )
        else:
            raise ValueError(f"Unrecognized instruction: {line}")

    return program


def run_program(program: list[Instruction], initial_acc: int) -> int:
    """Execute the instruction list starting from `initial_acc`."""
    acc = initial_acc
    for instr in program:
        if instr.cond_op == "<" and not (acc < instr.cond_y):  # type: ignore[operator]
            continue
        if instr.cond_op == ">" and not (acc > instr.cond_y):  # type: ignore[operator]
            continue

        if instr.op == "add":
            acc = acc + instr.x
        else:
            acc = instr.x - acc

    return acc


def part1(program: list[Instruction], verbose: bool = True) -> PartResult:
    """Part 1: Run the logistics software on item number 2026."""
    start = time.perf_counter()

    location_id = run_program(program, initial_acc=2026)
    elapsed = time.perf_counter() - start

    if verbose:
        print(
            f"  {Fore.CYAN}Instructions:{Style.RESET_ALL} {len(program):,}"
            f"  |  {Fore.CYAN}Item:{Style.RESET_ALL} 2026"
        )
        print(
            f"  {Fore.CYAN}Location ID:{Style.RESET_ALL}  "
            f"{Style.BRIGHT}{Fore.GREEN}{location_id:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=location_id,
        execution_time=elapsed,
        metrics={
            "instructions": len(program),
        },
    )


Interval = tuple[int, int]


def merge_intervals(intervals: list[Interval]) -> list[Interval]:
    """Sort and merge overlapping or adjacent closed integer intervals [lo, hi]."""
    if not intervals:
        return []
    intervals.sort()
    merged: list[Interval] = [intervals[0]]
    for lo, hi in intervals[1:]:
        prev_lo, prev_hi = merged[-1]
        if lo <= prev_hi + 1:
            if hi > prev_hi:
                merged[-1] = (prev_lo, hi)
        else:
            merged.append((lo, hi))
    return merged


def preimage_intervals(program: list[Instruction], target: int) -> list[Interval]:
    """
    Work backward from {target} through the program, tracking the exact set of
    valid integer `acc` values as merged closed intervals [lo, hi].
    """
    intervals: list[Interval] = [(target, target)]

    for instr in reversed(program):
        nxt: list[Interval] = []
        op = instr.op
        x = instr.x
        cop = instr.cond_op
        y = instr.cond_y

        if cop is None:
            if op == "add":
                nxt = [(lo - x, hi - x) for lo, hi in intervals]
            else:
                nxt = [(x - hi, x - lo) for lo, hi in intervals]
        elif cop == "<":
            assert y is not None
            for lo, hi in intervals:
                # Condition false (acc >= y): value unchanged
                if hi >= y:
                    nxt.append((lo if lo > y else y, hi))
                # Condition true (acc <= y - 1): invert op then intersect with (-inf, y - 1]
                ilo, ihi = (lo - x, hi - x) if op == "add" else (x - hi, x - lo)
                if ilo <= y - 1:
                    nxt.append((ilo, ihi if ihi < y - 1 else y - 1))
        else:  # ">"
            assert y is not None
            for lo, hi in intervals:
                # Condition false (acc <= y): value unchanged
                if lo <= y:
                    nxt.append((lo, hi if hi < y else y))
                # Condition true (acc >= y + 1): invert op then intersect with [y + 1, +inf)
                ilo, ihi = (lo - x, hi - x) if op == "add" else (x - hi, x - lo)
                if ihi >= y + 1:
                    nxt.append((ilo if ilo > y + 1 else y + 1, ihi))

        intervals = merge_intervals(nxt)

    return intervals


def part2(program: list[Instruction], verbose: bool = True) -> PartResult:
    """Part 2: Count all integer location IDs that produce item number 2026."""
    start = time.perf_counter()

    intervals = preimage_intervals(program, target=2026)
    total_ids = sum(hi - lo + 1 for lo, hi in intervals)

    elapsed = time.perf_counter() - start

    if verbose:
        print(
            f"  {Fore.CYAN}Intervals:{Style.RESET_ALL}    {len(intervals):,}"
            f"  |  {Fore.CYAN}Range:{Style.RESET_ALL} [{intervals[0][0]:,}, {intervals[-1][1]:,}]"
        )
        print(
            f"  {Fore.CYAN}Location IDs:{Style.RESET_ALL} "
            f"{Style.BRIGHT}{Fore.GREEN}{total_ids:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=total_ids,
        execution_time=elapsed,
        metrics={
            "intervals": len(intervals),
        },
    )


# ==============================================================================
# Formatting & Display Helpers
# ==============================================================================

def format_duration(seconds: float) -> str:
    """Format an elapsed duration in human-friendly units (µs, ms, or s)."""
    if seconds < 1e-3:
        return f"{seconds * 1e6:.1f} µs"
    if seconds < 1.0:
        return f"{seconds * 1e3:.2f} ms"
    return f"{seconds:.3f} s"


def format_value(value: Any) -> str:
    """Format a result value cleanly for table display."""
    if value is None:
        return "–"
    return str(value)


def print_banner(input_dir: Path, files: list[Path]) -> None:
    """Print the puzzle header banner."""
    title = f"Advent of Code {PUZZLE_YEAR}  ·  Day {PUZZLE_DAY:02d}: {PUZZLE_TITLE}"
    width = max(78, len(title) + 6)
    border = "═" * width

    print(f"\n{Style.BRIGHT}{Fore.CYAN}╔{border}╗")
    print(f"{Style.BRIGHT}{Fore.CYAN}║{Fore.WHITE}{title.center(width)}{Fore.CYAN}║")
    print(f"{Style.BRIGHT}{Fore.CYAN}╚{border}╝")
    print(f"{Fore.LIGHTBLACK_EX}Input dir : {input_dir}")
    print(
        f"{Fore.LIGHTBLACK_EX}Files ({len(files)}) : "
        f"{', '.join(f.name for f in files) if files else '(none)'}"
    )


def print_part_header(filename: str, part_num: int) -> None:
    """Print a compact section header for a file/part run."""
    label = f" {filename} · Part {part_num} "
    line = "─" * max(4, 78 - len(label))
    print(
        f"\n{Fore.CYAN}──{Style.BRIGHT}{Fore.YELLOW}{label}"
        f"{Style.NORMAL}{Fore.CYAN}{line}"
    )


def print_summary_table(
    results: dict[str, dict[str, PartResult]],
    total_elapsed: float,
) -> bool:
    """Print an aligned Unicode box-drawing summary table. Returns True if no failures."""
    rows: list[tuple[str, str, str, str, TestStatus, str]] = []
    has_failures = False
    passed_count = 0
    pending_count = 0

    for filename, parts in results.items():
        for part_name, res in parts.items():
            if res.status in (TestStatus.FAILED, TestStatus.ERROR):
                has_failures = True
            elif res.status == TestStatus.PASSED:
                passed_count += 1
            elif res.status in (TestStatus.IN_PROGRESS, TestStatus.EMPTY):
                pending_count += 1

            expected_str = (
                "–"
                if res.expected in (None, "N/A")
                else str(res.expected)
            )
            rows.append(
                (
                    filename,
                    part_name,
                    format_value(res.value),
                    expected_str,
                    res.status,
                    format_duration(res.execution_time),
                )
            )

    headers = ("File", "Part", "Result", "Expected", "Status", "Time")
    col_widths = [len(h) for h in headers]

    for fname, pname, val, exp, status, dur in rows:
        col_widths[0] = max(col_widths[0], len(fname))
        col_widths[1] = max(col_widths[1], len(pname))
        col_widths[2] = max(col_widths[2], len(val))
        col_widths[3] = max(col_widths[3], len(exp))
        col_widths[4] = max(col_widths[4], len(status.badge))
        col_widths[5] = max(col_widths[5], len(dur))

    def hline(left: str, mid: str, right: str) -> str:
        return left + mid.join("─" * (w + 2) for w in col_widths) + right

    print(f"\n{Style.BRIGHT}{Fore.CYAN}Final Summary")
    print(f"{Fore.CYAN}{hline('┌', '┬', '┐')}")
    header_cells = [
        f" {Style.BRIGHT}{Fore.WHITE}{h:<{col_widths[i]}}{Style.NORMAL}{Fore.CYAN} "
        for i, h in enumerate(headers)
    ]
    print(f"{Fore.CYAN}│{'│'.join(header_cells)}│")
    print(f"{Fore.CYAN}{hline('├', '┼', '┤')}")

    prev_file: str | None = None
    for fname, pname, val, exp, status, dur in rows:
        if prev_file is not None and fname != prev_file:
            print(f"{Fore.LIGHTBLACK_EX}{hline('├', '┼', '┤')}")
        prev_file = fname

        val_color = (
            Fore.RED
            if status in (TestStatus.FAILED, TestStatus.ERROR)
            else Fore.LIGHTBLACK_EX
            if status in (TestStatus.EMPTY, TestStatus.NOT_APPLICABLE)
            else Fore.GREEN
        )
        print(
            f"{Fore.CYAN}│ "
            f"{Fore.BLUE}{fname:<{col_widths[0]}}{Fore.CYAN} │ "
            f"{Fore.YELLOW}{pname:<{col_widths[1]}}{Fore.CYAN} │ "
            f"{val_color}{val:>{col_widths[2]}}{Fore.CYAN} │ "
            f"{Fore.LIGHTBLACK_EX}{exp:>{col_widths[3]}}{Fore.CYAN} │ "
            f"{status.color}{status.badge:<{col_widths[4]}}{Fore.CYAN} │ "
            f"{Fore.MAGENTA}{dur:>{col_widths[5]}}{Fore.CYAN} │"
        )

    print(f"{Fore.CYAN}{hline('└', '┴', '┘')}")

    if has_failures:
        verdict = f"{Style.BRIGHT}{Fore.RED}✗ SOME TESTS FAILED"
    elif passed_count > 0 and pending_count == 0:
        verdict = f"{Style.BRIGHT}{Fore.GREEN}★ ALL TESTS PASSED!"
    elif passed_count > 0:
        verdict = (
            f"{Style.BRIGHT}{Fore.GREEN}✓ {passed_count} PASSED"
            f"{Style.NORMAL}{Fore.YELLOW}  ·  {pending_count} PENDING"
        )
    else:
        verdict = f"{Style.BRIGHT}{Fore.YELLOW}… NO VERIFIED TESTS YET"

    print(
        f"  {verdict}{Style.RESET_ALL}   "
        f"{Fore.LIGHTBLACK_EX}(Total time: {format_duration(total_elapsed)})\n"
    )
    return not has_failures


# ==============================================================================
# Runner & Validation
# ==============================================================================

def determine_status(result: PartResult, expected: Any) -> TestStatus:
    """Validate a part's computed value against its expected solution."""
    if result.error is not None:
        return TestStatus.ERROR
    if expected is None:
        return TestStatus.NOT_APPLICABLE
    if expected == "N/A" or result.value == "N/A":
        return TestStatus.IN_PROGRESS
    if str(result.value) == str(expected):
        return TestStatus.PASSED
    return TestStatus.FAILED


def run_part(
    solver: Callable[[list[Instruction], bool], PartResult],
    data: list[Instruction],
    filename: str,
    part_num: int,
    expected: Any,
    verbose: bool,
) -> PartResult:
    """Execute a single puzzle part with timing, validation, and error handling."""
    if verbose:
        print_part_header(filename, part_num)

    if expected is None:
        if verbose:
            print(f"  {Fore.LIGHTBLACK_EX}Skipped (not applicable for {filename}).")
        return PartResult(
            value=None,
            execution_time=0.0,
            status=TestStatus.NOT_APPLICABLE,
            expected=None,
        )

    try:
        res = solver(data, verbose)
        res.expected = expected
        res.status = determine_status(res, expected)
        if res.status == TestStatus.FAILED and verbose:
            print(
                f"  {Fore.RED}✗ Mismatch — Expected: {expected}, Got: {res.value}"
            )
        return res
    except Exception as exc:
        if verbose:
            print(f"  {Fore.RED}Error: {exc}")
            traceback.print_exc()
        return PartResult(
            value="ERR",
            execution_time=0.0,
            status=TestStatus.ERROR,
            expected=expected,
            error=str(exc),
        )


def process_file(
    filepath: Path,
    selected_parts: tuple[int, ...],
    verbose: bool,
) -> dict[str, PartResult]:
    """Read, parse, and execute selected parts on a single input file."""
    filename = filepath.name
    content = filepath.read_text(encoding="utf-8")
    solutions = TEST_SOLUTIONS.get(filename, {})

    if not content.strip():
        if verbose:
            print(
                f"\n{Fore.LIGHTBLACK_EX}── {filename} "
                f"(empty — paste your puzzle input here) ──"
            )
        return {
            f"part{p}": PartResult(
                value=None,
                status=TestStatus.EMPTY,
                expected=solutions.get(f"part{p}", "N/A"),
            )
            for p in selected_parts
        }

    data = parse_input(content)
    solvers: dict[int, Callable[[list[Instruction], bool], PartResult]] = {
        1: part1,
        2: part2,
    }

    file_results: dict[str, PartResult] = {}
    for part_num in selected_parts:
        part_key = f"part{part_num}"
        expected = solutions.get(part_key, "N/A")
        file_results[part_key] = run_part(
            solvers[part_num], data, filename, part_num, expected, verbose
        )
    return file_results


def discover_input_files(input_dir: Path, file_filter: str | None = None) -> list[Path]:
    """Return input files sorted with test files first, then puzzle inputs."""
    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory '{input_dir}' does not exist.")

    def sort_key(path: Path) -> tuple[int, str]:
        name = path.name
        if name.startswith("test"):
            return (0, name)
        if name.startswith("input"):
            return (1, name)
        return (2, name)

    files = [p for p in input_dir.iterdir() if p.is_file()]
    if file_filter:
        files = [p for p in files if p.name == file_filter]
        if not files:
            raise FileNotFoundError(
                f"File '{file_filter}' not found in '{input_dir}'."
            )
    files.sort(key=sort_key)
    return files


# ==============================================================================
# CLI Entry Point
# ==============================================================================

def parse_args() -> argparse.Namespace:
    default_dir = Path(__file__).resolve().parent / "input"
    parser = argparse.ArgumentParser(
        description=f"Advent of Code {PUZZLE_YEAR} - Day {PUZZLE_DAY:02d}: {PUZZLE_TITLE}"
    )
    parser.add_argument(
        "input_dir",
        nargs="?",
        default=str(default_dir),
        help="Directory containing test_*.txt and input_*.txt files (default: ./input next to script)",
    )
    parser.add_argument(
        "-f",
        "--file",
        dest="file_filter",
        default=None,
        help="Run only a specific filename inside the input directory (e.g. test_I.txt)",
    )
    parser.add_argument(
        "-p",
        "--part",
        choices=("1", "2", "both"),
        default="both",
        help="Which part(s) to run (default: both)",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Show only the final summary table",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_dir = Path(args.input_dir)
    selected_parts = (1, 2) if args.part == "both" else (int(args.part),)
    verbose = not args.quiet

    try:
        files = discover_input_files(input_dir, args.file_filter)
        if verbose:
            print_banner(input_dir, files)

        overall_start = time.perf_counter()
        all_results: dict[str, dict[str, PartResult]] = {}

        for filepath in files:
            all_results[filepath.name] = process_file(
                filepath, selected_parts, verbose
            )

        total_elapsed = time.perf_counter() - overall_start
        ok = print_summary_table(all_results, total_elapsed)
        if not ok:
            sys.exit(1)

    except Exception as exc:
        print(f"{Fore.RED}Error: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
