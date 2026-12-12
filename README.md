# Advent of Code 🎄

Personal collection of solutions for **[Advent of Code](https://adventofcode.com/)** spanning **2022 through 2026**.

## Historical Overview

| Year | Language | Days Solved | Format / Evolution | Link |
| :-: | :--- | :-: | :--- | :--- |
| **2026** | Python 3 | `12 / 12` ✅ | Typed template (`TestStatus`, `PartResult`, `argparse`), Unicode summary table, and `aoc_fetch.py` downloader | [`2026/README.md`](2026/README.md) |
| **2025** | Python 3 | `12 / 12` ✅ | 12-day calendar format, `TEST_SOLUTIONS` validation, and `colorama` output | [`2025/`](2025/) |
| **2024** | Python 3 | `25 / 25` ✅ | Full 25-day calendar completed | [`2024/`](2024/) |
| **2023** | Python 3 | `8 / 25` | Switched to Python (`advent_2023_XX.py`) | [`2023/`](2023/) |
| **2022** | C++ / Bash | `2 / 25` | Initial C++ solutions (`day_XXa.cpp`, `day_XXb.cpp` + `test.sh`) | [`2022/`](2022/) |

**Total across the repository:** `59` days implemented across `5` editions.

---

## Repository Structure

```text
advent_of_code/
├── README.md              # Global overview and yearly history
├── aoc_fetch.py           # Automatic puzzle & input fetcher (uses AOC_SESSION)
├── .env.example           # Template for setting your AOC_SESSION cookie
├── 2022/                  # C++ solutions (days 01–02)
├── 2023/                  # Python solutions (days 01–08)
├── 2024/                  # Python solutions (days 01–25)
├── 2025/                  # Python solutions (days 01–12)
└── 2026/                  # Python solutions (days 01–12) + detailed guide
    ├── README.md          # Per-day problem breakdown and solution write-ups
    └── 01/ .. 12/
        ├── advent_2026_XX.py
        └── input/
            ├── test_I.txt
            └── input_I.txt
```

---

## Workflow (2026)

### 1. Automatic puzzle & input download (optional)
Copy `.env.example` to `.env` (git-ignored) and paste your `session` cookie from `adventofcode.com`:

```env
AOC_SESSION=your_session_cookie_here
```

Verify your session and fetch any day:

```bash
python aoc_fetch.py --check          # Verify AOC_SESSION is valid
python aoc_fetch.py 12                # Fetch statement + input_I.txt for Day 12
python aoc_fetch.py 12 --puzzle-only  # Re-read statement after unlocking Part 2
```

### 2. Running solutions
```bash
python 2026/01/advent_2026_01.py             # Run all tests and personal input
python 2026/01/advent_2026_01.py -q          # Summary table only
python 2026/01/advent_2026_01.py -p 1        # Part 1 only
python 2026/01/advent_2026_01.py -f test_I.txt
```

---

## Detailed Yearly History

### 2026 — Completed (`12 / 12` days · `24 ★`) ✅
See [`2026/README.md`](2026/README.md) for detailed explanations of each puzzle and algorithm.

| Day | Title | Script |
| :-: | :--- | :--- |
| 01 | Dusty Shed | [`2026/01/advent_2026_01.py`](2026/01/advent_2026_01.py) |
| 02 | Fulminating Farmland | [`2026/02/advent_2026_02.py`](2026/02/advent_2026_02.py) |
| 03 | Foggy Forest | [`2026/03/advent_2026_03.py`](2026/03/advent_2026_03.py) |
| 04 | Perilous Pier | [`2026/04/advent_2026_04.py`](2026/04/advent_2026_04.py) |
| 05 | Rhythmic Factory | [`2026/05/advent_2026_05.py`](2026/05/advent_2026_05.py) |
| 06 | Obscured Airfield | [`2026/06/advent_2026_06.py`](2026/06/advent_2026_06.py) |
| 07 | Lava Flows | [`2026/07/advent_2026_07.py`](2026/07/advent_2026_07.py) |
| 08 | Word Pass | [`2026/08/advent_2026_08.py`](2026/08/advent_2026_08.py) |
| 09 | Peaceful Parlor | [`2026/09/advent_2026_09.py`](2026/09/advent_2026_09.py) |
| 10 | Icy Expanse | [`2026/10/advent_2026_10.py`](2026/10/advent_2026_10.py) |
| 11 | Sprawling Warehouse | [`2026/11/advent_2026_11.py`](2026/11/advent_2026_11.py) |
| 12 | Unfathomable Workshop | [`2026/12/advent_2026_12.py`](2026/12/advent_2026_12.py) |

<details>
<summary><strong>2025 — Completed (12 / 12 days)</strong></summary>

| Day | Title | Script |
| :-: | :--- | :--- |
| 01 | Secret Entrance | [`2025/01/advent_2025_01.py`](2025/01/advent_2025_01.py) |
| 02 | Gift Shop | [`2025/02/advent_2025_02.py`](2025/02/advent_2025_02.py) |
| 03 | Lobby | [`2025/03/advent_2025_03.py`](2025/03/advent_2025_03.py) |
| 04 | Printing Department | [`2025/04/advent_2025_04.py`](2025/04/advent_2025_04.py) |
| 05 | Cafeteria | [`2025/05/advent_2025_05.py`](2025/05/advent_2025_05.py) |
| 06 | Trash Compactor | [`2025/06/advent_2025_06.py`](2025/06/advent_2025_06.py) |
| 07 | Laboratories | [`2025/07/advent_2025_07.py`](2025/07/advent_2025_07.py) |
| 08 | Playground | [`2025/08/advent_2025_08.py`](2025/08/advent_2025_08.py) |
| 09 | Movie Theater | [`2025/09/advent_2025_09.py`](2025/09/advent_2025_09.py) |
| 10 | Factory | [`2025/10/advent_2025_10.py`](2025/10/advent_2025_10.py) |
| 11 | Reactor | [`2025/11/advent_2025_11.py`](2025/11/advent_2025_11.py) |
| 12 | Christmas Tree Farm | [`2025/12/advent_2025_12.py`](2025/12/advent_2025_12.py) |

</details>

<details>
<summary><strong>2024 — Completed (25 / 25 days)</strong></summary>

| Day | Title | Folder |
| :-: | :--- | :--- |
| 01 | Historian Hysteria | [`2024/01/`](2024/01/) |
| 02 | Red-Nosed Reports | [`2024/02/`](2024/02/) |
| 03 | Mull It Over | [`2024/03/`](2024/03/) |
| 04 | Ceres Search | [`2024/04/`](2024/04/) |
| 05 | Print Queue | [`2024/05/`](2024/05/) |
| 06 | Guard Gallivant | [`2024/06/`](2024/06/) |
| 07 | Bridge Repair | [`2024/07/`](2024/07/) |
| 08 | Resonant Collinearity | [`2024/08/`](2024/08/) |
| 09 | Disk Fragmenter | [`2024/09/`](2024/09/) |
| 10 | Hoof It | [`2024/10/`](2024/10/) |
| 11 | Plutonian Pebbles | [`2024/11/`](2024/11/) |
| 12 | Garden Groups | [`2024/12/`](2024/12/) |
| 13 | Claw Contraption | [`2024/13/`](2024/13/) |
| 14 | Restroom Redoubt | [`2024/14/`](2024/14/) |
| 15 | Warehouse Woes | [`2024/15/`](2024/15/) |
| 16 | Reindeer Maze | [`2024/16/`](2024/16/) |
| 17 | Chronospatial Computer | [`2024/17/`](2024/17/) |
| 18 | RAM Run | [`2024/18/`](2024/18/) |
| 19 | Linen Layout | [`2024/19/`](2024/19/) |
| 20 | Race Condition | [`2024/20/`](2024/20/) |
| 21 | Keypad Conundrum | [`2024/21/`](2024/21/) |
| 22 | Monkey Market | [`2024/22/`](2024/22/) |
| 23 | LAN Party | [`2024/23/`](2024/23/) |
| 24 | Crossed Wires | [`2024/24/`](2024/24/) |
| 25 | Code Chronicle | [`2024/25/`](2024/25/) |

</details>

<details>
<summary><strong>2023 — 8 / 25 days</strong></summary>

| Day | Script |
| :-: | :--- |
| 01 | [`2023/01/advent_2023_01.py`](2023/01/advent_2023_01.py) |
| 02 | [`2023/02/advent_2023_02.py`](2023/02/advent_2023_02.py) |
| 03 | [`2023/03/advent_2023_03.py`](2023/03/advent_2023_03.py) |
| 04 | [`2023/04/advent_2023_04.py`](2023/04/advent_2023_04.py) |
| 05 | [`2023/05/advent_2023_05.py`](2023/05/advent_2023_05.py) |
| 06 | [`2023/06/advent_2023_06.py`](2023/06/advent_2023_06.py) |
| 07 | [`2023/07/advent_2023_07.py`](2023/07/advent_2023_07.py) |
| 08 | [`2023/08/advent_2023_08.py`](2023/08/advent_2023_08.py) |

</details>

<details>
<summary><strong>2022 — 2 / 25 days (C++)</strong></summary>

| Day | Files |
| :-: | :--- |
| 01 | [`2022/01/day_01a.cpp`](2022/01/day_01a.cpp), [`2022/01/day_01b.cpp`](2022/01/day_01b.cpp) |
| 02 | [`2022/02/day_02a.cpp`](2022/02/day_02a.cpp), [`2022/02/day_02b.cpp`](2022/02/day_02b.cpp) |

</details>
