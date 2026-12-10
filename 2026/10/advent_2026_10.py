#!/usr/bin/env python3
"""
--- Day 10: Icy Expanse ---

Regions (separated by blank lines) contain paths (.), crystals (#), robots (@),
and shelters (S).

Part 1:
Send instructions (U/D/L/R) to one robot at a time to move every robot in each
region onto its own shelter. Multiply together the minimum instructions needed
for each region.

Example:
  Region 1: 28 (8 + 8 + 12)
  Region 2: 36
  Region 3: 48
  Product : 28 * 36 * 48 = 48384

For each region, determine the minimum number of instructions required to move
every robot in that region into its own shelter. What do you get if you
multiply these values together?


--- Part Two ---

In broadcast mode, every instruction is sent simultaneously to all robots in a
region (each robot moves if unblocked, otherwise stays put). Robots can wait in
shelters, but will leave if an instruction can move them out.

Example (broadcast mode):
  Region 1: 21
  Region 2: 16
  Region 3: 34
  Product : 21 * 16 * 34 = 11424

Using broadcast mode, for each region, determine the minimum number of
instructions required to move every robot into its own shelter simultaneously.
What do you get if you multiply these values together?
"""

from __future__ import annotations

import argparse
import heapq
import math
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
PUZZLE_DAY = 10
PUZZLE_TITLE = "Icy Expanse"

