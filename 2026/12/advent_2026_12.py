#!/usr/bin/env python3
"""
--- Day 12: Unfathomable Workshop ---

The workshop schematic defines room types, each with:
  1. A recursive M×M template of sub-room names.
  2. A mundane M×M grid of walls (#) and empty space (.), with a single
     doorway in the middle of each of its four outer walls (U, D, L, R).

Starting with a recursive deployment of room "T", perform 8 recursive
expansions (9 template levels above the mundane base level), then deploy every
room in mundane mode. Find the fewest steps from any empty space in the
leftmost column to any empty space in the rightmost column.

Example (5×5 rooms):
  0 recursive expansions (level 1, 25×25)       -> 40 steps
  8 recursive expansions (level 9, 5^10×5^10)   -> 19472200 steps

--- Part Two ---
(Automatically awarded upon collecting all 23 previous stars!)
"""

from __future__ import annotations

import argparse
import heapq
import re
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
PUZZLE_DAY = 12
PUZZLE_TITLE = "Unfathomable Workshop"

RECURSIVE_EXPANSIONS = 8  # 0 expansions = level 1, 8 expansions = level 9

# Side indices: 0=U, 1=D, 2=L, 3=R
U, D, L, R = 0, 1, 2, 3
SIDE_STEP = (
    (-1, 0, D),  # From U, move up into neighbor's D
    (1, 0, U),   # From D, move down into neighbor's U
    (0, -1, R),  # From L, move left into neighbor's R
    (0, 1, L),   # From R, move right into neighbor's L
)

