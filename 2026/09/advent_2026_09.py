#!/usr/bin/env python3
"""
--- Day 9: Peaceful Parlor ---

The ice cream machine's mainboard is a 2D grid of obstructions (#), damaged
traces (.), and 6 trace shapes, each connecting in exactly two orthogonal
directions:
  | : U, D (base time 2)
  - : L, R (base time 3)
  F : D, R (base time 5)
  7 : D, L (base time 7)
  L : U, R (base time 11)
  J : U, L (base time 13)

Actual print time for a known trace at 0-based (r, c):
  base_time * (1 + r + 1000 * c)

Examples:
  3x3  (F-7 / |#| / L-J)  -> 50104
  6x6  example            -> 290521
  10x10 example           -> 1853455

Deduce the shapes of as many damaged traces as you can on the soft serve
machine's mainboard. How many microseconds would it take to print a
partially-repaired mainboard with as many traces as you can deduce?


--- Part Two ---

Every trace on the board must form a single giant closed loop (no premature
smaller subloops). Deduce the shape of every damaged trace and compute the
total print time.

Examples:
  6x6  example -> 662985
  10x10 example -> 2663193

Figure out how to fully repair every damaged trace in the soft serve machine's
mainboard. How many microseconds would it take to print?
"""

from __future__ import annotations

import argparse
import sys
import time
import traceback
from collections import deque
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
PUZZLE_DAY = 9
PUZZLE_TITLE = "Peaceful Parlor"

# Directions order: (U, D, L, R) -> boolean tuple of which 2 sides connect.
TILE_DIRS: dict[str, tuple[bool, bool, bool, bool]] = {
    "|": (True, True, False, False),
    "-": (False, False, True, True),
    "F": (False, True, False, True),
    "7": (False, True, True, False),
    "L": (True, False, False, True),
    "J": (True, False, True, False),
}
DIRS_TO_TILE: dict[tuple[bool, bool, bool, bool], str] = {
    dirs: ch for ch, dirs in TILE_DIRS.items()
}

BASE_TIME: dict[str, int] = {
    "|": 2,
    "-": 3,
    "F": 5,
    "7": 7,
    "L": 11,
    "J": 13,
}

