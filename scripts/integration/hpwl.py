"""Pin-center HPWL for rectangular pin geometries in the project fixtures."""
from decimal import Decimal
import re

NUM = r"-?(?:\d+(?:\.\d*)?|\.\d+)"
RECT = re.compile(r"\bRECT\s+" + r"\s+".join([f"({NUM})"] * 4) + r"\s*;")
PAIR = r"\(\s*(-?\d+)\s+(-?\d+)\s*\)"


def centered(x, y, orient):
    transforms = {
        "N": (x, y), "W": (-y, x), "S": (-x, -y), "E": (y, -x),
        "FN": (-x, y), "FW": (y, x), "FS": (x, -y), "FE": (-y, -x),
    }
    return transforms[orient]


def rect_center(rects):
    return ((min(r[0] for r in rects) + max(r[2] for r in rects)) / 2,
            (min(r[1] for r in rects) + max(r[3] for r in rects)) / 2)


def model(case, checker):
    text = (case / "placed.def").read_text()
    before, _ = checker.components(text)
    dbu = int(re.search(r"(?m)^UNITS DISTANCE MICRONS (\d+)\s*;", text)[1])
    lef = (case / "cells_modified.lef").read_text()
    sizes = checker.macros(lef, dbu)
    masters = {}
    for master, body in re.findall(r"(?ms)^MACRO\s+(\S+)\s*\n(.*?)^END\s+\1\s*$", lef):
        w, h = sizes[master]
        pins = {}
        for name, pin in re.findall(r"(?ms)^\s*PIN[ \t]+(\S+)[ \t]*\n(.*?)^\s*END[ \t]+\1[ \t]*$", body):
            rects = [tuple(float(Decimal(x) * dbu) for x in v) for v in RECT.findall(pin)]
            if rects:
                x, y = rect_center(rects)
                pins[name] = (x - w / 2, y - h / 2)
        masters[master] = pins

    io = {}
    for pin in checker.section_entries(text, "PINS"):
        name = re.match(r"-\s+(\S+)", pin)[1]
        pos = checker.PLACEMENT.search(pin)
        if not pos:
            continue
        _, px, py, orient = pos.groups()
        rects = [tuple(map(int, r)) for r in re.findall(r"\+\s+LAYER\s+\S+\s+" + PAIR + r"\s*" + PAIR, pin)]
        if not rects:
            continue
        x, y = centered(*rect_center(rects), orient)
        io[name] = (int(px) + x, int(py) + y)
    nets = []
    for line in checker.section_entries(text, "NETS"):
        connection_text = re.split(r"\s+\+\s+", line, maxsplit=1)[0]
        nets.append(re.findall(r"\(\s*(\S+)\s+([^()\s]+)\s*\)", connection_text))

    def count(components):
        cells = {}
        for name, comp in components.items():
            w, h = sizes[comp.master]
            if comp.orient in {"W", "E", "FW", "FE"}:
                w, h = h, w
            cells[name] = (comp.x + w / 2, comp.y + h / 2, comp.orient, masters[comp.master])
        total = 0.
        for net in nets:
            points = []
            for name, pin in net:
                if name == "PIN":
                    points.append(io[pin])
                else:
                    x, y, orient, offsets = cells[name]
                    dx, dy = centered(*offsets[pin], orient)
                    points.append((x + dx, y + dy))
            if len(points) > 1:
                xs, ys = zip(*points)
                total += max(xs) - min(xs) + max(ys) - min(ys)
        return total / dbu

    original = count(before)
    return original, count
