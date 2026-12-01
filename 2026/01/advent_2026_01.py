#!/usr/bin/env python3
"""
--- Day 1: Dusty Shed ---

"So, you know how we've been having such bad weather?" The Elf's hat is almost
blown off her head as she leads you further into the outskirts of the North Pole
complex. "The planes haven't been able to fly for a while, which means we're
getting quite low on supplies. If we don't get new parts soon, we won't have
time to make all the presents for Christmas!"

She leads you around a corner and toward a building you've never been inside.
"Of course, we haven't always used planes." You almost trip over a long piece of
metal as she slowly pushes open a rusty door on the side of the building. It
takes your vision a few moments to adjust to the darkness; at first, all you can
make out is dust and cobwebs.

"That brings us to our backup plan." You finally manage to resolve the large
machine in the middle of the room: it's a giant Christmas train! Elves are
hurriedly cleaning, organizing, loading, and otherwise preparing the train for
immediate departure.

The Elf carefully leads you through the chaos. "There's an old rail network that
reaches enough of the important facilities near here to get us what we need, if
you're quick." Clearly, the Elves have already decided that you will be going on
this mission.

To save Christmas, the Elves need you to return with the supplies they need by
December 12th.

Collect stars by solving puzzles. Two puzzles will be made available on each
day; the second puzzle is unlocked when you complete the first. Each puzzle
grants one star. Good luck!

There are only six more types of things that the Elves need to find and load on
the train before it can depart. All of the crates, tanks, boxes, and bins are
labeled with the ID number of the type of thing they contain; the Elves have
even found a list of each container's ID number (your puzzle input) for you to
reference.

Unfortunately, although there was clearly a careful inventory management system
at work here once, those records seem to have been lost, and so nobody remembers
what each ID actually means.

You approach a group of Elves searching for the contraptions, gizmos, and
apparatuses. They have had no luck searching through the hundreds of crates, but
one of the Elves seems to recall that they used to have a lot of apparatuses and
gizmos and contraptions.

Maybe there's a faster way to find what they're looking for: identify the three
most common IDs in the list. For example:

57
57
55
57
76
78
57
45
43
78
43
76
43
78
57
45
57
76
43
43
76

In this list, the three most common IDs are 76, 57, and 43. Surely, these are
the IDs for the gizmos, contraptions, and apparatuses! (Multiplying these IDs
together gives 186276.)

Analyze your list of IDs. What do you get if you multiply together the three IDs
which appear most often?


--- Part Two ---

That worked perfectly! The Elves quickly locate all the contraptions,
apparatuses, and gizmos they need.

While they're loaded onto the train, you go to help the Elves looking for the
remaining three types of things they need: thingamabobs, thingamajigs, and
screws. One of the Elves vaguely recalls her grandfather complaining about how
he had to walk all the way across the shed every time he needed a thingamajig,
thingamabob, or a screw, since there were always so few containers of each.

This time, you'll need to identify the three least common IDs in the list. In
the example list above, the three least common IDs are 45, 78, and 55; these
multiply together to produce 193050.

Analyze your list of IDs again. What do you get if you multiply together the
three IDs which appear least often?
"""

from __future__ import annotations

import argparse
import math
import sys
import time
import traceback
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from colorama import Fore, Style, init

# Ensure UTF-8 output on Windows consoles for box-drawing characters and icons.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

init(autoreset=True)


# ==============================================================================
# Configuration
# ==============================================================================

PUZZLE_YEAR = 2026
PUZZLE_DAY = 1
PUZZLE_TITLE = "Dusty Shed"

# Expected solutions:
#   - int / str : validated against computed result (PASSED / FAILED)
#   - "N/A"     : solution not yet known (IN_PROGRESS)
#   - None      : part does not apply to this file (NOT_APPLICABLE)
TEST_SOLUTIONS: dict[str, dict[str, int | str | None]] = {
    "test_I.txt": {
        "part1": 186276,
        "part2": 193050,
    },
    "input_I.txt": {
        "part1": 100387260,
        "part2": 259561484,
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

def parse_input(content: str) -> list[int]:
    """Parse container ID numbers (one integer per non-empty line)."""
    return [int(line.strip()) for line in content.splitlines() if line.strip()]


def _solve_extreme_ids(
    container_ids: list[int],
    *,
    most_common: bool,
    verbose: bool = True,
) -> PartResult:
    """Multiply together the 3 most common (or least common) container IDs."""
    start = time.perf_counter()

    counts = Counter(container_ids)
    if len(counts) < 3:
        raise ValueError(
            f"Expected at least 3 distinct container IDs, found {len(counts)}."
        )

    if most_common:
        selected = counts.most_common(3)
        label = "Top 3 IDs"
    else:
        selected = counts.most_common()[:-4:-1]
        label = "Bottom 3 IDs"

    selected_ids = [item_id for item_id, _ in selected]
    product = math.prod(selected_ids)
    elapsed = time.perf_counter() - start

    if verbose:
        print(
            f"  {Fore.CYAN}Containers:{Style.RESET_ALL}   {len(container_ids):,} total"
            f"  |  {Fore.CYAN}Unique IDs:{Style.RESET_ALL} {len(counts):,}"
        )
        sel_str = ", ".join(
            f"{Fore.YELLOW}{item_id}{Style.RESET_ALL} ({freq}x)"
            for item_id, freq in selected
        )
        print(f"  {Fore.CYAN}{label + ':':<13}{Style.RESET_ALL} {sel_str}")
        expr = " × ".join(str(item_id) for item_id in selected_ids)
        print(
            f"  {Fore.CYAN}Product:{Style.RESET_ALL}      {expr} = "
            f"{Style.BRIGHT}{Fore.GREEN}{product:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=product,
        execution_time=elapsed,
        metrics={
            "total_containers": len(container_ids),
            "unique_ids": len(counts),
            "selected": selected,
        },
    )


def part1(container_ids: list[int], verbose: bool = True) -> PartResult:
    """Part 1: Multiply together the three most common container IDs."""
    return _solve_extreme_ids(container_ids, most_common=True, verbose=verbose)


def part2(container_ids: list[int], verbose: bool = True) -> PartResult:
    """Part 2: Multiply together the three least common container IDs."""
    return _solve_extreme_ids(container_ids, most_common=False, verbose=verbose)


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
    solver: Callable[[list[int], bool], PartResult],
    data: list[int],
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
    solvers: dict[int, Callable[[list[int], bool], PartResult]] = {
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
