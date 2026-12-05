#!/usr/bin/env python3
"""
--- Day 5: Rhythmic Factory ---

You exit the mountain pass and turn the corner to arrive at some kind of large
manufacturing facility. In one room, a group of Elves is struggling to operate
a fancy microwave.

The screen initially displays 0. Available buttons (your puzzle input) may be:
- [A]     : Append digits A to the displayed value (if 0, replace with A).
- [*A]    : Multiply the displayed value by A.
- [/A]    : Integer divide the displayed value by A (rounded down).
- [A->B]  : Replace all instances of A in the displayed value with B.
- [oct]   : Replace the displayed value with the digits of its octal form.
- [bksp]  : Remove the rightmost digit (single digit becomes 0).

Example:
  [9] [*9] [/2] [1->9] [oct] [bksp]
Reachable numbers in at most 3 button presses sum to 4268 (22 distinct values).

Considering just the buttons on the Elves' fancy microwave, what is the sum of
every number reachable in at most three button presses?


--- Part Two ---

The fancy microwave's screen can only display at most four digits (0..9999).
If pressing a button would cause the displayed value to exceed four digits,
that button does nothing.

Starting from 0 with any number of button presses:
- Example ([9] [*9] [/2] [1->9] [oct] [bksp]) -> sum is 35332647.

What is the sum of every number reachable in any number of button presses?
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
PUZZLE_DAY = 5
PUZZLE_TITLE = "Rhythmic Factory"

# Expected solutions:
#   - int / str : validated against computed result (PASSED / FAILED)
#   - "N/A"     : solution not yet known (IN_PROGRESS)
#   - None      : part does not apply to this file (NOT_APPLICABLE)
TEST_SOLUTIONS: dict[str, dict[str, int | str | None]] = {
    "test_I.txt": {
        "part1": 4268,
        "part2": 35332647,
    },
    "input_I.txt": {
        "part1": 17893,
        "part2": 45651060,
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

ButtonOp = Callable[[int], int]


def make_button_op(label: str) -> ButtonOp:
    """Compile a single button label (without brackets) into a fast transition function."""
    if label == "oct":
        return lambda v: int(format(v, "o"))
    if label == "bksp":
        return lambda v: v // 10
    if label.startswith("*"):
        factor = int(label[1:])
        return lambda v, f=factor: v * f
    if label.startswith("/"):
        divisor = int(label[1:])
        return lambda v, d=divisor: v // d
    if "->" in label:
        src, dst = label.split("->", 1)
        return lambda v, s=src, d=dst: int(str(v).replace(s, d))
    if label.isdigit():
        append_val = int(label)
        return lambda v, s=label, a=append_val: a if v == 0 else int(f"{v}{s}")
    raise ValueError(f"Unknown button label: [{label}]")


def parse_input(content: str) -> list[tuple[str, ButtonOp]]:
    """Parse bracketed button labels like '[9] [*9] [/2] [1->9] [oct] [bksp]'."""
    labels = re.findall(r"\[([^\]]+)\]", content)
    return [(label, make_button_op(label)) for label in labels]


def explore_reachable(
    buttons: list[tuple[str, ButtonOp]],
    *,
    max_presses: int | None = None,
    max_value: int | None = None,
) -> tuple[set[int], int]:
    """BFS from 0 returning (reachable values, depth reached)."""
    ops = [op for _, op in buttons]
    visited: set[int] = {0}
    frontier: set[int] = {0}
    depth = 0

    while frontier and (max_presses is None or depth < max_presses):
        next_frontier: set[int] = set()
        for val in frontier:
            for op in ops:
                nxt = op(val)
                if max_value is not None and nxt > max_value:
                    continue
                if nxt not in visited:
                    visited.add(nxt)
                    next_frontier.add(nxt)
        if not next_frontier:
            break
        depth += 1
        frontier = next_frontier

    return visited, depth


def part1(buttons: list[tuple[str, ButtonOp]], verbose: bool = True) -> PartResult:
    """Part 1: Sum of all distinct numbers reachable in at most 3 button presses."""
    start = time.perf_counter()

    reachable, _ = explore_reachable(buttons, max_presses=3)
    total = sum(reachable)

    elapsed = time.perf_counter() - start

    if verbose:
        labels = " ".join(f"[{lbl}]" for lbl, _ in buttons)
        print(f"  {Fore.CYAN}Buttons ({len(buttons)}):{Style.RESET_ALL} {labels}")
        print(
            f"  {Fore.CYAN}Reachable:{Style.RESET_ALL}   {len(reachable):,} distinct values"
            f"  |  {Fore.CYAN}Max:{Style.RESET_ALL} {max(reachable):,}"
        )
        print(
            f"  {Fore.CYAN}Sum:{Style.RESET_ALL}         "
            f"{Style.BRIGHT}{Fore.GREEN}{total:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=total,
        execution_time=elapsed,
        metrics={
            "buttons": len(buttons),
            "reachable_count": len(reachable),
        },
    )


def part2(buttons: list[tuple[str, ButtonOp]], verbose: bool = True) -> PartResult:
    """Part 2: Sum of all distinct 4-digit numbers (0..9999) reachable in any presses."""
    start = time.perf_counter()

    reachable, max_depth = explore_reachable(buttons, max_presses=None, max_value=9999)
    total = sum(reachable)

    elapsed = time.perf_counter() - start

    if verbose:
        pct = len(reachable) / 10_000 * 100
        print(
            f"  {Fore.CYAN}Reachable:{Style.RESET_ALL}   {len(reachable):,} / 10,000 ({pct:.1f}%)"
            f"  |  {Fore.CYAN}Max depth:{Style.RESET_ALL} {max_depth} presses"
        )
        print(
            f"  {Fore.CYAN}Sum:{Style.RESET_ALL}         "
            f"{Style.BRIGHT}{Fore.GREEN}{total:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=total,
        execution_time=elapsed,
        metrics={
            "reachable_count": len(reachable),
            "max_depth": max_depth,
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
    solver: Callable[[list[tuple[str, ButtonOp]], bool], PartResult],
    data: list[tuple[str, ButtonOp]],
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
    solvers: dict[int, Callable[[list[tuple[str, ButtonOp]], bool], PartResult]] = {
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
