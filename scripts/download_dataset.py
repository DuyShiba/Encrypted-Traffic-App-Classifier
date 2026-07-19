from __future__ import annotations

import os
import random
from pathlib import Path

import numpy as np
import pandas as pd

from common_utils import (
    CAC_COT_DAC_TRUNG,
    CAC_LOP_UNG_DUNG,
    THU_MUC_DU_LIEU,
    THU_MUC_PCAP,
    cau_hinh_log,
    ghi_json,
    tao_dac_trung_mau,
    tao_thu_muc_can_thiet,
)


MAX_RAW_CSV_MB = 500


def _cho_phep_synthetic_fallback() -> bool:
    gia_tri = os.getenv("ALLOW_SYNTHETIC_FALLBACK", "false")
    return gia_tri.strip().lower() in {"1", "true", "yes", "y", "on"}


def _kiem_tra_kich_thuoc_file(duong_dan: Path, gioi_han_mb: int) -> None:
    if not duong_dan.exists():
        raise FileNotFoundError(f"Khong tim thay file: {duong_dan}")
    kich_thuoc_mb = duong_dan.stat().st_size / (1024 * 1024)
    if kich_thuoc_mb > gioi_han_mb:
        raise ValueError(
            f"File qua lon: {kich_thuoc_mb:.2f} MB > {gioi_han_mb} MB"
        )


def _doc_csv_an_toan(
    duong_dan: Path,
    ten_file: str,
    gioi_han_mb: int,
    chunksize: int = 100_000,
) -> pd.DataFrame:
    _kiem_tra_kich_thuoc_file(duong_dan, gioi_han_mb)
    try:
        cac_chunk = pd.read_csv(duong_dan, chunksize=chunksize)
        return pd.concat(cac_chunk, ignore_index=True)
    except ValueError as loi:
        raise ValueError(f"{ten_file} khong co du lieu") from loi


