#!/usr/bin/env python3
"""
--- Day 2: Fulminating Farmland ---

You ride the train to its first stop: a large farm surrounded by fields. The
Elves explain that you're not actually here for anything the farm grows;
apparently, this farm also collects thunder from passing storms. This explains
the surprisingly rumbly crates being loaded onto the train.

In an attempt to distance yourself from the noise, you take a walk and explore
some of the farm. After a few minutes, you come across some Elves tinkering
with an interesting-looking robot.

From a brief conversation, you learn that the robot's job is to follow a long
series of colorful waypoints, automatically watering, fertilizing, and weeding
as it travels. The Elves are trying to figure out how far the robot's current
program will take it.

The waypoints appear in a repeating pattern of six colors: red (r), orange (o),
yellow (y), green (g), blue (b), and violet (v). The robot starts at a red
waypoint. So, the first few waypoints look like this:

roygbvroygbvroygbvroygbvroygbvroygbvroygbvroygbv...

The robot has a program (your puzzle input) which tells it which color of
waypoint to go to next. The robot always goes to the very next waypoint of the
indicated color. So, if the robot were at a red waypoint, an instruction of o
would cause it to travel a distance of 1 (to the waypoint directly in front of
it), while an instruction of r would cause it to travel a distance of 6 before
it found the next red waypoint.

For example, using ^ to mark the robot's current position, suppose the robot
had a program of obbvb:

roygbvroygbvroygbvroygbvroygbvroygbvroygbvroygbv
^ initial robot position

roygbvroygbvroygbvroygbvroygbvroygbvroygbvroygbv
 ^ robot travels distance 1 to next orange waypoint

roygbvroygbvroygbvroygbvroygbvroygbvroygbvroygbv
    ^ robot travels distance 3 to next blue waypoint

roygbvroygbvroygbvroygbvroygbvroygbvroygbvroygbv
          ^ robot travels distance 6 to next blue waypoint

roygbvroygbvroygbvroygbvroygbvroygbvroygbvroygbv
           ^ robot travels distance 1 to next violet waypoint

roygbvroygbvroygbvroygbvroygbvroygbvroygbvroygbv
                ^ robot travels distance 5 to next blue waypoint

After these instructions, the robot has traveled a total distance of 16.

Here are a few more examples:
- A robot with program roygbv would travel a total distance of 11.
- A robot with program vbgyor would travel a total distance of 30.
- A robot with program vvvvvv would travel a total distance of 35.

However, the robot's actual program is much longer. Starting at a red waypoint,
what distance would the program cause the robot to travel?


--- Part Two ---

Unfortunately, you've confirmed the Elves' suspicions: this program simply
won't take the robot far enough.

The Elves would just give the robot a longer program, but some of the keys on
their keyboard are broken, so they can't type the letters they need. The only
thing they can do is rearrange the colors in the existing program.

However, they do know a trick for making the robot travel long distances.
Whenever the robot is about to move, it should always get the instruction that
would cause it to move the furthest. So, if the robot is at an orange waypoint,
it would be best if the robot's next instruction were o (for distance 6); if
there aren't any o instructions left, the next-best instruction would be r (for
distance 5), and so on.

So, your job is to rearrange the colors in the robot's program so that each
color causes the robot to move as far as possible. For example, suppose the
robot had an initial program of rybryb:

- The robot starts at a red waypoint.
- First two instructions: r (distance 6), r (distance 6).
- Next two instructions: b (distance 4), b (distance 6).
- Last two instructions: y (distance 4), y (distance 6).

So, the program rybryb could be rearranged into rrbbyy, giving a total distance
of 32.

Here are a few more examples:
- vrvbvg -> rvvvbg, total distance of 33.
- groovyyoyo -> total distance of 55.
- roygbvroygbvroygbv -> total distance of 103.

Use the Elves' trick to rearrange the instructions in the program. Starting at
a red waypoint, what distance would the rearranged program cause the robot to
travel?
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
PUZZLE_DAY = 2
PUZZLE_TITLE = "Fulminating Farmland"

WAYPOINT_COLORS = "roygbv"
COLOR_INDEX = {color: idx for idx, color in enumerate(WAYPOINT_COLORS)}
CYCLE_LEN = len(WAYPOINT_COLORS)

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
        "part2": 32,
    },
    "input_I.txt": {
        "part1": 3600,
        "part2": 5911,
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

def parse_input(content: str) -> str:
    """Parse the robot's color waypoint program (strip whitespace)."""
    program = "".join(content.split())
    invalid = set(program) - COLOR_INDEX.keys()
    if invalid:
        raise ValueError(f"Unexpected waypoint color(s) in input: {sorted(invalid)}")
    return program


