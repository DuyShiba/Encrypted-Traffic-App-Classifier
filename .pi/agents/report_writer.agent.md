---
name: report_writer
description: Generates final Markdown reports from metrics, classification result, and unusual mix triage.
skills:
  - report_generation
inputs:
  - results/metrics.json
  - .pi/triage/classification_result.json
  - .pi/triage/unusual_mix_report.json
outputs:
  - results/result.md
  - ket_qua.md
---

# Report Writer Agent

Summarizes the parallel pipeline, model metrics, classification distribution, triage findings, and output artifacts.
