#!/usr/bin/env python3
"""
--- Day 4: Perilous Pier ---

The ever-growing train slowly rolls to a stop near an array of shipping
containers at the top secret North Pole port. Although these containers surely
hold many useful things, the Elves are specifically looking for a shipment of
parabolas.

The shipping containers are normally well-organized, but things have fallen into
mild disarray due to the recent weather. Even the barcodes on the shipping
containers have been too damaged to read clearly!

Each line of text in the list represents a single barcode. Barcodes consist of
an ordered list of any of six colors: red (r), orange (o), yellow (y), green
(g), blue (b), and violet (v). Whenever a color can't be determined, a question
mark (?) is given instead.

For example:

rgbrgbrgbr
?rv
o??v???y
??bg?v??
??b?????
???

The barcode printer charges money per instruction and repeats the given list of
instructions until it has produced a barcode of the desired length.

- rgbrgbrgbr -> 3 (rgb)
- ?rv        -> 2 (vr)
- o??v???y   -> 5 (ovyvo)
- ??bg?v??   -> 4 (bvbg)
- ??b?????   -> 1 (b)
- ???        -> 1 (r)

Total required instructions in this example: 16 (3 + 2 + 5 + 4 + 1 + 1).

Figure out the fewest number of instructions required to reprint each barcode
in the list. What is the total number of required instructions?


--- Part Two ---

You give the Elves the barcode printer instructions, but there seems to have
been a miscommunication. That document they gave you wasn't a list of barcodes
- it was one barcode. They aren't sure how all the random newlines got in there.

Start by removing all of the newlines in your document; this will leave you
with the actual, very long barcode that needs reprinting.

In the Part 2 example (test_II.txt), joining all lines yields a 70-character
barcode requiring a minimum of 16 instructions (e.g. rrovbrgogryybvro).

What is the fewest number of instructions required to reprint the single giant
barcode?
"""

from __future__ import annotations

import argparse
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
PUZZLE_DAY = 4
PUZZLE_TITLE = "Perilous Pier"

# Expected solutions:
#   - int / str : validated against computed result (PASSED / FAILED)
#   - "N/A"     : solution not yet known (IN_PROGRESS)
#   - None      : part does not apply to this file (NOT_APPLICABLE)
TEST_SOLUTIONS: dict[str, dict[str, int | str | None]] = {
    "test_I.txt": {
        "part1": 16,
        "part2": None,
    },
    "test_II.txt": {
        "part1": None,
        "part2": 16,
    },
    "input_I.txt": {
        "part1": 8078,
        "part2": 1857,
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

def parse_input(content: str) -> list[str]:
    """Parse one barcode string per non-empty line."""
    return [line.strip() for line in content.splitlines() if line.strip()]


def is_valid_period(barcode: str, period: int) -> bool:
    """Return True if all known (non-'?') colors agree at every position mod period."""
    for start in range(period):
        seen: str | None = None
        for ch in barcode[start::period]:
            if ch != "?":
                if seen is None:
                    seen = ch
                elif ch != seen:
                    return False
    return True


def min_instructions(barcode: str) -> int:
    """Return the shortest repeating instruction length that matches barcode."""
    for period in range(1, len(barcode) + 1):
        if is_valid_period(barcode, period):
            return period
    return len(barcode)


def part1(barcodes: list[str], verbose: bool = True) -> PartResult:
    """Part 1: Sum of shortest repeating instruction lengths across all barcodes."""
    start = time.perf_counter()

    costs = [min_instructions(code) for code in barcodes]
    total_instructions = sum(costs)

    elapsed = time.perf_counter() - start

    if verbose:
        avg_len = sum(len(b) for b in barcodes) / len(barcodes) if barcodes else 0.0
        avg_cost = total_instructions / len(barcodes) if barcodes else 0.0
        print(
            f"  {Fore.CYAN}Barcodes:{Style.RESET_ALL}     {len(barcodes):,}"
            f"  |  {Fore.CYAN}Avg length:{Style.RESET_ALL} {avg_len:.2f}"
            f"  |  {Fore.CYAN}Avg cost:{Style.RESET_ALL} {avg_cost:.2f}"
        )
        print(
            f"  {Fore.CYAN}Instructions:{Style.RESET_ALL} "
            f"{Style.BRIGHT}{Fore.GREEN}{total_instructions:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=total_instructions,
        execution_time=elapsed,
        metrics={
            "barcodes": len(barcodes),
        },
    )


def part2(barcodes: list[str], verbose: bool = True) -> PartResult:
    """Part 2: Shortest repeating instruction length for all lines joined as one barcode."""
    start = time.perf_counter()

    giant_barcode = "".join(barcodes)
    result = min_instructions(giant_barcode)

    elapsed = time.perf_counter() - start

    if verbose:
        known = sum(1 for ch in giant_barcode if ch != "?")
        known_pct = (known / len(giant_barcode) * 100) if giant_barcode else 0.0
        print(
            f"  {Fore.CYAN}Total length:{Style.RESET_ALL} {len(giant_barcode):,}"
            f"  |  {Fore.CYAN}Known colors:{Style.RESET_ALL} {known:,} ({known_pct:.1f}%)"
        )
        print(
            f"  {Fore.CYAN}Instructions:{Style.RESET_ALL} "
            f"{Style.BRIGHT}{Fore.GREEN}{result:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=result,
        execution_time=elapsed,
        metrics={
            "total_length": len(giant_barcode),
            "known_colors": sum(1 for ch in giant_barcode if ch != "?"),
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
    solver: Callable[[list[str], bool], PartResult],
    data: list[str],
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
    solvers: dict[int, Callable[[list[str], bool], PartResult]] = {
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
