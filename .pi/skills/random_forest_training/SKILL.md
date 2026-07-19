# Random Forest Training

## Description

Train a RandomForestClassifier from labeled training flow features.

## Inputs

- `.pi/data/training_flows.csv`

## Outputs

- `results/app_classifier_model.pkl`
- `results/metrics.json`
- `results/confusion_matrix.png`

## Tools

- Python
- pandas
- scikit-learn
- matplotlib
- joblib

## Usage

```powershell
python scripts/train_model.py
```
