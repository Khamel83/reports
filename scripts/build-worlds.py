#!/usr/bin/env python3
"""Write the worlds layer of tokens.css from design/worlds.css (DESIGN.md "Worlds").

design/worlds.css is readable CSS with two shorthands: @R means "any report page" and @W(name) means
"pages in world <name>". This script expands them and replaces everything after the "@layer worlds{"
line in tokens.css. --check exits 1 if tokens.css is out of date.
"""
import random, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KINDS = {"proof": "review", "night": "bed", "dawn": "morning", "route": "plan", "instrument": "status", "library": "research"}
R = ':root:is(:has(meta[name="report:kind"]),:has(meta[name="report:world"]))'


def world(name: str) -> str:
    chosen = f':has(meta[name="report:world"][content="{name}"])'
    free = ':not(:has(meta[name="report:world"]))'
    if name == "studio":
        mapped = ",".join(f'[content="{k}"]' for k in KINDS.values())
        by_kind = f'{free}:has(meta[name="report:kind"]):not(:has(meta[name="report:kind"]:is({mapped})))'
    else:
        by_kind = f'{free}:has(meta[name="report:kind"][content="{KINDS[name]}"])'
    return f":root:is({chosen},{by_kind})"


def shifts() -> str:
    """The last character of report:ticket turns the hue by -1..1 of the world's spread."""
    chars = "0123456789abcdefghijklmnopqrstuvwxyz"
    values = [round(-1 + 2 * i / 35, 2) for i in range(36)]
    random.Random(7).shuffle(values)  # neighbouring slugs land far apart; fixed seed keeps pages stable
    return "".join(f':root:has(meta[name="report:ticket"][content$="{c}"]){{--shift:{v}}}\n' for c, v in zip(chars, values))


def build() -> str:
    src = (ROOT / "design/worlds.css").read_text()
    src = re.sub(r"@W\((\w+)\)", lambda m: world(m.group(1)), src)
    src = re.sub(r"@R\b", R, src)
    tokens = (ROOT / "tokens.css").read_text()
    head = tokens[: tokens.index("@layer worlds{\n") + len("@layer worlds{\n")]
    return head + src.rstrip() + "\n/* Slug hue turn (generated). */\n" + shifts() + "}\n"


if __name__ == "__main__":
    out, path = build(), ROOT / "tokens.css"
    if "--check" in sys.argv:
        sys.exit(0 if path.read_text() == out else 1)
    path.write_text(out)
