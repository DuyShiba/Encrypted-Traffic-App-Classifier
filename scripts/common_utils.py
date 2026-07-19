from __future__ import annotations

import os
import json
import logging
import random
import pandas as pd
from pathlib import Path
from typing import Any



THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_PI = THU_MUC_GOC / ".pi"
THU_MUC_DU_LIEU = THU_MUC_PI / "data"
THU_MUC_PCAP = THU_MUC_DU_LIEU / "pcaps"
THU_MUC_LOG = THU_MUC_PI / "logs"
THU_MUC_TRIAGE = THU_MUC_PI / "triage"
THU_MUC_KET_QUA = THU_MUC_GOC / "results"

CAC_COT_DAC_TRUNG = [
    "duration",
    "packet_count",
    "total_bytes",
    "bytes_sent",
    "bytes_received",
    "mean_packet_size",
    "min_packet_size",
    "max_packet_size",
    "std_packet_size",
    "mean_inter_arrival_time",
    "std_inter_arrival_time",
    "upload_download_ratio",
]

CAC_LOP_UNG_DUNG = ["BROWSING", "CHAT", "FILE_TRANSFER", "STREAMING", "VOIP", "VPN"]

MAX_CSV_MB = 500
MAX_PCAP_MB = 500
MAX_PCAP_PACKETS = 1_000_000
HUONG_HOP_LE = {"forward", "backward"}



def tao_thu_muc_can_thiet() -> None:
    for duong_dan in [THU_MUC_DU_LIEU, THU_MUC_PCAP, THU_MUC_LOG, THU_MUC_TRIAGE, THU_MUC_KET_QUA]:
        duong_dan.mkdir(parents=True, exist_ok=True)


def cau_hinh_log(ten_script: str) -> logging.Logger:
    tao_thu_muc_can_thiet()
    logger = logging.getLogger(ten_script)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    dinh_dang = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    for ten_file in ["run.log", "audit.log"]:
        bo_ghi = logging.FileHandler(THU_MUC_LOG / ten_file, encoding="utf-8")
        bo_ghi.setFormatter(dinh_dang)
        logger.addHandler(bo_ghi)

    bo_ghi_man_hinh = logging.StreamHandler()
    bo_ghi_man_hinh.setFormatter(dinh_dang)
    logger.addHandler(bo_ghi_man_hinh)
    return logger


def ghi_json(duong_dan: Path, noi_dung: dict[str, Any] | list[Any]) -> None:
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    duong_dan.write_text(json.dumps(noi_dung, ensure_ascii=False, indent=2), encoding="utf-8")


def doc_json(duong_dan: Path) -> dict[str, Any]:
    if not duong_dan.exists():
        raise FileNotFoundError(f"Khong tim thay file JSON: {duong_dan}")
    return json.loads(duong_dan.read_text(encoding="utf-8"))

def lay_bien_bool_env(ten_bien: str, mac_dinh: bool = False) -> bool:
    gia_tri = os.getenv(ten_bien)
    if gia_tri is None:
        return mac_dinh
    return gia_tri.strip().lower() in {"1", "true", "yes", "y", "on"}

def cho_phep_synthetic_fallback() -> bool:
    return lay_bien_bool_env("ALLOW_SYNTHETIC_FALLBACK", False)

def tao_dac_trung_mau(ung_dung: str, bo_ngau_nhien: random.Random) -> dict[str, float | int | str]:
    """Tao mot dong feature synthetic co phan biet hanh vi ung dung."""
    cau_hinh = {
        "BROWSING": (1.2, 18, 16000, 0.35, 700),
        "CHAT": (0.8, 12, 4200, 0.55, 260),
        "FILE_TRANSFER": (7.0, 90, 260000, 0.18, 1300),
        "STREAMING": (8.5, 120, 360000, 0.08, 1150),
        "VOIP": (12.0, 180, 72000, 0.50, 220),
        "VPN": (6.0, 110, 190000, 0.45, 900),
    }
    duration_goc, packet_goc, byte_goc, ti_le_up, size_goc = cau_hinh[ung_dung]
    duration = max(0.05, bo_ngau_nhien.gauss(duration_goc, duration_goc * 0.18))
    packet_count = max(3, int(bo_ngau_nhien.gauss(packet_goc, packet_goc * 0.15)))
    total_bytes = max(300, int(bo_ngau_nhien.gauss(byte_goc, byte_goc * 0.20)))
    bytes_sent = max(1, int(total_bytes * min(0.95, max(0.03, bo_ngau_nhien.gauss(ti_le_up, 0.06)))))
    bytes_received = max(1, total_bytes - bytes_sent)
    mean_packet_size = total_bytes / packet_count
    min_packet_size = max(40, int(bo_ngau_nhien.gauss(size_goc * 0.35, 30)))
    max_packet_size = max(min_packet_size + 1, int(bo_ngau_nhien.gauss(size_goc * 1.6, 120)))
    std_packet_size = abs(bo_ngau_nhien.gauss(size_goc * 0.28, 35))
    mean_iat = duration / max(1, packet_count - 1)
    std_iat = abs(bo_ngau_nhien.gauss(mean_iat * 0.45, mean_iat * 0.12))
    return {
        "duration": round(duration, 6),
        "packet_count": packet_count,
        "total_bytes": total_bytes,
        "bytes_sent": bytes_sent,
        "bytes_received": bytes_received,
        "mean_packet_size": round(mean_packet_size, 6),
        "min_packet_size": min_packet_size,
        "max_packet_size": max_packet_size,
        "std_packet_size": round(std_packet_size, 6),
        "mean_inter_arrival_time": round(mean_iat, 6),
        "std_inter_arrival_time": round(std_iat, 6),
        "upload_download_ratio": round(bytes_sent / bytes_received, 6),
        "application_type": ung_dung,
    }
