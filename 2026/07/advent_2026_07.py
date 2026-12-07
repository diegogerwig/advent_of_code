#!/usr/bin/env python3
"""
--- Day 7: Lava Flows ---

The emergency backup shovel location instructions describe 2D locations, each
named by a unique sequence of capital letters:

- `X is at x,y`            -> X has coordinates (x, y).
- `Y is dx,dy from X`      -> Y is at (X.x + dx, X.y + dy).
- `Z is between X and Y`   -> Z is halfway between X and Y.

Example:
A is at 10606,13707
B is +17,-161 from A
C is -91,+60 from D
E is at 10379,13888
G is +0,-0 from H
SHOVEL is between F and C
F is at 9960,13817
D is between E and B

In this example, SHOVEL is at 10185,13797.

What are the coordinates of the SHOVEL?


--- Part Two ---

The Elves also need to find where the barrel of quantum uncertainty is buried:
under a giant X. Unlike SHOVEL, X cannot be found by simple one-by-one forward
substitution alone; its location is determined by solving the system of linear
equations formed by all instructions.

Check your location instructions again. What are the coordinates of the X?
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import traceback
from dataclasses import dataclass, field
from enum import Enum
from fractions import Fraction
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
PUZZLE_DAY = 7
PUZZLE_TITLE = "Lava Flows"

# Expected solutions:
#   - int / str : validated against computed result (PASSED / FAILED)
#   - "N/A"     : solution not yet known (IN_PROGRESS)
#   - None      : part does not apply to this file (NOT_APPLICABLE)
TEST_SOLUTIONS: dict[str, dict[str, int | str | None]] = {
    "test_I.txt": {
        "part1": "10185,13797",
        "part2": None,
    },
    "input_I.txt": {
        "part1": "17845,13930",
        "part2": "11957,19491",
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

RE_AT = re.compile(r"^([A-Z]+) is at ([+-]?\d+),([+-]?\d+)$")
RE_FROM = re.compile(r"^([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)$")
RE_BETWEEN = re.compile(r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$")

Instruction = tuple[Any, ...]


def parse_input(content: str) -> list[Instruction]:
    """Parse all location instruction lines into a list of typed tuples."""
    instructions: list[Instruction] = []
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        if m := RE_AT.match(line):
            name, x, y = m.groups()
            instructions.append(("at", name, int(x), int(y)))
        elif m := RE_FROM.match(line):
            name, dx, dy, base = m.groups()
            instructions.append(("from", name, int(dx), int(dy), base))
        elif m := RE_BETWEEN.match(line):
            name, first, second = m.groups()
            instructions.append(("between", name, first, second))
        else:
            raise ValueError(f"Unrecognized instruction: {line}")

    return instructions


def solve_known_locations(instructions: list[Instruction]) -> dict[str, tuple[int, int]]:
    """Repeatedly deduce coordinates from known locations until no more progress."""
    known: dict[str, tuple[int, int]] = {}
    for instr in instructions:
        if instr[0] == "at":
            _, name, x, y = instr
            known[name] = (x, y)

    changed = True
    while changed:
        changed = False
        for instr in instructions:
            kind = instr[0]
            if kind == "from":
                _, name, dx, dy, base = instr
                if base in known and name not in known:
                    bx, by = known[base]
                    known[name] = (bx + dx, by + dy)
                    changed = True
            elif kind == "between":
                _, name, first, second = instr
                if first in known and second in known and name not in known:
                    x1, y1 = known[first]
                    x2, y2 = known[second]
                    known[name] = ((x1 + x2) // 2, (y1 + y2) // 2)
                    changed = True

    return known


def part1(instructions: list[Instruction], verbose: bool = True) -> PartResult:
    """Part 1: Resolve the (x, y) coordinates of SHOVEL."""
    start = time.perf_counter()

    known = solve_known_locations(instructions)
    if "SHOVEL" not in known:
        raise KeyError("Could not determine the coordinates of SHOVEL.")

    x, y = known["SHOVEL"]
    answer = f"{x},{y}"

    elapsed = time.perf_counter() - start

    if verbose:
        print(
            f"  {Fore.CYAN}Instructions:{Style.RESET_ALL} {len(instructions):,}"
            f"  |  {Fore.CYAN}Resolved:{Style.RESET_ALL} {len(known):,} locations"
        )
        print(
            f"  {Fore.CYAN}SHOVEL:{Style.RESET_ALL}       "
            f"{Style.BRIGHT}{Fore.GREEN}{answer}{Style.RESET_ALL}"
        )

    return PartResult(
        value=answer,
        execution_time=elapsed,
        metrics={
            "instructions": len(instructions),
            "resolved": len(known),
        },
    )


def solve_linear_target(
    instructions: list[Instruction], target: str
) -> tuple[int, int]:
    """Solve the sparse linear system with exact Fractions to isolate target's (x, y)."""
    # Convert each instruction into a sparse linear equation: sum(c[v] * v) = (rx, ry)
    equations: list[tuple[dict[str, Fraction], Fraction, Fraction]] = []
    for instr in instructions:
        kind = instr[0]
        if kind == "at":
            _, name, x, y = instr
            equations.append(({name: Fraction(1)}, Fraction(x), Fraction(y)))
        elif kind == "from":
            _, name, dx, dy, base = instr
            coeffs = {name: Fraction(1), base: Fraction(-1)}
            equations.append((coeffs, Fraction(dx), Fraction(dy)))
        elif kind == "between":
            _, name, first, second = instr
            coeffs: dict[str, Fraction] = {}
            coeffs[name] = coeffs.get(name, Fraction(0)) + 2
            coeffs[first] = coeffs.get(first, Fraction(0)) - 1
            coeffs[second] = coeffs.get(second, Fraction(0)) - 1
            coeffs = {k: v for k, v in coeffs.items() if v != 0}
            equations.append((coeffs, Fraction(0), Fraction(0)))

    # Sparse Gauss-Jordan elimination, always preferring non-target pivots so that
    # target is eliminated last and ends up isolated as {target: 1} = (x, y).
    pivots: dict[str, tuple[dict[str, Fraction], Fraction, Fraction]] = {}

    for raw_coeffs, rx, ry in equations:
        coeffs = dict(raw_coeffs)

        # Eliminate any variables that already have a pivot row.
        while True:
            hit = next((v for v in coeffs if v in pivots), None)
            if hit is None:
                break
            factor = coeffs[hit]
            p_coeffs, prx, pry = pivots[hit]
            for k, val in p_coeffs.items():
                nv = coeffs.get(k, Fraction(0)) - factor * val
                if nv == 0:
                    coeffs.pop(k, None)
                else:
                    coeffs[k] = nv
            rx -= factor * prx
            ry -= factor * pry

        if not coeffs:
            continue

        # Pick a pivot variable (avoid picking target unless it is the only one left).
        non_target = [v for v in coeffs if v != target]
        pv = non_target[0] if non_target else target

        inv = Fraction(1) / coeffs[pv]
        coeffs = {k: v * inv for k, v in coeffs.items()}
        rx *= inv
        ry *= inv

        # Back-substitute this pivot into all existing pivot rows.
        for opv, (oc, orx, ory) in list(pivots.items()):
            if pv in oc:
                factor = oc[pv]
                for k, val in coeffs.items():
                    nv = oc.get(k, Fraction(0)) - factor * val
                    if nv == 0:
                        oc.pop(k, None)
                    else:
                        oc[k] = nv
                pivots[opv] = (oc, orx - factor * rx, ory - factor * ry)

        pivots[pv] = (coeffs, rx, ry)

    if target not in pivots:
        raise KeyError(f"Location '{target}' is not uniquely determined by the equations.")

    t_coeffs, tx, ty = pivots[target]
    if list(t_coeffs.keys()) != [target] or tx.denominator != 1 or ty.denominator != 1:
        raise ValueError(f"Could not isolate integer coordinates for '{target}': {pivots[target]}")

    return int(tx), int(ty)


def part2(instructions: list[Instruction], verbose: bool = True) -> PartResult:
    """Part 2: Solve the linear equation system to find the coordinates of X."""
    start = time.perf_counter()

    x, y = solve_linear_target(instructions, "X")
    answer = f"{x},{y}"

    elapsed = time.perf_counter() - start

    if verbose:
        print(
            f"  {Fore.CYAN}Equations:{Style.RESET_ALL} {len(instructions):,}"
            f"  |  {Fore.CYAN}Target:{Style.RESET_ALL} X"
        )
        print(
            f"  {Fore.CYAN}X coords:{Style.RESET_ALL}  "
            f"{Style.BRIGHT}{Fore.GREEN}{answer}{Style.RESET_ALL}"
        )

    return PartResult(
        value=answer,
        execution_time=elapsed,
        metrics={
            "equations": len(instructions),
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
