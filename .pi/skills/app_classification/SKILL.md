# App Classification

## Description

Predict application type for extracted TLS/HTTPS flows using the trained Random Forest model.

## Inputs

- `.pi/data/features.csv`
- `results/app_classifier_model.pkl`

## Outputs

- `.pi/triage/classification_result.json`
- `results/app_mix_summary.json`

## Tools

- Python
- pandas
- joblib

## Usage

```powershell
python scripts/classify_app.py
```
