#!/usr/bin/env python3
"""Print a declaration-by-declaration matrix from the read-only Go source and PARITY.md."""

from collections import Counter
from pathlib import Path
import re
import sys


STATUSES = {"P": "Implemented", "L": "Implemented", "N": "Native equivalent", "E": "Eager adaptation", "G": "Blocked"}


def declaration(line):
    function = re.match(r"func (?:\(([^)]+)\) )?([A-Z]\w*)", line)
    if function:
        receiver = re.match(r"\w+\s+\*?(\w+)", function[1])[1] if function[1] else ""
        return receiver, function[2], "function"
    named_type = re.match(r"type ([A-Z]\w*)", line)
    return ("", named_type[1], "type") if named_type else None


def mappings(text):
    result = {}
    module = None
    for line in text.splitlines():
        heading = re.search(r"`([a-z]+)/[^`]+\.go`", line) if line.startswith("#") else None
        if heading:
            module = heading[1]
        if not module or not line.startswith("|"):
            continue
        cells = line.split("|")
        if len(cells) < 4 or cells[2].strip() not in STATUSES:
            continue
        names = re.findall(r"`([^`]+)`", cells[1])
        for name in names:
            result[module, name] = cells[2].strip(), names[0]
    return result


def generate(source):
    assert declaration("func (p PSeq[T]) Map[R any](") == ("PSeq", "Map", "function")
    assert declaration("func (s Seq2[K, V]) Map[R any](") == ("Seq2", "Map", "function")
    assert declaration("func Map[T any](") == ("", "Map", "function")
    assert declaration("type Pair[T, U any] = T2[T, U]") == ("", "Pair", "type")
    assert declaration("func private()") is None
    rules = mappings((Path(__file__).resolve().parents[1] / "PARITY.md").read_text())
    rows = []
    functions = 0
    for path in sorted(source.rglob("*.go")):
        if path.name.endswith("_test.go"):
            continue
        relative = path.relative_to(source)
        module = relative.parts[0]
        struct = None
        for number, line in enumerate(path.read_text().splitlines(), 1):
            parsed = declaration(line)
            if parsed:
                receiver, name, kind = parsed
                functions += kind == "function"
            elif struct and (field := re.match(r"\s+([A-Z]\w*)\s+", line)):
                receiver, name, kind = struct, field[1], "field"
            else:
                if line == "}":
                    struct = None
                continue
            if named := re.match(r"type ([A-Z]\w*)(?:\[.*\])? struct \{", line):
                struct = named[1]
            key = receiver + "." + name if receiver else name
            status, group = rules.get((module, key), rules.get((module, name), (None, None)))
            if status is None:
                raise SystemExit("No explicit parity status for " + module + "." + key)
            rows.append((module + "." + key, str(relative) + ":" + str(number), status, module, group))
    assert functions == 479, "Go function inventory differs from the documented source revision"
    assert len({row[0] for row in rows}) == len(rows), "Duplicate receiver-qualified export"
    counts = Counter(STATUSES[row[2]] for row in rows)
    print("# Go export status inventory\n")
    print("Generated from Go functionalish at `71d13e4567caa8d5edbb2cd3ec5382b40a54f0f7`.")
    print("One row per exported declaration, not just per unique method name.")
    print("Fields and types are included. Mapping links point to the explanatory groups in PARITY.md.\n")
    print("Implemented rows cover the explicitly described Blood form, not full Go source compatibility.")
    print("Lazy std.Iter objects are pure single-pass cursors. Their captured/effectful factory form is blocked.")
    print("Eager adaptations do not retain deferred execution or upstream short-circuiting.")
    print("Blocked rows may name a tested limited alternative, but do not claim the original API works.\n")
    print(f"Inventory: {len(rows)} declarations, including {functions} functions/methods.")
    print("Counts are an inventory, not a completion percentage: " + ", ".join(f"{key}={value}" for key, value in sorted(counts.items())) + ".\n")
    print("Regenerate with `python3 functionalish/repros/api_matrix.py /path/to/go-libs/functionalish`.\n")
    print("| Go export | Source | Status | Mapping group |")
    print("| --- | --- | --- | --- |")
    for name, location, status, module, group in rows:
        label = STATUSES[status] + (" (pure lazy form)" if status == "L" else "")
        print(f"| `{name}` | `{location}` | {label} | [{module}:{group}](PARITY.md#{module}) |")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: api_matrix.py /path/to/go-libs/functionalish")
    generate(Path(sys.argv[1]).resolve())
