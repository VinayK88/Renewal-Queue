# Renewal Queue

[![Python checks](https://github.com/VinayK88/Renewal-Queue/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/VinayK88/Renewal-Queue/actions/workflows/tests.yml) &nbsp; **Python 3.11+** · Offline CLI · Optional FastAPI service

Schedule certificate renewals across teams, compare deadlines with service impact and identify when extra capacity is worth requesting.

[Quick start](#quick-start) · [Dashboard](#interactive-dashboard) · [Benchmark](#synthetic-benchmark) · [Your data](#use-your-own-data) · [API + ML](#api-and-forecasting) · [Reference](#technical-reference)

![Sales first cuts weighted exposure from 40 days to six. Two weekly starts allow both renewals to finish before expiry.](case-map.svg)

**Request a second start this week.** With one slot, prioritizing booking and payment leaves reporting six days late. With two slots, both certificates finish on December 3. Verify deployment on all three services before closing the tickets.

*Fictional airline case · December 1, 2026 at 12:00 UTC* &nbsp; [Input](case.csv) · [Policy](case.json) · [Evidence](case-result.json)

## Quick start

```sh
git clone https://github.com/VinayK88/Renewal-Queue.git
cd Renewal-Queue
python3 case_study.py --html > case-report.html
python3 studio.py > dashboard.html
```

Open `case-report.html` to inspect the case above or `dashboard.html` to explore a larger synthetic dataset.

**Prefer a ready-made demo?** Open a [successful workflow run](https://github.com/VinayK88/Renewal-Queue/actions/workflows/tests.yml), download `Renewal-Queue-demo` from **Artifacts** and unzip it. The archive also includes the benchmark report and JSON evidence.

## Interactive dashboard

Change **Tickets per owner** from two to three per week. Across 180 certificates and 448 deployments, projected starts that miss expiry fall from **90 to 15**. Four starts bring that to 14. Six produce no further improvement.

[![Weekly plan by owner and sensitivity across five settings. Synthetic dashboard preview.](scenario.svg)](scenario.svg)

Choose a setting, filter the queue and select **Inspect** to see the evidence. **Export filtered JSON** includes matches from every page. The charts always show the full scenario.

<details>
<summary>How to read the chart and reproduce the dashboard</summary>

The dashboard groups deployments by certificate, takes the longest lead time and orders tickets within each owner by renewal deadline, expiry and ID. A start at expiry counts as a miss. The schedule permits early renewal and ignores holidays and completion time.

```sh
python3 studio.py --format csv > demo.csv
python3 studio.py demo.csv --as-of 2026-12-01T12:00:00Z > replay.html
python3 studio.py --format json > scenarios.json
python3 figure.py > scenario.svg
```

[Scenario model](studio.py) · [Dashboard template](template.html) · [Visual generator](figure.py) · [Scenario tests](test_studio.py)

</details>

## Synthetic benchmark

### Which schedule reduces exposure?

| Scheduling rule | Weighted deployment-days past expiry |
| --- | ---: |
| Earliest renewal deadline first | 3,225 |
| Minimum weighted exposure | 1,214 |

Exposure falls **62.36%**, but **25 certificates fare worse**. Review negative savings before accepting the plan. This benchmark models completion dates, while the dashboard above compares start dates.

[Results](metrics.json) · [Algorithm](analysis_engine.py) · [Tests](test_benchmark.py)

<details>
<summary>Method, assumptions and reproduction steps</summary>

Each owner has two starts per week. Completion takes three days. For each possible slot, multiply future seconds past expiry by the sum of deployment weights. The demo assigns weights of 1 or 10. The Hungarian algorithm finds a minimum-cost assignment per owner. A dual bound and exhaustive small examples check optimality.

**Limits**  
The objective assumes independent owners, no release windows and no hard deadlines. Weighted exposure estimates scheduling impact. It does not measure observed downtime.

```sh
python3 benchmark.py --format input > experiment.json
python3 benchmark.py experiment.json > evidence.json
python3 benchmark.py experiment.json --format html > evaluation.html
```

Edit `experiment.json` to change the data or assumptions, then rerun the last two commands. Open `evaluation.html` to filter the evidence.

</details>

## API and forecasting

[![Service verification](https://github.com/VinayK88/Renewal-Queue/actions/workflows/service.yml/badge.svg?branch=main)](https://github.com/VinayK88/Renewal-Queue/actions/workflows/service.yml) · [Run with Docker](OPERATIONS.md) · [Example request](example.json) · [Model card](MODEL.md)

**Will a newly queued renewal finish after expiry?** The optional forecasting experiment ranks cases for review. The operational analysis still uses the explicit rules and assumptions described above.

| Synthetic time split | Result |
| --- | ---: |
| Training rows available before cutoff | 420 |
| Held-out records | 120 |
| Constant baseline Brier score | 0.2998 |
| Logistic model Brier score | 0.2061 |
| Positive outcomes among the top 24 | 20 |

Lower Brier scores indicate smaller squared probability errors. The simulation generates outcomes from the input features. These results test the evaluation pipeline and cannot establish performance on real records.

The local service accepts **AWS Certificate Manager inventory joined to service ownership** in a prepared JSON format. It returns the case evidence and keeps aggregate history in PostgreSQL or SQLite. It requires no access to a live vendor account.

## Use your own data

Use one row per certificate and service pair. Supply a stable certificate ID, one owner, a consistent expiration timestamp and positive integer lead days. For the case scheduler, provide a weight for every service plus weekly capacity and completion time in the policy.

```csv
certificate,service,owner,expires,lead_days
```

Match [case.csv](case.csv) and adapt [case.json](case.json) to your export. Set `as_of` to the snapshot time. Include a UTC offset or `Z` on every timestamp.

```sh
python3 case_study.py --csv /path/to/export.csv --policy /path/to/policy.json > result.json
```

> [!IMPORTANT]
> Keep real exports and generated reports outside public repositories. HTML reports contain the underlying evidence even when rows are hidden. These tools work on local files and do not change live systems.

## Technical reference

<details>
<summary>Single-snapshot CLI, sample output and exit codes</summary>

The [small sample](sample.csv) is separate from the airline case and the larger dashboard.

![Snapshot report for Renewal Queue](preview.svg)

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

The snapshot queues due certificates with expired ones first. Services count once per owner. Inventory alone cannot confirm which certificate a service is using.

```sh
python3 renewal_queue.py --format html > report.html
python3 renewal_queue.py --format svg > preview.svg
python3 renewal_queue.py /path/to/export.csv --as-of 2026-12-01T12:00:00Z --fail-on-findings > findings.json
```

Replace the example cutoff with your snapshot time. The chart shows up to eight groups. JSON includes the full analysis.

| Exit code | Meaning |
| ---: | --- |
| 0 | Completed successfully |
| 1 | Findings present with `--fail-on-findings` enabled |
| 2 | Invalid input or arguments |

[CLI source](renewal_queue.py) · [Renderer](visuals.py) · [Report tests](test_reports.py)

</details>

<details>
<summary>Verify the case and run the test suite</summary>

```sh
python3 case_study.py | diff - case-result.json
python3 -m unittest discover -v
```

The [workflow](.github/workflows/tests.yml) runs unit tests on Python 3.11 and 3.13. A separate browser job uses Playwright to test the dashboard and package the demo. Playwright is only needed for browser testing.

[Case runner](case_study.py) · [Decision test](test_case.py) · [Benchmark runner](benchmark.py) · [Browser checks](browser_check.py)

</details>
