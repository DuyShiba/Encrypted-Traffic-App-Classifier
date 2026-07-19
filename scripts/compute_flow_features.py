from __future__ import annotations

import pandas as pd
from pathlib import Path

from common_utils import THU_MUC_DU_LIEU, cau_hinh_log, tao_thu_muc_can_thiet

def kiem_tra_kich_thuoc_file(duong_dan: Path, gioi_han_mb: int) -> None:
    if not duong_dan.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {duong_dan}")
    kich_thuoc_mb = duong_dan.stat().st_size / (1024 * 1024)
    if kich_thuoc_mb > gioi_han_mb:
        raise ValueError(
            f"File quá lớn: {kich_thuoc_mb:.2f} MB > {gioi_han_mb} MB"
        )


def kiem_tra_cot_bat_buoc(
    bang: pd.DataFrame,
    cac_cot: set[str],
    ten_file: str,
) -> None:
    cot_thieu = cac_cot - set(bang.columns)
    if cot_thieu:
        raise ValueError(
            f"{ten_file} thiếu cột: {', '.join(sorted(cot_thieu))}"
        )


def ep_kieu_so_bat_buoc(
    bang: pd.DataFrame,
    cac_cot: list[str],
    ten_file: str,
) -> pd.DataFrame:
    ket_qua = bang.copy()
    cot_loi = {}

    for cot in cac_cot:
        truoc = ket_qua[cot]
        sau = pd.to_numeric(truoc, errors="coerce")
        so_loi = int((sau.isna() & truoc.notna()).sum())
        if so_loi:
            cot_loi[cot] = so_loi
        ket_qua[cot] = sau

    if cot_loi:
        raise ValueError(f"{ten_file} có dữ liệu số không hợp lệ: {cot_loi}")
    return ket_qua

def tinh_dac_trung_flow() -> str:
    logger = cau_hinh_log("compute_flow_features")
    tao_thu_muc_can_thiet()
    duong_dan_vao = THU_MUC_DU_LIEU / "extracted_flows.csv"
    duong_dan_ra = THU_MUC_DU_LIEU / "features.csv"
    if not duong_dan_vao.exists():
        raise FileNotFoundError("Khong tim thay .pi/data/extracted_flows.csv. Hay chay extract_tls_flows.py truoc.")

    bang_goi = pd.read_csv(duong_dan_vao)
    cac_cot_can = {"flow_id", "timestamp", "packet_size", "direction"}
    cot_thieu = cac_cot_can - set(bang_goi.columns)
    if cot_thieu:
        raise ValueError(f"extracted_flows.csv thieu cot: {', '.join(sorted(cot_thieu))}")

    bang_goi["timestamp"] = pd.to_numeric(bang_goi["timestamp"], errors="coerce")
    bang_goi["packet_size"] = pd.to_numeric(bang_goi["packet_size"], errors="coerce").fillna(0)
    bang_goi = bang_goi.dropna(subset=["timestamp"])
    if bang_goi.empty:
        raise ValueError("Khong co packet hop le de tinh flow features.")

    cac_dong = []
    for flow_id, nhom in bang_goi.groupby("flow_id"):
        nhom = nhom.sort_values("timestamp")
        sizes = nhom["packet_size"]
        times = nhom["timestamp"]
        iat = times.diff().dropna()
        bytes_sent = float(nhom.loc[nhom["direction"] == "forward", "packet_size"].sum())
        bytes_received = float(nhom.loc[nhom["direction"] == "backward", "packet_size"].sum())
        cac_dong.append(
            {
                "flow_id": flow_id,
                "duration": round(float(times.max() - times.min()), 6),
                "packet_count": int(len(nhom)),
                "total_bytes": int(sizes.sum()),
                "bytes_sent": int(bytes_sent),
                "bytes_received": int(bytes_received),
                "mean_packet_size": round(float(sizes.mean()), 6),
                "min_packet_size": int(sizes.min()),
                "max_packet_size": int(sizes.max()),
                "std_packet_size": round(float(sizes.std(ddof=0)), 6),
                "mean_inter_arrival_time": round(float(iat.mean()) if not iat.empty else 0.0, 6),
                "std_inter_arrival_time": round(float(iat.std(ddof=0)) if not iat.empty else 0.0, 6),
                "upload_download_ratio": round(bytes_sent / max(bytes_received, 1.0), 6),
            }
        )

    bang_features = pd.DataFrame(cac_dong)
    bang_features.to_csv(duong_dan_ra, index=False)
    logger.info("Da tinh features cho %s flows", len(bang_features))
    return str(duong_dan_ra)


if __name__ == "__main__":
    tinh_dac_trung_flow()
