# Renewal Queue

Group certificate deployments into renewal tickets and estimate affected services.

![Distinct services by renewal owner. Synthetic data from the included CSV.](preview.svg)

**Certificate operations** · Python 3.11+ · Standard library · Offline

## What the sample reveals

**cert-a** covers checkout and refunds. The longer 14-day lead time brings both deployments into one renewal ticket. **cert-b** expires exactly at the cutoff and goes to the front of the queue.

```mermaid
flowchart TD
    A["cert-a · expires Dec 8"] --> B["Checkout · 7 days"]
    A --> C["Refunds · 14 days"]
    B --> D["Payments · renew by Nov 24"]
    C --> D
    E["cert-b · expires Dec 1"] --> F["Portal · 10 days"]
    F --> G["Web · renew by Nov 21"]
```

The earliest deployment deadline sets the renewal date for the entire certificate.

## Run it locally

```sh
git clone https://github.com/VinayK88/Renewal-Queue.git
cd Renewal-Queue
python3 renewal_queue.py --format html > report.html
```

Open `report.html` locally. Search the queue by certificate, decision or evidence, expand individual findings and open **Full summary** for the underlying metrics. Filtering leaves the chart unchanged so you can compare a subset with the full snapshot.

## How to read the numbers

Group by issued certificate before routing work. Count a service once per owner even when several tickets affect it. Bars use all distinct affected services as the denominator. The owner queues contain both the ticket IDs and deployment checklist.

Use a stable certificate identifier per issued certificate, one row per service and a single renewal owner. The longest required lead time determines the deadline. Expired certificates come first. Confirm replacement on every listed service. Inventory data alone cannot establish which certificate is live.

## Analyze your own export

Match the header in [sample.csv](sample.csv). Every field is required. Use timestamps with UTC offsets or Z and set the cutoff to the time of your export.

```csv
certificate,service,owner,expires,lead_days
```

```sh
python3 renewal_queue.py /path/to/export.csv --as-of 2026-12-01T12:00:00Z --fail-on-findings > findings.json
```

| Exit | Meaning |
| --- | --- |
| 0 | Completed successfully |
| 1 | Review items found with `--fail-on-findings` enabled |
| 2 | Invalid input or arguments |

Keep real exports and reports private. HTML contains the evidence even when a row is filtered out. The tool only reads supplied records. Verify findings with the responsible team before acting.

## Reproduce the visual

```sh
python3 -m unittest discover -v
python3 renewal_queue.py --format svg > preview.svg
```

The [analysis code](renewal_queue.py) computes the metrics used by the [renderer](visuals.py). The [report tests](test_reports.py) compare the checked-in chart with fresh output, check threshold behavior and verify that input labels are escaped. The chart displays up to eight groups. JSON includes the complete analysis.
