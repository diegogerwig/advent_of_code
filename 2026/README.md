# Advent of Code 2026 🎄🚂

Soluciones en **Python 3** para **Advent of Code 2026**, con estructura tipada, validación automática contra ejemplos y tabla resumen con tiempos de ejecución.

## Progreso (`6 / 24 ★`)

| Día | Puzzle | Parte 1 | Parte 2 | Script |
| :-: | :--- | --: | --: | :--- |
| [01](#día-1-dusty-shed) | Dusty Shed | `100387260` | `259561484` | [`advent_2026_01.py`](01/advent_2026_01.py) |
| [02](#día-2-fulminating-farmland) | Fulminating Farmland | `3600` | `5911` | [`advent_2026_02.py`](02/advent_2026_02.py) |
| [03](#día-3-foggy-forest) | Foggy Forest | `283` | `947` | [`advent_2026_03.py`](03/advent_2026_03.py) |

---

## Ejecución

Todos los scripts comparten la misma interfaz CLI y pueden ejecutarse desde cualquier directorio:

```bash
python 2026/01/advent_2026_01.py             # Ejecuta todos los tests e inputs del día
python 2026/01/advent_2026_01.py -q          # Solo tabla resumen final
python 2026/01/advent_2026_01.py -p 1        # Solo Parte 1
python 2026/01/advent_2026_01.py -f test_I.txt
```

Para descargar enunciados e inputs automáticamente (requiere `AOC_SESSION` en `.env`):

```bash
python aoc_fetch.py 4                # Descarga enunciado e input_I.txt del día 4
python aoc_fetch.py 4 --puzzle-only  # Relee el enunciado tras desbloquear la Parte 2
```

---

## Día 1: Dusty Shed

**Script:** [`01/advent_2026_01.py`](01/advent_2026_01.py)

### El problema
Tenemos una lista de IDs numéricos de contenedores (uno por línea):
- **Parte 1:** Encontrar los **3 IDs más frecuentes** y multiplicarlos entre sí.
- **Parte 2:** Encontrar los **3 IDs menos frecuentes** y multiplicarlos entre sí.

### Ejemplo sencillo
Con la lista de 21 contenedores del enunciado (`57`×6, `43`×5, `76`×4, `78`×3, `45`×2, `55`×1):
- **Parte 1 (top 3):** `57 × 43 × 76 = 186276`
- **Parte 2 (bottom 3):** `55 × 45 × 78 = 193050`

### Solución implementada
- Se cuentan todas las apariciones en una sola pasada con `collections.Counter`.
- Un único helper `_solve_extreme_ids` resuelve ambas partes:
  - Parte 1 toma `counts.most_common(3)`.
  - Parte 2 toma los 3 últimos invertidos: `counts.most_common()[:-4:-1]`.
- Se multiplican los 3 IDs con `math.prod`.
- **Complejidad:** `O(N)` para el conteo (`~0.3 ms` sobre 2.024 contenedores y 500 IDs únicos).

### Resultados
- **Parte 1:** `745 (7x) × 342 (6x) × 394 (6x)` = **`100387260`**
- **Parte 2:** `871 (1x) × 367 (1x) × 812 (2x)` = **`259561484`**

---

## Día 2: Fulminating Farmland

**Script:** [`02/advent_2026_02.py`](02/advent_2026_02.py)

### El problema
Un robot avanza siempre hacia delante por una fila infinita de balizas de 6 colores cíclicos: `r (0), o (1), y (2), g (3), b (4), v (5)`, empezando en `r`. Cada letra del programa indica el color de la **siguiente** baliza a la que debe avanzar (distancia de `1` a `6`; si pide el color actual, avanza `6`).
- **Parte 1:** Calcular la distancia total siguiendo el programa en su orden original.
- **Parte 2:** Reordenar las letras del programa eligiendo en cada turno, entre las letras restantes, la que haga avanzar al robot **lo más lejos posible** (priorizando distancia `6`, luego `5`, etc.).

### Ejemplo sencillo
- **Parte 1 (`obbvb` desde `r`):**
  `r→o (+1)`, `o→b (+3)`, `b→b (+6)`, `b→v (+1)`, `v→b (+5)` = **`16`**.
- **Parte 2 (`rybryb` → `r:2, y:2, b:2`):**
  Desde `r`, lo más lejano es `r (+6)` y repetir `r (+6)`; luego `b (+4)` y `b (+6)`; por último `y (+4)` y `y (+6)` → `rrbbyy` = **`32`**.

### Solución implementada
- **Parte 1:** Aritmética modular en `O(N)`:
  ```python
  step = (target - pos) % 6 or 6
  ```
- **Parte 2:** Estrategia voraz (*greedy*) por bloques. Como las distancias a los 6 colores son todas distintas (`6..1`), nunca hay empates; y en cuanto caemos en un color, repetir ese mismo color siempre da la distancia máxima (`6`), así que consumimos todas sus `qty` copias de golpe:
  $$\text{aporte} = \text{step} + 6 \cdot (\text{qty} - 1)$$
  El bucle da como máximo **6 iteraciones** (una por color distinto presente), ejecutándose en `~65 µs`.

### Resultados
- **Parte 1:** **`3600`** (986 instrucciones, paso medio `3.65`)
- **Parte 2:** **`5911`** (orden por bloques `r×183 → v×195 → g×143 → y×185 → o×280`, paso medio `5.99`)

---

## Día 3: Foggy Forest

**Script:** [`03/advent_2026_03.py`](03/advent_2026_03.py)

### El problema
Dado un mapa 2D con árboles (`#`) y suelo (`.`):
- **Parte 1:** Contar cuántos grupos de 4 árboles forman las esquinas de un **cuadrado alineado con la cuadrícula**.
- **Parte 2:** Contar todos los cuadrados formados por 4 árboles permitiendo **cualquier rotación** (alineados e inclinados).

### Ejemplo sencillo
- En una cuadrícula completa `5×5` de `#`, hay `16 + 9 + 4 + 1 = 30` cuadrados alineados (Parte 1) y `50` en total incluyendo los rotados (Parte 2).
- Un cuadrado rotado sencillo en `5×5`:
  ```text
  .#...
  ....#
  .....
  #....
  ...#.
  ```

### Solución implementada
- **Parte 1 (máscaras de bits por fila):**
  Cada fila se codifica como un entero binario (`# = 1`, `. = 0`). Para cada pareja de filas separadas `d`:
  ```python
  both = row_masks[r] & row_masks[r + d]
  squares += (both & (both >> d)).bit_count()
  ```
  Así se comprueban todas las columnas en paralelo en `~2 ms`.
- **Parte 2 (diagonales por paridad):**
  Dos esquinas opuestas `A = (r1, c1)` y `C = (r2, c2)` determinan de forma única las otras dos esquinas `B` y `D` girando la mitad del vector diagonal 90° alrededor del centro. Además, para que `B` y `D` caigan en coordenadas enteras, `A` y `C` deben tener la misma paridad `(r + c) % 2` (mismo color en un tablero de ajedrez). Dividiendo los árboles en pares e impares, comprobando `B` y `D` en un `bytearray` plano en `O(1)`, y dividiendo el total entre `2` (cada cuadrado tiene 2 diagonales), el cálculo tarda `~150 ms`.

### Resultados
- **Parte 1:** **`283`** cuadrados alineados (`141×141`, 1.247 árboles)
- **Parte 2:** **`947`** cuadrados totales (`283` alineados + `664` rotados)
