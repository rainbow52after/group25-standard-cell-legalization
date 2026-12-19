#!/usr/bin/env python3
"""Independent geometry and integrity checks for the public pci_bridge32_a_md1 DEF."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
import json
from pathlib import Path
import re


@dataclass(frozen=True)
class Component:
    master: str
    status: str
    x: int
    y: int
    orient: str
    static_tokens: tuple


PLACEMENT = re.compile(r"\+\s+(PLACED|FIXED|COVER)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\w+)")
COMPONENTS = re.compile(r"(?ms)^COMPONENTS\s+(\d+)\s*;(.*?)^END COMPONENTS\b")


def components(text):
    section = COMPONENTS.search(text)
    if not section or not re.search(r"(?m)^END DESIGN\s*$", text):
        raise ValueError("Missing COMPONENTS section or END DESIGN")
    result = {}
    for raw in section.group(2).split(";"):
        if not raw.strip():
            continue
        head = re.match(r"\s*-\s+(\S+)\s+(\S+)", raw)
        pos = PLACEMENT.search(raw)
        if not head or not pos:
            raise ValueError(f"Unsupported or unplaced component: {raw[:80]}")
        name, master = head.groups()
        if name in result:
            raise ValueError(f"Duplicate component: {name}")
        status, x, y, orient = pos.groups()
        result[name] = Component(master, status, int(x), int(y), orient,
                                 tuple(PLACEMENT.sub("", raw).split()))
    if len(result) != int(section.group(1)):
        raise ValueError("COMPONENTS count does not match the header")
    return result, section


def macros(text, dbu):
    result = {}
    for name, body in re.findall(r"(?ms)^MACRO\s+(\S+)\s*\n(.*?)^END\s+\1\s*$", text):
        size = re.search(r"\bSIZE\s+(\S+)\s+BY\s+(\S+)\s*;", body)
        origin = re.search(r"\bORIGIN\s+(\S+)\s+(\S+)\s*;", body)
        if not size or (origin and any(Decimal(x) for x in origin.groups())):
            raise ValueError(f"Missing size or unsupported nonzero origin: {name}")
        values = [Decimal(x) * dbu for x in size.groups()]
        if any(x != int(x) for x in values):
            raise ValueError(f"Non-integral macro dimensions in DEF units: {name}")
        result[name] = tuple(map(int, values))
    return result


def check(case, output):
    initial = (case / "placed.def").read_text()
    final = output.read_text()
    if case.name != "pci_bridge32_a_md1" or re.search(r"(?m)^BLOCKAGES\s", initial):
        raise ValueError("Expected PCI fixture with no blockages")
    # This fixture has four fences, each partitioned into disjoint rectangles.
    regions = {}
    for name, body in re.findall(r"-\s+(\w+)\s+([^;]+?)\+\s*TYPE FENCE",initial.split("REGIONS 4 ;")[1].split("END REGIONS")[0]):
        regions[name] = [tuple(map(int, v)) for v in re.findall(
            r"\(\s*(\d+)\s+(\d+)\s*\)\s*\(\s*(\d+)\s+(\d+)\s*\)",body)]
    groups = {name: tuple(p[:-1] for p in patterns.split()) for patterns,name in
              re.findall(r"-\s+\w+\s+([^;]+?)\+\s*REGION\s+(\w+)",initial.split("GROUPS 4 ;")[1].split("END GROUPS")[0])}
    assert len(regions)==4 and regions.keys()==groups.keys() and sum(map(len,regions.values()))==15
    violations = []
    dbu = int(re.search(r"(?m)^UNITS DISTANCE MICRONS (\d+)\s*;", initial)[1])
    die = tuple(map(int, re.search(
        r"(?m)^DIEAREA\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*;", initial
    ).groups()))
    sites = dict((name, int(Decimal(height) * dbu)) for name, height in re.findall(
        r"(?ms)^SITE\s+(\S+)\s*\n.*?\bSIZE\s+\S+\s+BY\s+(\S+)\s*;",
        (case / "tech.lef").read_text()))
    rows = defaultdict(list)
    line = re.compile(r"(?m)^ROW\s+\S+\s+(\S+)\s+(-?\d+)\s+(-?\d+)\s+\w+\s+DO\s+(\d+)\s+BY\s+1\s+STEP\s+(\d+)\s+0\s*;")
    heights = set()
    for site, x, y, count, pitch in line.findall(initial):
        heights.add(sites[site])
        rows[int(y)].append((int(x), int(count), int(pitch)))
    if len(heights) != 1 or sum(map(len, rows.values())) != len(re.findall(r"(?m)^ROW\s", initial)):
        raise ValueError("Unsupported row format")
    height = heights.pop()
    shapes = macros((case / "cells_modified.lef").read_text(), dbu)
    before, old_section = components(initial)
    after, new_section = components(final)
    checks = {
        "component_names_and_master_types": before.keys() == after.keys() and all(
            (c.status, c.static_tokens) == (before[n].status, before[n].static_tokens)
            for n, c in after.items() if n in before),
        "fixed_and_cover_components_unchanged": all(after.get(n) == c for n, c in before.items()
                                                     if c.status in {"FIXED", "COVER"}),
        "non_component_def_tokens_preserved": (
            split_outside(initial, old_section) == split_outside(final, new_section)),
    }
    bounds, offsite, overlap_pairs = [], [], set()
    buckets, per_height = defaultdict(list), defaultdict(list)
    for n, cell in after.items():
        w, h = shapes[cell.master]
        if cell.orient in {"W", "E", "FW", "FE"}:
            w, h = h, w
        elif cell.orient not in {"N", "S", "FN", "FS"}:
            raise ValueError(f"Unsupported orientation: {cell.orient}")
        x1, y1, x2, y2 = cell.x, cell.y, cell.x + w, cell.y + h
        movable = cell.status == "PLACED"
        if movable:
            for region, boxes in regions.items():
                area = sum(max(0,min(x2,c)-max(x1,a))*max(0,min(y2,d)-max(y1,b))
                           for a,b,c,d in boxes)
                if area != (w*h if n.startswith(groups[region]) else 0):
                    violations.append((n,region))
            if not (die[0] <= x1 < x2 <= die[2] and die[1] <= y1 < y2 <= die[3]):
                bounds.append(n)
            if h % height or any(not any(x0 <= x1 and x2 <= x0 + count * pitch and
                                          (x1 - x0) % pitch == 0
                                          for x0, count, pitch in rows[y])
                                 for y in range(y1, y2, height)):
                offsite.append(n)
            if n in before:
                orig = before[n]
                per_height[h / height].append((abs(x1 - orig.x) + abs(y1 - orig.y)) / height)
        rect = (x1, x2, y1, y2, n, movable)
        for bucket in range(y1 // height, (y2 - 1) // height + 1):
            buckets[bucket].append(rect)
    for rects in buckets.values():
        active = []
        for x1, x2, y1, y2, name, movable in sorted(rects):
            active = [other for other in active if other[1] > x1]
            for _, _, a, b, other, other_movable in active:
                if (movable or other_movable) and max(y1, a) < min(y2, b):
                    overlap_pairs.add(tuple(sorted((name, other))))
            active.append((x1, x2, y1, y2, name, movable))
    checks.update(fence_membership=not violations, movable_within_die=not bounds, movable_on_rows_and_sites=not offsite,
                  no_movable_overlaps=not overlap_pairs)
    moves = [m for values in per_height.values() for m in values]
    return dict(
        case=case.name,
        passes_scope=all(checks.values()),
        checks=checks,
        counts={"fence_errors":len(violations),"components": len(after), "movable": len(moves), "out_of_die": len(bounds),
                "off_row_or_site": len(offsite), "overlap_pairs": len(overlap_pairs)},
        examples={"fence":violations[:5],"out_of_die": bounds[:5], "off_row_or_site": offsite[:5],
                  "overlap_pairs": sorted(overlap_pairs)[:5]},
        displacement_row_heights={"average": sum(moves) / len(moves), "max": max(moves),
                                  "average_by_height": {str(int(k)): sum(v) / len(v)
                                                        for k, v in sorted(per_height.items())}},
        scope_exclusions=["placement blockages (absent)",
                          "independent P/G and orientation legality checks",
                          "pin access, shorts, utilization and HPWL"],
    )


def split_outside(text, section):
    return (text[:section.start()] + text[section.end():]).split()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = check(args.case, args.output)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passes_scope"] else 1)
