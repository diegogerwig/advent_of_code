#!/usr/bin/env python3
"""
--- Day 6: Obscured Airfield ---

The airfield lighting system is a large, square grid of lights where each light
is connected orthogonally (up, down, left, right) to its adjacent lights by
undirected wires.

Each input line has the format `ID-neighbor1,neighbor2,...` describing
undirected connections.

Example:
7-8
6-9,8
1-4,6
5-7,6,2
9-2,4
3-1
8-3

Unfolded grid:
4--9--2
|  |  |
1--6--5
|  |  |
3--8--7

The light exactly in the middle of this grid is 6.

Analyze the wire connections described in the instruction manual. What is the
ID of the light which is exactly in the middle of the grid?


--- Part Two ---

Once unfolded into a square grid, the grid must be flipped, rotated, and
translated so that lights 1, 2, and 3 land on specific coordinates:
- Puzzle input: 1 -> (47,30), 2 -> (29,59), 3 -> (56,35), target ID = 2026.
- Example:      1 -> (11,20), 2 -> (10,22), 3 -> (12,20), target ID = 7 -> 12,22.

Once the lighting system is correctly positioned, what are the coordinates of
the light with ID 2026?
"""

from __future__ import annotations

import argparse
import math
import sys
import time
import traceback
from collections import defaultdict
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
PUZZLE_DAY = 6
PUZZLE_TITLE = "Obscured Airfield"

