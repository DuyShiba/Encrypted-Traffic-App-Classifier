# Report Generation

## Description

Generate final Markdown reports from model metrics, app classification output, and unusual mix triage.

## Inputs

- `results/metrics.json`
- `.pi/triage/classification_result.json`
- `.pi/triage/unusual_mix_report.json`

## Outputs

- `results/result.md`
- `ket_qua.md`

## Tools

- Python
- json
- pathlib

## Usage

```powershell
python scripts/generate_report.py
```
