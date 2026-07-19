from __future__ import annotations

import os
import random
from collections import Counter
from pathlib import Path

import pandas as pd

from common_utils import (
    THU_MUC_DU_LIEU,
    THU_MUC_PCAP,
    cau_hinh_log,
    ghi_json,
    tao_dac_trung_mau,
    tao_thu_muc_can_thiet,
)


MAX_PCAP_MB = 200
MAX_PCAP_PACKETS = 200_000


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


def _flow_key(src: str, dst: str, sport: int, dport: int, proto: str) -> tuple:
    ben_a = (src, int(sport))
    ben_b = (dst, int(dport))
    if ben_a <= ben_b:
        return ben_a[0], ben_b[0], ben_a[1], ben_b[1], proto
    return ben_b[0], ben_a[0], ben_b[1], ben_a[1], proto


def _fallback_extracted_flows() -> pd.DataFrame:
    bo_ngau_nhien = random.Random(7)
    cac_dong = []
    for flow_idx, ung_dung in enumerate(["BROWSING", "STREAMING", "FILE_TRANSFER", "CHAT", "VOIP", "VPN"]):
        dac_trung = tao_dac_trung_mau(ung_dung, bo_ngau_nhien)
        packet_count = int(dac_trung["packet_count"])
        src = f"10.0.0.{flow_idx + 10}"
        dst = f"203.0.113.{flow_idx + 20}"
        sport = 52000 + flow_idx
        dport = 443
        proto = "tcp" if flow_idx % 2 == 0 else "udp"
        flow_id = f"{src}:{sport}-{dst}:{dport}-{proto}"
        thoi_gian = 1000.0 + flow_idx * 20
        for packet_idx in range(packet_count):
            huong = "forward" if packet_idx % 3 != 0 else "backward"
            kich_thuoc = max(
                60,
                int(
                    bo_ngau_nhien.gauss(
                        float(dac_trung["mean_packet_size"]),
                        float(dac_trung["std_packet_size"]) + 1,
                    )
                ),
            )
            cac_dong.append(
                {
                    "flow_id": flow_id,
                    "src_ip": src if huong == "forward" else dst,
                    "dst_ip": dst if huong == "forward" else src,
                    "src_port": sport if huong == "forward" else dport,
                    "dst_port": dport if huong == "forward" else sport,
                    "protocol": proto,
                    "timestamp": round(thoi_gian, 6),
                    "packet_size": kich_thuoc,
                    "direction": huong,
                    "source": "synthetic_fallback",
                }
            )
            thoi_gian += max(
                0.001,
                bo_ngau_nhien.gauss(float(dac_trung["mean_inter_arrival_time"]), 0.01),
            )
    return pd.DataFrame(cac_dong)


def _ghi_fallback_neu_duoc_phep(logger, duong_dan_ra: Path, ly_do: str) -> Path:
    if not _cho_phep_synthetic_fallback():
        raise RuntimeError(
            f"{ly_do}. Neu chi demo synthetic, dat ALLOW_SYNTHETIC_FALLBACK=true."
        )

    bang_fallback = _fallback_extracted_flows()
    bang_fallback.to_csv(duong_dan_ra, index=False)
    logger.warning("%s Da ghi extracted_flows.csv bang synthetic fallback.", ly_do)
    return duong_dan_ra


def _import_scapy_pcap():
    try:
        from scapy.all import IP, TCP, UDP, PcapReader
    except ImportError as loi:
        raise RuntimeError("Thieu Scapy. Cai bang: pip install scapy") from loi
    return IP, TCP, UDP, PcapReader