# Expected solutions:
#   - int / str : validated against computed result (PASSED / FAILED)
#   - "N/A"     : solution not yet known (IN_PROGRESS)
#   - None      : part does not apply to this file (NOT_APPLICABLE)
TEST_SOLUTIONS: dict[str, dict[str, int | str | None]] = {
    "test_I.txt": {
        "part1": 48384,
        "part2": 11424,
    },
    "input_I.txt": {
        "part1": 74370816000,
        "part2": 1357600200,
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

Region = list[str]
DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def parse_input(content: str) -> list[Region]:
    """Parse blank-line-separated maze regions."""
    blocks = content.strip().split("\n\n")
    return [
        [line.strip() for line in block.splitlines() if line.strip()]
        for block in blocks
        if block.strip()
    ]


def shortest_path_to_shelter(grid: Region, start: tuple[int, int]) -> int:
    """BFS shortest path from a robot '@' to its reachable shelter 'S'."""
    height = len(grid)
    width = len(grid[0])
    queue: deque[tuple[int, int, int]] = deque([(start[0], start[1], 0)])
    seen: set[tuple[int, int]] = {start}

    while queue:
        r, c, dist = queue.popleft()
        if grid[r][c] == "S":
            return dist
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if (
                0 <= nr < height
                and 0 <= nc < width
                and grid[nr][nc] != "#"
                and (nr, nc) not in seen
            ):
                seen.add((nr, nc))
                queue.append((nr, nc, dist + 1))

    raise ValueError(f"No shelter reachable from robot at {start}")


def part1(regions: list[Region], verbose: bool = True) -> PartResult:
    """Part 1: Product of minimum total instructions across all regions."""
    start = time.perf_counter()

    region_costs: list[int] = []
    for grid in regions:
        robots = [
            (r, c)
            for r, row in enumerate(grid)
            for c, ch in enumerate(row)
            if ch == "@"
        ]
        cost = sum(shortest_path_to_shelter(grid, pos) for pos in robots)
        region_costs.append(cost)

    product = math.prod(region_costs)
    elapsed = time.perf_counter() - start

    if verbose:
        costs_str = " × ".join(str(c) for c in region_costs)
        print(
            f"  {Fore.CYAN}Regions:{Style.RESET_ALL} {len(regions)}"
            f"  |  {Fore.CYAN}Costs:{Style.RESET_ALL} {costs_str}"
        )
        print(
            f"  {Fore.CYAN}Product:{Style.RESET_ALL} "
            f"{Style.BRIGHT}{Fore.GREEN}{product:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=product,
        execution_time=elapsed,
        metrics={
            "regions": len(regions),
            "region_costs": region_costs,
        },
    )


def shortest_broadcast_instructions(grid: Region) -> int:
    """
    A* search for the minimum broadcast instruction sequence that places all
    robots in `grid` onto their shelters simultaneously.

    Admissible & consistent heuristic: max over all robots of each robot's
    individual shortest-path distance to its shelter.
    """
    height = len(grid)
    width = len(grid[0])
    robots = [
        (r, c)
        for r, row in enumerate(grid)
        for c, ch in enumerate(row)
        if ch == "@"
    ]
    k = len(robots)

    starts: list[int] = []
    goals: list[int] = []
    trans: list[list[list[int]]] = []
    dists: list[list[int]] = []

    for start in robots:
        # Discover all reachable cells in this robot's sub-maze.
        queue: deque[tuple[int, int]] = deque([start])
        cell_id: dict[tuple[int, int], int] = {start: 0}
        cells: list[tuple[int, int]] = [start]
        shelter: tuple[int, int] | None = None

        while queue:
            r, c = queue.popleft()
            if grid[r][c] == "S":
                shelter = (r, c)
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < height
                    and 0 <= nc < width
                    and grid[nr][nc] != "#"
                    and (nr, nc) not in cell_id
                ):
                    cell_id[(nr, nc)] = len(cells)
                    cells.append((nr, nc))
                    queue.append((nr, nc))

        if shelter is None:
            raise ValueError(f"No shelter reachable from robot at {start}")

        n = len(cells)
        goal_id = cell_id[shelter]

        # Precompute exact BFS distances from shelter to every cell in this sub-maze.
        dist = [-1] * n
        dist[goal_id] = 0
        q_dist: deque[int] = deque([goal_id])
        while q_dist:
            u = q_dist.popleft()
            r, c = cells[u]
            for dr, dc in DIRS:
                v = cell_id.get((r + dr, c + dc))
                if v is not None and dist[v] == -1:
                    dist[v] = dist[u] + 1
                    q_dist.append(v)

        # Precompute transition table tr[dir_idx][cell_idx] -> next_cell_idx.
        tr = [[0] * n for _ in range(4)]
        for u, (r, c) in enumerate(cells):
            for d, (dr, dc) in enumerate(DIRS):
                tr[d][u] = cell_id.get((r + dr, c + dc), u)

        starts.append(0)
        goals.append(goal_id)
        trans.append(tr)
        dists.append(dist)

    start_state = tuple(starts)
    goal_state = tuple(goals)
    h0 = max(dists[i][starts[i]] for i in range(k))

    pq: list[tuple[int, int, tuple[int, ...]]] = [(h0, 0, start_state)]
    best_g: dict[tuple[int, ...], int] = {start_state: 0}

    while pq:
        _, g, state = heapq.heappop(pq)
        if state == goal_state:
            return g
        if g > best_g[state]:
            continue

        ng = g + 1
        for d in range(4):
            nxt = tuple(trans[i][d][state[i]] for i in range(k))
            prev = best_g.get(nxt)
            if prev is None or ng < prev:
                best_g[nxt] = ng
                h = max(dists[i][nxt[i]] for i in range(k))
                heapq.heappush(pq, (ng + h, ng, nxt))

    raise ValueError("No broadcast sequence places all robots in shelters.")


def part2(regions: list[Region], verbose: bool = True) -> PartResult:
    """Part 2: Product of minimum broadcast instructions across all regions."""
    start = time.perf_counter()

    region_costs = [shortest_broadcast_instructions(grid) for grid in regions]
    product = math.prod(region_costs)
    elapsed = time.perf_counter() - start

    if verbose:
        costs_str = " × ".join(str(c) for c in region_costs)
        print(
            f"  {Fore.CYAN}Regions:{Style.RESET_ALL} {len(regions)}"
            f"  |  {Fore.CYAN}Costs:{Style.RESET_ALL} {costs_str}"
        )
        print(
            f"  {Fore.CYAN}Product:{Style.RESET_ALL} "
            f"{Style.BRIGHT}{Fore.GREEN}{product:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=product,
        execution_time=elapsed,
        metrics={
            "regions": len(regions),
            "region_costs": region_costs,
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
    solver: Callable[[list[Region], bool], PartResult],
    data: list[Region],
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
    solvers: dict[int, Callable[[list[Region], bool], PartResult]] = {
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
