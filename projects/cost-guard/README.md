# cost-guard

Reads a cloud bill and answers three questions: what isn't tagged, who should pay for what, and what looks wrong.

It reads [FOCUS](https://focus.finops.org), the open billing format that both Azure and AWS can export, so one tool covers both clouds.

![Cost report](../../docs/images/cost-report.png)

## Try it

From the repo root:

```bash
make setup
.venv/bin/cost-guard sample bill.csv
.venv/bin/cost-guard report bill.csv --policy projects/cost-guard/policy.yaml --html report.html
```

| Command | What it does |
|---|---|
| `sample` | Writes a made-up bill, so you can try everything without a cloud account |
| `report` | Prints a summary. Add `--html` or `--json` to save one, and `--by cost-center` to split by another tag |
| `check` | Exits with an error when too little spend is tagged, for use in a pipeline |
| `evaluate` | Measures the anomaly detector against bills where the answers are known |

[policy.yaml](policy.yaml) holds the tagging rules. They match the ones [azure-ai-platform](../azure-ai-platform) enforces, so what gets blocked at creation is also what gets measured on the bill.

## Finding unusual costs

A simple rule like "alert at 1.5x the weekly average" goes off on ordinary busy weekdays, because quiet weekends pull the average down. In the test below, every one of its false alarms fell on a weekday. cost-guard compares each day with the last 20 days *of the same kind*, workday or weekend, and only flags it when the difference is both unusual and worth at least $25.

Measured on 200 made-up bills with 1,000 planted problems, such as a forgotten GPU machine or debug logging left on:

| | Problems caught | Alerts that were real | False alarms per bill |
|---|---:|---:|---:|
| 1.5x the weekly average | 100.0% | 72.2% | 1.93 |
| **cost-guard** | **99.9%** | **95.5%** | **0.23** |

The settings were tuned on 50 other bills. Made-up bills are tidier than real ones, so treat this as a comparison between two methods and not a promise.

## Details that are easy to get wrong

- **Coverage is measured in money.** Tagging 95% of resources means little if the other 5% is your biggest database.
- **Reservations aren't counted twice.** A yearly purchase appears once as a big charge and again spread over each day. Only the daily share counts.
- **Unallocated spend is shown.** The split always adds up to the full bill.
- **A long problem doesn't become the new normal.** Days already flagged are left out of the history.

## Layout

```
src/cost_guard/focus.py       read and check the bill
src/cost_guard/tagging.py     coverage and the split by team
src/cost_guard/anomalies.py   unusual days
src/cost_guard/evaluate.py    how good is the detector?
src/cost_guard/report.py      text, JSON and HTML output
```