def part1(program: str, verbose: bool = True) -> PartResult:
    """Part 1: Total forward distance starting from red ('r') along 'roygbv...'."""
    start = time.perf_counter()

    pos = COLOR_INDEX["r"]
    total_distance = 0

    for color in program:
        target = COLOR_INDEX[color]
        step = (target - pos) % CYCLE_LEN or CYCLE_LEN
        total_distance += step
        pos = target

    elapsed = time.perf_counter() - start

    if verbose:
        avg_step = total_distance / len(program) if program else 0.0
        end_color = WAYPOINT_COLORS[pos]
        print(
            f"  {Fore.CYAN}Instructions:{Style.RESET_ALL} {len(program):,}"
            f"  |  {Fore.CYAN}Avg step:{Style.RESET_ALL} {avg_step:.2f}"
            f"  |  {Fore.CYAN}Final color:{Style.RESET_ALL} {Fore.YELLOW}{end_color}"
        )
        print(
            f"  {Fore.CYAN}Distance:{Style.RESET_ALL}     "
            f"{Style.BRIGHT}{Fore.GREEN}{total_distance:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=total_distance,
        execution_time=elapsed,
        metrics={
            "instructions": len(program),
            "final_color": WAYPOINT_COLORS[pos],
        },
    )


def part2(program: str, verbose: bool = True) -> PartResult:
    """Part 2: Greedy rearrangement picking the furthest remaining color at each step."""
    start = time.perf_counter()

    counts = [0] * CYCLE_LEN
    for color in program:
        counts[COLOR_INDEX[color]] += 1

    pos = COLOR_INDEX["r"]
    total_distance = 0
    order: list[tuple[str, int]] = []

    while any(counts):
        for step in range(CYCLE_LEN, 0, -1):
            target = (pos + step) % CYCLE_LEN
            if counts[target] > 0:
                qty = counts[target]
                total_distance += step + CYCLE_LEN * (qty - 1)
                counts[target] = 0
                pos = target
                order.append((WAYPOINT_COLORS[target], qty))
                break

    elapsed = time.perf_counter() - start

    if verbose:
        avg_step = total_distance / len(program) if program else 0.0
        order_str = " → ".join(
            f"{Fore.YELLOW}{c}{Style.RESET_ALL}×{q}" for c, q in order
        )
        print(
            f"  {Fore.CYAN}Instructions:{Style.RESET_ALL} {len(program):,}"
            f"  |  {Fore.CYAN}Avg step:{Style.RESET_ALL} {avg_step:.2f}"
            f"  |  {Fore.CYAN}Order:{Style.RESET_ALL} {order_str}"
        )
        print(
            f"  {Fore.CYAN}Distance:{Style.RESET_ALL}     "
            f"{Style.BRIGHT}{Fore.GREEN}{total_distance:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=total_distance,
        execution_time=elapsed,
        metrics={
            "instructions": len(program),
            "order": order,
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
    solver: Callable[[str, bool], PartResult],
    data: str,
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
    solvers: dict[int, Callable[[str, bool], PartResult]] = {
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
