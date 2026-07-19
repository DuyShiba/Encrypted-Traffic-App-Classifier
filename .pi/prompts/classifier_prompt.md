# Classifier Prompt

Classify encrypted TLS/HTTPS flows using timing and size-based features.

Expected inputs:

- `.pi/data/features.csv`
- `results/app_classifier_model.pkl`

Expected outputs:

- `.pi/triage/classification_result.json`
- `results/app_mix_summary.json`

The classifier must use only metadata features such as duration, packet counts, byte totals, packet-size statistics, inter-arrival-time statistics, and upload/download ratio.