# Expected solutions:
#   - int / str : validated against computed result (PASSED / FAILED)
#   - "N/A"     : solution not yet known (IN_PROGRESS)
#   - None      : part does not apply to this file (NOT_APPLICABLE)
TEST_SOLUTIONS: dict[str, dict[str, int | str | None]] = {
    "test_I.txt": {
        "part1": 1853455,
        "part2": 2663193,
    },
    "input_I.txt": {
        "part1": 7976009703,
        "part2": 8752893467,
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
    """Parse the mainboard grid as a list of non-empty rows."""
    return [line.strip() for line in content.splitlines() if line.strip()]


def deduce_board(grid: list[str], *, forbid_subloops: bool = False) -> list[list[str]]:
    """
    Propagate degree-2 trace constraints across shared cell edges.
    When `forbid_subloops=True` (Part 2), also track open chain endpoints and
    block any edge that would prematurely close a loop smaller than all traces.

    Edge states: 0 = unknown, 1 = connected, -1 = blocked.
    - v_edge[r][c]: edge between (r-1, c) and (r, c), for 0 <= r <= H, 0 <= c < W.
    - h_edge[r][c]: edge between (r, c-1) and (r, c), for 0 <= r < H, 0 <= c <= W.
    """
    height = len(grid)
    width = len(grid[0]) if height else 0

    board = [list(row) for row in grid]
    v_edge = [[0] * width for _ in range(height + 1)]
    h_edge = [[0] * (width + 1) for _ in range(height)]

    # Outer border edges cannot connect outside the board.
    for c in range(width):
        v_edge[0][c] = -1
        v_edge[height][c] = -1
    for r in range(height):
        h_edge[r][0] = -1
        h_edge[r][width] = -1

    # For Part 2: track the opposite endpoint and length of each open trace chain.
    total_traces = sum(ch != "#" for row in grid for ch in row)
    other_end = {
        (r, c): (r, c)
        for r in range(height)
        for c in range(width)
        if grid[r][c] != "#"
    }
    chain_len = {cell: 1 for cell in other_end}

    queue: deque[tuple[int, int]] = deque()
    in_queue: set[tuple[int, int]] = set()

    def enqueue(r: int, c: int) -> None:
        if 0 <= r < height and 0 <= c < width and board[r][c] == ".":
            if (r, c) not in in_queue:
                in_queue.add((r, c))
                queue.append((r, c))

    def block_if_adjacent(a: tuple[int, int], b: tuple[int, int]) -> None:
        """If two endpoints of the same chain are adjacent, block their shared edge."""
        if chain_len[a] == total_traces:
            return
        ar, ac = a
        br, bc = b
        if ar == br and abs(ac - bc) == 1:
            ec = max(ac, bc)
            if h_edge[ar][ec] == 0:
                set_h(ar, ec, -1)
        elif ac == bc and abs(ar - br) == 1:
            er = max(ar, br)
            if v_edge[er][ac] == 0:
                set_v(er, ac, -1)

    def connect_cells(u: tuple[int, int], v: tuple[int, int]) -> None:
        ou = other_end[u]
        ov = other_end[v]
        if ou == v:
            if chain_len[u] < total_traces:
                raise ValueError(
                    f"Premature subloop of length {chain_len[u]} (< {total_traces})"
                )
            return
        new_len = chain_len[u] + chain_len[v]
        other_end[ou] = ov
        other_end[ov] = ou
        chain_len[ou] = new_len
        chain_len[ov] = new_len
        block_if_adjacent(ou, ov)

    def set_v(r: int, c: int, state: int) -> None:
        if v_edge[r][c] == 0:
            v_edge[r][c] = state
            enqueue(r - 1, c)
            enqueue(r, c)
            if forbid_subloops and state == 1:
                connect_cells((r - 1, c), (r, c))
        elif v_edge[r][c] != state:
            raise ValueError(f"Contradiction on vertical edge ({r}, {c})")

    def set_h(r: int, c: int, state: int) -> None:
        if h_edge[r][c] == 0:
            h_edge[r][c] = state
            enqueue(r, c - 1)
            enqueue(r, c)
            if forbid_subloops and state == 1:
                connect_cells((r, c - 1), (r, c))
        elif h_edge[r][c] != state:
            raise ValueError(f"Contradiction on horizontal edge ({r}, {c})")

    # Seed edges from obstructions (#) and already-known trace tiles.
    for r in range(height):
        for c in range(width):
            ch = board[r][c]
            if ch == "#":
                set_v(r, c, -1)
                set_v(r + 1, c, -1)
                set_h(r, c, -1)
                set_h(r, c + 1, -1)
            elif ch in TILE_DIRS:
                u, d, l, ri = TILE_DIRS[ch]
                set_v(r, c, 1 if u else -1)
                set_v(r + 1, c, 1 if d else -1)
                set_h(r, c, 1 if l else -1)
                set_h(r, c + 1, 1 if ri else -1)

    for r in range(height):
        for c in range(width):
            if board[r][c] == ".":
                enqueue(r, c)

    while queue:
        r, c = queue.popleft()
        in_queue.discard((r, c))
        if board[r][c] != ".":
            continue

        edges = (v_edge[r][c], v_edge[r + 1][c], h_edge[r][c], h_edge[r][c + 1])
        connected = edges.count(1)
        blocked = edges.count(-1)

        if connected > 2 or blocked > 2:
            raise ValueError(f"Degree contradiction at ({r}, {c})")

        if connected == 2:
            if edges[0] == 0:
                set_v(r, c, -1)
            if edges[1] == 0:
                set_v(r + 1, c, -1)
            if edges[2] == 0:
                set_h(r, c, -1)
            if edges[3] == 0:
                set_h(r, c + 1, -1)
            final = (
                v_edge[r][c] == 1,
                v_edge[r + 1][c] == 1,
                h_edge[r][c] == 1,
                h_edge[r][c + 1] == 1,
            )
            board[r][c] = DIRS_TO_TILE[final]
        elif blocked == 2:
            if edges[0] == 0:
                set_v(r, c, 1)
            if edges[1] == 0:
                set_v(r + 1, c, 1)
            if edges[2] == 0:
                set_h(r, c, 1)
            if edges[3] == 0:
                set_h(r, c + 1, 1)
            final = (
                v_edge[r][c] == 1,
                v_edge[r + 1][c] == 1,
                h_edge[r][c] == 1,
                h_edge[r][c + 1] == 1,
            )
            board[r][c] = DIRS_TO_TILE[final]

    return board


def board_print_time(board: list[list[str]]) -> int:
    """Sum base_time * (1 + r + 1000 * c) over all known trace tiles."""
    total = 0
    for r, row in enumerate(board):
        for c, ch in enumerate(row):
            base = BASE_TIME.get(ch)
            if base is not None:
                total += base * (1 + r + 1000 * c)
    return total


def part1(grid: list[str], verbose: bool = True) -> PartResult:
    """Part 1: Deduce as many damaged traces as possible and compute print time."""
    start = time.perf_counter()

    initial_unknown = sum(row.count(".") for row in grid)
    board = deduce_board(grid)
    remaining_unknown = sum(row.count(".") for row in board)
    deduced = initial_unknown - remaining_unknown
    total_time = board_print_time(board)

    elapsed = time.perf_counter() - start

    if verbose:
        height = len(grid)
        width = len(grid[0]) if height else 0
        print(
            f"  {Fore.CYAN}Board:{Style.RESET_ALL}      {height}×{width}"
            f"  |  {Fore.CYAN}Deduced:{Style.RESET_ALL} {deduced:,} / {initial_unknown:,}"
            f"  |  {Fore.CYAN}Remaining '.':{Style.RESET_ALL} {remaining_unknown:,}"
        )
        print(
            f"  {Fore.CYAN}Print time:{Style.RESET_ALL} "
            f"{Style.BRIGHT}{Fore.GREEN}{total_time:,}{Style.RESET_ALL} µs"
        )

    return PartResult(
        value=total_time,
        execution_time=elapsed,
        metrics={
            "deduced": deduced,
            "remaining_unknown": remaining_unknown,
        },
    )


def part2(grid: list[str], verbose: bool = True) -> PartResult:
    """Part 2: Repair every damaged trace into a single closed loop and compute print time."""
    start = time.perf_counter()

    initial_unknown = sum(row.count(".") for row in grid)
    board = deduce_board(grid, forbid_subloops=True)
    remaining_unknown = sum(row.count(".") for row in board)
    if remaining_unknown != 0:
        raise ValueError(f"{remaining_unknown} damaged traces could not be deduced.")

    total_time = board_print_time(board)
    elapsed = time.perf_counter() - start

    if verbose:
        height = len(grid)
        width = len(grid[0]) if height else 0
        print(
            f"  {Fore.CYAN}Board:{Style.RESET_ALL}      {height}×{width}"
            f"  |  {Fore.CYAN}Repaired:{Style.RESET_ALL} {initial_unknown:,} / {initial_unknown:,}"
            f"  |  {Fore.CYAN}Single loop:{Style.RESET_ALL} ✓"
        )
        print(
            f"  {Fore.CYAN}Print time:{Style.RESET_ALL} "
            f"{Style.BRIGHT}{Fore.GREEN}{total_time:,}{Style.RESET_ALL} µs"
        )

    return PartResult(
        value=total_time,
        execution_time=elapsed,
        metrics={
            "repaired": initial_unknown,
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
