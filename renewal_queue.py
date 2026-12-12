"""Group certificate deployments into renewal tickets and estimate affected services."""

import argparse
import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


def instant(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("include a UTC offset on every timestamp")
    return dt.astimezone(timezone.utc)


def number(value):
    n = int(value)
    if n <= 0:
        raise ValueError("expected a positive integer")
    return n


def unique(rows, *fields):
    seen = set()
    for row in rows:
        key = tuple(row[k] for k in fields)
        if key in seen:
            raise ValueError(f"duplicate key {key}")
        seen.add(key)


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError(f"expected columns {FIELDS}")
        rows = []
        for row in reader:
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f"incomplete or extra fields near line {reader.line_num}")
            rows.append({k: v.strip() for k, v in row.items()})
        if not rows:
            raise ValueError("empty export")
        return rows


FIELDS = "certificate,service,owner,expires,lead_days".split(",")


def analyze(rows, now):
    unique(rows, "certificate", "service")
    certs = {}
    for r in rows:
        key = r["certificate"]
        expiry = instant(r["expires"])
        record = certs.setdefault(key, dict(certificate=key, owner=r["owner"],
                                            expiry=expiry, services=[], lead_days=0))
        if (expiry, r["owner"]) != (record["expiry"], record["owner"]):
            raise ValueError("inconsistent certificate metadata")
        record["services"].append(r["service"])
        record["lead_days"] = max(record["lead_days"], number(r["lead_days"]))

    findings = []
    for record in certs.values():
        expiry = record.pop("expiry")
        due = expiry - timedelta(days=record["lead_days"])
        if due <= now:
            record["services"].sort()
            findings.append(dict(**record, renew_by=due.isoformat(),
                                 expires=expiry.isoformat(), expired=expiry <= now))
    findings.sort(key=lambda x: (not x["expired"], x["renew_by"], x["certificate"]))
    return dict(certificates=len(certs), findings=findings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?")
    parser.add_argument("--as-of", type=instant, help="ISO 8601 timestamp with offset")
    parser.add_argument("--fail-on-findings", action="store_true")
    args = parser.parse_args()
    if args.csv and not args.as_of:
        parser.error("specify --as-of for your own export")
    try:
        rows = load(args.csv or Path(__file__).with_name("sample.csv"))
        result = analyze(rows, args.as_of or instant("2026-12-01T12:00:00Z"))
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(args.fail_on_findings and bool(result["findings"]))


if __name__ == "__main__":
    raise SystemExit(main())
