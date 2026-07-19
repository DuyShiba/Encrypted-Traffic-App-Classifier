---
name: deepseek_triage
description: Flags unusual encrypted traffic application mixes using DeepSeek with rule-based fallback.
skills:
  - deepseek_mix_triage
inputs:
  - results/app_mix_summary.json
  - .pi/triage/classification_result.json
outputs:
  - .pi/triage/unusual_mix_report.json
---

# DeepSeek Triage Agent

Builds a DeepSeek prompt for application mix review and falls back to deterministic rules when DeepSeek is unavailable.
