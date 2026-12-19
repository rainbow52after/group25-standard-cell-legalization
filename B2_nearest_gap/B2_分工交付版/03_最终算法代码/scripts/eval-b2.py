
import re
import sys
from pathlib import Path
from decimal import Decimal
from collections import defaultdict
from math import gcd


def read_def(path):
    text = Path(path).read_text()

    units = int(re.search(
        r"UNITS DISTANCE MICRONS\s+(\d+)",
        text
    ).group(1))

    section = re.search(
        r"(?ms)^\s*COMPONENTS\s+(\d+)\s*;"
        r"(.*?)^\s*END COMPONENTS\b",
        text
    )

    components = {}

    for record in section.group(2).split(";"):
        if not record.strip():
            continue

        name = re.match(
            r"\s*-\s+(\S+)\s+(\S+)", record
        )

        pos = re.search(
            r"\+\s+(PLACED|FIXED|COVER)\s*"
            r"\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)",
            record
        )

        if not name or not pos:
            raise ValueError("Unsupported component: " + record)

        assert name[1] not in components

        components[name[1]] = (
            name[2], pos[1],
            int(pos[2]), int(pos[3]), pos[4]
        )

    assert len(components) == int(section.group(1))

    rows = re.findall(
        r"(?m)^\s*ROW\s+\S+\s+\S+\s+"
        r"(-?\d+)\s+(-?\d+)",
        text
    )

    ys = sorted(set(int(y) for x, y in rows))

    row_height = 0
    for a, b in zip(ys, ys[1:]):
        row_height = gcd(row_height, b - a)

    assert row_height > 0
    return components, units, row_height


def read_heights(path, units):
    text = Path(path).read_text()
    heights = {}

    macros = list(re.finditer(
        r"(?m)^\s*MACRO\s+(\S+)", text
    ))

    for i, macro in enumerate(macros):
        end = (macros[i + 1].start()
               if i + 1 < len(macros) else len(text))

        body = text[macro.end():end]

        size = re.search(
            r"\bSIZE\s+([\d.]+)\s+BY\s+([\d.]+)\s*;",
            body
        )

        height = Decimal(size[2]) * units
        assert height == int(height)
        heights[macro[1]] = int(height)

    return heights


def evaluate(initial, lef, b0, b1):
    gp, units, H = read_def(initial)
    p0, u0, h0 = read_def(b0)
    p1, u1, h1 = read_def(b1)

    assert units == u0 == u1
    assert H == h0 == h1
    assert gp.keys() == p0.keys() == p1.keys()

    heights = read_heights(lef, units)
    groups = defaultdict(list)

    for name, cell in gp.items():
        assert cell[:2] == p0[name][:2] == p1[name][:2]

        master, status, x, y, orient = cell

        if status != "PLACED":
            assert cell == p0[name] == p1[name]
            continue

        assert heights[master] % H == 0
        degree = heights[master] // H

        d0 = (
            abs(x - p0[name][2]) +
            abs(y - p0[name][3])
        ) / H

        d1 = (
            abs(x - p1[name][2]) +
            abs(y - p1[name][3])
        ) / H

        groups[degree].append((d0, d1))

    all_cells = [
        p for pairs in groups.values() for p in pairs
    ]

    multi = [
        p for h, pairs in groups.items()
        if h > 1 for p in pairs
    ]

    print("Row height:", H, "DBU")
    print("Group       Count     B0 avg     B2 avg"
          "    Change(%)     B0 max     B2 max")

    def report(label, pairs):
        n = len(pairs)
        if not n:
            return

        a = [p[0] for p in pairs]
        b = [p[1] for p in pairs]

        avg0 = sum(a) / n
        avg1 = sum(b) / n

        change = (
            (avg1 / avg0 - 1) * 100
            if avg0 else float("nan")
        )

        print(
            f"{label:<10} {n:>6} "
            f"{avg0:>10.6f} {avg1:>10.6f} "
            f"{change:>11.3f} "
            f"{max(a):>10.4f} {max(b):>10.4f}"
        )

    for h, pairs in sorted(groups.items()):
        report(f"{h}H", pairs)

    report("Multi-row", multi)
    report("All", all_cells)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(
            "Usage: python3 eval_displacement.py "
            "placed.def cells_modified.lef B0.def B2.def"
        )

    evaluate(*sys.argv[1:])