# Expected solutions:
#   - int / str : validated against computed result (PASSED / FAILED)
#   - "N/A"     : solution not yet known (IN_PROGRESS)
#   - None      : part does not apply to this file (NOT_APPLICABLE)
TEST_SOLUTIONS: dict[str, dict[str, int | str | None]] = {
    "test_I.txt": {
        "part1": 19472200,
        "part2": None,
    },
    "input_I.txt": {
        "part1": 951767742853854,
        "part2": None,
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

@dataclass
class RoomDef:
    name: str
    template: list[str]
    mundane: list[str]


DistMatrix = list[list[int | None]]


def parse_input(content: str) -> dict[str, RoomDef]:
    """Parse Room blocks into a dict mapping room name -> RoomDef."""
    blocks = re.split(r"\n(?=Room \")", content.strip())
    rooms: dict[str, RoomDef] = {}

    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        m = re.match(r'^Room "(.)":$', lines[0])
        if not m:
            raise ValueError(f"Unexpected room header: {lines[0]}")
        name = m.group(1)

        # Split between recursive template (room names) and mundane grid ('#' / '.')
        mun_start = next(i for i, line in enumerate(lines[1:], 1) if "#" in line)
        template = lines[1:mun_start]
        mundane = lines[mun_start:]
        rooms[name] = RoomDef(name=name, template=template, mundane=mundane)

    return rooms


def compute_mundane_distances(mundane: list[str]) -> DistMatrix:
    """Compute pairwise BFS distances between the 4 middle doorways (U, D, L, R)."""
    size = len(mundane)
    mid = size // 2
    doors = ((0, mid), (size - 1, mid), (mid, 0), (mid, size - 1))

    mat: DistMatrix = [[None] * 4 for _ in range(4)]
    for i, start in enumerate(doors):
        if mundane[start[0]][start[1]] != ".":
            continue
        queue: deque[tuple[int, int, int]] = deque([(start[0], start[1], 0)])
        seen: set[tuple[int, int]] = {start}
        while queue:
            r, c, d = queue.popleft()
            for j, target in enumerate(doors):
                if (r, c) == target:
                    mat[i][j] = d
            for dr, dc, _ in SIDE_STEP:
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < size
                    and 0 <= nc < size
                    and mundane[nr][nc] == "."
                    and (nr, nc) not in seen
                ):
                    seen.add((nr, nc))
                    queue.append((nr, nc, d + 1))

    return mat


def expand_room_distances(
    template: list[str],
    sub_dists: dict[str, DistMatrix],
) -> DistMatrix:
    """
    Given pairwise 4-port distances for level (k - 1) rooms, compute pairwise
    4-port distances for a level-k room built from `template` using Dijkstra.
    """
    size = len(template)
    mid = size // 2
    outer_ports = (
        (0, mid, U),
        (size - 1, mid, D),
        (mid, 0, L),
        (mid, size - 1, R),
    )

    mat: DistMatrix = [[None] * 4 for _ in range(4)]
    target_set = set(outer_ports)

    for i, start_port in enumerate(outer_ports):
        # Quick skip: if the entry sub-room has no internal connection from this port, skip.
        sr, sc, ss = start_port
        s_mat = sub_dists[template[sr][sc]]
        if all(s_mat[ss][ns] is None for ns in range(4) if ns != ss):
            mat[i][i] = 0
            continue

        dist: dict[tuple[int, int, int], int] = {start_port: 0}
        pq: list[tuple[int, int, int, int]] = [(0, sr, sc, ss)]
        found = 0

        while pq:
            d, r, c, side = heapq.heappop(pq)
            if d > dist[(r, c, side)]:
                continue

            if (r, c, side) in target_set:
                for j, tp in enumerate(outer_ports):
                    if (r, c, side) == tp and mat[i][j] is None:
                        mat[i][j] = d
                        found += 1
                if found == 4:
                    break

            # 1) Traverse internally through sub-room (r, c) from `side` to `ns`.
            room_mat = sub_dists[template[r][c]]
            for ns in range(4):
                if ns == side:
                    continue
                w = room_mat[side][ns]
                if w is not None:
                    nd = d + w
                    key = (r, c, ns)
                    if nd < dist.get(key, 10**30):
                        dist[key] = nd
                        heapq.heappush(pq, (nd, r, c, ns))

            # 2) Step across the shared doorway (cost 1) into the adjacent sub-room.
            dr, dc, opp = SIDE_STEP[side]
            nr, nc = r + dr, c + dc
            if 0 <= nr < size and 0 <= nc < size:
                nd = d + 1
                key = (nr, nc, opp)
                if nd < dist.get(key, 10**30):
                    dist[key] = nd
                    heapq.heappush(pq, (nd, nr, nc, opp))

    return mat


def solve_shortest_path(rooms: dict[str, RoomDef], expansions: int) -> int:
    """
    Compute the shortest L -> R path through room 'T' after `expansions`
    recursive expansions (total template depth = expansions + 1).
    """
    dists: dict[str, DistMatrix] = {
        name: compute_mundane_distances(room.mundane)
        for name, room in rooms.items()
    }

    for level in range(1, expansions + 2):
        if level == expansions + 1:
            # At the final level, we only need room "T".
            dists = {"T": expand_room_distances(rooms["T"].template, dists)}
        else:
            dists = {
                name: expand_room_distances(room.template, dists)
                for name, room in rooms.items()
            }

    ans = dists["T"][L][R]
    if ans is None:
        raise ValueError("No path found from leftmost column to rightmost column.")
    return ans


def part1(rooms: dict[str, RoomDef], verbose: bool = True) -> PartResult:
    """Part 1: Fewest steps from leftmost to rightmost column after 8 expansions."""
    start = time.perf_counter()

    steps = solve_shortest_path(rooms, expansions=RECURSIVE_EXPANSIONS)
    elapsed = time.perf_counter() - start

    if verbose:
        size = len(rooms["T"].template)
        full_side = size ** (RECURSIVE_EXPANSIONS + 2)
        print(
            f"  {Fore.CYAN}Rooms:{Style.RESET_ALL} {len(rooms)} ({size}×{size})"
            f"  |  {Fore.CYAN}Expansions:{Style.RESET_ALL} {RECURSIVE_EXPANSIONS}"
            f"  |  {Fore.CYAN}Full map:{Style.RESET_ALL} {full_side:,}×{full_side:,}"
        )
        print(
            f"  {Fore.CYAN}Steps:{Style.RESET_ALL} "
            f"{Style.BRIGHT}{Fore.GREEN}{steps:,}{Style.RESET_ALL}"
        )

    return PartResult(
        value=steps,
        execution_time=elapsed,
        metrics={
            "rooms": len(rooms),
            "size": len(rooms["T"].template),
        },
    )


def part2(rooms: dict[str, RoomDef], verbose: bool = True) -> PartResult:
    """Part 2: Final day bonus star (no separate computation)."""
    start = time.perf_counter()
    if verbose:
        print(f"  {Fore.LIGHTBLACK_EX}Final day — Part 2 is the 24th star!")
    return PartResult(
        value=None,
        execution_time=time.perf_counter() - start,
        status=TestStatus.NOT_APPLICABLE,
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
    solver: Callable[[dict[str, RoomDef], bool], PartResult],
    data: dict[str, RoomDef],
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
    solvers: dict[int, Callable[[dict[str, RoomDef], bool], PartResult]] = {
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
