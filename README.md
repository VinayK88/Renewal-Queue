# Renewal Queue

Group certificate deployments into renewal tickets and estimate affected services.

## Try it

Run inside this folder with Python 3.11 or newer. The default run uses [synthetic records](sample.csv) and a fixed cutoff of noon UTC on December 1, 2026.

```sh
python3 renewal_queue.py
python3 -m unittest discover
python3 renewal_queue.py sample.csv --as-of 2026-12-01T12:00:00Z
```

## Interpret the report

Use a stable certificate identifier per issued certificate, one row per service and a single renewal owner. The longest required lead time determines the deadline. Expired certificates come first. Confirm replacement on every listed service. Inventory data alone cannot establish which certificate is live.

Use the exact CSV header shown below. All fields are required. Include an offset or Z on timestamps. Use a consistent snapshot at the cutoff.

```csv
certificate,service,owner,expires,lead_days
```

Reports go to standard output. Add `--fail-on-findings` to return exit code 1 when the queue has entries. Invalid input returns 2. Keep real exports and reports outside the repository.

## Sample result

```json
{
  "certificates": 3,
  "findings": [
    {
      "certificate": "cert-b",
      "owner": "web",
      "services": [
        "portal"
      ],
      "lead_days": 10,
      "renew_by": "2026-11-21T12:00:00+00:00",
      "expires": "2026-12-01T12:00:00+00:00",
      "expired": true
    },
    {
      "certificate": "cert-a",
      "owner": "payments",
      "services": [
        "checkout",
        "refunds"
      ],
      "lead_days": 14,
      "renew_by": "2026-11-24T12:00:00+00:00",
      "expires": "2026-12-08T12:00:00+00:00",
      "expired": false
    }
  ]
}
```
