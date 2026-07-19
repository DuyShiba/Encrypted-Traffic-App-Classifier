# TLS Flow Extraction

## Description

Extract TLS/HTTPS packet metadata from PCAP without decrypting payload.

## Inputs

- `.pi/data/pcaps/sample_input.pcap`

## Outputs

- `.pi/data/extracted_flows.csv`

## Tools

- Python
- scapy optional
- pandas

## Usage

```powershell
python scripts/extract_tls_flows.py
```
