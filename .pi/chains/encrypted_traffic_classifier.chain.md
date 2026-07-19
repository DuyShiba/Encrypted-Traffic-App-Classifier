# Topic 08 - Encrypted Traffic App Classifier Chain

execution_mode: hybrid_parallel_then_sequential

## Phase 0: Dataset Preparation

- Agent: `dataset_builder`
- Skill: `dataset_preparation`
- Script: `scripts/download_dataset.py`
- Input: `.pi/data/raw_dataset.csv`
- Output: `.pi/data/training_flows.csv` and optional `.pi/data/pcaps/sample_input.pcap`

## Phase 1: Parallel Seam

The chain runs two independent branches concurrently.

### Branch A: TLS/HTTPS Flow Extraction and Feature Computation

- Agent: `tls_flow_extractor`
- Skill: `tls_flow_extraction`
- Script: `scripts/extract_tls_flows.py`
- Action: read PCAP, filter TCP/443 and UDP/443, group packets by 5-tuple, avoid payload decryption.
- Output: `.pi/data/extracted_flows.csv`

Then:

- Agent: `flow_feature_engineer`
- Skill: `flow_feature_computation`
- Script: `scripts/compute_flow_features.py`
- Action: compute duration, packet_count, total_bytes, bytes_sent, bytes_received, packet-size stats, inter-arrival-time stats, and upload_download_ratio.
- Output: `.pi/data/features.csv`

### Branch B: Random Forest Training

- Agent: `model_trainer`
- Skill: `random_forest_training`
- Script: `scripts/train_model.py`
- Action: train RandomForestClassifier from labeled training flow CSV.
- Output: `results/app_classifier_model.pkl`, `results/metrics.json`, `results/confusion_matrix.png`

## Phase 2: Merge Classification

- Agent: `app_classifier`
- Skill: `app_classification`
- Script: `scripts/classify_app.py`
- Action: load computed features and trained model, classify application type.
- Output: `.pi/triage/classification_result.json`, `results/app_mix_summary.json`

## Phase 3: DeepSeek / Rule-Based Triage

- Agent: `deepseek_triage`
- Skill: `deepseek_mix_triage`
- Script: `scripts/deepseek_triage.py`
- Action: prompt DeepSeek or fallback to rule-based checks for unusual application mixes.
- Output: `.pi/triage/unusual_mix_report.json`

## Phase 4: Report Generation

- Agent: `report_writer`
- Skill: `report_generation`
- Script: `scripts/generate_report.py`
- Output: `results/result.md`, `ket_qua.md`


