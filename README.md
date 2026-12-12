# Renewal Queue

Plan certificate starts against expiry dates and owner workload.

![Weekly plan by owner and sensitivity across five settings](scenario.svg)

[Dashboard build and tests](https://github.com/VinayK88/Renewal-Queue/actions/workflows/tests.yml) · [Analysis](studio.py) · [Scenario tests](test_studio.py) · [CSV format](sample.csv)

## Field example · Competing certificate renewals

One platform team has a single renewal start this week. Should it prioritize an internal reporting certificate or a shared booking and payment certificate?

Earliest deadline first leaves booking and payment exposed for four days each, totaling **40 weighted deployment-days**. Starting TLS-sales first reduces that to six but leaves reporting six days late. Both orders miss a deadline.

**Operational decision**  
The certificate owner requests an extra start this week. With capacity of two, both finish December 3 before expiry. Confirm installation and validation on all three services. Treat the weighted schedule as escalation evidence, not approval for downtime.

**Try the fictional airline case**

```sh
python3 case_study.py --html > case-report.html
```

[Input CSV](case.csv) · [Policy and cutoff](case.json) · [Expected evidence](case-result.json) · [Decision test](test_case.py)

<details>
<summary>Using an operational export</summary>

Export certificate IDs, UTC expiration dates, owners and deployment bindings from the certificate inventory. Use consistent IDs for a certificate shared across services. Obtain business impact weights from the service owners.

Match the example headers and update the policy cutoff to the export time. Keep sensitive files outside this repository. Run locally with Python 3.11 or later.

```sh
python3 case_study.py --csv /path/to/export.csv --policy /path/to/policy.json > /path/to/result.json
```

The sample snapshot is December 1, 2026 at 12:00 UTC. This is a read-only exercise with fictional records. The script does not connect to enterprise systems or apply changes.

</details>

## Optimal renewal scheduling under capacity limits

At two weekly starts per owner, optimized scheduling cuts weighted exposure from **3,225 to 1,214 deployment-days**. That is **62.36% less**, while **25 tickets** incur more individual exposure.

**Synthetic benchmark** · [Methods](analysis_engine.py) · [Results](metrics.json) · [Verification](test_benchmark.py)

Compare earliest renewal deadline first with an exact Hungarian assignment of certificates to start slots per owner. Completion is three days after the start. The cost is future seconds past expiry multiplied by the sum of deployment weights. The demo uses weights of 1 and 10. Inspect negative savings to identify tickets the aggregate objective sacrifices. A dual bound check and exhaustive small-instance tests verify the assignment.

Optimality applies only to the specified additive objective. There are no release windows, cross-owner constraints or hard deadlines. Weighted exposure is a planning proxy, not observed outage time.

<details>
<summary>Reproduce the comparison or test a different scenario</summary>

Run from the repository root with Python 3.11 or newer.

```sh
python3 benchmark.py --format input > experiment.json
python3 benchmark.py experiment.json > evidence.json
python3 benchmark.py experiment.json --format html > evaluation.html
python3 -m unittest discover -v
```

Edit the generated JSON to change assumptions or replace the example records. Open **evaluation.html** to filter the underlying evidence. The GitHub Actions demo archive includes both this report and the original interactive dashboard. Only synthetic inputs belong in public artifacts.

</details>

## Where does additional renewal capacity stop helping?

For 180 certificates covering 448 deployments, moving from two to three starts per owner per week cuts missed expiry dates from **90 to 15**. At four starts, 14 remain. Six produces the same count.

These results come from a seeded synthetic dataset as of December 1, 2026 at noon UTC. The model runs locally with Python 3.11+ and the standard library.

## Explore the scenarios

```sh
git clone https://github.com/VinayK88/Renewal-Queue.git
cd Renewal-Queue
python3 studio.py > dashboard.html
```

Open **dashboard.html** in a browser. Select a setting under **Tickets per owner**, filter the table by status, then select **Inspect** for the evidence. Export filtered JSON includes all matching pages. The chart and headline numbers always describe the full scenario.

You can also download **Renewal-Queue-demo** from a successful GitHub Actions run while the artifact is available. Extract the archive before opening the dashboard.

### Method and assumptions

Consolidate deployments into a certificate ticket using the longest lead time. Within each owner, sort tickets by deadline, expiry and identifier. Assign weekly start slots beginning at the cutoff. A start exactly at expiry misses it. Already expired inventory stays in the workload. This is a deterministic scheduling heuristic with no guarantee of optimality.

Up to seven owners. One slot is one planned start. This assumes early renewals are allowed and ignores completion time and holidays.

### Reproduce or replace the dataset

```sh
python3 studio.py --format csv > demo.csv
python3 studio.py demo.csv --as-of 2026-12-01T12:00:00Z > replay.html
python3 studio.py --format json > scenarios.json
python3 figure.py > scenario.svg
python3 -m unittest discover -v
```

For a local export, substitute its filename and actual cutoff. The dashboard embeds evidence for all five settings, even when filters hide rows. Keep real reports private. For large inputs, start with a bounded cohort because the browser loads all scenarios into memory.

---

## Single-snapshot CLI

The smaller [sample.csv](sample.csv) below is a separate worked example for checking individual decisions by hand.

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

### Run the snapshot report

```sh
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

### Reproduce the snapshot visual

```sh
python3 -m unittest discover -v
python3 renewal_queue.py --format svg > preview.svg
```

The [analysis code](renewal_queue.py) computes the metrics used by the [renderer](visuals.py). The [report tests](test_reports.py) compare the checked-in chart with fresh output, check threshold behavior and verify that input labels are escaped. The chart displays up to eight groups. JSON includes the complete analysis.
