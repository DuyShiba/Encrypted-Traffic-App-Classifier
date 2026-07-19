from __future__ import annotations

from datetime import datetime
from pathlib import Path

from common_utils import THU_MUC_GOC, THU_MUC_KET_QUA, THU_MUC_TRIAGE, cau_hinh_log, doc_json, tao_thu_muc_can_thiet


def tao_bao_cao() -> tuple[Path, Path]:
    logger = cau_hinh_log("generate_report")
    tao_thu_muc_can_thiet()

    metrics = doc_json(THU_MUC_KET_QUA / "metrics.json")
    classification = doc_json(THU_MUC_TRIAGE / "classification_result.json")
    unusual = doc_json(THU_MUC_TRIAGE / "unusual_mix_report.json")
    app_mix = doc_json(THU_MUC_KET_QUA / "app_mix_summary.json")

    bang_mix = "\n".join(
        f"| {ung_dung} | {so_luong} | {app_mix.get('application_percentages', {}).get(ung_dung, 0)}% |"
        for ung_dung, so_luong in app_mix.get("application_counts", {}).items()
    )
    cac_co = unusual.get("flags", [])
    danh_sach_co = "\n".join(f"- {co}" for co in cac_co) if cac_co else "- Không phát hiện mix bất thường nghiêm trọng."
    thoi_gian = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    noi_dung = f"""# Topic 08 - Encrypted Traffic App Classifier

Generated at: {thoi_gian}

## Pipeline

Project chạy theo chain có parallel seam:

- Branch A: extract TLS/HTTPS flows từ PCAP, sau đó tính timing và size-based features.
- Branch B: train RandomForestClassifier từ labeled training CSV.
- Merge: classify extracted flows, triage unusual application mixes, generate report.

## Model Metrics

| Metric | Value |
| --- | ---: |
| Model | {metrics.get("model", "N/A")} |
| Training rows | {metrics.get("rows", 0)} |
| Test rows | {metrics.get("test_rows", 0)} |
| Accuracy | {metrics.get("accuracy", 0):.4f} |
| F1 macro | {metrics.get("f1_macro", 0):.4f} |

## Classification Summary

| Application | Count | Percent |
| --- | ---: | ---: |
{bang_mix}

Total classified flows: {classification.get("total_flows", 0)}

## DeepSeek / Rule-Based Triage

- Mode: {unusual.get("triage_mode", "unknown")}
- Provider: {unusual.get("provider", "unknown")}
- Severity: {unusual.get("severity", "unknown")}
- Summary: {unusual.get("summary", "")}

### Flags

{danh_sach_co}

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
"""

    duong_dan_result = THU_MUC_KET_QUA / "result.md"
    duong_dan_ket_qua = THU_MUC_GOC / "ket_qua.md"
    duong_dan_result.write_text(noi_dung, encoding="utf-8")
    duong_dan_ket_qua.write_text(
        noi_dung
        + "\n## Kết luận ngắn\n\n"
        + "Pipeline đã chạy được end-to-end, thể hiện rõ branch song song giữa PCAP flow extraction và model training, sau đó merge để phân loại và triage bằng DeepSeek hoặc rule-based fallback.\n",
        encoding="utf-8",
    )
    logger.info("Da tao results/result.md va ket_qua.md")
    return duong_dan_result, duong_dan_ket_qua


if __name__ == "__main__":
    tao_bao_cao()
