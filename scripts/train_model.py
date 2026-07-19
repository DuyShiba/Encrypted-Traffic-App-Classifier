from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from joblib import dump
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split

from common_utils import CAC_COT_DAC_TRUNG, THU_MUC_DU_LIEU, THU_MUC_KET_QUA, cau_hinh_log, ghi_json, tao_thu_muc_can_thiet


def huan_luyen_mo_hinh() -> Path:
    logger = cau_hinh_log("train_model")
    tao_thu_muc_can_thiet()
    duong_dan_training = THU_MUC_DU_LIEU / "training_flows.csv"
    if not duong_dan_training.exists():
        raise FileNotFoundError("Khong tim thay .pi/data/training_flows.csv. Hay chay scripts/download_dataset.py truoc.")

    bang_training = pd.read_csv(duong_dan_training)
    cot_nhan = "application_type"
    cac_cot_thieu = [cot for cot in CAC_COT_DAC_TRUNG + [cot_nhan] if cot not in bang_training.columns]
    if cac_cot_thieu:
        raise ValueError(f"training_flows.csv thieu cac cot bat buoc: {', '.join(cac_cot_thieu)}")

    X = bang_training[CAC_COT_DAC_TRUNG].apply(pd.to_numeric, errors="coerce").fillna(0)
    y = bang_training[cot_nhan].astype(str)
    if y.nunique() < 2:
        raise ValueError("Can it nhat 2 application_type de train RandomForestClassifier.")

    co_the_stratify = y.value_counts().min() >= 2
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y if co_the_stratify else None,
    )

    mo_hinh = RandomForestClassifier(n_estimators=180, random_state=42, class_weight="balanced", n_jobs=-1)
    mo_hinh.fit(X_train, y_train)
    du_doan = mo_hinh.predict(X_test)
    cac_lop = sorted(y.unique())
    ma_tran = confusion_matrix(y_test, du_doan, labels=cac_lop)

    metrics = {
        "model": "RandomForestClassifier",
        "rows": int(len(bang_training)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "label_column": cot_nhan,
        "classes": cac_lop,
        "accuracy": float(accuracy_score(y_test, du_doan)),
        "f1_macro": float(f1_score(y_test, du_doan, average="macro", zero_division=0)),
        "classification_report": classification_report(y_test, du_doan, zero_division=0, output_dict=True),
    }

    duong_dan_model = THU_MUC_KET_QUA / "app_classifier_model.pkl"
    dump({"model": mo_hinh, "feature_columns": CAC_COT_DAC_TRUNG, "label_column": cot_nhan, "classes": cac_lop}, duong_dan_model)
    ghi_json(THU_MUC_KET_QUA / "metrics.json", metrics)

    kich_thuoc = max(6, len(cac_lop) * 1.2)
    plt.figure(figsize=(kich_thuoc, kich_thuoc))
    plt.imshow(ma_tran, interpolation="nearest", cmap="Blues")
    plt.title("Confusion Matrix - Encrypted Traffic App Classifier")
    plt.colorbar()
    plt.xticks(range(len(cac_lop)), cac_lop, rotation=35, ha="right")
    plt.yticks(range(len(cac_lop)), cac_lop)
    plt.xlabel("Predicted")
    plt.ylabel("Actual")
    for i in range(ma_tran.shape[0]):
        for j in range(ma_tran.shape[1]):
            plt.text(j, i, str(ma_tran[i, j]), ha="center", va="center", color="black")
    plt.tight_layout()
    plt.savefig(THU_MUC_KET_QUA / "confusion_matrix.png", dpi=160)
    plt.close()

    logger.info("Da train RandomForest. Accuracy=%.4f, F1 macro=%.4f", metrics["accuracy"], metrics["f1_macro"])
    return duong_dan_model


if __name__ == "__main__":
    huan_luyen_mo_hinh()
