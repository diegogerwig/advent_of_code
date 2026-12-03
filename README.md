# Advent of Code 🎄

Colección personal de soluciones para **[Advent of Code](https://adventofcode.com/)** desde **2022 hasta 2026**.

## Resumen histórico

| Año | Lenguaje | Días resueltos | Formato / Evolución | Enlace |
| :-: | :--- | :-: | :--- | :--- |
| **2026** | Python 3 | `3 / 12` *(en curso)* | Plantilla tipada (`TestStatus`, `PartResult`, `argparse`), tabla Unicode y descargador `aoc_fetch.py` | [`2026/README.md`](2026/README.md) |
| **2025** | Python 3 | `12 / 12` ✅ | Nuevo calendario de 12 días, validación con `TEST_SOLUTIONS` y salida con `colorama` | [`2025/`](2025/) |
| **2024** | Python 3 | `25 / 25` ✅ | Calendario completo de 25 días | [`2024/`](2024/) |
| **2023** | Python 3 | `8 / 25` | Migración a Python (`advent_2023_XX.py`) | [`2023/`](2023/) |
| **2022** | C++ / Bash | `2 / 25` | Primeras soluciones en C++ (`day_XXa.cpp`, `day_XXb.cpp` + `test.sh`) | [`2022/`](2022/) |

**Total acumulado en el repositorio:** `50` días implementados a lo largo de `5` ediciones.

---

## Estructura del repositorio

```text
advent_of_code/
├── README.md              # Este archivo (visión global e historial)
├── aoc_fetch.py           # Descargador automático de enunciados e inputs (AOC_SESSION)
├── .env.example           # Plantilla para configurar la cookie AOC_SESSION
├── 2022/                  # Soluciones en C++ (días 01–02)
├── 2023/                  # Soluciones en Python (días 01–08)
├── 2024/                  # Soluciones en Python (días 01–25)
├── 2025/                  # Soluciones en Python (días 01–12)
└── 2026/                  # Soluciones en Python (en curso) + guía detallada
    ├── README.md          # Explicación de cada problema y su solución
    └── 01/ .. 03/
        ├── advent_2026_XX.py
        └── input/
            ├── test_I.txt
            └── input_I.txt
```

---

## Flujo de trabajo (2026)

### 1. Configurar descarga automática (opcional)
Copia `.env.example` a `.env` (ignorado por Git) y añade tu cookie `session` de `adventofcode.com`:

```env
AOC_SESSION=tu_cookie_de_sesion
```

Verifica y descarga cualquier día:

```bash
python aoc_fetch.py --check          # Comprueba que la sesión es válida
python aoc_fetch.py 4                # Descarga enunciado + input_I.txt del día 4
python aoc_fetch.py 4 --puzzle-only  # Relee el enunciado tras desbloquear la Parte 2
```

### 2. Ejecutar soluciones
```bash
python 2026/01/advent_2026_01.py             # Ejecuta tests e input personal
python 2026/01/advent_2026_01.py -q          # Solo tabla resumen
python 2026/01/advent_2026_01.py -p 1        # Solo Parte 1
python 2026/01/advent_2026_01.py -f test_I.txt
```

---

## Historial detallado por año

### 2026 — En curso (`3 / 12` días · `6 ★`)
Consulta las explicaciones detalladas de cada problema y algoritmo en [`2026/README.md`](2026/README.md).

| Día | Título | Script |
| :-: | :--- | :--- |
| 01 | Dusty Shed | [`2026/01/advent_2026_01.py`](2026/01/advent_2026_01.py) |
| 02 | Fulminating Farmland | [`2026/02/advent_2026_02.py`](2026/02/advent_2026_02.py) |
| 03 | Foggy Forest | [`2026/03/advent_2026_03.py`](2026/03/advent_2026_03.py) |

<details>
<summary><strong>2025 — Completo (12 / 12 días)</strong></summary>

| Día | Título | Script |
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
<summary><strong>2024 — Completo (25 / 25 días)</strong></summary>

| Día | Título | Script |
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
<summary><strong>2023 — 8 / 25 días</strong></summary>

| Día | Script |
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
<summary><strong>2022 — 2 / 25 días (C++)</strong></summary>

| Día | Archivos |
| :-: | :--- |
| 01 | [`2022/01/day_01a.cpp`](2022/01/day_01a.cpp), [`2022/01/day_01b.cpp`](2022/01/day_01b.cpp) |
| 02 | [`2022/02/day_02a.cpp`](2022/02/day_02a.cpp), [`2022/02/day_02b.cpp`](2022/02/day_02b.cpp) |

</details>
