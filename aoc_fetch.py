#!/usr/bin/env python3
"""
Helper to fetch Advent of Code puzzle statements and personal inputs using AOC_SESSION.

Usage:
    python aoc_fetch.py 2                # Fetch Day 2 (2026): statement + input_I.txt
    python aoc_fetch.py 2 --puzzle-only  # Print statement (useful after unlocking Part 2)
    python aoc_fetch.py --check          # Verify AOC_SESSION is configured and working
"""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

from colorama import Fore, Style, init

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

init(autoreset=True)

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_YEAR = 2026
USER_AGENT = "github.com/advent_of_code_personal_fetcher (python urllib)"


def load_session_cookie() -> str | None:
    """Load AOC_SESSION from environment or local .env file (never printed)."""
    env_val = os.environ.get("AOC_SESSION", "").strip()
    if env_val:
        return env_val

    for env_name in (".env", ".env.local"):
        env_path = REPO_ROOT / env_name
        if not env_path.is_file():
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            if key.strip() == "AOC_SESSION":
                cleaned = val.strip().strip('"').strip("'")
                if cleaned:
                    return cleaned
    return None


def http_get(url: str, session: str | None = None) -> str:
    """Perform an authenticated (or public) GET request to adventofcode.com."""
    headers = {"User-Agent": USER_AGENT}
    if session:
        headers["Cookie"] = f"session={session}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        if exc.code == 400:
            raise RuntimeError(
                "HTTP 400: La cookie AOC_SESSION parece inválida o expirada."
            ) from exc
        if exc.code == 404:
            raise RuntimeError(
                f"HTTP 404: Recurso no disponible todavía ({url})."
            ) from exc
        if exc.code == 500:
            raise RuntimeError(
                "HTTP 500: Error del servidor de Advent of Code (¿cookie inválida?)."
            ) from exc
        raise RuntimeError(f"HTTP {exc.code} al acceder a {url}") from exc


def extract_articles(page_html: str) -> list[str]:
    """Extract clean text for each <article class='day-desc'> (Part 1 / Part 2)."""
    raw_articles = re.findall(
        r'<article class="day-desc">(.*?)</article>', page_html, flags=re.S
    )
    cleaned: list[str] = []
    for art in raw_articles:
        text = re.sub(r"</h2>", "\n\n", art)
        text = re.sub(r"</p>", "\n\n", text)
        text = re.sub(r"</pre>", "\n", text)
        text = re.sub(r"</li>", "\n", text)
        text = re.sub(r"<li[^>]*>", "- ", text)
        text = re.sub(r"<[^>]+>", "", text)
        text = html.unescape(text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        cleaned.append(text)
    return cleaned


def check_session(year: int) -> None:
    """Verify AOC_SESSION works by checking the calendar page for a logged-in user."""
    session = load_session_cookie()
    if not session:
        print(
            f"{Fore.RED}✗ AOC_SESSION no está configurada.\n"
            f"{Fore.YELLOW}  Pega tu cookie 'session' en {REPO_ROOT / '.env'} "
            f"(AOC_SESSION=...) o defínela como variable de entorno."
        )
        sys.exit(1)

    page = http_get(f"https://adventofcode.com/{year}", session=session)
    user_match = re.search(r'<div class="user">([^<]+)', page)
    if user_match:
        username = html.unescape(user_match.group(1)).strip()
        stars_match = re.search(r'<span class="star-count">([^<]+)</span>', page)
        stars = f" ({stars_match.group(1)})" if stars_match else ""
        print(
            f"{Fore.GREEN}✓ Sesión válida en Advent of Code {year} "
            f"como {Style.BRIGHT}{username}{Style.NORMAL}{stars}"
        )
    else:
        print(
            f"{Fore.RED}✗ La cookie AOC_SESSION no autenticó ninguna cuenta. "
            f"Comprueba que la copiaste completa y sin espacios."
        )
        sys.exit(1)


def fetch_day(year: int, day: int, *, force: bool, puzzle_only: bool) -> None:
    """Fetch puzzle description and (optionally) personal input for year/day."""
    session = load_session_cookie()
    if not session and not puzzle_only:
        print(
            f"{Fore.RED}✗ AOC_SESSION no encontrada. "
            f"Configúrala en {REPO_ROOT / '.env'} para descargar tu input personal."
        )
        sys.exit(1)

    day_dir = REPO_ROOT / str(year) / f"{day:02d}"
    input_dir = day_dir / "input"
    input_file = input_dir / "input_I.txt"
    test_file = input_dir / "test_I.txt"

    # 1. Fetch puzzle page (authenticated if session exists -> includes Part 2 if unlocked)
    puzzle_url = f"https://adventofcode.com/{year}/day/{day}"
    print(f"{Fore.CYAN}Consultando {puzzle_url} ...")
    page_html = http_get(puzzle_url, session=session)
    articles = extract_articles(page_html)

    if not articles:
        print(f"{Fore.YELLOW}⚠ No se encontró enunciado en {puzzle_url}.")
    else:
        for idx, art in enumerate(articles, start=1):
            print(f"\n{Style.BRIGHT}{Fore.CYAN}{'=' * 78}")
            print(f"{Style.BRIGHT}{Fore.YELLOW}Part {idx}")
            print(f"{Style.BRIGHT}{Fore.CYAN}{'=' * 78}{Style.RESET_ALL}\n")
            print(art)

    if puzzle_only:
        return

    # 2. Fetch personal input (cached locally to avoid redundant requests)
    input_dir.mkdir(parents=True, exist_ok=True)
    if not test_file.exists():
        test_file.write_text("", encoding="utf-8")

    if input_file.exists() and input_file.read_text(encoding="utf-8").strip() and not force:
        print(
            f"\n{Fore.YELLOW}ℹ {input_file} ya existe y tiene contenido "
            f"(usa --force para volver a descargarlo)."
        )
    else:
        input_url = f"{puzzle_url}/input"
        print(f"\n{Fore.CYAN}Descargando input personal desde {input_url} ...")
        puzzle_input = http_get(input_url, session=session)
        input_file.write_text(puzzle_input, encoding="utf-8")
        line_count = len(puzzle_input.splitlines())
        print(
            f"{Fore.GREEN}✓ Guardado en {input_file} "
            f"({line_count:,} líneas, {len(puzzle_input):,} bytes)"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Descargador de enunciados e inputs personales de Advent of Code."
    )
    parser.add_argument(
        "day",
        nargs="?",
        type=int,
        help="Número de día (1-25)",
    )
    parser.add_argument(
        "-y",
        "--year",
        type=int,
        default=DEFAULT_YEAR,
        help=f"Año de Advent of Code (por defecto: {DEFAULT_YEAR})",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Sobrescribir input_I.txt aunque ya exista",
    )
    parser.add_argument(
        "--puzzle-only",
        action="store_true",
        help="Solo mostrar el enunciado (útil tras desbloquear la Parte 2)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Comprobar si AOC_SESSION es válida",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        if args.check:
            check_session(args.year)
            return

        if args.day is None:
            print(f"{Fore.RED}Debes indicar un día (ej: python aoc_fetch.py 1) o usar --check.")
            sys.exit(1)

        if not (1 <= args.day <= 25):
            print(f"{Fore.RED}El día debe estar entre 1 y 25.")
            sys.exit(1)

        fetch_day(args.year, args.day, force=args.force, puzzle_only=args.puzzle_only)
    except Exception as exc:
        print(f"{Fore.RED}Error: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
