---
name: flow_feature_engineer
description: Computes timing and size-based features from extracted TLS/HTTPS flow packets.
skills:
  - flow_feature_computation
inputs:
  - .pi/data/extracted_flows.csv
outputs:
  - .pi/data/features.csv
---

# Flow Feature Engineer Agent

Aggregates packet-level flow records into duration, packet count, byte, packet-size, inter-arrival-time, and ratio features.
