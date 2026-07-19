# DeepSeek Mix Triage

## Description

Create a DeepSeek triage prompt to flag unusual encrypted traffic application mixes, with rule-based fallback when DeepSeek is unavailable.

## Inputs

- `results/app_mix_summary.json`
- `.pi/triage/classification_result.json`

## Outputs

- `.pi/triage/unusual_mix_report.json`

## Tools

- Python
- DeepSeek API
- rule-based fallback

## Usage

```powershell
python scripts/deepseek_triage.py
```
