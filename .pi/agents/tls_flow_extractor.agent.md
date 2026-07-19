---
name: tls_flow_extractor
description: Extracts TLS/HTTPS packet records from PCAP without decrypting payload.
skills:
  - tls_flow_extraction
inputs:
  - .pi/data/pcaps/sample_input.pcap
outputs:
  - .pi/data/extracted_flows.csv
---

# TLS Flow Extractor Agent

Filters TCP/443 and UDP/443 packets, groups them by 5-tuple flow identity, and preserves only metadata needed for feature computation.
