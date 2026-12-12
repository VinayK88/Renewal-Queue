"""Build a self-contained scenario explorer from a validated snapshot."""

from collections import defaultdict
import argparse
import csv
import io
import json
from datetime import timedelta
from html import escape
from pathlib import Path
from random import Random

from renewal_queue import FIELDS, analyze, instant, load

ROOT = Path(__file__).resolve().parent
NOW = instant("2026-12-01T12:00Z")
COLOR = "#6c45ba"
LIGHT = "#cab4ff"
RED = "#df605f"
GOLD = "#e69a39"
GRID = "#e5ebf3"


def label(x, y, text, anchor="start"):
    value = "".join(c for c in str(text) if c.isprintable())
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}">{escape(value)}</text>'


def rect(x, y, w, h, color, title=""):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{color}">'
            f'<title>{escape(str(title))}</title></rect>')


def finish(setting, score, metrics, rows, chart):
    rows.sort(key=lambda r: (r[0], r[1][0]))
    svg = ('<svg viewBox="0 0 720 224" role="img" aria-label="' +
           META["chartTitle"] + '">' + "".join(chart) + '</svg>')
    return dict(label=setting, score=score, metrics=metrics, rows=rows, svg=svg)


def build(rows, now, demo=False):
    analyze(rows, now)  # Enforce the same input contract as the CLI.
    runs = scenarios(rows, now)
    source = "Synthetic" if demo else "Local CSV"
    return dict(**META, color=COLOR, light=LIGHT, runs=runs,
                origin=f"{source}   /   {now:%d %b %Y · %H:%M UTC}")


def render(model):
    payload = json.dumps(model, separators=(",", ":")).replace("<", "\\u003c")
    return (ROOT / "template.html").read_text(encoding="utf-8").replace("__MODEL__", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", type=Path)
    parser.add_argument("--as-of", type=instant)
    parser.add_argument("--format", choices=("html", "json", "csv"), default="html")
    args = parser.parse_args()
    if bool(args.csv) != bool(args.as_of):
        parser.error("supply a CSV and --as-of together or omit both")
    if args.csv and args.format == "csv":
        parser.error("CSV generation is for the demo only")
    try:
        rows = load(args.csv) if args.csv else sample()
        if args.format == "csv":
            buf = io.StringIO()
            writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            print(buf.getvalue(), end="")
            return
        model = build(rows, args.as_of or NOW, not args.csv)
        if args.format == "json":
            print(json.dumps({**model, "runs": [
                {k: v for k, v in r.items() if k != "svg"} for r in model["runs"]
            ]}, indent=2))
        else:
            print(render(model))
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))


META = {
    "title": "Renewal capacity",
    "subtitle": "Plan certificate starts against expiry dates and owner workload.",
    "chartTitle": "Weekly plan by owner",
    "caption": "Red misses expiry · amber starts late · violet starts on time",
    "control": "Tickets per owner",
    "explain": "Assign each owner the same weekly capacity. Schedule the earliest renewal deadlines first, starting at the snapshot.",
    "comparison": "Compared with 3 tickets per week. Expired certificates cannot be rescued by extra capacity.",
    "unit": "missed dates",
    "notes": "Up to seven owners. One slot is one planned start. This assumes early renewals are allowed and ignores completion time and holidays.",
    "base": 2,
    "headers": [
        "Certificate",
        "Owner",
        "Services",
        "Due",
        "Planned"
    ],
    "states": [
        "Miss expiry",
        "Late start",
        "On time"
    ],
    "brand": "Renewal Queue"
}


def sample():
    rng = Random(84)
    data = []
    for i in range(180):
        owner = ["Identity", "Payments", "Core", "Analytics", "Edge", "Retail"][i%6]
        expires = NOW+timedelta(days=rng.randrange(-4,96))
        for service in rng.sample(range(55), rng.randint(1,4)):
            data.append(dict(certificate=f"TLS-{i+100:03}", service=f"app-{service:02}",
                             owner=owner, expires=expires.isoformat(),
                             lead_days=str(rng.choice([7, 14, 21]))))
    return data


def scenarios(rows, now):
    inventory = {}
    for r in rows:
        ticket = inventory.setdefault(r["certificate"], dict(
            owner=r["owner"], expires=r["expires"], services=[], lead=0))
        ticket["services"].append(r["service"])
        ticket["lead"] = max(ticket["lead"], int(r["lead_days"]))
    queues = defaultdict(list)
    for key, t in inventory.items():
        due = instant(t["expires"])-timedelta(days=t["lead"])
        queues[t["owner"]].append((due, instant(t["expires"]), key))
    runs = []
    for limit in (1, 2, 3, 4, 6):
        records, loads = [], {}
        exposed = set()
        for owner, queue in queues.items():
            counts = [0,0,0]
            for index, (due, expiry, key) in enumerate(sorted(queue)):
                days = 7*(index//limit)
                slot = now+timedelta(days=days)
                rank = 0 if slot >= expiry else 1 if slot > due else 2
                counts[rank] += 1
                t = inventory[key]
                if rank == 0:
                    exposed.update(t["services"])
                records.append((rank, [key, owner, len(t["services"]), due.date().isoformat(),
                                       slot.date().isoformat()],
                                dict(expires=t["expires"], planned=slot.isoformat(),
                                     deadline=due.isoformat(), services=sorted(t["services"]))))
            loads[owner] = counts
        chart = []
        scale = max(map(sum, loads.values()))
        for j,(k, counts) in enumerate(sorted(loads.items(), key=lambda p:(-p[1][0], -p[1][1], p[0]))[:7]):
            y = 9+30*j
            chart.append(label(2,y+15,k[:17]))
            x = 140
            for v,c in zip(counts,[RED, GOLD, COLOR]):
                w = 510*v/scale
                if v:
                    chart.append(rect(x,y,w,20,c,v))
                x += w
            chart.append(label(x+10, y+15, sum(counts)))
        n = sum(r[0]==0 for r in records)
        runs.append(finish(f"{limit}/wk", n, [
            ("Renewals", len(inventory), f"{len(rows)} deployments"),
            ("Miss expiry", n, "Includes expired inventory"),
            ("Late starts", sum(r[0]==1 for r in records), "After lead deadline only"),
            ("Services exposed", len(exposed), "Unique across missed dates")], records, chart))
    return runs


if __name__ == "__main__":
    main()
