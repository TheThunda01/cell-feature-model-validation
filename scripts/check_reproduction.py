"""Compare generated aggregate tables to the checked-in numerical evidence.

Floating point results use a small tolerance; categorical values and table rows
must agree exactly. Images are deliberately left to visual review.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path


def equivalent(expected, actual, location="root"):
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or expected.keys() != actual.keys():
            raise ValueError(f"{location}: fields differ")
        for key in expected:
            equivalent(expected[key], actual[key], f"{location}.{key}")
    elif isinstance(expected, list):
        if not isinstance(actual, list) or len(expected) != len(actual):
            raise ValueError(f"{location}: sequence length or type differs")
        for i, (a, b) in enumerate(zip(expected, actual)):
            equivalent(a, b, f"{location}[{i}]")
    elif type(expected) in (float, int):
        if (type(actual) not in (float, int) or not math.isfinite(expected)
                or not math.isfinite(actual)
                or not math.isclose(expected, actual, rel_tol=1e-8, abs_tol=1e-10)):
            raise ValueError(f"{location}: expected {expected!r}, received {actual!r}")
    elif type(expected) is not type(actual) or expected != actual:
        raise ValueError(f"{location}: expected {expected!r}, received {actual!r}")


def scalar(value):
    try:
        return float(value)
    except ValueError:
        return value


def unique_object(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"Duplicate JSON field {key!r}")
        fields[key] = value
    return fields


def checked_json(path):
    """Verify byte provenance inside each run before comparing numeric results."""
    value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if path.name == "prevalence_sensitivity.json":
        source = path.parent / "holdout_thresholds.csv"
        observed = hashlib.sha256(source.read_bytes()).hexdigest()
        if value.get("source_table_sha256") != observed:
            raise ValueError(f"{path}: source-table fingerprint mismatch")
        # Equivalent floats can have different CSV text across numerical runtimes.
        # Each hash is checked above; CSV values are compared below with tolerance.
        value = {key: item for key, item in value.items() if key != "source_table_sha256"}
    return value


def read_table(path):
    """Reject ambiguous CSV headers and row widths before converting values."""
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream, strict=True)
        names = next(reader, [])
        if not names or any(not name.strip() for name in names) or len(names) != len(set(names)):
            raise ValueError(f"{path.name}: expected unique nonempty column names")
        rows = []
        for row in reader:
            if len(row) != len(names):
                raise ValueError(f"{path.name} line {reader.line_num}: expected {len(names)} cells, got {len(row)}")
            rows.append(dict(zip(names, map(scalar, row))))
    return names, rows


def compare_table(reference, candidate):
    names, expected = read_table(reference)
    actual_names, actual = read_table(candidate)
    if set(names) != set(actual_names):
        raise ValueError(f"{reference.name}: fields differ")
    if len(actual) != len(expected):
        raise ValueError(f"{reference.name}: expected {len(expected)} rows, got {len(actual)}")
    differences = []
    for index, (saved, observed) in enumerate(zip(expected, actual)):
        for key in names:
            try:
                equivalent(saved[key], observed[key], f"{reference.name}[{index}].{key}")
            except ValueError as error:
                differences.append(str(error))
    if differences:
        examples = "\n".join(differences[:12])
        if len(differences) > 12:
            examples += f"\n... {len(differences) - 12} further differences"
        raise ValueError(f"{reference.name}: {len(differences)} differing cells\n{examples}")


def check(expected_dir, actual_dir):
    expected_dir, actual_dir = Path(expected_dir), Path(actual_dir)
    json_files = sorted(expected_dir.glob("*.json"))
    files = sorted(expected_dir.glob("*.csv"))
    if not json_files and not files:
        raise ValueError(f"No reference JSON or CSV files found in {expected_dir}")
    failures = []
    for file in [*json_files, *files]:
        candidate = actual_dir / file.name
        try:
            if file.suffix == ".json":
                equivalent(checked_json(file), checked_json(candidate), file.name)
            else:
                compare_table(file, candidate)
        except (OSError, ValueError, csv.Error) as error:
            detail = str(error)
            failures.append(detail if file.name in detail else f"{file.name}: {detail}")
    if failures:
        raise ValueError(f"Reproduction failed for {len(failures)} files\n" + "\n".join(failures))
    print(f"Reproduced {len(json_files)} JSON outputs and {len(files)} aggregate CSV tables within numeric tolerance.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("actual_dir", type=Path)
    parser.add_argument("--expected-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    check(args.expected_dir, args.actual_dir)