def trich_xuat_tls_flows() -> Path:
    logger = cau_hinh_log("extract_tls_flows")
    tao_thu_muc_can_thiet()
    duong_dan_pcap = THU_MUC_PCAP / "sample_input.pcap"
    duong_dan_ra = THU_MUC_DU_LIEU / "extracted_flows.csv"

    if not duong_dan_pcap.exists():
        return _ghi_fallback_neu_duoc_phep(
            logger,
            duong_dan_ra,
            "Khong co sample_input.pcap",
        )

    _kiem_tra_kich_thuoc_file(duong_dan_pcap, MAX_PCAP_MB)

    try:
        IP, TCP, UDP, PcapReader = _import_scapy_pcap()
    except RuntimeError as loi:
        return _ghi_fallback_neu_duoc_phep(logger, duong_dan_ra, str(loi))

    flow_dau_tien: dict[tuple, tuple[str, int]] = {}
    cac_dong = []
    thong_ke = Counter()
    thoi_gian_dau = None
    thoi_gian_cuoi = None

    with PcapReader(str(duong_dan_pcap)) as reader:
        for so_thu_tu, pkt in enumerate(reader, start=1):
            if so_thu_tu > MAX_PCAP_PACKETS:
                raise ValueError(
                    f"PCAP vuot gioi han {MAX_PCAP_PACKETS} packets"
                )

            thong_ke["total_packets"] += 1
            thoi_gian_pkt = float(pkt.time)
            if thoi_gian_dau is None:
                thoi_gian_dau = thoi_gian_pkt
            thoi_gian_cuoi = thoi_gian_pkt

            if IP not in pkt:
                thong_ke["non_ip_packets"] += 1
                continue
            thong_ke["ip_packets"] += 1

            if TCP in pkt:
                proto = "tcp"
                sport, dport = int(pkt[TCP].sport), int(pkt[TCP].dport)
                thong_ke["tcp_packets"] += 1
            elif UDP in pkt:
                proto = "udp"
                sport, dport = int(pkt[UDP].sport), int(pkt[UDP].dport)
                thong_ke["udp_packets"] += 1
            else:
                thong_ke["other_ip_packets"] += 1
                continue

            if 443 not in (sport, dport):
                continue

            thong_ke[f"{proto}_443_packets"] += 1
            src = str(pkt[IP].src)
            dst = str(pkt[IP].dst)
            key = _flow_key(src, dst, sport, dport, proto)
            flow_id = f"{key[0]}:{key[2]}-{key[1]}:{key[3]}-{key[4]}"
            if key not in flow_dau_tien:
                flow_dau_tien[key] = (src, sport)
            huong = "forward" if flow_dau_tien[key] == (src, sport) else "backward"
            cac_dong.append(
                {
                    "flow_id": flow_id,
                    "src_ip": src,
                    "dst_ip": dst,
                    "src_port": sport,
                    "dst_port": dport,
                    "protocol": proto,
                    "timestamp": thoi_gian_pkt,
                    "packet_size": int(len(pkt)),
                    "direction": huong,
                    "source": "pcap",
                }
            )

    if not cac_dong:
        return _ghi_fallback_neu_duoc_phep(
            logger,
            duong_dan_ra,
            "PCAP khong co TCP/443 hoac UDP/443",
        )

    bang_ra = pd.DataFrame(cac_dong)
    bang_ra = bang_ra[
        [
            "flow_id",
            "src_ip",
            "dst_ip",
            "src_port",
            "dst_port",
            "protocol",
            "timestamp",
            "packet_size",
            "direction",
            "source",
        ]
    ]
    bang_ra.to_csv(duong_dan_ra, index=False)
    ghi_json(
        THU_MUC_DU_LIEU / "pcap_profile.json",
        {
            "pcap_file": ".pi/data/pcaps/sample_input.pcap",
            "source": "pcap",
            "max_pcap_packets": MAX_PCAP_PACKETS,
            "total_packets": int(thong_ke["total_packets"]),
            "ip_packets": int(thong_ke["ip_packets"]),
            "non_ip_packets": int(thong_ke["non_ip_packets"]),
            "tcp_packets": int(thong_ke["tcp_packets"]),
            "udp_packets": int(thong_ke["udp_packets"]),
            "tcp_443_packets": int(thong_ke["tcp_443_packets"]),
            "udp_443_packets": int(thong_ke["udp_443_packets"]),
            "tls_https_packet_records": int(len(bang_ra)),
            "tls_https_flows": int(bang_ra["flow_id"].nunique()),
            "capture_duration_seconds": round((thoi_gian_cuoi - thoi_gian_dau), 6)
            if thoi_gian_dau is not None and thoi_gian_cuoi is not None
            else 0,
            "columns": list(bang_ra.columns),
        },
    )
    logger.info(
        "Da trich xuat %s packet records tu %s TLS/HTTPS flows",
        len(bang_ra),
        bang_ra["flow_id"].nunique(),
    )
    return duong_dan_ra


if __name__ == "__main__":
    trich_xuat_tls_flows()
