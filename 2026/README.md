# Advent of Code 2026 🎄🚂

**Python 3** solutions for **Advent of Code 2026**, featuring a typed runner template, automatic test validation, and an aligned Unicode summary table with sub-millisecond timing.

## Progress (`24 / 24 ★` ✅)

| Day | Puzzle | Status | Script |
| :-: | :--- | :-: | :--- |
| [01](#day-1-dusty-shed) | Dusty Shed | ★★ | [`advent_2026_01.py`](01/advent_2026_01.py) |
| [02](#day-2-fulminating-farmland) | Fulminating Farmland | ★★ | [`advent_2026_02.py`](02/advent_2026_02.py) |
| [03](#day-3-foggy-forest) | Foggy Forest | ★★ | [`advent_2026_03.py`](03/advent_2026_03.py) |
| [04](#day-4-perilous-pier) | Perilous Pier | ★★ | [`advent_2026_04.py`](04/advent_2026_04.py) |
| [05](#day-5-rhythmic-factory) | Rhythmic Factory | ★★ | [`advent_2026_05.py`](05/advent_2026_05.py) |
| [06](#day-6-obscured-airfield) | Obscured Airfield | ★★ | [`advent_2026_06.py`](06/advent_2026_06.py) |
| [07](#day-7-lava-flows) | Lava Flows | ★★ | [`advent_2026_07.py`](07/advent_2026_07.py) |
| [08](#day-8-word-pass) | Word Pass | ★★ | [`advent_2026_08.py`](08/advent_2026_08.py) |
| [09](#day-9-peaceful-parlor) | Peaceful Parlor | ★★ | [`advent_2026_09.py`](09/advent_2026_09.py) |
| [10](#day-10-icy-expanse) | Icy Expanse | ★★ | [`advent_2026_10.py`](10/advent_2026_10.py) |
| [11](#day-11-sprawling-warehouse) | Sprawling Warehouse | ★★ | [`advent_2026_11.py`](11/advent_2026_11.py) |
| [12](#day-12-unfathomable-workshop) | Unfathomable Workshop | ★★ | [`advent_2026_12.py`](12/advent_2026_12.py) |

---

## Running Solutions

All 2026 scripts share the same CLI and can be executed from any working directory:

```bash
python 2026/01/advent_2026_01.py             # Run all tests and personal input
python 2026/01/advent_2026_01.py -q          # Summary table only
python 2026/01/advent_2026_01.py -p 1        # Part 1 only
python 2026/01/advent_2026_01.py -f test_I.txt
```

To fetch puzzle descriptions and personal inputs automatically (requires `AOC_SESSION` in `.env`):

```bash
python aoc_fetch.py 12                # Fetch statement + input_I.txt for Day 12
python aoc_fetch.py 12 --puzzle-only  # Re-read statement after unlocking Part 2
```

---

## Day 1: Dusty Shed

**Script:** [`01/advent_2026_01.py`](01/advent_2026_01.py)

### Problem
Given a list of numeric container IDs (one per line):
- **Part 1:** Identify the **3 most common IDs** and multiply them together.
- **Part 2:** Identify the **3 least common IDs** and multiply them together.

### Simple Example
With the 21-container example from the prompt (`57`×6, `43`×5, `76`×4, `78`×3, `45`×2, `55`×1):
- **Part 1 (top 3):** `57 × 43 × 76 = 186276`
- **Part 2 (bottom 3):** `55 × 45 × 78 = 193050`

### Solution Approach
- Count occurrences in a single `O(N)` pass with `collections.Counter`.
- A shared `_solve_extreme_ids` helper handles both parts:
  - Part 1 selects `counts.most_common(3)`.
  - Part 2 selects the last 3 entries reversed: `counts.most_common()[:-4:-1]`.
- Multiply the selected IDs using `math.prod`.
- **Complexity:** `O(N)` counting (`< 1 ms` runtime).

---

## Day 2: Fulminating Farmland

**Script:** [`02/advent_2026_02.py`](02/advent_2026_02.py)

### Problem
A robot moves strictly forward along an infinite repeating sequence of 6 colored waypoints: `r (0), o (1), y (2), g (3), b (4), v (5)`, starting at `r`. Each letter in the program tells the robot to move to the **next** waypoint of that color (distance `1..6`; requesting the current color advances `6`).
- **Part 1:** Compute the total distance traveled following the program in its original order.
- **Part 2:** Rearrange the letters of the program using a greedy rule: at every step, pick whichever remaining color moves the robot **the furthest** (distance `6`, then `5`, etc.). Compute the total distance.

### Simple Example
- **Part 1 (`obbvb` starting at `r`):**
  `r→o (+1)`, `o→b (+3)`, `b→b (+6)`, `b→v (+1)`, `v→b (+5)` = **`16`**.
- **Part 2 (`rybryb` → `r:2, y:2, b:2`):**
  From `r`, pick `r (+6)` then `r (+6)`; next furthest is `b (+4)` then `b (+6)`; finally `y (+4)` then `y (+6)` → `rrbbyy` = **`32`**.

### Solution Approach
- **Part 1:** Single `O(N)` pass with modular arithmetic:
  ```python
  step = (target - pos) % 6 or 6
  ```
- **Part 2:** Greedy block consumption. From any position, the 6 colors have strictly distinct distances (`6..1`), so there are never ties; once a color is chosen, repeating that same color always yields the maximum distance (`6`), so all `qty` copies of that color are consumed back-to-back:
  $$\text{contribution} = \text{step} + 6 \cdot (\text{qty} - 1)$$
  The main loop runs at most **6 iterations** (one per distinct color present), finishing in microseconds.

---

## Day 3: Foggy Forest

**Script:** [`03/advent_2026_03.py`](03/advent_2026_03.py)

### Problem
Given a 2D grid of trees (`#`) and empty ground (`.`):
- **Part 1:** Count how many sets of 4 trees sit at the corners of a **grid-aligned square**.
- **Part 2:** Count all squares formed by 4 trees at **any rotation** (aligned or tilted).

### Simple Example
- A full `5×5` grid of `#` contains `16 + 9 + 4 + 1 = 30` grid-aligned squares (Part 1) and `50` total squares including rotated ones (Part 2).
- A simple rotated square on a `5×5` grid:
  ```text
  .#...
  ....#
  .....
  #....
  ...#.
  ```

### Solution Approach
All tree coordinates `(r, c)` are stored in a `set` (`trees`) for `O(1)` membership checks:
- **Part 1 (direct corner check):**
  Treat each tree `(r, c)` as the top-left corner and test every valid side length `d`, checking whether `(r, c + d)`, `(r + d, c)`, and `(r + d, c + d)` are all in `trees`.
- **Part 2 (pick an edge and rotate 90°):**
  For every ordered pair of distinct trees `A = (r1, c1)` and `B = (r2, c2)` forming edge `(dr, dc) = (r2 - r1, c2 - c1)`, rotate the edge 90° to `(-dc, dr)` and check whether `(r1 - dc, c1 + dr)` and `(r2 - dc, c2 + dr)` are in `trees`. Because every square has 4 directed edges, divide the total hit count by `4`.

---

## Day 4: Perilous Pier

**Script:** [`04/advent_2026_04.py`](04/advent_2026_04.py)

### Problem
We are given damaged color barcodes made of 6 colors (`r, o, y, g, b, v`) and illegible wildcard positions (`?`). A barcode printer takes a sequence of `k` color instructions and repeats it until reaching the target length.
- **Part 1:** Each line is a separate barcode. Find the sum of the shortest valid repeating instruction lengths across all lines.
- **Part 2:** All lines actually belong to a **single giant barcode** (join all lines removing newlines). Find the shortest repeating instruction length that reproduces the entire combined barcode.

### Simple Example
- **Part 1:** `rgbrgbrgbr → 3 (rgb)`, `?rv → 2 (vr)`, `o??v???y → 5`, `??bg?v?? → 4`, `??b????? → 1`, `??? → 1` → total **`16`**.
- **Part 2:** Joining the 14 example lines into one 70-character barcode requires a minimum period of **`16`** instructions.

### Solution Approach
Both parts reuse the same `min_instructions(barcode)` helper:
- A period `k` is valid if and only if, for every remainder `start` in `0..k-1`, all known (non-`?`) characters in `barcode[start::k]` are identical (`is_valid_period`).
- Testing `k = 1, 2, ...` with early exit on the first conflict finds the shortest valid period cleanly for both individual barcodes (Part 1) and the full joined string (Part 2) in a few milliseconds.

---

## Day 5: Rhythmic Factory

**Script:** [`05/advent_2026_05.py`](05/advent_2026_05.py)

### Problem
A fancy microwave starts displaying `0` and has a custom set of buttons (`[A]` append digits, `[*A]` multiply, `[/A]` floor-divide, `[A->B]` digit replace, `[oct]` convert to octal digits, `[bksp]` drop last digit).
- **Part 1:** Find the sum of all distinct numbers reachable from `0` in **at most 3 button presses**.
- **Part 2:** With a 4-digit screen limit (`0..9999`, where any button that would exceed 4 digits does nothing), find the sum of all distinct numbers reachable in **any number of button presses**.

### Simple Example
With `[9] [*9] [/2] [1->9] [oct] [bksp]`:
- **Part 1 (≤ 3 presses):** 22 distinct reachable numbers summing to **`4268`**.
- **Part 2 (any presses, ≤ 4 digits):** 8,040 distinct reachable numbers summing to **`35332647`**.

### Solution Approach
A straightforward `press_button(value, button)` helper applies any button rule directly, and both parts share the same round-by-round exploration (`find_reachable`):
- **Part 1:** Explore up to `max_presses=3` rounds starting from `{0}`.
- **Part 2:** Continue round by round over the 4-digit range `0..9999` (`max_value=9999`), ignoring values `> 9999` and skipping already-seen numbers until no new values appear.

---

## Day 6: Obscured Airfield

**Script:** [`06/advent_2026_06.py`](06/advent_2026_06.py)

### Problem
An $N \times N$ square grid of airfield lights is given only as an unordered list of undirected wire connections (`ID-neighbor1,neighbor2,...`), where each light connects orthogonally to its adjacent neighbors.
- **Part 1:** Find the ID of the light located **exactly in the middle** of the grid.
- **Part 2:** Unfold, rotate/flip, and translate the grid so that anchor lights `1`, `2`, and `3` land on their specified coordinates, then find the final coordinates of light `2026`.

### Simple Example
The 9-light example unfolds to:
```text
4--9--2
|  |  |
1--6--5
|  |  |
3--8--7
```
- **Part 1:** Center light is **`6`**.
- **Part 2:** Placing `1` at `11,20`, `2` at `10,22`, and `3` at `12,20` puts light `7` at **`12,22`**.

### Solution Approach
- **Part 1 (peeling layers from the border):**
  Every outer-border light has `< 4` neighbors (corners have `2`, edges have `3`, interior lights have `4`). Starting from all border nodes and stepping inward layer by layer converges directly to the unique center light.
- **Part 2 (row-by-row unfolding + 8 square symmetries):**
  1. Pick any corner (degree `2`) as `(0, 0)`, walk along the top border (degree `<= 3`) to build row `0`, and fill every subsequent row by taking the unique unvisited neighbor of each cell directly above (`unfold_grid`).
  2. Test all 8 square orientations (`4 rotations × 2 flips`) with the translation anchored on light `1` until lights `2` and `3` also match their target coordinates, then read off the target light's coordinates.

---

## Day 7: Lava Flows

**Script:** [`07/advent_2026_07.py`](07/advent_2026_07.py)

### Problem
A set of named 2D locations is defined by three kinds of rules:
- `P is at x,y` (exact coordinates)
- `Y is dx,dy from X` (relative offset: $Y = X + (dx, dy)$)
- `Z is between X and Y` (midpoint: $2Z = X + Y$)

Some locations appear in multiple rules, and unrelated instructions are mixed in.
- **Part 1:** Find the coordinates of `SHOVEL`.
- **Part 2:** Find the coordinates of `X` (where the barrel of quantum uncertainty is buried).

### Simple Example
With the 8-line example (`A` at `10606,13707`, `B` offset from `A`, `D` between `E` and `B`, `C` offset from `D`, `SHOVEL` between `F` and `C`), forward substitution yields `SHOVEL = 10185,13797`.

### Solution Approach
- **Part 1 (forward propagation):**
  Start with all `at` coordinates and repeatedly evaluate `from` and `between` rules whose dependencies are already known until `SHOVEL` is resolved (`solve_known_locations`).
- **Part 2 (exact sparse linear system):**
  `X` sits inside coupled equations that cannot be solved one variable at a time. Each instruction is converted into a sparse linear equation (`P = (x,y)`, `Y - X = (dx,dy)`, `2Z - X - Y = (0,0)`) and reduced with exact `Fraction` Gauss-Jordan elimination (`solve_linear_target`), avoiding `X` as a pivot until it is isolated as `1·X = (x, y)`.

---

## Day 8: Word Pass

**Script:** [`08/advent_2026_08.py`](08/advent_2026_08.py)

### Problem
Starting from a short seed string, on each step `N = 1, 2, 3, ...`, take the `N` letters starting at the `N`-th letter (1-based), reverse them, and append them to the end of the string.
- **Part 1:** Read `Password length` letters starting at `Password start`.
- **Part 2:** Add `100,000,000,000,000` (`10^14`) to `Password start` and find the resulting password without building the full string.

### Simple Example
With `Seed: abcde`, `Password start: 60`, `Password length: 8`:
- **Part 1:** **`dceacbed`** (reached in 11 steps).
- **Part 2 (`start = 100000000000060`):** **`edebcaac`**.

### Solution Approach
- **Part 1 (direct extension):** Extend the string step by step until its length reaches `start + length - 1`.
- **Part 2 (backward index tracing):**
  Before step `N`, the string length is $L + \frac{N(N-1)}{2}$. For any 0-based index `idx >= L`, we compute the exact step `N` that wrote it via `math.isqrt(1 + 8 * (idx - L))`, then map `idx` back to its reversed source position `(2 * N - 2) - offset`. Each jump shrinks `idx` roughly to its square root, reaching the seed in only ~6–7 hops (`< 100 µs`).

---

## Day 9: Peaceful Parlor

**Script:** [`09/advent_2026_09.py`](09/advent_2026_09.py)

### Problem
A 2D circuit board contains obstructions (`#`), damaged traces (`.`), and 6 trace shapes (`|`, `-`, `F`, `7`, `L`, `J`), where every trace connects in **exactly 2 orthogonal directions**. Each known trace at 0-based `(r, c)` has print time `base_time * (1 + r + 1000 * c)`.
- **Part 1:** Deduce as many damaged traces as possible using the degree-2 rule and sum the print time of all known traces.
- **Part 2:** Every trace on the board must belong to a **single closed loop** (no smaller disconnected subloops). Fully repair all damaged traces and compute the total print time.

### Simple Example
- On the `10×10` example (`test_I.txt`), local deduction yields `1853455` µs (Part 1), and enforcing a single closed loop repairs all 77 damaged traces for `2663193` µs (Part 2).

### Solution Approach
Both parts share `deduce_board(grid, forbid_subloops=...)` over shared cell edges (`unknown`, `connected`, `blocked`):
- **Part 1 (`forbid_subloops=False`):** Seed blocked edges from borders/`#` and known edges from undamaged tiles. Whenever a `.` cell has 2 connected edges, block the other 2; whenever it has 2 blocked edges, connect the other 2, propagating via a queue.
- **Part 2 (`forbid_subloops=True`):** Track the opposite endpoint and length of each open trace chain. Whenever the two endpoints of the same chain are adjacent (and shorter than the total number of trace cells), block their shared edge to prevent a premature subloop. This cascades through the degree-2 rules and resolves the entire board without backtracking (`< 100 ms`).

---

## Day 10: Icy Expanse

**Script:** [`10/advent_2026_10.py`](10/advent_2026_10.py)

### Problem
Multiple regions (separated by blank lines) each contain isolated sub-mazes of paths (`.`), crystals (`#`), robots (`@`), and shelters (`S`). For each region, find the fewest movement instructions (`U/D/L/R`) needed to place every robot into a shelter simultaneously, then multiply the region counts together.
- **Part 1:** Each instruction targets a single robot.
- **Part 2 (broadcast mode):** Every instruction is sent simultaneously to **all** robots in the region; each robot moves if unblocked (including out of a shelter) or stays put.

### Simple Example
- **Part 1:** `28 × 36 × 48 = 48384`.
- **Part 2 (broadcast):** `21 × 16 × 34 = 11424`.

### Solution Approach
- **Part 1 (per-robot BFS):** Since each robot and its shelter sit in an isolated sub-maze, run BFS from every `@` to `S`, sum per region, and multiply across regions.
- **Part 2 (A\* with `max` distance heuristic):** Precompute each sub-maze's transition table and exact BFS distance from every cell to its shelter. Run A\* over the joint robot state tuple using `h(state) = max_i dist_i[pos_i]`, which is admissible and consistent because a single broadcast step reduces any robot's distance by at most `1`.

---

## Day 11: Sprawling Warehouse

**Script:** [`11/advent_2026_11.py`](11/advent_2026_11.py)

### Problem
A single-register (`acc`) assembly program consists of two operations (`acc = acc + X` and `acc = X - acc`), each optionally guarded by `if acc < Y` or `if acc > Y`.
- **Part 1:** Run the program starting from `acc = 2026` and report the final value.
- **Part 2:** Count how many distinct integer inputs (including negative integers) produce final output `2026`.

### Simple Example
- **Part 1:** Starting from `2026` yields **`3545`**.
- **Part 2:** Exactly **`40`** integer inputs (across `[412, 507]`) produce `2026`.

### Solution Approach
- **Part 1 (direct execution):** Evaluate each instruction top-to-bottom from `acc = 2026` (`run_program`).
- **Part 2 (backward interval inversion):** Start from the single closed interval `[2026, 2026]` at the end of the program and invert each instruction in reverse (`preimage_intervals`):
  - `acc = acc + X` shifts `[lo, hi]` to `[lo - X, hi - X]`.
  - `acc = X - acc` reflects `[lo, hi]` to `[X - hi, X - lo]`.
  - Conditional instructions split each interval into the unchanged branch (condition false) and the inverted branch intersected with the guard range (condition true), then sort and merge overlapping/adjacent intervals. Summing `hi - lo + 1` at the start gives the exact count in `~200–300 ms`.

---

## Day 12: Unfathomable Workshop

**Script:** [`12/advent_2026_12.py`](12/advent_2026_12.py)

### Problem
A recursive workshop schematic defines room types, each having an $M \times M$ recursive template of sub-room names and an $M \times M$ mundane maze with a single doorway in the middle of each outer wall (`U, D, L, R`). Starting from a recursive deployment of room `"T"`, perform **8 recursive expansions** (9 template levels above the mundane base level) and then deploy all rooms in mundane mode.
- **Part 1:** Find the fewest steps from any empty space in the leftmost column to any empty space in the rightmost column.
- **Part 2:** Final day completion star (`24 / 24 ★`).

### Simple Example
With the 4-room `5×5` example:
- `0` recursive expansions (`25×25`): **`40`** steps.
- `8` recursive expansions (`9,765,625 × 9,765,625`): **`19472200`** steps.

### Solution Approach
Across every room type, only the 4 middle border doorways (`U, D, L, R`) can connect through to another outer border; all other border entries dead-end. By induction, at every expansion level `k = 0..9`, each room type reduces to a `4×4` pairwise shortest-path distance matrix between its 4 middle ports:
- **Level `0` (`compute_mundane_distances`):** BFS between the 4 doorways of each mundane maze.
- **Level `k` (`expand_room_distances`):** Dijkstra on the `M×M` template graph where traversing inside a sub-room costs its level-`(k - 1)` port-to-port distance and stepping across a shared doorway costs `1`.
- At level `9`, `dists["T"][L][R]` gives the exact shortest path across the trillion-scale expanded map in `< 2 s`.
