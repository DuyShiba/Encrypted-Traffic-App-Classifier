# Dataset Preparation

## Description

Prepare labeled training flow data and sample PCAP/fallback demo data for the encrypted traffic app classifier.

## Inputs

- Optional labeled flow dataset
- Optional sample PCAP

## Outputs

- `.pi/data/training_flows.csv`
- `.pi/data/pcaps/sample_input.pcap` when packet generation is available

## Tools

- Python
- pandas
- scapy optional

## Usage

```powershell
python scripts/download_dataset.py
```
