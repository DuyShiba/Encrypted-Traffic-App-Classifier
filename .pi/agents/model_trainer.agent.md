---
name: model_trainer
description: Trains a RandomForestClassifier from labeled training flow features.
skills:
  - random_forest_training
inputs:
  - .pi/data/training_flows.csv
outputs:
  - results/app_classifier_model.pkl
  - results/metrics.json
  - results/confusion_matrix.png
---

# Model Trainer Agent

Runs the independent model-training branch of the chain and saves classifier artifacts.
