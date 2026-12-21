"""Material master data quality checker.

Reads a CSV of materials and reports the kinds of problems that cause trouble in an ERP:
missing fields, duplicate IDs, near-duplicate descriptions, bad units of measure,
negative values and descriptions longer than the 40 characters SAP allows.
"""
import argparse
import csv
import re
import sys
from collections import defaultdict

REQUIRED = ["material_id", "description", "material_type", "base_uom", "plant"]
VALID_UOM = {"EA", "KG", "G", "L", "ML", "M", "MM", "PC", "BOX", "ROL", "SET"}
UOM_FIXES = {"PCS": "PC", "PIECE": "PC", "EACH": "EA", "METER": "M", "METRE": "M",
             "LITRE": "L", "LTR": "L", "BOXES": "BOX", "ROLL": "ROL"}
ID_PATTERN = re.compile(r"^MAT-\d{5}$")
MAX_DESC = 40  # SAP material description (MAKTX) length

ERROR, WARNING = "ERROR", "WARNING"


def normalise(text):
    """Lower-case, strip punctuation, sort words: 'Hex BOLT m8x40' == 'hex bolt M8x40'."""
    words = re.sub(r"[^a-z0-9 ]", " ", text.lower()).split()
    return " ".join(sorted(words))


def check_rows(rows):
    """Return a list of (severity, row_number, material_id, rule, message). Row 1 is the first data row."""
    issues = []

    def add(sev, n, row, rule, msg):
        issues.append((sev, n, row.get("material_id", ""), rule, msg))

    ids = defaultdict(list)
    descs = defaultdict(list)
    for n, row in enumerate(rows, start=1):
        for col in REQUIRED:
            if not (row.get(col) or "").strip():
                add(ERROR, n, row, "missing-field", f"{col} is empty")

        mid = (row.get("material_id") or "").strip()
        if mid:
            ids[mid].append(n)
            if not ID_PATTERN.match(mid):
                add(ERROR, n, row, "id-format", f"'{mid}' does not match MAT-00000")

        desc = row.get("description") or ""
        if desc.strip():
            if desc != desc.strip() or "  " in desc:
                add(WARNING, n, row, "whitespace", "description has leading, trailing or double spaces")
            if len(desc.strip()) > MAX_DESC:
                add(ERROR, n, row, "description-length",
                    f"description is {len(desc.strip())} characters, SAP allows {MAX_DESC}")
            descs[(normalise(desc), (row.get("material_type") or "").strip())].append(n)

        uom = (row.get("base_uom") or "").strip()
        if uom and uom not in VALID_UOM:
            fix = UOM_FIXES.get(uom.upper())
            hint = f", did you mean {fix}?" if fix else ""
            add(ERROR, n, row, "uom", f"'{uom}' is not a valid unit{hint}")

        for col in ("weight_kg", "unit_price", "stock"):
            raw = (row.get(col) or "").strip()
            if not raw:
                continue
            try:
                value = float(raw)
            except ValueError:
                add(ERROR, n, row, "not-a-number", f"{col} '{raw}' is not a number")
                continue
            if value < 0:
                add(ERROR, n, row, "negative", f"{col} is negative ({raw})")
            elif value == 0 and col == "unit_price":
                add(WARNING, n, row, "zero-price", "unit_price is zero")

    for mid, where in ids.items():
        if len(where) > 1:
            for n in where:
                add(ERROR, n, rows[n - 1], "duplicate-id", f"{mid} appears on rows {', '.join(map(str, where))}")
    for (_, _), where in descs.items():
        if len(where) > 1:
            for n in where:
                add(WARNING, n, rows[n - 1], "similar-description",
                    f"description matches rows {', '.join(map(str, where))} (possible duplicate material)")
    issues.sort(key=lambda i: (i[1], i[3]))
    return issues


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def summary(issues):
    counts = defaultdict(int)
    for sev, _, _, rule, _ in issues:
        counts[(sev, rule)] += 1
    return counts


def main(argv=None):
    p = argparse.ArgumentParser(description="Check a material master CSV for data quality problems.")
    p.add_argument("csv_file")
    p.add_argument("--report", help="write every issue to this CSV file")
    a = p.parse_args(argv)

    rows = read_csv(a.csv_file)
    issues = check_rows(rows)
    for sev, n, mid, rule, msg in issues:
        print(f"row {n:>3}  {sev:<7}  {mid or '-':<10}  {rule:<18}  {msg}")
    errors = sum(1 for i in issues if i[0] == ERROR)
    warnings = len(issues) - errors
    print(f"\n{len(rows)} rows checked: {errors} errors, {warnings} warnings")
    for (sev, rule), c in sorted(summary(issues).items()):
        print(f"  {sev:<7} {rule:<18} {c}")
    if a.report:
        with open(a.report, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["severity", "row", "material_id", "rule", "message"])
            w.writerows(issues)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
