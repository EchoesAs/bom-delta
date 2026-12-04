"""Compare two flat CSV bills of materials by part number."""

import argparse
import csv
import io
import json
import re
import sys
import unicodedata
from fractions import Fraction


DEMO_OLD = "part,qty\nBRK-04,1\nM4-WASHER,4\nSEAL-M,0.75\n"
DEMO_NEW = "part,qty\nBRK-04,1\nM4-WASHER,4\nM4-WASHER,2\nPAD-03,2\n"
DELIMITERS = {"comma": ",", "semicolon": ";", "tab": "\t"}
QUANTITY = re.compile(r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)\Z")


def read_bom(stream, label, part_column, qty_column, delimiter):
    reader = csv.reader(stream, delimiter=delimiter, strict=True)
    totals = {}
    try:
        header = [name.strip() for name in next(reader, [])]
        if part_column == qty_column or any(header.count(name) != 1 for name in (part_column, qty_column)):
            raise ValueError(f"{label}: expected distinct columns {part_column!r} and {qty_column!r}, each once")
        part_index = header.index(part_column)
        qty_index = header.index(qty_column)
        for row in reader:
            if not row or all(not field.strip() for field in row):
                continue
            location = f"{label}, line {reader.line_num}"
            if len(row) != len(header):
                raise ValueError(f"{location}: expected {len(header)} fields, got {len(row)}")
            part = row[part_index].strip()
            qty = row[qty_index].strip()
            if not part or not part.isprintable():
                raise ValueError(f"{location}: expected a single-line, nonempty part number")
            if not QUANTITY.fullmatch(qty):
                raise ValueError(f"{location}: expected a nonnegative decimal quantity")
            totals[part] = totals.get(part, Fraction()) + Fraction(qty)
    except csv.Error as exc:
        raise ValueError(f"{label}, line {reader.line_num}: {exc}") from exc
    return totals


def decimal_text(value):
    """Print an exact finite decimal. All input quantities have base-ten denominators."""
    whole, remainder = divmod(abs(value.numerator), value.denominator)
    digits = []
    while remainder:
        digit, remainder = divmod(remainder * 10, value.denominator)
        digits.append(str(digit))
    fraction = "." + "".join(digits) if digits else ""
    sign = "-" if value < 0 else ""
    return f"{sign}{whole}{fraction}"


def compare(before, after):
    changes = []
    for part in sorted(before.keys() | after.keys()):
        old = before.get(part)
        new = after.get(part)
        if old == new:
            continue
        status = "changed"
        if old is None:
            status = "added"
        elif new is None:
            status = "removed"
        changes.append({
            "part": part,
            "status": status,
            "old": decimal_text(old) if old is not None else None,
            "new": decimal_text(new) if new is not None else None,
            "delta": decimal_text((new or 0) - (old or 0)),
        })
    return changes


def label_width(label):
    return sum(2 if unicodedata.east_asian_width(char) in {"W", "F"} else 1
               for char in label if not unicodedata.combining(char))


def render(changes):
    if not changes:
        return "No part or quantity changes."
    rows = [("PART", "STATUS", "OLD", "NEW", "DELTA")]
    for item in changes:
        rows.append((item["part"], item["status"], item["old"] or "-", item["new"] or "-", item["delta"]))
    part_width = max(label_width(row[0]) for row in rows)
    _, status_width, old_width, new_width, delta_width = [max(map(len, column)) for column in zip(*rows)]
    lines = []
    for part, status, old, new, delta in rows:
        pad = " " * (part_width - label_width(part))
        lines.append(f"{part}{pad}  {status:<{status_width}}  {old:>{old_width}}  "
                     f"{new:>{new_width}}  {delta:>{delta_width}}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", metavar="CSV", help="old CSV followed by new CSV")
    parser.add_argument("--demo", action="store_true", help="compare two built-in sample revisions")
    parser.add_argument("--part-column", default="part", help="part number column (default: part)")
    parser.add_argument("--qty-column", default="qty", help="quantity column (default: qty)")
    parser.add_argument("--delimiter", choices=DELIMITERS, default="comma")
    parser.add_argument("--encoding", default="utf-8-sig", help="CSV encoding (default: UTF-8 with optional BOM)")
    parser.add_argument("--json", action="store_true", help="emit a JSON array of changes")
    parser.add_argument("--check", action="store_true", help="exit 1 if the BOMs differ")
    args = parser.parse_args(argv)
    if (args.demo and args.files) or (not args.demo and len(args.files) != 2):
        parser.error("supply OLD.csv NEW.csv, or use --demo")
    options = (args.part_column, args.qty_column, DELIMITERS[args.delimiter])
    try:
        if args.demo:
            before = read_bom(io.StringIO(DEMO_OLD), "demo A", "part", "qty", ",")
            after = read_bom(io.StringIO(DEMO_NEW), "demo B", "part", "qty", ",")
        else:
            revisions = []
            for path in args.files:
                with open(path, encoding=args.encoding, newline="") as stream:
                    revisions.append(read_bom(stream, path, *options))
            before, after = revisions
        changes = compare(before, after)
    except (OSError, ValueError, LookupError) as exc:
        parser.exit(2, f"bom-delta: {exc}\n")
    print(json.dumps(changes, ensure_ascii=True, indent=2) if args.json else render(changes))
    return int(args.check and bool(changes))


if __name__ == "__main__":
    sys.exit(main())
