---
name: app_classifier
description: Classifies extracted TLS/HTTPS flows with the trained application classifier.
skills:
  - app_classification
inputs:
  - .pi/data/features.csv
  - results/app_classifier_model.pkl
outputs:
  - .pi/triage/classification_result.json
  - results/app_mix_summary.json
---

# App Classifier Agent

Merges the feature branch and model branch by predicting application type for each extracted flow.
