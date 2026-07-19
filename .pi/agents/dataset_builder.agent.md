---
name: dataset_builder
description: Prepares labeled training flows and sample PCAP or fallback demo data for Topic 08.
skills:
  - dataset_preparation
inputs:
  - optional external dataset
outputs:
  - .pi/data/training_flows.csv
  - .pi/data/pcaps/sample_input.pcap
---

# Dataset Builder Agent

Builds the training dataset used by the Random Forest branch and creates a demo PCAP when packet tooling is available.
