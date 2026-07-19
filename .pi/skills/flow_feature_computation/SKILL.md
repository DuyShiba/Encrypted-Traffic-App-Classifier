# Flow Feature Computation

## Description

Compute timing and size-based flow features from extracted TLS/HTTPS packet records.

## Inputs

- `.pi/data/extracted_flows.csv`

## Outputs

- `.pi/data/features.csv`

## Tools

- Python
- pandas
- numpy-compatible numeric processing

## Usage

```powershell
python scripts/compute_flow_features.py
```
