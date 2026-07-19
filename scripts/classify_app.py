from __future__ import annotations

from collections import Counter
from pathlib import Path

import pandas as pd
from joblib import load

from common_utils import CAC_COT_DAC_TRUNG, THU_MUC_DU_LIEU, THU_MUC_KET_QUA, THU_MUC_TRIAGE, cau_hinh_log, ghi_json, tao_thu_muc_can_thiet


def phan_loai_ung_dung() -> Path:
    logger = cau_hinh_log("classify_app")
    tao_thu_muc_can_thiet()
    duong_dan_features = THU_MUC_DU_LIEU / "features.csv"
    duong_dan_model = THU_MUC_KET_QUA / "app_classifier_model.pkl"
    if not duong_dan_features.exists():
        raise FileNotFoundError("Khong tim thay .pi/data/features.csv. Hay chay compute_flow_features.py truoc.")
    if not duong_dan_model.exists():
        raise FileNotFoundError("Khong tim thay results/app_classifier_model.pkl. Hay chay train_model.py truoc.")

    goi_model = load(duong_dan_model)
    mo_hinh = goi_model["model"]
    cot_dac_trung = goi_model.get("feature_columns", CAC_COT_DAC_TRUNG)
    bang_features = pd.read_csv(duong_dan_features)
    for cot in cot_dac_trung:
        if cot not in bang_features.columns:
            bang_features[cot] = 0
    X = bang_features[cot_dac_trung].apply(pd.to_numeric, errors="coerce").fillna(0)
    du_doan = mo_hinh.predict(X)

    ket_qua_dong = []
    for chi_so, nhan in enumerate(du_doan):
        dong = {"row_index": int(chi_so), "predicted_application": str(nhan)}
        if "flow_id" in bang_features.columns:
            dong["flow_id"] = str(bang_features.loc[chi_so, "flow_id"])
        ket_qua_dong.append(dong)

    phan_bo = dict(sorted(Counter(map(str, du_doan)).items()))
    classification_result = {
        "features_path": ".pi/data/features.csv",
        "model_path": "results/app_classifier_model.pkl",
        "total_flows": int(len(du_doan)),
        "predicted_distribution": phan_bo,
        "predictions": ket_qua_dong,
        "sample_predictions": ket_qua_dong[:20],
    }
    tong = max(1, len(du_doan))
    app_mix_summary = {
        "total_flows": int(len(du_doan)),
        "application_counts": phan_bo,
        "application_percentages": {nhan: round(so_luong / tong * 100, 2) for nhan, so_luong in phan_bo.items()},
        "dominant_application": max(phan_bo, key=phan_bo.get) if phan_bo else None,
    }

    duong_dan_classification = THU_MUC_TRIAGE / "classification_result.json"
    ghi_json(duong_dan_classification, classification_result)
    ghi_json(THU_MUC_KET_QUA / "app_mix_summary.json", app_mix_summary)
    logger.info("Da phan loai %s TLS/HTTPS flows", len(du_doan))
    return duong_dan_classification


if __name__ == "__main__":
    phan_loai_ung_dung()
