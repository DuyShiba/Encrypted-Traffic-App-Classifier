# Topic 08 - Encrypted Traffic App Classifier

Generated at: 2026-06-24 09:04:57

## Pipeline

Project chạy theo chain có parallel seam:

- Branch A: extract TLS/HTTPS flows từ PCAP, sau đó tính timing và size-based features.
- Branch B: train RandomForestClassifier từ labeled training CSV.
- Merge: classify extracted flows, triage unusual application mixes, generate report.

## Model Metrics

| Metric | Value |
| --- | ---: |
| Model | RandomForestClassifier |
| Training rows | 59706 |
| Test rows | 11942 |
| Accuracy | 0.9003 |
| F1 macro | 0.8911 |

## Classification Summary

| Application | Count | Percent |
| --- | ---: | ---: |
| BROWSING | 43 | 60.56% |
| FT | 13 | 18.31% |
| VPN-BROWSING | 8 | 11.27% |
| VPN-FT | 7 | 9.86% |

Total classified flows: 71

## DeepSeek / Rule-Based Triage

- Mode: deepseek_deepseek-chat
- Provider: deepseek
- Severity: medium
- Summary: Phân tích 71 luồng: Browsing chiếm ưu thế (60.56%), FT 18.31%, VPN-Browsing 11.27%, VPN-FT 9.86%. Phát hiện tỷ lệ FT và VPN-FT cao bất thường, có thể là dấu hiệu exfiltration hoặc sử dụng VPN trái phép.

### Flags

- FT cao (18.31%)
- VPN-FT cao (9.86%)
- VPN-Browsing (11.27%)
- Exfiltration tiềm nghi

## Output Artifacts

- `.pi/data/training_flows.csv`
- `.pi/data/extracted_flows.csv`
- `.pi/data/features.csv`
- `results/app_classifier_model.pkl`
- `results/metrics.json`
- `results/confusion_matrix.png`
- `.pi/triage/classification_result.json`
- `.pi/triage/unusual_mix_report.json`
- `results/app_mix_summary.json`

## Kết luận ngắn

Pipeline đã chạy được end-to-end, thể hiện rõ branch song song giữa PCAP flow extraction và model training, sau đó merge để phân loại và triage bằng DeepSeek hoặc rule-based fallback.
