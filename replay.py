#!/usr/bin/env python3
"""Replay versioned refund rules on synthetic orders and check golden results."""

import argparse
import csv
import json
import sqlite3
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORT_DATE = date(2026, 8, 1)
INPUTS = {
    "orders": ("order_id", "order_date", "tier_code", "fulfilled", "gross_cents"),
    "refunds": ("order_id", "posted_date", "settled", "amount_cents"),
    "refund_windows": ("effective_date", "tier_code", "window_days"),
}
METRICS = ("recognized", "refund_cents", "net_cents")
POLICY_VERSION = {"baseline": "MIN", "grounded": "MAX"}


def load_fixture(directory, table, columns):
    def parse(column, value):
        if column.endswith("_date"):
            return date.fromisoformat(value).toordinal()
        number = int(value)
        if not 0 <= number < 2**63:
            raise ValueError(f"{column} must be a nonnegative 64-bit integer")
        if column in {"fulfilled", "settled", "recognized"} and number not in {0, 1}:
            raise ValueError(f"{column} must be 0 or 1")
        return number

    path = directory / (table + ".csv")
    with path.open(encoding="utf-8", newline="") as fixture:
        reader = csv.reader(fixture, strict=True)
        if tuple(next(reader, ())) != columns:
            raise ValueError(f"{path.name} columns must be {', '.join(columns)}")
        rows = []
        for row in reader:
            try:
                if len(row) != len(columns):
                    raise ValueError(f"expected {len(columns)} fields")
                rows.append(tuple(parse(column, value) for column, value in zip(columns, row)))
            except ValueError as error:
                raise ValueError(f"{path.name}, line {reader.line_num}: {error}") from error
    return rows


def load_inputs(directory):
    inputs = {name: load_fixture(directory, name, columns) for name, columns in INPUTS.items()}
    order_ids = {row[0] for row in inputs["orders"]}
    if not order_ids or len(order_ids) != len(inputs["orders"]):
        raise ValueError("orders.csv must contain unique order IDs and at least one order")
    if any(row[0] not in order_ids for row in inputs["refunds"]):
        raise ValueError("refunds.csv refers to an unknown order")
    windows = inputs["refund_windows"]
    if len({row[:2] for row in windows}) != len(windows):
        raise ValueError("refund window keys must be unique per tier and effective date")
    for order_id, ordered, tier, _, gross in inputs["orders"]:
        if not gross or not any(code == tier and start <= ordered for start, code, _ in windows):
            raise ValueError(f"order {order_id} needs a positive gross and an applicable policy")
    return inputs


def build_query(inputs, version):
    ctes = []
    for table, columns in INPUTS.items():
        rows = inputs[table]
        if rows:
            first, *remaining = rows
            first_select = ", ".join(f"{value} AS {column}" for value, column in zip(first, columns))
            selects = [first_select] + [", ".join(map(str, row)) for row in remaining]
            body = "SELECT " + "\n  UNION ALL SELECT ".join(selects)
        else:
            values = ", ".join(f"0 AS {column}" for column in columns)
            body = f"SELECT {values} WHERE 1 = 0"
        ctes.append(f"{table} AS (\n  {body}\n)")
    template = (ROOT / "replay.sql").read_text(encoding="utf-8")
    logic = template.format(
        cutoff=REPORT_DATE.toordinal(),
        revision_selection=f"{POLICY_VERSION[version]}(w.effective_date)",
    )
    return f"-- Refund-policy replay as of {REPORT_DATE} ({version})\nWITH " + ",\n".join(ctes + [logic])


def evaluate(db, inputs, expected, version):
    actual = {}
    net_cents = 0
    for order_id, policy_date, *values in db.execute(build_query(inputs, version)):
        metrics = dict(zip(METRICS, values))
        actual[order_id] = {"policy_date": date.fromordinal(policy_date).isoformat(), **metrics}
        net_cents += metrics["net_cents"]
    differences = []
    for order_id in sorted(actual.keys() | expected.keys()):
        observed = actual.get(order_id)
        target = expected.get(order_id)
        if observed is None or target is None or any(observed[key] != target[key] for key in METRICS):
            differences.append({"order_id": order_id, "actual": observed, "expected": target})
    return {"version": version, "net_cents": net_cents, "differences": differences}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, default=ROOT / "fixtures", help="Use a fixture directory with the documented schema")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--emit-sql", choices=POLICY_VERSION, help="Print a self-contained read-only GoogleSQL query")
    mode.add_argument("--json", action="store_true", help="Print structured replay results")
    args = parser.parse_args()
    try:
        inputs = load_inputs(args.fixtures)
        if args.emit_sql:
            print(build_query(inputs, args.emit_sql), end="")
            return 0
        cases = load_fixture(args.fixtures, "expected", ("order_id", *METRICS))
        expected = {order_id: dict(zip(METRICS, values)) for order_id, *values in cases}
        if len(expected) != len(cases) or expected.keys() != {row[0] for row in inputs["orders"]}:
            raise ValueError("expected.csv must contain exactly one case per input order")
        with sqlite3.connect(":memory:") as db:
            results = [evaluate(db, inputs, expected, version) for version in POLICY_VERSION]
    except (OSError, ValueError, csv.Error, sqlite3.Error) as error:
        parser.exit(2, f"Replay error: {error}\n")

    if args.json:
        print(json.dumps({"report_date": REPORT_DATE.isoformat(), "order_count": len(expected), "runs": results}, indent=2))
    else:
        print(f"Refund policy replay through {REPORT_DATE} · {len(expected)} orders")
        for run in results:
            count = len(run["differences"])
            print(f'{run["version"]:8} · {count} mismatches · net {run["net_cents"]} cents')
            for item in run["differences"]:
                print(f'  order {item["order_id"]} · actual {item["actual"]} · expected {item["expected"]}')
    return int(bool(results[1]["differences"]))


if __name__ == "__main__":
    raise SystemExit(main())