def _tao_sample_pcap_neu_co_scapy(duong_dan_pcap: Path) -> bool:
    try:
        from scapy.all import IP, TCP, UDP, Raw, wrpcap
    except ImportError:
        return False

    goi_tin = []
    thoi_gian = 1.0
    cau_hinh_flow = [
        ("10.0.0.10", "93.184.216.34", 51001, 443, "tcp", 12, 380),
        ("10.0.0.11", "142.250.190.78", 51002, 443, "udp", 18, 950),
        ("10.0.0.12", "104.18.12.20", 51003, 443, "tcp", 40, 1200),
        ("10.0.0.13", "13.107.42.14", 51004, 443, "tcp", 22, 260),
    ]
    for src, dst, sport, dport, proto, so_goi, kich_thuoc in cau_hinh_flow:
        for i in range(so_goi):
            if i % 2 == 0:
                ip = IP(src=src, dst=dst)
                sp, dp = sport, dport
            else:
                ip = IP(src=dst, dst=src)
                sp, dp = dport, sport
            if proto == "tcp":
                pkt = ip / TCP(sport=sp, dport=dp) / Raw(
                    load=bytes(max(1, kich_thuoc // 2))
                )
            else:
                pkt = ip / UDP(sport=sp, dport=dp) / Raw(
                    load=bytes(max(1, kich_thuoc // 2))
                )
            pkt.time = thoi_gian
            thoi_gian += random.uniform(0.01, 0.18)
            goi_tin.append(pkt)
    wrpcap(str(duong_dan_pcap), goi_tin)
    return True


def _tim_cot_nhan(cac_cot: list[str]) -> str:
    for ten in ["application_type", "traffic_type", "application", "label", "class"]:
        if ten in cac_cot:
            return ten
    raise ValueError(
        "Raw dataset thieu cot nhan. Can mot trong: "
        "application_type, traffic_type, application, label, class."
    )


def _doc_so(bang: pd.DataFrame, ten_cot: str, mac_dinh: float = 0.0) -> pd.Series:
    if ten_cot not in bang.columns:
        return pd.Series(mac_dinh, index=bang.index, dtype="float64")

    du_lieu_cu = bang[ten_cot]
    du_lieu_moi = pd.to_numeric(du_lieu_cu, errors="coerce")
    so_dong_loi = int((du_lieu_moi.isna() & du_lieu_cu.notna()).sum())
    so_dong_vo_cuc = int(np.isinf(du_lieu_moi).sum())
    if so_dong_loi or so_dong_vo_cuc:
        raise ValueError(
            f"raw_dataset.csv.{ten_cot} co du lieu so khong hop le: "
            f"parse_error={so_dong_loi}, infinite={so_dong_vo_cuc}"
        )

    return du_lieu_moi.fillna(mac_dinh)


def _chuyen_raw_sang_training(bang_raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    cot_nhan = _tim_cot_nhan(list(bang_raw.columns))
    duration_raw = _doc_so(bang_raw, "duration", 0.0).clip(lower=1.0)
    duration_seconds = duration_raw / 1_000_000.0
    # Dataset goc dung microseconds cho duration/IAT.
    flow_pkts_per_second = _doc_so(bang_raw, "flowPktsPerSecond", 0.0).clip(lower=0.0)
    flow_bytes_per_second = _doc_so(bang_raw, "flowBytesPerSecond", 0.0).clip(lower=0.0)

    packet_count = (flow_pkts_per_second * duration_seconds).round().clip(lower=1)
    total_bytes = (flow_bytes_per_second * duration_seconds).round().clip(lower=1)
    mean_packet_size = (total_bytes / packet_count).clip(lower=1)

    mean_fiat = _doc_so(bang_raw, "mean_fiat", 0.0).clip(lower=0.0)
    mean_biat = _doc_so(bang_raw, "mean_biat", 0.0).clip(lower=0.0)
    upload_weight = (1 / (mean_fiat + 1)) / (
        (1 / (mean_fiat + 1)) + (1 / (mean_biat + 1))
    )
    upload_weight = upload_weight.replace(
        [np.inf, -np.inf],
        np.nan,
    ).fillna(0.5).clip(lower=0.05, upper=0.95)
    bytes_sent = (total_bytes * upload_weight).round().clip(lower=1)
    bytes_received = (total_bytes - bytes_sent).round().clip(lower=1)

    min_packet_size = (mean_packet_size * 0.35).round().clip(lower=40)
    max_packet_size = (mean_packet_size * 1.75).round()
    max_packet_size = max_packet_size.where(
        max_packet_size > min_packet_size,
        min_packet_size + 1,
    )
    std_packet_size = (max_packet_size - min_packet_size) / 4
    mean_inter_arrival_time = (
        _doc_so(bang_raw, "mean_flowiat", 0.0) / 1_000_000.0
    ).clip(lower=0.0)
    std_inter_arrival_time = (
        _doc_so(bang_raw, "std_flowiat", 0.0) / 1_000_000.0
    ).clip(lower=0.0)
    upload_download_ratio = bytes_sent / bytes_received.clip(lower=1)

    bang_training = pd.DataFrame(
        {
            "duration": duration_seconds.round(6),
            "packet_count": packet_count.astype(int),
            "total_bytes": total_bytes.astype(int),
            "bytes_sent": bytes_sent.astype(int),
            "bytes_received": bytes_received.astype(int),
            "mean_packet_size": mean_packet_size.round(6),
            "min_packet_size": min_packet_size.astype(int),
            "max_packet_size": max_packet_size.astype(int),
            "std_packet_size": std_packet_size.round(6),
            "mean_inter_arrival_time": mean_inter_arrival_time.round(6),
            "std_inter_arrival_time": std_inter_arrival_time.round(6),
            "upload_download_ratio": upload_download_ratio.round(6),
            "application_type": bang_raw[cot_nhan].astype(str).str.strip(),
        }
    )
    bang_training = bang_training.replace([np.inf, -np.inf], np.nan).dropna()
    bang_training = bang_training[bang_training["application_type"] != ""]
    bang_training = bang_training.sample(frac=1.0, random_state=42).reset_index(drop=True)

    ho_so = {
        "source": ".pi/data/raw_dataset.csv",
        "label_column": cot_nhan,
        "rows_in": int(len(bang_raw)),
        "rows_out": int(len(bang_training)),
        "feature_columns": CAC_COT_DAC_TRUNG,
        "notes": [
            "duration va flow IAT duoc doi tu microseconds sang seconds.",
            "packet_count duoc uoc luong tu flowPktsPerSecond * duration_seconds.",
            "total_bytes duoc uoc luong tu flowBytesPerSecond * duration_seconds.",
            "bytes_sent/bytes_received duoc suy ra tu mean_fiat va mean_biat.",
            "packet size min/max/std duoc suy ra vi raw dataset khong co truc tiep.",
        ],
    }
    return bang_training, ho_so


def _tao_training_synthetic() -> tuple[pd.DataFrame, dict]:
    bo_ngau_nhien = random.Random(42)
    cac_dong = []
    for ung_dung in CAC_LOP_UNG_DUNG:
        for _ in range(180):
            cac_dong.append(tao_dac_trung_mau(ung_dung, bo_ngau_nhien))
    bang_training = pd.DataFrame(cac_dong).sample(frac=1.0, random_state=42).reset_index(drop=True)
    return bang_training, {
        "source": "synthetic_fallback",
        "rows_in": int(len(bang_training)),
        "rows_out": int(len(bang_training)),
        "notes": ["ALLOW_SYNTHETIC_FALLBACK=true nen dung synthetic training data."],
    }


def chuan_bi_dataset() -> Path:
    logger = cau_hinh_log("download_dataset")
    tao_thu_muc_can_thiet()
    duong_dan_raw = THU_MUC_DU_LIEU / "raw_dataset.csv"

    if duong_dan_raw.exists():
        logger.info("Doc raw dataset that tu .pi/data/raw_dataset.csv")
        bang_raw = _doc_csv_an_toan(
            duong_dan_raw,
            "raw_dataset.csv",
            gioi_han_mb=MAX_RAW_CSV_MB,
        )
        bang_training, ho_so = _chuyen_raw_sang_training(bang_raw)
    else:
        if not _cho_phep_synthetic_fallback():
            raise FileNotFoundError(
                "Khong co .pi/data/raw_dataset.csv. "
                "Neu chi demo synthetic, dat ALLOW_SYNTHETIC_FALLBACK=true."
            )
        logger.warning("Khong co raw dataset, dang dung synthetic fallback.")
        bang_training, ho_so = _tao_training_synthetic()

    duong_dan_training = THU_MUC_DU_LIEU / "training_flows.csv"
    bang_training.to_csv(duong_dan_training, index=False)
    ghi_json(THU_MUC_DU_LIEU / "training_profile.json", ho_so)

    duong_dan_pcap = THU_MUC_PCAP / "sample_input.pcap"
    if not duong_dan_pcap.exists():
        if not _cho_phep_synthetic_fallback():
            raise FileNotFoundError(
                "Khong co .pi/data/pcaps/sample_input.pcap. "
                "Production khong tu tao PCAP gia lap. "
                "Neu chi demo synthetic, dat ALLOW_SYNTHETIC_FALLBACK=true."
            )
        da_tao_pcap = _tao_sample_pcap_neu_co_scapy(duong_dan_pcap)
        if da_tao_pcap:
            logger.warning("Da tao sample synthetic PCAP tai %s", duong_dan_pcap)
        else:
            raise RuntimeError(
                "Khong tao duoc sample PCAP vi thieu Scapy. "
                "Cai scapy hoac dat san file PCAP that."
            )

    logger.info(
        "Da tao training_flows.csv tu %s voi %s dong",
        ho_so.get("source"),
        len(bang_training),
    )
    return duong_dan_training


if __name__ == "__main__":
    chuan_bi_dataset()