# Expected solutions:
#   - int / str : validated against computed result (PASSED / FAILED)
#   - "N/A"     : solution not yet known (IN_PROGRESS)
#   - None      : part does not apply to this file (NOT_APPLICABLE)
TEST_SOLUTIONS: dict[str, dict[str, int | str | None]] = {
    "test_I.txt": {
        "part1": 6,
        "part2": "12,22",
    },
    "input_I.txt": {
        "part1": 1072,
        "part2": "31,38",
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

Graph = dict[int, set[int]]


def parse_input(content: str) -> Graph:
    """Parse undirected light connections of the form 'u-v1,v2,...'."""
    graph: Graph = defaultdict(set)
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        left, right = line.split("-", 1)
        u = int(left)
        for part in right.split(","):
            v = int(part)
            graph[u].add(v)
            graph[v].add(u)
    return dict(graph)


def part1(graph: Graph, verbose: bool = True) -> PartResult:
    """Part 1: Find the exact center light by peeling layers inward from the border."""
    start = time.perf_counter()

    # In an N×N grid, every outer-border light has fewer than 4 neighbors
    # (corners have 2, edges have 3, interior lights have 4).
    # Stepping inward layer by layer from the border converges to the single center.
    visited = {node for node, neighbors in graph.items() if len(neighbors) < 4}
    current_layer = set(visited)
    layers = 0

    while True:
        next_layer = {
            nbr
            for node in current_layer
            for nbr in graph[node]
            if nbr not in visited
        }
        if not next_layer:
            break
        visited |= next_layer
        current_layer = next_layer
        layers += 1

    if len(current_layer) != 1:
        raise ValueError(
            f"Expected a single center light, found {sorted(current_layer)}"
        )

    center_id = next(iter(current_layer))
    elapsed = time.perf_counter() - start

    if verbose:
        side = math.isqrt(len(graph))
        corners = [n for n, nbrs in graph.items() if len(nbrs) == 2]
        print(
            f"  {Fore.CYAN}Lights:{Style.RESET_ALL} {len(graph):,} ({side}×{side})"
            f"  |  {Fore.CYAN}Corners:{Style.RESET_ALL} {sorted(corners)}"
            f"  |  {Fore.CYAN}Layers:{Style.RESET_ALL} {layers}"
        )
        print(
            f"  {Fore.CYAN}Center:{Style.RESET_ALL} "
            f"{Style.BRIGHT}{Fore.GREEN}{center_id}{Style.RESET_ALL}"
        )

    return PartResult(
        value=center_id,
        execution_time=elapsed,
        metrics={
            "lights": len(graph),
            "side": math.isqrt(len(graph)),
            "layers": layers,
        },
    )


def unfold_grid(graph: Graph) -> dict[int, tuple[int, int]]:
    """Unfold an N×N orthogonal grid graph into local (row, col) coordinates."""
    side = math.isqrt(len(graph))
    if side * side != len(graph):
        raise ValueError(f"Expected a square grid, got {len(graph)} lights.")

    # Pick any corner (degree 2) as (0, 0) and one of its neighbors as (0, 1).
    corners = sorted(n for n, nbrs in graph.items() if len(nbrs) == 2)
    start_corner = corners[0]
    first_step = min(graph[start_corner])

    grid: list[list[int]] = [[start_corner, first_step]]
    visited: set[int] = {start_corner, first_step}

    # Walk along the top border (degree <= 3) until the next corner.
    while len(grid[0]) < side:
        prev = grid[0][-1]
        candidates = [
            nbr for nbr in graph[prev] if nbr not in visited and len(graph[nbr]) <= 3
        ]
        if len(candidates) != 1:
            raise ValueError(f"Ambiguous top border step from {prev}: {candidates}")
        nxt = candidates[0]
        grid[0].append(nxt)
        visited.add(nxt)

    # Fill every remaining row: each cell is the unique unvisited neighbor of the cell above it.
    for r in range(1, side):
        row: list[int] = []
        for c in range(side):
            above = grid[r - 1][c]
            candidates = [nbr for nbr in graph[above] if nbr not in visited]
            if len(candidates) != 1:
                raise ValueError(
                    f"Ambiguous downward step at ({r}, {c}) from {above}: {candidates}"
                )
            nxt = candidates[0]
            row.append(nxt)
            visited.add(nxt)
        grid.append(row)

    return {
        light_id: (r, c)
        for r, row in enumerate(grid)
        for c, light_id in enumerate(row)
    }


def apply_symmetry(r: int, c: int, sym: int) -> tuple[int, int]:
    """Apply one of the 8 square symmetries (4 rotations × 2 reflections)."""
    if sym == 0:
        return (r, c)
    if sym == 1:
        return (r, -c)
    if sym == 2:
        return (-r, c)
    if sym == 3:
        return (-r, -c)
    if sym == 4:
        return (c, r)
    if sym == 5:
        return (c, -r)
    if sym == 6:
        return (-c, r)
    return (-c, -r)


def part2(graph: Graph, verbose: bool = True) -> PartResult:
    """Part 2: Unfold, align using anchor lights 1, 2, 3, and locate the target light."""
    start = time.perf_counter()

    local_pos = unfold_grid(graph)

    # Use puzzle-input anchors when light 2026 exists, otherwise example anchors.
    if 2026 in graph:
        anchors = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
        target_id = 2026
    else:
        anchors = {1: (11, 20), 2: (10, 22), 3: (12, 20)}
        target_id = 7

    matched: tuple[int, int, int] | None = None
    for sym in range(8):
        u1, v1 = apply_symmetry(*local_pos[1], sym)
        dx = anchors[1][0] - u1
        dy = anchors[1][1] - v1

        if all(
            (
                apply_symmetry(*local_pos[aid], sym)[0] + dx,
                apply_symmetry(*local_pos[aid], sym)[1] + dy,
            )
            == target_xy
            for aid, target_xy in anchors.items()
        ):
            matched = (sym, dx, dy)
            break

    if matched is None:
        raise ValueError("No valid grid rotation/reflection matched the 3 anchor lights.")

    sym, dx, dy = matched
    tu, tv = apply_symmetry(*local_pos[target_id], sym)
    final_x, final_y = tu + dx, tv + dy
    answer = f"{final_x},{final_y}"

    elapsed = time.perf_counter() - start

    if verbose:
        print(
            f"  {Fore.CYAN}Symmetry:{Style.RESET_ALL} #{sym}"
            f"  |  {Fore.CYAN}Offset:{Style.RESET_ALL} ({dx:+d}, {dy:+d})"
            f"  |  {Fore.CYAN}Target ID:{Style.RESET_ALL} {target_id}"
        )
        print(
            f"  {Fore.CYAN}Coords:{Style.RESET_ALL}   "
            f"{Style.BRIGHT}{Fore.GREEN}{answer}{Style.RESET_ALL}"
        )

    return PartResult(
        value=answer,
        execution_time=elapsed,
        metrics={
            "symmetry": sym,
            "offset": (dx, dy),
            "target_id": target_id,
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
    solver: Callable[[Graph, bool], PartResult],
    data: Graph,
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
    solvers: dict[int, Callable[[Graph, bool], PartResult]] = {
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
