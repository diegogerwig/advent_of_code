#!/usr/bin/env python3
"""
--- Day 3: Foggy Forest ---

The train comes to a stop in a large, misty forest. The Elves are here for
petrichor, and they need the highest quality petrichor possible. The best
petrichor comes from natural forests, but the Elves are having trouble
remembering whether this part of the forest is natural or artificial.

The local afforestation protocols call for trees in artificial forests to be
somewhat evenly spaced, causing them to sometimes appear in predictable
arrangements. Even if the forest has been left unattended for a while, these
predictable arrangements can sometimes still be detected.

That's where you come in. The Elves hand you a map of all of the trees in the
area (your puzzle input).

The map is a grid where each position either contains a tree (#) or just
ground (.). Your job is to count the number of times that four trees occur
exactly at the four corners of a grid-aligned square.

Examples:
- Single-square 5x5 maps -> 1 square
- Double-square maps -> 2 squares
- 3x3 spaced grid (#.#.# / ..... / #.#.# / ..... / #.#.#) -> 5 squares
- Full 5x5 grid of '#' -> 30 squares

Analyze your map of all the trees in the area. How many squares does the map
contain?


--- Part Two ---

As you're finishing your analysis, one of the Elves points out that the local
afforestation protocols don't actually require that the trees be planted in a
grid-aligned way. The resulting squares might be rotated!

Your job is once again to count squares, but now, you'll need to include
squares at any rotation.

Examples:
- Single rotated/aligned squares -> 1 square
- 3x3 spaced (aligned or rotated) -> 6 squares
- #.### / .##.# / ##.## / .#.#. / .##.# -> 5 squares
- Full 7x7 grid of '#' -> 196 squares

Analyze your map again. Allowing for rotated squares, how many squares does
the map contain?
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
PUZZLE_DAY = 3
PUZZLE_TITLE = "Foggy Forest"

# Expected solutions:
#   - int / str : validated against computed result (PASSED / FAILED)
#   - "N/A"     : solution not yet known (IN_PROGRESS)
#   - None      : part does not apply to this file (NOT_APPLICABLE)
TEST_SOLUTIONS: dict[str, dict[str, int | str | None]] = {
    "test_I.txt": {
        "part1": 30,
        "part2": 50,
    },
    "test_II.txt": {
        "part1": None,
        "part2": 196,
    },
    "input_I.txt": {
        "part1": 283,
        "part2": 947,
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
    """Parse the forest map as a list of non-empty grid rows."""
    grid = [line.strip() for line in content.splitlines() if line.strip()]
    if not grid:
        return grid
    width = len(grid[0])
    if any(len(row) != width for row in grid):
        raise ValueError("Forest grid rows do not all have the same width.")
    return grid


def part1(grid: list[str], verbose: bool = True) -> PartResult:
    """Part 1: Count grid-aligned squares whose 4 corners are all trees ('#')."""
    start = time.perf_counter()

    height = len(grid)
    width = len(grid[0]) if height else 0

    # Encode each row as an integer bitmask where bit c is 1 iff grid[r][c] == '#'
    row_masks = [
        int(row.replace("#", "1").replace(".", "0"), 2)
        for row in grid
    ]

    total_squares = 0
    max_side = min(height, width) - 1

    for d in range(1, max_side + 1):
        for r in range(height - d):
            both = row_masks[r] & row_masks[r + d]
            if both:
                total_squares += (both & (both >> d)).bit_count()

    elapsed = time.perf_counter() - start

    if verbose:
        tree_count = sum(mask.bit_count() for mask in row_masks)
        density = (tree_count / (height * width) * 100) if (height * width) else 0.0
        print(
            f"  {Fore.CYAN}Grid:{Style.RESET_ALL}    {height}×{width}"
            f"  |  {Fore.CYAN}Trees:{Style.RESET_ALL} {tree_count:,} ({density:.1f}%)"
        )
        print(
            f"  {Fore.CYAN}Squares:{Style.RESET_ALL} "
            f"{Style.BRIGHT}{Fore.GREEN}{total_squares:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=total_squares,
        execution_time=elapsed,
        metrics={
            "height": height,
            "width": width,
        },
    )


def part2(grid: list[str], verbose: bool = True) -> PartResult:
    """Part 2: Count all squares (grid-aligned and rotated) with 4 tree corners."""
    start = time.perf_counter()

    height = len(grid)
    width = len(grid[0]) if height else 0

    # Opposite corners (r1, c1) and (r2, c2) of any lattice square always share
    # the same checkerboard parity (r + c) % 2, so we only pair trees within
    # the same parity group. Each square has 2 diagonals -> divide count by 2.
    parity_groups: tuple[list[tuple[int, int]], list[tuple[int, int]]] = ([], [])
    is_tree = bytearray(height * width)

    for r, row in enumerate(grid):
        row_offset = r * width
        for c, ch in enumerate(row):
            if ch == "#":
                is_tree[row_offset + c] = 1
                parity_groups[(r + c) & 1].append((r, c))

    diagonal_hits = 0
    for trees in parity_groups:
        n = len(trees)
        for i in range(n):
            r1, c1 = trees[i]
            for j in range(i + 1, n):
                r2, c2 = trees[j]
                sr = r1 + r2
                sc = c1 + c2
                dr = r2 - r1
                dc = c2 - c1

                br = (sr - dc) >> 1
                bc = (sc + dr) >> 1
                if 0 <= br < height and 0 <= bc < width and is_tree[br * width + bc]:
                    dr_pt = (sr + dc) >> 1
                    dc_pt = (sc - dr) >> 1
                    if (
                        0 <= dr_pt < height
                        and 0 <= dc_pt < width
                        and is_tree[dr_pt * width + dc_pt]
                    ):
                        diagonal_hits += 1

    total_squares = diagonal_hits // 2
    elapsed = time.perf_counter() - start

    if verbose:
        tree_count = len(parity_groups[0]) + len(parity_groups[1])
        print(
            f"  {Fore.CYAN}Grid:{Style.RESET_ALL}    {height}×{width}"
            f"  |  {Fore.CYAN}Trees:{Style.RESET_ALL} {tree_count:,}"
            f"  |  {Fore.CYAN}Even/Odd:{Style.RESET_ALL} "
            f"{len(parity_groups[0])}/{len(parity_groups[1])}"
        )
        print(
            f"  {Fore.CYAN}Squares:{Style.RESET_ALL} "
            f"{Style.BRIGHT}{Fore.GREEN}{total_squares:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=total_squares,
        execution_time=elapsed,
        metrics={
            "height": height,
            "width": width,
            "trees": len(parity_groups[0]) + len(parity_groups[1]),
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
